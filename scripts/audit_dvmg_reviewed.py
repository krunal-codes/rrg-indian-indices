"""Read-only verification of the current reviewed-admission increment."""
from collections import Counter
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT, EvidenceStore, canonical, now, rebuild
from import_dvmg_reviewed import BATCH, import_batch, validate_batch
from query_dvmg_evidence import financial_view


def main():
    admission=json.loads((BATCH.parent/'import-validation.json').read_text())
    batch=json.loads(BATCH.read_text());validate_batch(batch)
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snapshot=store.snapshot()
    previous=EvidenceStore.readonly(ROOT/admission['backup']);old=previous.snapshot();previous.close()
    retained={table:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][table]))
        for table,rows in old['tables'].items()}
    assert all(retained.values()),'Existing row removed or changed'
    cutoff=(datetime.fromisoformat(admission['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat().replace('+00:00','Z')
    before=store.query(cutoff,kind='financial');current=financial_view(store,now())
    statuses=dict(Counter(g['status'] for g in current['groups']))
    assert len(before)==109
    assert statuses=={'selected':169,'unavailable':3}
    keys=set(admission['batch_observation_keys'])
    assert len(keys)==63 and not keys.intersection(r['observation_key'] for r in before)
    assert not financial_view(store,now(),mode='original-vintage')['groups']
    assert not store.query('2026-09-29T12:00:00Z',kind='financial')
    assert len(store.query(now(),kind='financial',entity='pilot:VAML'))==0
    actual={r['observation_key']:r for r in store.query(now(),kind='financial') if r['observation_key'] in keys}
    missing=[r for r in actual.values() if json.loads(r['payload_json'])['value_inr_crore'] is None]
    assert len(missing)==3
    assert all(r['available_observed_at']>=admission['import_observed_at'] for r in actual.values())
    assert store.snapshot()['logical_sha256']==snapshot['logical_sha256']
    with TemporaryDirectory(prefix='reviewed-audit-') as tmp:
        restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
        assert import_batch(restored,batch,BATCH)['logical_sha256']==snapshot['logical_sha256']
        restored.close()
    result={'validated_at':now(),'verification':store.verify(),'previous_rows_retained_unchanged':retained,
        'previous_logical_sha256':old['logical_sha256'],'knowledge_cutoff_before_import':cutoff,
        'financial_before_import':len(before),'current_group_status_counts':statuses,
        'new_observations':len(keys),'new_numeric_values':len(keys)-len(missing),'new_unavailable_fields':len(missing),
        'new_issuers':sorted({r['entity_ref'] for r in actual.values()}),
        'new_rows_hidden_before_import':True,'historical_financial_query_empty':True,
        'original_vintage_query_empty':True,'vaml_numeric_admission':False,
        'read_only_queries_preserve_digest':True,'rebuild_same_digest':True,'repeat_import_same_digest':True,
        'limitation':'Local observations only; no original-publication, historical-security or financial-quality certification.'}
    store.close();(BATCH.parent/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['verification','previous_rows_retained_unchanged','new_issuers']},indent=2))


if __name__=='__main__':main()
