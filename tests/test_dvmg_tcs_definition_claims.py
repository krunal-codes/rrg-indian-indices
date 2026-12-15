"""Synthetic-only definition admission, overlay scope and cutoff regressions."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_tcs_definition_claims as claims
from dvmg_store import EvidenceStore,utc

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-11T12:00:00Z';PAST='2026-12-11T11:59:59Z';LATER='2026-12-12T00:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(claims,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    def source(name,content):
        p=tmp_path/name;p.write_text(content);raw=p.read_bytes()
        return {'local_path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
                'url':'https://example.invalid/'+name,'retrieved_at':OLD}
    pdf=source('pdf.txt','Synthetic PDF');bse=source('bse.txt','Synthetic BSE')
    candidate=source('review.json','{"synthetic":true}')
    original=s.source('fixture-pdf',pdf,artifact_sha=s.artifact(pdf['local_path']))
    records=[];rows=[]
    for index in range(5):
        metric='fixture_'+str(index);f={'metric':metric,'metric_definition':None,'value_inr_crore':'0',
            'period_start':'2025-04-01','period_end':'2026-03-31','period_kind':'annual',
            'statement_basis':'consolidated','source_sha256':pdf['sha256'],
            'point_in_time_ready':False,'public_available_at':None}
        key=s.observe('financial','pilot:TCS',metric,f,links=[(original,'original')],quality=[])
        p={'record_type':'financial_definition_claim','observation_key':key,'stored_metric':metric,
            'stored_metric_definition':None,'source_concept':'Concept'+str(index),
            'period_start':f['period_start'],'period_end':f['period_end'],'period_kind':f['period_kind'],
            'statement_basis':'consolidated','value_inr_crore':'0','reviewed_definition':'Synthetic definition '+str(index),
            'source_label':'Synthetic label','pdf_page_1_based':index+1,
            'pdf_sha256':pdf['sha256'],'bse_sha256':bse['sha256'],'review_candidate_sha256':candidate['sha256'],
            'point_in_time_ready':False,'public_available_at':None}
        records.append({'entity_ref':'pilot:TCS','natural_key':'definition:'+key,'payload':p,'quality':[]})
        rows.append({**{k:p[k] for k in ['observation_key','stored_metric','stored_metric_definition','source_concept',
                    'period_start','period_end','period_kind','statement_basis','value_inr_crore']},'status':'reviewed_observation'})
    s.db.commit();s.observed_at=utc(FIRST)
    expected={'candidate_review':candidate,'review_candidate_at':OLD,'sources':[pdf,bse],
              'inputs':[pdf,bse,candidate],'records':records}
    monkeypatch.setattr(claims,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':claims.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch))
    return s,batch,path,expected,rows


def test_claims_are_late_separate_and_idempotent(tmp_path,monkeypatch):
    s,batch,path,_,rows=fixture(tmp_path,monkeypatch)
    before=[dict(r) for r in s.query(LATER,kind='financial')]
    result=claims.import_batch(s,batch,path);digest=result['logical_sha256']
    assert s.query(LATER,kind='financial')==before
    assert len(s.query(LATER,kind='event'))==5 and not s.query(PAST,kind='event')
    assert all(r['reviewed_definition'] is None for r in claims.overlay(s,PAST,deepcopy(rows)))
    current=claims.overlay(s,FIRST,deepcopy(rows))
    assert all(r['definition_review_status']=='current_period_scope_supported' for r in current)
    assert all(r['stored_metric_definition'] is None and r['value_inr_crore']=='0' for r in current)
    assert not s.query(LATER,kind='event',mode='original-vintage')
    s.observed_at=utc(LATER)
    assert claims.import_batch(s,batch,path)['logical_sha256']==digest
    path.write_text('{}')  # Overlay uses frozen admission, not the mutable working file.
    assert all(r['reviewed_definition'] for r in claims.overlay(s,LATER,deepcopy(rows)))
    s.close()


def test_missing_evidence_wrong_scope_or_multiple_claims_withhold_definition(tmp_path,monkeypatch):
    s,batch,path,_,rows=fixture(tmp_path,monkeypatch);claims.import_batch(s,batch,path)
    wrong=deepcopy(rows);wrong[0]['period_end']='2025-03-31'
    assert claims.overlay(s,LATER,wrong)[0]['definition_review_status']=='claim_scope_conflict'
    evidence_at=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda k,t:[e for e in evidence_at(k,t) if e['role']!='supporting'])
    assert all(r['reviewed_definition'] is None for r in claims.overlay(s,LATER,deepcopy(rows)))
    monkeypatch.setattr(s,'evidence_at',evidence_at)
    event=s.query(LATER,kind='event')[0];p=json.loads(event['payload_json'])
    links=[(e['source_key'],e['role']) for e in s.evidence_at(event['observation_key'],LATER)]
    s.observe('event','pilot:TCS','second-review',p,links=links,quality=[]);s.db.commit()
    result=claims.overlay(s,LATER,deepcopy(rows))
    assert sum(r['definition_review_status']=='claim_conflict' and r['reviewed_definition'] is None for r in result)==1
    s.close()


def test_late_failure_rolls_back_entire_claim_batch(tmp_path,monkeypatch):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    expected['records'][-1]['payload']['point_in_time_ready']=True
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='certify'):claims.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_tampering_and_future_review_fail_before_mutation(tmp_path,monkeypatch):
    s,batch,path,_,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Review clock'):claims.import_batch(s,future,path)
    path.write_text(json.dumps(batch));(tmp_path/'bse.txt').write_text('Altered synthetic source')
    with pytest.raises(ValueError):claims.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_definition_audit_allows_later_financial_admissions(tmp_path,monkeypatch):
    from audit_dvmg_tcs_definition_admission import financials_unchanged_at_admission
    s,batch,path,_,_=fixture(tmp_path,monkeypatch)
    old=s.query(PAST,kind='financial');claims.import_batch(s,batch,path)
    s.observed_at=utc(LATER)
    original=next(e['source_key'] for e in s.evidence_at(old[0]['observation_key'],LATER) if e['role']=='original')
    p=json.loads(old[0]['payload_json']);p['metric']='later_financial_field'
    s.observe('financial','pilot:OTHER','later-period',p,links=[(original,'original')],quality=[]);s.db.commit()
    assert financials_unchanged_at_admission(s,old,FIRST)
    assert not financials_unchanged_at_admission(s,old,LATER)
    s.close()
