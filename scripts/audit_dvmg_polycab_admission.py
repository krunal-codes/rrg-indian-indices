"""Read-only Polycab retention, scope-overlay, cutoff and rebuild verification."""
from collections import Counter
from datetime import datetime,timedelta
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import dvmg_polycab_admission as admission
from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild


def check(store,batch,first):
    admission.validate_batch(batch);snapshot=store.snapshot()
    previous=EvidenceStore.readonly(ROOT/first['backup'])
    try:
        old=previous.snapshot()
        if not all(set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][table])) for table,rows in old['tables'].items()):
            raise ValueError('Previous evidence changed')
    finally:previous.close()
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    keys=set(first['batch_observation_keys']);supported=set(first['supported_legacy_observation_keys'])
    before=store.query(cutoff,entity='pilot:POLYCAB');current=store.query(now(),entity='pilot:POLYCAB')
    if len(keys)!=18 or len(supported)!=7 or keys & supported:raise ValueError('Batch/reconciliation key mismatch')
    if keys & {r['observation_key'] for r in before}:raise ValueError('New evidence visible before admission')
    if not supported<={r['observation_key'] for r in before}:raise ValueError('Earlier FY2026 evidence lost')
    actual={r['observation_key']:r for r in current}
    new=[actual[k] for k in keys]
    if dict(Counter(r['kind'] for r in new))!={'financial':14,'event':4}:raise ValueError('New kind counts mismatch')
    facts=[json.loads(r['payload_json']) for r in new if r['kind']=='financial']
    if dict(Counter(p['period_end'] for p in facts))!={'2024-03-31':7,'2025-03-31':7}:
        raise ValueError('New financial periods mismatch')
    for p in facts:
        instant=p['source_concept'] in admission.audit.INSTANTS
        if (p['period_kind']=='instant')!=instant or (instant and p['period_start'] is not None):
            raise ValueError('New statement scope mismatch')
    for match in batch['reconciliations']:
        oldrow=match['legacy']['observation']
        if actual[oldrow['observation_key']]!=oldrow:raise ValueError('Old financial row or clock changed')
        url=json.loads(oldrow['payload_json'])['source_url']
        early=store.evidence_at(oldrow['observation_key'],cutoff)
        late=store.evidence_at(oldrow['observation_key'],now())
        if any(e['role']=='supporting' and e['source_url']==url for e in early):raise ValueError('Late source support leaked')
        if sum(e['role']=='supporting' and e['source_url']==url for e in late)!=1:raise ValueError('Current support missing/duplicated')
    view=admission.window_view(store,now())
    if view['summary']['available_cells']!=21 or view['scope_claim_summary']['supported_instant_scopes']!=3:
        raise ValueError('Unexpected Polycab view')
    corrected=[r for r in view['rows'] if r['scope_review_status']=='source_instant_scope_supported']
    if any(r['period_kind']!='annual' or r['reviewed_source_period_kind']!='instant' for r in corrected):
        raise ValueError('Stored scope rewritten')
    if admission.window_view(store,cutoff)['rows'] or admission.window_view(store,now(),mode='original-vintage')['rows']:
        raise ValueError('Review or original-vintage visibility failure')
    if store.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only checks changed DB')
    return {'previous_rows_retained':True,'old_fy2026_rows_and_clocks_unchanged':True,
        'new_financial_observations':14,'new_scope_claims':3,'new_window_reviews':1,'existing_observations_supported':7,
        'late_support_hidden_before_admission':True,'all_new_records_hidden_before_admission':True,
        'pre_admission_cutoff':cutoff,'current_view_cells':21,'source_instant_overlays':3,
        'stored_scopes_rewritten':False,'original_vintage_view_empty':True,'historical_uniformity_certified':False}


def html_report(view):
    def e(value):return escape(str(value))
    rows=[]
    for r in view['rows']:
        scope=e(r['reviewed_source_period_kind'] or 'No separate claim')
        if r.get('scope_claim_available_observed_at'):scope+='<br><small>Claim observed: '+e(r['scope_claim_available_observed_at'])+'</small>'
        src=r['evidence'][0] if r['evidence'] else None
        link=f'<a href="{e(src["source_url"])}">BSE source</a>' if src else 'Unavailable'
        values=[e(r['period_end']),e(r['metric']),e(r['value_inr_crore']),e(r['period_kind']),
                e(r['period_start'] or '-'),scope,e(r['scope_review_status']),link]
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    headings=['Period ended','Reviewed metric','INR crore','Stored scope','Stored start','Separate reviewed scope','Scope review','Evidence']
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Polycab reviewed window</title>
<style>body{font:15px system-ui;margin:30px;color:#182d40}table{border-collapse:collapse;width:100%}
td,th{padding:10px;border:1px solid #ccd7df;text-align:left}th{background:#eaf0f5}small{color:#526777}</style>
<h1>Polycab reviewed financial window</h1>'''+f'<p>Observed cutoff: {e(view["as_of"])}.</p>'+'''
<p>21 selected values across FY2024-FY2026. Three FY2026 source-instant claims appear beside unchanged
stored annual labels. No stored scope is rewritten. Original publication, complete statements,
historical comparability and backtests remain uncertified. No score is calculated.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in headings)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'


def main():
    batch=json.loads(admission.BATCH.read_text());first=json.loads((admission.DIRECTORY/'import-validation.json').read_text())
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        snapshot=store.snapshot();result=check(store,batch,first)
        with TemporaryDirectory(prefix='polycab-replay-') as tmp:
            restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                if admission.import_batch(restored,batch,admission.BATCH)['logical_sha256']!=snapshot['logical_sha256']:
                    raise ValueError('Replay changed DB')
            finally:restored.close()
        current=admission.window_view(store,now())
        for name,view in [('current',current),('before-admission',admission.window_view(store,result['pre_admission_cutoff'])),
                          ('original-vintage',admission.window_view(store,now(),mode='original-vintage'))]:
            (admission.DIRECTORY/(name+'.json')).write_text(json.dumps(view,indent=2)+'\n')
        (admission.DIRECTORY/'current.html').write_text(html_report(current))
        result.update(checked_at=now(),verification=store.verify(),rebuild_and_replay='passed')
        (admission.DIRECTORY/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='verification'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
