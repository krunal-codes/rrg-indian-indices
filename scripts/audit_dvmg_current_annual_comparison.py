#!/usr/bin/env python3
"""Bounded current-0.11 acceptance against frozen current-0.10, including peer effects."""
import json
from statistics import median
from dvmg_current_engine import ROOT, CONFIG, number
from dvmg_lender_comparability import apply_comparability
from dvmg_regulatory_inputs import sha
from audit_dvmg_current_comparability import comparable, DB_SHA

BASE=ROOT/'data/dvmg/current/nifty500'
KEYS={'lender_nii_yoy','lender_pat_yoy','lender_nii_acceleration','lender_pat_acceleration','lender_nii_consistency'}


def main():
    current=json.loads((BASE/'snapshot.json').read_text())
    old=json.loads((BASE/'releases/current-0.10/snapshot.json').read_text())
    assert current['model_version']=='current-0.11' and old['model_version']=='current-0.10'
    prior={r['symbol']:r for r in old['stocks']};rows=current['stocks']
    assert set(prior)=={r['symbol'] for r in rows} and old['counts']==current['counts']
    config=json.loads(CONFIG.read_text());assert config==current['methodology_config']
    for s in [current,old]:
        for source in s['input_manifest']:
            if s is old and ROOT/source['path'] in (CONFIG,BASE/'comparability/claims.json'):continue
            assert sha(ROOT/source['path'])==source['sha256'],source['path']
    assert config['non_comparable_industry_input_policy']=='Preserve base comparability reason; omit uncomputed industry-relative reported value'
    before=old['methodology_config']
    assert {k:v for k,v in config.items() if k not in ('version','lender_comparability_claims_sha256','non_comparable_industry_input_policy')}=={k:v for k,v in before.items() if k not in ('version','lender_comparability_claims_sha256','non_comparable_industry_input_policy')}
    claims_path=BASE/'comparability/claims.json';assert sha(claims_path)==config['lender_comparability_claims_sha256']
    frozen=BASE/'releases/current-0.10/comparability-claims.json';assert sha(frozen)==before['lender_comparability_claims_sha256']
    claims=json.loads(claims_path.read_text())['claims'];previous_claims=json.loads(frozen.read_text())['claims']
    assert claims[:-1]==previous_claims and claims[-1]['symbol']=='ICICIBANK'
    assert claims[-1]['effect']=='withhold_reviewed_annual_comparison'
    replay=json.loads(json.dumps(prior['ICICIBANK']['features']))
    apply_comparability(replay,BASE/'comparability',symbol='ICICIBANK',isin=prior['ICICIBANK']['isin'],as_of=current['as_of'],expected_sha256=config['lender_comparability_claims_sha256'])
    changed_derived=[];g_changes=[]
    eligible=[r for r in rows if r['eligibility']['status']=='eligible']
    for row in rows:
        previous=prior[row['symbol']]
        assert row['queue']==previous['queue'] and row['scores']['G']['value']==previous['scores']['G']['value']
        for letter in 'DVM':assert comparable(row['scores'][letter])==comparable(previous['scores'][letter]),(row['symbol'],letter)
        if row['model']!='bank':assert comparable(row['scores']['G'])==comparable(previous['scores']['G']),row['symbol']
        elif comparable(row['scores']['G'])!=comparable(previous['scores']['G']):g_changes.append(row['symbol'])
        assert set(row['features'])==set(previous['features'])
        for key,cell in row['features'].items():
            old_cell=previous['features'][key]
            if row['symbol']=='ICICIBANK' and key in KEYS:
                assert cell==replay[key] and cell['status']=='non_comparable' and cell['value'] is None,key
                preserved=old_cell.get('reported_value') if old_cell['status']=='non_comparable' else old_cell['value']
                assert cell['reported_value']==preserved
            elif row['model']=='bank' and key=='lender_industry_nii' and row in eligible:
                source=row['features']['lender_nii_yoy']
                peers=[p['features']['lender_nii_yoy'] for p in eligible if p['symbol']!=row['symbol'] and p['model']==row['model'] and p.get('industry') and p.get('industry')==row.get('industry')]
                vals=[p['value'] for p in peers if p['status']=='available' and number(p['value']) and p['period_end']==source['period_end'] and p['reporting_basis']==source['reporting_basis']]
                med=median(vals) if len(vals)>=config['minimum_industry_peers'] else None
                value=source['value']-med if source['status']=='available' and number(source['value']) and number(med) else None
                expected={**source,'value':value,'status':'available' if value is not None else 'missing','industry_median':med,'peer_count':len(vals),'reason':None if value is not None else 'Insufficient eligible lender peers with matching annual period, business model, industry and reporting scope','source':'Eligible same-model/industry/period/scope NII YoY peers, excluding company'}
                if source.get('status')=='non_comparable':
                    expected.pop('reported_value',None)
                    expected['reason']='Base annual NII growth is non-comparable: '+source.get('reason','Reviewed issuer comparison excluded')
                assert cell==expected,(row['symbol'],'independently recomputed peer input')
                if cell!=old_cell:changed_derived.append(row['symbol'])
            else:assert cell==old_cell,(row['symbol'],key)
    icici=next(r for r in rows if r['symbol']=='ICICIBANK')
    assert icici['scores']['G']['coverage']==0 and icici['scores']['G']['value'] is None
    assert sha(ROOT/'data/dvmg/evidence.sqlite')==DB_SHA
    report={'model_version':current['model_version'],'as_of':current['as_of'],'status':'passed','previous_version':old['model_version'],
        'all_500_DVM_unchanged':True,'all_nonbank_G_unchanged':True,'all_published_G_and_queues_unchanged':True,
        'excluded_or_provenance_updated_inputs':{'ICICIBANK':sorted(KEYS)},'independently_recomputed_bank_industry_NII_changes':changed_derived,
        'bank_G_explanation_or_partial_changes':g_changes,'counts':current['counts'],'source_manifest_verified':True,'all_prior_observation_sources_unchanged':True,'all_prior_claims_preserved':True,
        'historical_database_sha256':DB_SHA,'snapshot_sha256':sha(BASE/'snapshot.json'),'config_sha256':sha(CONFIG),'claims_sha256':sha(claims_path),
        'scope':'Current annual comparison exclusion only. No adjusted financial series, original publication clocks, historical admission or backtest.'}
    (ROOT/'research/dvmg/reports/current-annual-comparison-checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
