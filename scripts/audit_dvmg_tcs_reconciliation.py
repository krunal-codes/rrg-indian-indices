"""Export and verify the scoped TCS view without changing the evidence store."""
from datetime import datetime,timedelta
from html import escape
import json

from dvmg_store import ROOT,EvidenceStore,now
from dvmg_tcs_reconciliation import reconciliation_view
from import_dvmg_tcs_window import DIRECTORY as ADMISSION

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/tcs-reconciliation'


def html_report(view):
    def e(value):return escape(str(value))
    body=[]
    for r in view['rows']:
        source=r['evidence'][0] if r['evidence'] else None
        link=(f'<a href="{e(source["source_url"])}">BSE filing</a><br><small>Link observed: '
              f'{e(source["link_observed_at"])}</small>') if source else 'Unavailable'
        cells=[e(r['period_end']),e(r['metric']),e(r['value_inr_crore']) if r['value_inr_crore'] is not None else 'Unavailable',
            e(r['stored_metric']),e(r['stored_metric_definition'] or 'Unrecorded legacy definition'),
            e(r.get('reviewed_definition') or 'No separate definition claim observed')+
              (f'<br><small>Claim observed: {e(r["definition_claim_available_observed_at"])}</small>' if r.get('reviewed_definition') else ''),
            e(r['period_kind']),e(r['status']),link]
        body.append('<tr>'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
    headings=['Period ended','Reviewed metric','₹ crore','Stored metric','Stored definition','Separate reviewed definition','Scope','Status','Evidence']
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>TCS reviewed financial window</title>'+'''
<style>body{font:15px system-ui;margin:32px;color:#152738;background:#fafbfc}h1{font-size:26px}
table{border-collapse:collapse;width:100%;background:white}th,td{padding:10px;border:1px solid #d8e0e6;text-align:left}
th{background:#e9eff5}small{color:#516171}p{max-width:1100px;line-height:1.5}a{color:#075aa8}</style>
<h1>TCS reviewed financial window</h1>'''+f'<p>Observed evidence cutoff: {e(view["as_of"])}. '+'''
21 selected observations across FY2024–FY2026. This display preserves stored names and definitions.
Original publication, uniform feature inputs and historical backtests remain uncertified.</p>
<p>Two reviewed local metric-name aliases; five unrecorded legacy definitions. Separately timed definition
claims appear beside the original definitions when visible. Fourteen later-comparative
checks remain unavailable. No global alias merge or score is calculated.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in headings)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></html>'


def main():
    first=json.loads((ADMISSION/'import-validation.json').read_text())
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256'];clock=now()
        current=reconciliation_view(store,clock);earlier=reconciliation_view(store,cutoff)
        original=reconciliation_view(store,clock,mode='original-vintage')
        assert current['summary']=={'displayed_cells':21,'available_cells':21,
            'cell_status_counts':{'reviewed_observation':21},'stored_metric_aliases':2,'legacy_definitions_unrecorded':5}
        assert not earlier['rows'] and 'comparative_presentations' not in earlier
        assert not original['rows']
        assert sum(c['status']=='unavailable' for p in current['comparative_presentations']
                   for c in p['comparisons_against_prior_source_checked_vendor'])==14
        assert store.snapshot()['logical_sha256']==before
        DIRECTORY.mkdir(exist_ok=True)
        for name,view in [('current',current),('before-admission',earlier),('original-vintage',original)]:
            (DIRECTORY/(name+'.json')).write_text(json.dumps(view,indent=2)+'\n')
        (DIRECTORY/'current.html').write_text(html_report(current))
        validation={'checked_at':clock,'database_logical_sha256':before,'database_unchanged':True,
            'pre_admission_cutoff':cutoff,'current_summary':current['summary'],
            'pre_admission_review_hidden':True,'original_vintage_view_empty':True,
            'unavailable_comparative_checks':14,'provider_calls':0,'provider_payments_inr':0}
        (DIRECTORY/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
        print(json.dumps(validation,indent=2))
    finally:store.close()


if __name__=='__main__':main()
