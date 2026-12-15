"""Verify BSE scope-only admission, unchanged financials and readiness cutoffs."""
from datetime import datetime,timedelta
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild
import dvmg_bse_scope as scope
from audit_dvmg_tcs_definition_admission import financials_unchanged_at_admission
from dvmg_readiness_matrix import matrix


def check(store,batch,first,*,module=scope):
    module.validate_batch(batch);snapshot=store.snapshot()
    prior=EvidenceStore.readonly(ROOT/first['backup'])
    try:
        old=prior.snapshot()
        if not all(set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t])) for t,rows in old['tables'].items()):
            raise ValueError('Previous BSE-scope evidence changed')
    finally:prior.close()
    financial=[r for r in old['tables']['observations'] if r['kind']=='financial']
    if not financials_unchanged_at_admission(store,financial,first['import_observed_at']):
        raise ValueError('Scope admission changed financial evidence')
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    keys=set(first['batch_observation_keys'])
    if len(keys)!=3 or keys & {r['observation_key'] for r in store.query(cutoff)}:raise ValueError('Scope count/cutoff failure')
    current=module.scope_view(store,now());earlier=module.scope_view(store,cutoff)
    if current['supported_scope_count']!=3 or earlier['rows'] or module.scope_view(store,now(),mode='original-vintage')['rows']:
        raise ValueError('BSE scope visibility failure')
    for record in batch['records']:
        oldrow=record['target']['observation']
        actual=store.db.execute('SELECT * FROM observations WHERE observation_key=?',(oldrow['observation_key'],)).fetchone()
        if actual is None or dict(actual)!=oldrow:raise ValueError('Target row or clock changed')
    a=matrix(store,cutoff)['summary'];b=matrix(store,first['import_observed_at'])['summary']
    if a['balance_scope_reviews_pending']-b['balance_scope_reviews_pending']!=3:raise ValueError('Readiness boundary mismatch')
    if a['financial_observations']!=b['financial_observations']:raise ValueError('Financial count changed at scope admission')
    if store.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only audit changed DB')
    return {'previous_rows_retained':True,'financial_rows_unchanged_at_admission':True,
        'old_target_rows_and_clocks_unchanged':True,'new_scope_events':3,'current_supported_scopes':3,
        'pre_admission_cutoff':cutoff,'scope_claims_hidden_before_admission':True,
        'readiness_pending_decrease_at_admission':3,'original_vintage_view_empty':True,
        'stored_scopes_rewritten':False,'historical_uniformity_certified':False}


def html_report(view):
    symbol=view['view'].split('_exact_source_scope_review')[0]
    def e(v):return escape(str(v))
    rows=[]
    for r in view['rows']:
        values=[e(r.get('metric','Unavailable')),e(r.get('value_inr_crore','Unavailable')),
            e(r.get('stored_period_kind','Unavailable')),e(r.get('stored_period_start','Unavailable')),
            e(r.get('reviewed_source_period_kind') or 'Unavailable'),e(r.get('period_end','Unavailable')),
            e(r.get('source_context_id','Unavailable')),e(r.get('claim_available_observed_at','Unavailable'))]
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    basis=e(view.get('statement_basis','consolidated'))
    heads=['Metric','INR crore','Stored scope','Stored start','Reviewed source scope','Source instant date','XBRL context','Claim observed']
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>'+e(symbol)+' issuer scope review</title>'+'''
<style>body{font:15px system-ui;margin:30px;color:#193044}td,th{padding:10px;border:1px solid #ccd8e0;text-align:left}
table{border-collapse:collapse}th{background:#eaf0f5}p{max-width:1150px;line-height:1.5}</style>
<h1>'''+e(symbol)+' issuer: exact-source balance-sheet scope review</h1>'+f'<p>Observed cutoff: {e(view["as_of"])}.</p>'+'''
<p>Three preserved primary XBRL facts identify a March 31, 2026 instant for this '''+basis+''' filing.
The original stored annual scopes and values remain unchanged. Separately timed claims support the source scopes;
they do not certify original publication, historical comparability or backtest eligibility.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'


def run_audit(module):
    batch=json.loads(module.BATCH.read_text());first=json.loads((module.DIRECTORY/'import-validation.json').read_text())
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        snapshot=s.snapshot();result=check(s,batch,first,module=module)
        with TemporaryDirectory(prefix='bse-scope-replay-') as tmp:
            restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                if module.import_batch(restored,batch,module.BATCH)['logical_sha256']!=snapshot['logical_sha256']:
                    raise ValueError('BSE scope replay changed DB')
            finally:restored.close()
        current=module.scope_view(s,now())
        for name,view in [('current',current),('before-admission',module.scope_view(s,result['pre_admission_cutoff'])),
                          ('original-vintage',module.scope_view(s,now(),mode='original-vintage'))]:
            (module.DIRECTORY/(name+'.json')).write_text(json.dumps(view,indent=2)+'\n')
        (module.DIRECTORY/'current.html').write_text(html_report(current))
        result.update(checked_at=now(),verification=s.verify(),rebuild_and_replay='passed')
        (module.DIRECTORY/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='verification'},indent=2))
    finally:s.close()


def main():run_audit(scope)


if __name__=='__main__':main()
