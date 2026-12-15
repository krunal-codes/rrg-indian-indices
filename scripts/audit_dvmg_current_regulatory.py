#!/usr/bin/env python3
"""Offline primary-cell reconstruction and release-isolation checks (no acquisition)."""
import argparse
import hashlib
import json
from pathlib import Path
from dvmg_current_engine import ROOT
from dvmg_regulatory_inputs import reconstruct,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--previous',type=Path,required=True)
    args=parser.parse_args();base=args.directory.resolve()
    current=json.loads((base/'snapshot.json').read_text())
    previous=json.loads(args.previous.read_text());prior={r['symbol']:r for r in previous['stocks']}
    assert set(prior)=={r['symbol'] for r in current['stocks']},'Universe changed'
    claims=json.loads((base/'primary/claims.json').read_text())
    assert sha(base/'primary/claims.json')==current['methodology_config']['regulatory_claims_sha256']
    cells=[]
    for claim in claims['claims']:
        value=reconstruct(claim,base/'primary')
        stock=next(r for r in current['stocks'] if r['symbol']==claim['symbol'])
        assert stock['isin']==claim['isin']
        assert stock['features'][claim['metric']]['reported_value']==value
        cells.append({'symbol':claim['symbol'],'metric':claim['metric'],'reconstructed_fraction':value,
            'period_end':claim['period_end'],'reporting_basis':claim['reporting_basis'],
            'measurement_basis':claim['measurement_basis'],'extraction_method':claim.get('extraction_method','native_text'),
            'source_url':claim['source_url'],'page':claim['pdf_page'],'pdf_sha256':claim['pdf']['sha256'],
            'render_sha256':claim['render']['sha256'],'reconstruction_passed':True})
    bank_changes=[]
    def comparable(value):
        # The display label changed; population membership and reference sizes did not.
        if isinstance(value,dict):return {k:({family:round(points,12) for family,points in v.items()} if k=='family_contributions' else comparable(v)) for k,v in value.items() if k!='reference_universe'}
        if isinstance(value,list):return [comparable(v) for v in value]
        return value
    for row in current['stocks']:
        old=prior[row['symbol']]
        for letter in 'VMG':
            assert comparable(row['scores'][letter])==comparable(old['scores'][letter]),(row['symbol'],letter,'changed')
        if row['model']!='bank':assert comparable(row['scores']['D'])==comparable(old['scores']['D']),(row['symbol'],'nonbank D changed')
        elif row['scores']['D']['value']!=old['scores']['D']['value']:
            bank_changes.append({'symbol':row['symbol'],'previous_D':old['scores']['D']['value'],'current_D':row['scores']['D']['value']})
    for source in current['input_manifest']:
        assert sha(ROOT/source['path'])==source['sha256'],source['path']
    coverage={metric:len({c['symbol'] for c in cells if c['metric']==metric}) for metric in ['capital_adequacy','liquidity_coverage']}
    report={'as_of':current['as_of'],'model_version':current['model_version'],
        'claims_sha256':sha(base/'primary/claims.json'),'reviewed_cell_count':len(cells),
        'reference_coverage':{'reviewed_banks':len({c['symbol'] for c in cells}),
            'eligible_banks':sum(r['model']=='bank' and r['eligibility']['status']=='eligible' for r in current['stocks']),
            **coverage},'cells':cells,'snapshot_counts':current['counts'],'scope_policy':claims['scope_policy'],
        'comparison':{'previous_version':previous['model_version'],'all_VMG_unchanged':True,'all_nonbank_D_unchanged':True,'bank_D_changes':bank_changes,
            'comparison_policy':'Scores, coverage, inputs, percentiles and contributions exact; family sums compared at 12 decimals for floating summation order; reference-universe display label excluded, membership and sizes unchanged'},
        'historical_database_sha256':sha(ROOT/'data/dvmg/evidence.sqlite'),
        'source_manifest_verified':True,
        'access_issues':{'KOTAKBANK':'Official LCR download HTTP403; no source bytes admitted',
            'SBIN':'Indexed LCR and official index HTTP404; no source bytes admitted',
            'BANKBARODA':'Saved index is CAPTCHA verification page; source stopped without solving or bypass',
            'FEDERALBNK':'Official capital link returned HTTP200 non-PDF response; capital value withheld; independently retrieved LCR verified'},
        'limitations':['Selected source subset; no complete bank-risk ranking or recall certification',
            'No owners-equity attribution inferred; bank D remains 85% coverage for published observations',
            'Three annual endpoints cannot establish three-year lender growth CAGR',
            'Regulatory scopes are separate from accounting scopes; no cross-scope arithmetic',
            'RBL capital infusion in June2026 limits historical comparability; current observation only',
            'OCR tool versions and language data are pinned; rebuild requires matching tools or a new review']}
    target=ROOT/'research/dvmg/reports/current-primary-regulatory-checks.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    lender_path=ROOT/'research/dvmg/reports/current-lender-input-coverage.json'
    lender=json.loads(lender_path.read_text());lender.update(as_of=current['as_of'],model_version=current['model_version'],counts=current['counts'])
    lender['lenders']=[{'symbol':r['symbol'],'model':r['model'],'coverage':r['lender_input_coverage'],
        'scores':{letter:{k:v for k,v in r['scores'][letter].items() if k not in ['features','families']} for letter in 'DG'}}
        for r in current['stocks'] if r.get('lender_input_coverage')]
    lender['source_manifest']=current['input_manifest']
    lender['historical_database_sha256']=report['historical_database_sha256']
    lender_path.write_text(json.dumps(lender,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['model_version','reviewed_cell_count','reference_coverage','comparison','historical_database_sha256']},indent=2))


if __name__=='__main__':main()
