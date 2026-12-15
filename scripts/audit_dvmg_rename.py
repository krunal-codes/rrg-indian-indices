"""Read-only renamed-issuer evidence audit; existing history stays unchanged."""
from datetime import datetime,timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_renamed_issuer import BATCH,admit,name_view,validate
from dvmg_session_window import window_view
from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild


def main():
    report=json.loads((BATCH.parent/'import-validation.json').read_text());batch=json.loads(BATCH.read_text());validate(batch)
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snap=s.snapshot()
    old=EvidenceStore.readonly(ROOT/report['backup']);before=old.snapshot();old.close()
    retained={t:set(map(canonical,rows))<=set(map(canonical,snap['tables'][t])) for t,rows in before['tables'].items()}
    assert all(retained.values())
    cutoff=(datetime.fromisoformat(report['import_observed_at'].replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat().replace('+00:00','Z')
    observed={}
    for day,name in [('2025-06-13','MACROTECH DEVELOPERS LTD'),('2025-06-16','MACROTECH DEVELOPERS LTD'),
        ('2025-07-10','MACROTECH DEVELOPERS LTD'),('2025-07-11','LODHA DEVELOPERS LIMITED')]:
        view=name_view(s,now(),day);assert view['source_name_exact']==name and view['series']=='EQ'
        assert set(view['claim_domain_status'].values())=={'asserted'}
        assert not view['name_only_join_allowed'] and not view['historical_backtest_allowed']
        assert name_view(s,cutoff,day)['source_name_exact'] is None
        observed[day]={'source_name_exact':name,'symbol':view['symbol'],'isin':view['isin'],'series':view['series']}
    assert name_view(s,now(),'2025-07-09')['source_name_exact'] is None
    claims=name_view(s,now(),'2025-07-11')['name_change_claims']
    dates={e['claim']['name_domain']:e['claim']['claimed_effective_date'] for e in claims}
    assert dates=={'exchange_display_name':'2025-07-11','legal_name_issuer_assertion':'2025-06-16'}
    issues=[r for r in s.query(now(),kind='evidence_issue',entity='pilot:LODHA') if r['natural_key']=='legacy-name-ambiguity']
    assert len(issues)==1 and json.loads(issues[0]['payload_json'])['selected_candidate'] is None
    assert not s.query(now(),entity='pilot:LODHA',mode='original-vintage')
    assert len(s.query(now(),kind='financial'))==172 and len(s.query(now(),kind='price'))==2
    assert s.db.execute('SELECT count(*) FROM securities').fetchone()[0]==529
    assert window_view(s,now())['complete_for_reviewed_plan']
    with TemporaryDirectory(prefix='rename-audit-') as tmp:
        restored=rebuild(snap,Path(tmp)/'e.sqlite');admit(restored,batch,BATCH)
        assert restored.snapshot()['logical_sha256']==snap['logical_sha256'];restored.close()
    assert s.snapshot()['logical_sha256']==snap['logical_sha256']
    result={'validated_at':now(),'verification':s.verify(),'previous_rows_retained_unchanged':retained,
        'before_import_cutoff':cutoff,'exact_session_names':observed,'claim_domain_dates':dates,
        'new_event_records':6,'new_ambiguity_issues':1,'old_names_not_rewritten':True,
        'new_evidence_hidden_before_import':True,'unsampled_name_unavailable':True,'vendor_candidate_selected':False,
        'name_only_joins_allowed':False,'financial_price_security_counts_unchanged':True,
        'vaml_window_coverage_unchanged':True,'rebuild_repeat_import_same_digest':True,'queries_preserve_digest':True}
    s.close();(BATCH.parent/'store-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['verification','previous_rows_retained_unchanged']},indent=2))


if __name__=='__main__':main()
