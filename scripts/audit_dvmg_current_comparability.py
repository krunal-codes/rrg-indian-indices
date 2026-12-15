#!/usr/bin/env python3
"""Verify the bounded current-0.8 exclusion against the frozen current-0.7."""
import json
import argparse
from pathlib import Path
from dvmg_current_engine import ROOT, CONFIG
from dvmg_regulatory_inputs import sha
from dvmg_lender_comparability import apply_comparability

BASE=ROOT/'data/dvmg/current/nifty500'
EXCLUDED={'lender_nii_acceleration','lender_pat_acceleration','lender_nii_consistency'}
DB_SHA='70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603'


def comparable(value):
    if isinstance(value,dict):
        return {k:({f:round(n,12) for f,n in v.items()} if k=='family_contributions' else comparable(v)) for k,v in value.items()}
    if isinstance(value,list):return [comparable(v) for v in value]
    return value


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--previous-version',default='current-0.7');parser.add_argument('--changed-symbol',action='append');args=parser.parse_args()
    changed_symbols=set(args.changed_symbol or ['CUB'])
    current=json.loads((BASE/'snapshot.json').read_text())
    old=json.loads((BASE/'releases'/args.previous_version/'snapshot.json').read_text())
    assert old['model_version']==args.previous_version
    previous={r['symbol']:r for r in old['stocks']}
    assert set(previous)=={r['symbol'] for r in current['stocks']}
    assert current['counts']==old['counts']
    config=json.loads(CONFIG.read_text());prior_config=old['methodology_config']
    assert {k:v for k,v in config.items() if k not in ('version','lender_comparability_claims_sha256')}=={k:v for k,v in prior_config.items() if k not in ('version','lender_comparability_claims_sha256')}
    assert config==current['methodology_config']
    for source in current['input_manifest']:assert sha(ROOT/source['path'])==source['sha256'],source['path']
    for source in old['input_manifest']:
        if ROOT/source['path'] not in (CONFIG,BASE/'comparability/claims.json'):assert sha(ROOT/source['path'])==source['sha256'],source['path']
    old_claim_path=BASE/'releases'/args.previous_version/'comparability-claims.json'
    if prior_config.get('lender_comparability_claims_sha256'):
        assert sha(old_claim_path)==prior_config['lender_comparability_claims_sha256']
        old_claims=json.loads(old_claim_path.read_text())['claims'];new_claims=json.loads((BASE/'comparability/claims.json').read_text())['claims']
        assert new_claims[:len(old_claims)]==old_claims,'Prior reviewed claims changed'
    assert sha(ROOT/'data/dvmg/evidence.sqlite')==DB_SHA
    changed_bank_g=[]
    for row in current['stocks']:
        prior=previous[row['symbol']]
        assert row['queue']==prior['queue'],(row['symbol'],'queue')
        assert row['scores']['G']['value']==prior['scores']['G']['value'],(row['symbol'],'published G')
        for letter in 'DVM':assert comparable(row['scores'][letter])==comparable(prior['scores'][letter]),(row['symbol'],letter)
        if row['model']!='bank':assert comparable(row['scores']['G'])==comparable(prior['scores']['G']),row['symbol']
        elif comparable(row['scores']['G'])!=comparable(prior['scores']['G']):
            changed_bank_g.append({'symbol':row['symbol'],'previous_coverage':prior['scores']['G']['coverage'],
                'current_coverage':row['scores']['G']['coverage'],'previous_partial':prior['scores']['G']['partial_value'],'current_partial':row['scores']['G']['partial_value']})
        assert set(row['features'])==set(prior['features'])
        for key,cell in row['features'].items():
            if row['symbol'] in changed_symbols and key in EXCLUDED:
                assert cell['value'] is None and cell['status']=='non_comparable'
                assert cell['reported_value']==prior['features'][key]['value']
                assert cell['observation_periods']==prior['features'][key]['observation_periods']
            else:assert cell==prior['features'][key],(row['symbol'],key)
    for symbol in changed_symbols:
        row=next(r for r in current['stocks'] if r['symbol']==symbol)
        reconstructed=json.loads(json.dumps(previous[symbol]['features']))
        apply_comparability(reconstructed,BASE/'comparability',symbol=symbol,isin=row['isin'],as_of=current['as_of'],expected_sha256=config['lender_comparability_claims_sha256'])
        for key in EXCLUDED:assert reconstructed[key]==row['features'][key]
    report={'as_of':current['as_of'],'model_version':current['model_version'],'status':'passed',
        'all_500_DVM_unchanged':True,'all_nonbank_G_unchanged':True,'only_raw_feature_changes':{symbol:sorted(EXCLUDED) for symbol in sorted(changed_symbols)},
        'bank_G_changes':changed_bank_g,'latest_changed_bank_NII_PAT_yoy_unchanged':True,
        'source_manifest_verified':True,'all_prior_observation_sources_unchanged':True,
        'historical_database_sha256':DB_SHA,'snapshot_sha256':sha(BASE/'snapshot.json'),
        'comparability_claims_sha256':sha(BASE/'comparability/claims.json'),'counts':current['counts'],
        'policy':'Current-vintage conservative exclusion. Four reported annual endpoints are not four certified comparable periods. No restatement, provider splice, historical admission or backtest.'}
    out=ROOT/'research/dvmg/reports/current-comparability-checks.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['model_version','status','only_raw_feature_changes','counts']},indent=2))


if __name__=='__main__':main()
