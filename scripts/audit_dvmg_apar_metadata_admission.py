"""Check separately timed metadata admission; frozen originals stay unchanged."""
from datetime import datetime,timedelta
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild
from dvmg_metadata_claims import metadata_view
from dvmg_readiness_matrix import matrix
from audit_dvmg_tcs_definition_admission import financials_unchanged_at_admission
import dvmg_apar_annual_metadata as annual


def check(store,batch,first,*,module=annual):
    module.validate_batch(batch);snapshot=store.snapshot();prior=EvidenceStore.readonly(ROOT/first['backup'])
    try:old=prior.snapshot()
    finally:prior.close()
    if not all(set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t])) for t,rows in old['tables'].items()):raise ValueError('Earlier metadata evidence changed')
    financial=[r for r in old['tables']['observations'] if r['kind']=='financial']
    if not financials_unchanged_at_admission(store,financial,first['import_observed_at']):raise ValueError('Metadata admission changed financial rows')
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    keys=set(first['batch_observation_keys']);targets={r['payload']['observation_key'] for r in batch['records']}
    if len(keys)!=len(targets) or keys & {r['observation_key'] for r in store.query(cutoff)}:raise ValueError('Metadata event count/cutoff mismatch')
    earlier=metadata_view(store,cutoff);current=metadata_view(store,now())
    if targets & {r['observation_key'] for r in earlier['rows']}:raise ValueError('Metadata leaked before admission')
    if not targets<={r['observation_key'] for r in current['rows'] if r['status']=='current_period_metadata_supported'}:raise ValueError('Missing metadata supports')
    if metadata_view(store,now(),mode='original-vintage')['rows']:raise ValueError('Unexpected original vintage metadata')
    before=matrix(store,cutoff)['summary'];after=matrix(store,first['import_observed_at'])['summary']
    if before['metadata_reviews_pending']-after['metadata_reviews_pending']!=len(targets):raise ValueError('Metadata readiness boundary mismatch')
    if before['observations_with_incomplete_scope']!=after['observations_with_incomplete_scope']:raise ValueError('Stored gap count rewritten')
    if store.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only metadata audit changed DB')
    return {'prior_rows_retained':True,'financial_rows_unchanged':True,'separate_metadata_claims':len(targets),
        'claims_hidden_before_admission':True,'pre_admission_cutoff':cutoff,'readiness_pending_decrease':len(targets),
        'stored_gap_counts_unchanged':True,'original_vintage_empty':True}


def html_report(view):
    def e(v):return escape(str(v if v is not None else 'Unrecorded'))
    symbol=(view.get('entity_ref') or 'pilot:APARINDS').split(':')[-1]
    heads=['Metric','INR crore','Stored model / regime / period kind','Reviewed model / regime / period kind','Reviewed period','Source PDF page','Claim observed']
    rows=[]
    for r in view['rows']:
        if r['status']!='current_period_metadata_supported':continue
        old=r['stored_metadata'];new=r['reviewed_metadata']
        values=[r['metric'],r['value_inr_crore'] if r['value_inr_crore'] is not None else 'Unavailable (unchanged)',' / '.join(e(old.get(k)) for k in ['accounting_model','accounting_regime','period_kind']),
            ' / '.join(e(new[k]) if k in new else 'Not reviewed in this claim' for k in ['accounting_model','accounting_regime','period_kind']),
            (str(new.get('period_start') or 'Instant')+' to '+new['period_end']) if 'period_end' in new else 'Not reviewed in this claim',
            r['pdf_page_1_based'],r['claim_available_observed_at']]
        rows.append('<tr>'+''.join('<td>'+e(v)+'</td>' for v in values)+'</tr>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><title>'''+e(symbol)+''' separate metadata review</title>
<style>body{font:14px system-ui;margin:28px;color:#193044}table{border-collapse:collapse}td,th{padding:10px;border:1px solid #ccd8e0;text-align:left}th{background:#eaf0f5}p{max-width:1100px;line-height:1.5}</style>
<h1>'''+e(symbol)+''': separately timed metadata review</h1>'''+f'<p>Observed cutoff: {e(view["as_of"])}.</p>'+'''
<p>Stored metadata and financial values remain unchanged. Reviewed metadata is a separate, cutoff-aware annotation. Model tags are research classifications from disclosed business and regulatory evidence; accounting standards and period headings are source-reported. No original-publication, historical uniformity or feature/backtest certification.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'


def run_audit(module):
    batch=json.loads(module.BATCH.read_text());first=json.loads((module.DIRECTORY/'import-validation.json').read_text());s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        snapshot=s.snapshot();result=check(s,batch,first,module=module)
        with TemporaryDirectory() as tmp:
            rebuilt=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                if module.import_batch(rebuilt,batch,module.BATCH)['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Metadata replay changed store')
            finally:rebuilt.close()
        targets={r['payload']['observation_key'] for r in batch['records']}
        def scoped_view(as_of,mode='observed'):
            view=metadata_view(s,as_of,entity=getattr(module,'ENTITY','pilot:APARINDS'),mode=mode)
            view['rows']=[r for r in view['rows'] if r['observation_key'] in targets]
            view['supported_metadata_count']=sum(r['status']=='current_period_metadata_supported' for r in view['rows'])
            return view
        current=scoped_view(now())
        for name,view in [('current',current),('before-admission',scoped_view(result['pre_admission_cutoff'])),
                          ('original-vintage',scoped_view(now(),mode='original-vintage'))]:
            (module.DIRECTORY/(name+'.json')).write_text(json.dumps(view,indent=2)+'\n')
        (module.DIRECTORY/'current.html').write_text(html_report(current))
        result.update(verification=s.verify(),rebuild_and_replay='passed',checked_at=now())
        (module.DIRECTORY/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    finally:s.close()


if __name__=='__main__':run_audit(annual)
