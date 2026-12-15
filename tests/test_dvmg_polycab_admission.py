"""Synthetic-only Polycab admission, immutable scopes and timed scope overlays."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_polycab_admission as admission
from dvmg_store import EvidenceStore,utc

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-11T15:00:00Z';PAST='2026-12-11T14:59:59Z';LATER='2026-12-12T00:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(admission,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    def source(name):
        p=tmp_path/name;p.write_text('Synthetic '+name);raw=p.read_bytes()
        return {'local_path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'url':'https://example.invalid/'+name,'retrieved_at':OLD}
    sources=[];source_rows=[]
    for year in (2024,2025,2026):
        src=source(str(year)+'.txt');src['period_end']=f'{year}-03-31';sources.append(src)
        source_rows.append({'period_start':f'{year-1}-04-01','period_end':f'{year}-03-31','source':src,
            'filed_at_vendor_claim':f'{year}-04-12T18:00:00+05:30','comparisons':[
                {'concept':c,'status':'exact_match','primary_value_inr':'0','context_id':'fixture'} for c in admission.METRICS]})
    src=sources[-1];original=s.source('old-original',src,artifact_sha=s.artifact(src['local_path']))
    legacy=[];overlap=[]
    for concept,metric in admission.METRICS.items():
        p={'symbol':'POLYCAB','source_concept':concept,'metric':metric,'metric_definition':metric,
            'period_kind':'annual','period_start':'2025-04-01','period_end':'2026-03-31',
            'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
            'source_sha256':src['sha256'],'source_url':src['url'],'value_inr_crore':'0',
            'point_in_time_ready':False,'public_available_at':None}
        natural='prior:'+concept
        key=s.observe('financial','pilot:POLYCAB',natural,p,links=[(original,'original')],quality=[],
            period_start=p['period_start'],period_end=p['period_end'])
        row=dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone())
        legacy.append({'observation':row,'original_sources':[original]})
        overlap.append({'source_concept':concept,'existing_reviewed_record':{'natural_key':natural,'payload':p},
                        'scope_review_required':concept in admission.audit.INSTANTS})
    s.db.commit();result={'rows':source_rows,'fy2026_overlap_review':overlap}
    records,matches,scope_claims=admission.plan(result,{'rows':legacy});provider=source('provider.txt')
    expected={'inputs':sources+[provider],'sources':sources,'provider':provider,'records':records,
        'reconciliations':matches,'scope_claims':scope_claims,
        'review_event':{'record_type':'financial_window_reconciliation','comparative_presentations':[],
            'provider_history_limits':{},'point_in_time_ready':False,'public_available_at':None}}
    monkeypatch.setattr(admission,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':admission.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch));s.observed_at=utc(FIRST)
    return s,batch,path,expected,result,legacy


def test_old_scopes_unchanged_and_claims_are_separate_and_cutoff_aware(tmp_path,monkeypatch):
    s,batch,path,_,_,legacy=fixture(tmp_path,monkeypatch)
    result=admission.import_batch(s,batch,path);digest=result['logical_sha256']
    assert len(s.query(LATER,kind='financial'))==21 and len(s.query(LATER,kind='event'))==4
    assert len(s.query(PAST,kind='financial'))==7 and not admission.window_view(s,PAST)['rows']
    view=admission.window_view(s,FIRST)
    assert view['summary']['available_cells']==21
    assert view['scope_claim_summary']['supported_instant_scopes']==3
    for row in legacy:
        old=row['observation'];assert dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(old['observation_key'],)).fetchone())==old
    changed=[r for r in view['rows'] if r['scope_review_status']=='source_instant_scope_supported']
    assert all(r['period_kind']=='annual' and r['period_start']=='2025-04-01' and r['reviewed_source_period_kind']=='instant' for r in changed)
    assert all(r['value_inr_crore']=='0' for r in view['rows'])
    assert not admission.window_view(s,LATER,mode='original-vintage')['rows']
    s.observed_at=utc(LATER)
    assert admission.import_batch(s,batch,path)['logical_sha256']==digest
    path.write_text('{}');assert admission.window_view(s,LATER)['scope_claim_summary']['supported_instant_scopes']==3
    s.close()


def test_scope_evidence_missing_or_multiple_claims_withhold_overlay(tmp_path,monkeypatch):
    s,batch,path,_,_,_=fixture(tmp_path,monkeypatch);admission.import_batch(s,batch,path)
    events=[r for r in s.query(LATER,kind='event') if json.loads(r['payload_json']).get('record_type')=='financial_scope_claim']
    event=events[0];original=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda k,t:[e for e in original(k,t) if not(k==event['observation_key'] and e['role']=='original')])
    assert admission.window_view(s,LATER)['scope_claim_summary']['supported_instant_scopes']==2
    monkeypatch.setattr(s,'evidence_at',original)
    p=json.loads(event['payload_json']);links=[(e['source_key'],e['role']) for e in original(event['observation_key'],LATER)]
    s.observe('event','pilot:POLYCAB','duplicate-review',p,links=links,quality=[]);s.db.commit()
    view=admission.window_view(s,LATER)
    assert view['scope_claim_summary']['supported_instant_scopes']==2
    assert any(r['scope_review_status']=='scope_claim_conflict' for r in view['rows'])
    s.close()


def test_invalid_late_scope_claim_rolls_back_facts_and_support_links(tmp_path,monkeypatch):
    s,batch,path,expected,_,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    expected['scope_claims'][-1]['payload']['point_in_time_ready']=True
    batch['scope_claims']=deepcopy(expected['scope_claims']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='certify'):admission.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_future_review_tampering_and_changed_existing_value_fail_closed(tmp_path,monkeypatch):
    s,batch,path,_,result,legacy=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Review clock'):admission.import_batch(s,future,path)
    changed=deepcopy(legacy);p=json.loads(changed[0]['observation']['payload_json']);p['value_inr_crore']='1'
    changed[0]['observation']['payload_json']=json.dumps(p)
    with pytest.raises(ValueError,match='mismatch'):admission.plan(result,{'rows':changed})
    path.write_text(json.dumps(batch));(tmp_path/'2024.txt').write_text('Tampered synthetic source')
    with pytest.raises(ValueError):admission.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
