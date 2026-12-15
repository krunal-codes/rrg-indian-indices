"""Read-only reconciliation, cutoff and replay checks for the TCS admission."""
from collections import Counter
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild
import import_dvmg_tcs_window as admission
from query_dvmg_evidence import financial_view


def check(store,batch,first):
    admission.validate_batch(batch)
    snapshot=store.snapshot()
    prior=EvidenceStore.readonly(ROOT/first['backup'])
    try:
        previous=prior.snapshot()
        retained={t:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t]))
                  for t,rows in previous['tables'].items()}
    finally:prior.close()
    if not all(retained.values()):raise ValueError('Earlier evidence changed')
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    current=store.query(now(),entity='pilot:TCS');before=store.query(cutoff,entity='pilot:TCS')
    new_keys=set(first['batch_observation_keys']);old_keys=set(first['supported_legacy_observation_keys'])
    if len(new_keys)!=17 or len(old_keys)!=5 or new_keys & old_keys:raise ValueError('Admission/reconciliation count mismatch')
    if new_keys & {r['observation_key'] for r in before}:raise ValueError('New record leaked before admission')
    if not old_keys<={r['observation_key'] for r in before}:raise ValueError('Earlier facts lost before support')
    by_key={r['observation_key']:r for r in current}
    for match in batch['reconciliations']:
        old=match['legacy']['observation'];key=old['observation_key']
        if by_key.get(key)!=old:raise ValueError('Old fact or its first clock changed')
        url=next(s['url'] for s in batch['sources'] if s['period_end']==match['period_end'])
        late=[s for s in store.evidence_at(key,now()) if s['role']=='supporting' and s['source_url']==url]
        early=[s for s in store.evidence_at(key,cutoff) if s['role']=='supporting' and s['source_url']==url]
        if len(late)!=1 or early:raise ValueError('Support provenance cutoff failure')
    facts=[json.loads(by_key[k]['payload_json']) for k in new_keys if by_key[k]['kind']=='financial']
    counts=dict(Counter(p['period_end'] for p in facts))
    if counts!={'2024-03-31':7,'2025-03-31':7,'2026-03-31':2}:raise ValueError('Financial period counts wrong')
    for p in facts:
        instant=p['metric'] in ('total_assets','total_liabilities','equity_attributable_to_parent')
        if instant!=(p['period_kind']=='instant') or (instant and p['period_start'] is not None):
            raise ValueError('Balance-sheet instant treated as annual flow')
    groups=financial_view(store,now(),entity='pilot:TCS')['groups']
    if len(groups)!=32 or any(g['status']!='selected' for g in groups):raise ValueError('Duplicate/conflicted financial group')
    if financial_view(store,now(),entity='pilot:TCS',mode='original-vintage')['groups']:
        raise ValueError('Unexpected original-vintage acceptance')
    if store.query('2026-09-29T12:00:00Z',entity='pilot:TCS'):raise ValueError('Historical query accepted uncertified facts')
    if store.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only checks changed DB')
    return {'prior_rows_retained':True,'new_financial_observations':16,'new_review_events':1,
        'new_financial_counts_by_period':counts,'legacy_supports':5,'legacy_rows_and_clocks_unchanged':True,
        'new_rows_hidden_before_admission':True,'late_support_hidden_before_admission':True,
        'tcs_financial_groups':len(groups),'original_vintage_query_empty':True,
        'historical_query_empty':True,'instant_and_flow_scopes_valid':True}


def main():
    batch=json.loads(admission.BATCH.read_text());first=json.loads((admission.DIRECTORY/'import-validation.json').read_text())
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        snapshot=store.snapshot();result=check(store,batch,first)
        with TemporaryDirectory(prefix='tcs-admission-audit-') as tmp:
            restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                if admission.import_batch(restored,batch,admission.BATCH)['logical_sha256']!=snapshot['logical_sha256']:
                    raise ValueError('Replay changed DB')
            finally:restored.close()
        result.update(checked_at=now(),verification=store.verify(),rebuild_and_idempotent_replay='passed')
        (admission.DIRECTORY/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='verification'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
