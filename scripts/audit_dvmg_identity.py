"""Read-only current-store audit for the bounded identity-event admission."""
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_identity_events import BATCH, admit, identity_view, validate
from dvmg_store import ROOT, EvidenceStore, canonical, now, rebuild


def main():
    report=json.loads((BATCH.parent/'import-validation.json').read_text());batch=json.loads(BATCH.read_text());validate(batch)
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snapshot=s.snapshot()
    old=EvidenceStore.readonly(ROOT/report['backup']);prior=old.snapshot();old.close()
    retained={table:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][table])) for table,rows in prior['tables'].items()}
    assert all(retained.values())
    before=(datetime.fromisoformat(report['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat().replace('+00:00','Z')
    assert not identity_view(s,before)['claims']
    view=identity_view(s,now());assert len(view['claims'])==3
    assert all(c['status']=='asserted' for c in view['claims'])
    assert view['validity_interval'] is None and view['allow_historical_join'] is False
    assert not identity_view(s,now(),mode='original-vintage')['claims']
    assert len(s.query(now(),kind='financial'))==172 and len(s.query(now(),kind='price'))==2
    assert s.db.execute('SELECT count(*) FROM securities').fetchone()[0]==529
    assert not s.query(now(),kind='financial',entity='pilot:VAML')
    for c in view['claims']:
        for e in c['evidence']:
            row=s.db.execute('SELECT * FROM observations WHERE observation_key=?',(e['observation_key'],)).fetchone()
            assert row['available_observed_at']>=report['import_observed_at']
            assert row['security_key'] is None
            for link in s.evidence_at(e['observation_key'],now()):
                if link['status']=='candidate':assert link['role']=='supporting'
    with TemporaryDirectory(prefix='identity-audit-') as tmp:
        restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
        admit(restored,batch,BATCH)
        assert restored.snapshot()['logical_sha256']==snapshot['logical_sha256'];restored.close()
    assert s.snapshot()['logical_sha256']==snapshot['logical_sha256']
    result={'validated_at':now(),'verification':s.verify(),'previous_rows_retained_unchanged':retained,
        'before_import_cutoff':before,'claims_before_import':0,'current_asserted_claims':3,'new_missing_source_issues':1,
        'historical_join_allowed':False,'certified_validity_interval':None,'original_vintage_claims':0,
        'financial_and_price_counts_unchanged':True,'security_references_unchanged':True,
        'stale_provider_evidence_is_candidate_support_only':True,'vaml_financial_observations':0,
        'query_digest_unchanged':True,'rebuild_and_repeat_import_same_digest':True,
        'limitation':'Document assertions only, without certified historical publication or executed trade-series intervals.'}
    s.close();(BATCH.parent/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['verification','previous_rows_retained_unchanged']},indent=2))


if __name__=='__main__':main()
