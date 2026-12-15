"""Read-only verification of the bounded planned session window."""
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_session_window import BATCH,ISIN,admit,exact_reconciliation,validate,window_view
from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild


def main():
    report=json.loads((BATCH.parent/'import-validation.json').read_text());batch=json.loads(BATCH.read_text());validate(batch)
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snapshot=s.snapshot()
    old=EvidenceStore.readonly(ROOT/report['backup']);previous=old.snapshot();old.close()
    retained={t:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][t])) for t,rows in previous['tables'].items()}
    assert all(retained.values())
    before=(datetime.fromisoformat(report['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat().replace('+00:00','Z')
    assert window_view(s,before)['status']=='calendar_unavailable'
    view=window_view(s,now());assert view['status']=='covered_reviewed_plan'
    assert view['planned_sessions']==view['observed_sessions']==11
    assert sum(d['calendar_status']=='declared_holiday' for d in view['dates'])==1
    assert sum(d['calendar_status']=='weekend' for d in view['dates'])==4
    for cell in view['dates']:
        day=cell['date'];series='EQ' if day=='2026-06-30' else 'BE'
        match=exact_reconciliation(s,now(),day,symbol='VAML',isin=ISIN,series=series)
        assert match['local_reconciliation_allowed']==(cell['calendar_status']=='planned_open')
        assert match['historical_backtest_allowed'] is False and match['executable_fill_allowed'] is False
    assert not exact_reconciliation(s,before,'2026-06-16',symbol='VAML',isin=ISIN,series='BE')['local_reconciliation_allowed']
    assert not exact_reconciliation(s,now(),'2026-06-30',symbol='VAML',isin=ISIN,series='BE')['local_reconciliation_allowed']
    assert not exact_reconciliation(s,now(),'2026-07-01',symbol='VAML',isin=ISIN,series='EQ')['local_reconciliation_allowed']
    assert len(s.query(now(),kind='financial'))==172 and len(s.query(now(),kind='price'))==2
    assert s.db.execute('SELECT count(*) FROM securities').fetchone()[0]==529
    with TemporaryDirectory(prefix='window-audit-') as tmp:
        restored=rebuild(snapshot,Path(tmp)/'e.sqlite');admit(restored,batch,BATCH)
        assert restored.snapshot()['logical_sha256']==snapshot['logical_sha256'];restored.close()
    assert s.snapshot()['logical_sha256']==snapshot['logical_sha256']
    result={'validated_at':now(),'verification':s.verify(),'previous_rows_retained_unchanged':retained,
        'before_import_cutoff':before,'window':view,'new_event_records':9,
        'calendar_and_new_sessions_hidden_before_import':True,'holiday_weekend_dates_not_missing_files':True,
        'wrong_series_and_unsampled_dates_rejected':True,'financial_price_security_counts_unchanged':True,
        'rebuild_repeat_import_same_digest':True,'queries_preserve_digest':True,'historical_backtests_allowed':False}
    s.close();(BATCH.parent/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['verification','previous_rows_retained_unchanged','window']},indent=2))


if __name__=='__main__':main()
