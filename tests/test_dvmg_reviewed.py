"""Synthetic-only fixtures for transactional reviewed admission and query clocks."""
import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import import_dvmg_reviewed as reviewed
from dvmg_store import EvidenceStore
from query_dvmg_evidence import financial_view

FIRST='2026-12-11T08:00:00Z'
PAST='2026-12-11T07:59:59Z'
LATER='2026-12-12T08:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(reviewed,'ROOT',tmp_path)
    sources=[]
    for name in ['primary','vendor']:
        p=tmp_path/(name+'.txt');p.write_text('Synthetic '+name+' evidence')
        raw=p.read_bytes();sources.append({'local_path':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    sources[0].update(url='https://example.invalid/fixture',retrieved_at='2026-12-10T00:00:00Z')
    records=[]
    for definition,value in [('gross','9'),('net','7'),('missing',None)]:
        records.append({'entity_ref':'fixture:issuer','natural_key':definition,'quality':['uncertified_publication'],
            'payload':{'symbol':'FIXTURE','metric':'revenue','metric_definition':definition,'statement_basis':'consolidated',
                'accounting_regime':'fixture','accounting_model':'non_financial','period_start':'2025-04-01',
                'period_end':'2026-03-31','period_kind':'annual','value_inr_crore':value,
                'public_available_at':None,'point_in_time_ready':False}})
    expected={'sources':[{'symbol':'FIXTURE','primary':sources[0],'provider':sources[1]}],
        'records':records,'inputs':sources}
    monkeypatch.setattr(reviewed,'reconstruct',lambda:copy.deepcopy(expected))
    batch={'schema_version':1,'scope':'nine-issuer-FY2026-source-checked','reviewed_at':FIRST,**copy.deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch))
    return batch,path


def test_review_import_is_idempotent_and_missing_stays_missing(tmp_path,monkeypatch):
    batch,path=fixture(tmp_path,monkeypatch)
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    result=reviewed.import_batch(store,batch,path)
    digest=result['logical_sha256']
    assert financial_view(store,PAST)['groups']==[]
    groups=financial_view(store,LATER)['groups']
    assert len(groups)==3
    assert {g['dimensions']['metric_definition'] for g in groups}=={'gross','net','missing'}
    assert sum(g['status']=='unavailable' for g in groups)==1
    assert sorted(g['value'] for g in groups if g['value'] is not None)==['7','9']
    assert financial_view(store,LATER,mode='original-vintage')['groups']==[]
    assert reviewed.import_batch(store,batch,path)['logical_sha256']==digest
    store.close()


def test_source_or_review_tampering_is_rejected_before_rows_are_admitted(tmp_path,monkeypatch):
    batch,path=fixture(tmp_path,monkeypatch)
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    changed=copy.deepcopy(batch);changed['records'][0]['payload']['value_inr_crore']='99'
    with pytest.raises(ValueError,match='reconstruction'):reviewed.import_batch(store,changed,path)
    (tmp_path/'primary.txt').write_text('Changed synthetic source')
    with pytest.raises(ValueError,match='manifest'):reviewed.import_batch(store,batch,path)
    assert store.query(LATER)==[]
    store.close()


def test_late_review_is_not_visible_before_review_clock(tmp_path,monkeypatch):
    batch,path=fixture(tmp_path,monkeypatch);batch['reviewed_at']=LATER;path.write_text(json.dumps(batch))
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    reviewed.import_batch(store,batch,path)
    assert store.query(FIRST)==[] and len(store.query(LATER))==3
    store.close()


def test_invalid_later_fact_rolls_back_entire_batch(tmp_path,monkeypatch):
    batch,path=fixture(tmp_path,monkeypatch)
    def invalid():
        return {k:copy.deepcopy(batch[k]) for k in ['sources','records','inputs']}
    monkeypatch.setattr(reviewed,'reconstruct',invalid)
    batch['records'][1]['payload']['point_in_time_ready']=True;path.write_text(json.dumps(batch))
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with pytest.raises(ValueError,match='certify'):reviewed.import_batch(store,batch,path)
    assert store.query(LATER)==[]
    assert store.db.execute('SELECT count(*) FROM sources').fetchone()[0]==0
    store.close()
