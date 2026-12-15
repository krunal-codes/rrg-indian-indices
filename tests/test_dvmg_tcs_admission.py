"""Synthetic-only transactional admission and late-support regressions."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_store import EvidenceStore
import import_dvmg_tcs_window as admission
from query_dvmg_evidence import financial_view

OLD='2026-12-10T00:00:00Z'
FIRST='2026-12-11T09:00:00Z'
PAST='2026-12-11T08:59:59Z'
LATER='2026-12-12T00:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(admission,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    def source(name):
        p=tmp_path/name;p.write_text('Synthetic evidence '+name);raw=p.read_bytes()
        return {'local_path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
                'url':'https://example.invalid/'+name,'retrieved_at':OLD}
    prior=source('prior.txt');sha=s.artifact(prior['local_path']);original=s.source('prior',prior,artifact_sha=sha)
    legacy=[]
    for concept,metric in admission.OVERLAPS.items():
        instant=concept in admission.INSTANTS
        p={'symbol':'TCS','metric':metric,'period_kind':'instant' if instant else 'annual',
            'period_start':None if instant else '2025-04-01','period_end':'2026-03-31',
            'accounting_model':'non_financial','accounting_regime':'Ind AS','statement_basis':'consolidated',
            'value_inr_crore':'0','public_available_at':None,'point_in_time_ready':False}
        key=s.observe('financial','pilot:TCS',metric,p,links=[(original,'original')],quality=[],
                      period_start=p['period_start'],period_end=p['period_end'])
        legacy.append({'observation':dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone()),
                       'original_sources':[original]})
    s.db.commit()
    sources=[];rows=[]
    for year in (2024,2025,2026):
        entry=source(str(year)+'.txt');entry['period_end']=f'{year}-03-31';sources.append(entry)
        rows.append({'period_start':f'{year-1}-04-01','period_end':f'{year}-03-31','source':entry,
            'filed_at_vendor_claim':f'{year}-04-12T18:00:00+05:30',
            'comparisons':[{'concept':concept,'status':'exact_match','context_id':'fixture',
                            'primary_value_inr':'0'} for concept in admission.METRICS]})
    result={'rows':rows};records,matches=admission.plan(result,{'rows':legacy})
    provider=source('provider.txt')
    expected={'inputs':sources+[provider],'sources':sources,'provider':provider,
              'records':records,'reconciliations':matches,
              'review_event':{'record_type':'fixture_review','point_in_time_ready':False,'public_available_at':None}}
    monkeypatch.setattr(admission,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':admission.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch));s.observed_at=FIRST
    return s,batch,path,expected,result,legacy


def test_admission_retains_old_clocks_and_hides_late_support(tmp_path,monkeypatch):
    s,batch,path,_,_,legacy=fixture(tmp_path,monkeypatch)
    old=[r['observation'] for r in legacy]
    admitted=admission.import_batch(s,batch,path);digest=admitted['logical_sha256']
    assert len(s.query(LATER,kind='financial'))==21  # Five old plus 16 new, not 26.
    assert len(s.query(PAST,kind='financial'))==5
    assert len(s.query(LATER,kind='event'))==1
    for row in old:
        assert dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(row['observation_key'],)).fetchone())==row
        assert not any(e['role']=='supporting' for e in s.evidence_at(row['observation_key'],PAST))
        assert sum(e['role']=='supporting' for e in s.evidence_at(row['observation_key'],LATER))==1
    assert not financial_view(s,LATER,mode='original-vintage')['groups']
    assert all(g['status']=='selected' for g in financial_view(s,LATER)['groups'])
    s.observed_at=LATER
    assert admission.import_batch(s,batch,path)['logical_sha256']==digest
    s.close()


def test_scope_and_value_conflicts_are_never_silently_deduplicated(tmp_path,monkeypatch):
    s,_,_,_,result,legacy=fixture(tmp_path,monkeypatch)
    for field,value in [('value_inr_crore','1'),('statement_basis','standalone'),('period_kind','instant')]:
        changed=deepcopy(legacy);p=json.loads(changed[0]['observation']['payload_json']);p[field]=value
        changed[0]['observation']['payload_json']=json.dumps(p)
        with pytest.raises(ValueError,match='mismatch'):admission.plan(result,{'rows':changed})
    s.close()


def test_tampering_rejected_and_invalid_last_fact_rolls_back_supports(tmp_path,monkeypatch):
    s,batch,path,expected,_,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    changed=deepcopy(batch);changed['records'][0]['payload']['value_inr_crore']='99'
    with pytest.raises(ValueError,match='reconstruction'):admission.import_batch(s,changed,path)
    # Exercise transaction failure after support links and earlier facts were inserted.
    expected['records'][-1]['payload']['point_in_time_ready']=True
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='certify'):admission.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    assert len(s.query(LATER,kind='financial'))==5
    s.close()


def test_source_tampering_fails_before_any_mutation(tmp_path,monkeypatch):
    s,batch,path,_,_,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    (tmp_path/'2024.txt').write_text('altered synthetic source')
    with pytest.raises(ValueError):admission.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_future_review_cannot_expose_support_early(tmp_path,monkeypatch):
    s,batch,path,_,_,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    batch['reviewed_at']=LATER;path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='Review clock'):admission.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
