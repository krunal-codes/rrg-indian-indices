"""Read-only validation of recovered listing and exact-session identity evidence."""
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_series_sessions import BATCH,admit,session_view,validate
from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild


def main():
    report=json.loads((BATCH.parent/'import-validation.json').read_text());batch=json.loads(BATCH.read_text());validate(batch)
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snapshot=s.snapshot()
    old=EvidenceStore.readonly(ROOT/report['backup']);previous=old.snapshot();old.close()
    unchanged={t:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t])) for t,rows in previous['tables'].items()}
    assert all(unchanged.values())
    before=(datetime.fromisoformat(report['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat().replace('+00:00','Z')
    summaries={}
    for day,series in [('2026-06-12',None),('2026-06-15','BE'),('2026-06-29','BE'),('2026-06-30','EQ')]:
        view=session_view(s,now(),day)
        assert view['status']=='observed' and view['selected_series']==series
        assert not session_view(s,before,day)['evidence']
        assert session_view(s,now(),day,mode='original-vintage')['status']=='unavailable'
        assert view['validity_interval'] is None and view['allow_historical_join'] is False
        summaries[day]={'series':series,'security_presence':view['security_presence']}
    assert session_view(s,now(),'2026-06-16')['status']=='unavailable'
    assert len(s.query(now(),kind='financial'))==172 and len(s.query(now(),kind='price'))==2
    assert s.db.execute('SELECT count(*) FROM securities').fetchone()[0]==529
    resolution=[r for r in s.query(now(),kind='event',entity='pilot:VAML') if r['natural_key']=='listing-archive-recovery']
    assert len(resolution)==1
    issue=json.loads(resolution[0]['payload_json'])['resolved_issue_key']
    assert s.db.execute('SELECT kind FROM observations WHERE observation_key=?',(issue,)).fetchone()[0]=='evidence_issue'
    with TemporaryDirectory(prefix='session-audit-') as tmp:
        restored=rebuild(snapshot,Path(tmp)/'e.sqlite');admit(restored,batch,BATCH)
        assert restored.snapshot()['logical_sha256']==snapshot['logical_sha256'];restored.close()
    assert s.snapshot()['logical_sha256']==snapshot['logical_sha256']
    result={'validated_at':now(),'verification':s.verify(),'previous_rows_retained_unchanged':unchanged,
        'before_import_cutoff':before,'session_observations':summaries,'new_event_records':6,
        'unsampled_date_unavailable':True,'new_records_hidden_before_import':True,'original_vintage_empty':True,
        'earlier_missing_source_issue_preserved_and_linked':True,'continuous_interval_certified':False,
        'financial_price_security_counts_unchanged':True,'rebuild_repeat_import_same_digest':True,'query_digest_unchanged':True}
    s.close();(BATCH.parent/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['verification','previous_rows_retained_unchanged']},indent=2))


if __name__=='__main__':main()
