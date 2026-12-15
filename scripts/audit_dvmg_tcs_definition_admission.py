"""Verify definition admission and its view without changing existing facts."""
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild
import dvmg_tcs_definition_claims as admission
from dvmg_tcs_reconciliation import reconciliation_view


def financials_unchanged_at_admission(store,old_rows,clock):
    # Later financial batches are allowed; compare this admission's own cutoff.
    return set(map(canonical,old_rows))==set(map(canonical,store.query(clock,kind='financial')))


def check(store,batch,first):
    admission.validate_batch(batch);snapshot=store.snapshot()
    prior=EvidenceStore.readonly(ROOT/first['backup'])
    try:
        previous=prior.snapshot()
        if not all(set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t]))
                   for t,rows in previous['tables'].items()):raise ValueError('Previous evidence changed')
        old_financials=[r for r in previous['tables']['observations'] if r['kind']=='financial']
    finally:prior.close()
    if not financials_unchanged_at_admission(store,old_financials,first['import_observed_at']):
        raise ValueError('Definition admission changed financial observations')
    cutoff=(datetime.fromisoformat(first['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
    earlier=reconciliation_view(store,cutoff);current=reconciliation_view(store,now())
    original=reconciliation_view(store,now(),mode='original-vintage')
    if len(earlier['rows'])!=21 or any(r.get('reviewed_definition') for r in earlier['rows']):
        raise ValueError('Definition overlay leaked before admission')
    supported=[r for r in current['rows'] if r.get('reviewed_definition')]
    if len(supported)!=5 or any(r['stored_metric_definition'] is not None for r in supported):
        raise ValueError('Definition overlay/legacy definitions mismatch')
    if current['summary']['available_cells']!=21 or original['rows']:raise ValueError('Financial visibility changed')
    keys=set(first['batch_observation_keys'])
    events={r['observation_key']:r for r in store.query(now(),kind='event',entity='pilot:TCS') if r['observation_key'] in keys}
    if len(keys)!=5 or len(events)!=5 or keys & {r['observation_key'] for r in store.query(cutoff)}:
        raise ValueError('Definition observation cutoff/count mismatch')
    if store.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only checks changed DB')
    return {'prior_rows_retained':True,'all_financial_observations_unchanged':True,'new_definition_events':5,
        'financial_comparison_cutoff':first['import_observed_at'],
        'definition_claims_hidden_before_admission':True,'pre_definition_cutoff':cutoff,
        'financial_cells_before_and_after':21,'supported_current_period_definitions':5,
        'legacy_stored_definitions_unrecorded':5,'original_vintage_view_empty':True,
        'historical_uniformity_certified':False}


def main():
    batch=json.loads(admission.BATCH.read_text());first=json.loads((admission.DIRECTORY/'import-validation.json').read_text())
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        snapshot=store.snapshot();result=check(store,batch,first)
        with TemporaryDirectory(prefix='definition-replay-') as tmp:
            restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                if admission.import_batch(restored,batch,admission.BATCH)['logical_sha256']!=snapshot['logical_sha256']:
                    raise ValueError('Definition replay changed DB')
            finally:restored.close()
        for name,view in [('current-overlay',reconciliation_view(store,now())),
                          ('before-definition-admission',reconciliation_view(store,result['pre_definition_cutoff']))]:
            (admission.DIRECTORY/(name+'.json')).write_text(json.dumps(view,indent=2)+'\n')
        result.update(checked_at=now(),verification=store.verify(),rebuild_and_replay='passed')
        (admission.DIRECTORY/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='verification'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
