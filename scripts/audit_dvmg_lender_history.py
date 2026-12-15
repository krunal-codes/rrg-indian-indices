#!/usr/bin/env python3
"""Read-only feasibility of extending lender histories from saved free sources.

Overlap agreement is evidence for investigation, never permission to splice series.
No score inputs, original filing clocks or historical evidence are written.
"""
import json
from pathlib import Path
from collections import Counter
from dvmg_current_engine import ROOT,number
from dvmg_regulatory_inputs import sha


def main():
    base=ROOT/'data/dvmg/current/nifty500'
    snapshot=json.loads((base/'snapshot.json').read_text());records=[];sources=[]
    for stock in snapshot['stocks']:
        if stock['model'] not in ('bank','nbfc'):continue
        symbol=stock['symbol'];pl=base/'screener'/f'{symbol}-profit_loss.json';annual=base/'lenders'/f'{symbol}-annual.json'
        a=json.loads(annual.read_text());s=json.loads(pl.read_text());data=s.get('data') or {};original=a.get('data') or {}
        sources.extend({'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in [pl,annual])
        labels=Counter(r['label'] for r in data.get('rows',[]));rows={r['label']:r['values'] for r in data.get('rows',[]) if labels[r['label']]==1}
        years=data.get('years') or [];overlaps=[]
        for p in original.get('periods',[]):
            label='Mar '+p['period_end'][:4] if p.get('period_end','').endswith('-03-31') else None
            if label not in years:continue
            i=years.index(label);income=p.get('income') or {}
            def cell(key):
                values=rows.get(key,[])
                return values[i] if i<len(values) and number(values[i]) else None
            rev,interest,pat=cell('Revenue'),cell('Interest'),cell('Net Profit')
            original_nii=income.get('net_interest_income');original_pat=income.get('net_income')
            nii_difference=rev-interest-original_nii/1e7 if all(number(v) for v in [rev,interest,original_nii]) else None
            pat_difference=pat-original_pat/1e7 if all(number(v) for v in [pat,original_pat]) else None
            overlaps.append({'period_end':p['period_end'],'candidate_revenue_minus_interest_cr':rev-interest if number(rev) and number(interest) else None,
                'reported_nii_cr':original_nii/1e7 if number(original_nii) else None,'nii_difference_cr':nii_difference,
                'candidate_net_profit_cr':pat,'reported_group_pat_cr':original_pat/1e7 if number(original_pat) else None,
                'group_pat_difference_cr':pat_difference,
                'nii_within_one_cr':abs(nii_difference)<=1.000001 if number(nii_difference) else None,
                'pat_within_one_cr':abs(pat_difference)<=1.000001 if number(pat_difference) else None})
        records.append({'symbol':symbol,'isin':stock['isin'],'model':stock['model'],
            'saved_screener_scope':data.get('financial_type'),'saved_annual_scope':original.get('statement_type'),
            'scope_label_agrees':data.get('financial_type')==original.get('statement_type'),
            'saved_screener_year_labels':years,'at_least_four_labels':len(years)>=4,
            'explicit_NII_row':any(k in rows for k in ['Net Interest Income','Net interest income','NII']),
            'explicit_group_PAT_attribution':False,'exact_flow_start_end_months_in_screener':False,
            'duplicate_row_labels':[k for k,v in labels.items() if v>1],
            'overlap_observations':overlaps,
            'all_overlap_NII_within_one_cr':len(overlaps)>=3 and all(p['nii_within_one_cr'] is True for p in overlaps),
            'all_overlap_PAT_within_one_cr':len(overlaps)>=3 and all(p['pat_within_one_cr'] is True for p in overlaps),
            'production_extension_ready':False,
            'blockers':['Revenue/Interest source labels do not certify bank interest-income/expense or NBFC NII definition',
                'Net Profit label does not establish group versus owners attribution and associate treatment',
                'Year labels alone do not certify annual flow duration, restatements or merger comparability',
                'Do not splice an older point from one provider into a newer-provider growth series']})
    report={'as_of':snapshot['as_of'],'active_model':snapshot['model_version'],'scope':'Saved sources only; no new provider calls or analytics changes',
        'counts':{'lenders':len(records),'banks':sum(r['model']=='bank' for r in records),'nbfcs':sum(r['model']=='nbfc' for r in records),
            'at_least_four_screener_year_labels':sum(r['at_least_four_labels'] for r in records),
            'all_three_NII_overlap_within_one_cr':sum(r['all_overlap_NII_within_one_cr'] for r in records),
            'all_three_PAT_overlap_within_one_cr':sum(r['all_overlap_PAT_within_one_cr'] for r in records),
            'all_three_NII_and_PAT_overlap_within_one_cr':sum(r['all_overlap_NII_within_one_cr'] and r['all_overlap_PAT_within_one_cr'] for r in records),
            'production_extension_ready':0},
        'comparison_policy':'One INR crore diagnostic tolerance for rounded secondary-source rows; agreement is not definition, duration or attribution certification',
        'next_evidence':'Obtain four comparable annual issuer NII/PAT observations from a single defined perimeter, with merger/restatement checks, or independently reconcile all endpoints; no weight/gate changes',
        'lenders':records,'source_manifest':sources,'active_snapshot_sha256':sha(base/'snapshot.json'),
        'historical_database_sha256':sha(ROOT/'data/dvmg/evidence.sqlite')}
    out=ROOT/'research/dvmg/reports/current-lender-history-feasibility.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['counts'],indent=2))


if __name__=='__main__':main()
