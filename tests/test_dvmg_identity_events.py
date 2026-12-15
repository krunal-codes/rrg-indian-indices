"""Synthetic identity assertions never imply a historical trading interval."""
import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_identity_events as identity
from dvmg_store import EvidenceStore

FIRST='2026-12-11T09:00:00Z'
LATER='2026-12-12T09:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(identity,'ROOT',tmp_path)
    entries=[]
    for name in ['primary','provider']:
        p=tmp_path/(name+'.txt');p.write_text('Synthetic '+name+' identity evidence')
        raw=p.read_bytes();entries.append({'local_path':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    claim={'claim_type':'announced_series_transfer','claimed_effective_date':'2026-06-30','symbol':'FIXTURE',
        'claimed_isin':None,'series_before':'BE','series_after':'EQ','assertion_level':'exchange_announcement'}
    expected={'claims':[{'source_id':'transfer','claim':claim}],
        'sources':{'transfer':entries[0]},'captures':{'artifacts':[entries[1]],'captured_no_later_than':FIRST},
        'missing_listing_circular':{'id':'fixture-missing','status':'unavailable','error':'Synthetic 404'},'inputs':entries}
    monkeypatch.setattr(identity,'build',lambda:copy.deepcopy(expected))
    batch={'reviewed_at':FIRST,**copy.deepcopy(expected)}
    p=tmp_path/'batch.json';p.write_text(json.dumps(batch))
    return batch,p,expected


def test_claim_cutoffs_idempotence_and_candidate_sources_never_establish_tradability(tmp_path,monkeypatch):
    batch,p,_=fixture(tmp_path,monkeypatch)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    identity.admit(s,batch,p)
    assert not identity.identity_view(s,'2026-12-11T08:59:59Z')['claims']
    view=identity.identity_view(s,LATER)
    assert view['claims'][0]['status']=='asserted'
    assert view['validity_interval'] is None and view['allow_historical_join'] is False
    assert view['trading_eligibility']=='unresolved'
    assert not identity.identity_view(s,LATER,mode='original-vintage')['claims']
    assert len(s.query(LATER,kind='price'))==0
    assert s.db.execute("SELECT count(*) FROM sources WHERE status='candidate'").fetchone()[0]==1
    digest=s.snapshot()['logical_sha256'];identity.admit(s,batch,p)
    assert s.snapshot()['logical_sha256']==digest
    s.close()


def test_conflicting_assertions_return_no_join_permission(tmp_path,monkeypatch):
    batch,p,_=fixture(tmp_path,monkeypatch);s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    identity.admit(s,batch,p)
    row=s.query(LATER,kind='event')[0];payload=json.loads(row['payload_json']);payload['claimed_effective_date']='2026-07-01'
    original=s.db.execute("SELECT source_key FROM sources WHERE status='verified' AND evidence_ref LIKE 'identity-primary:%'").fetchone()[0]
    with s.db:s.observe('event','pilot:VAML','conflicting-fixture',payload,links=[(original,'original')],quality=[])
    view=identity.identity_view(s,LATER)
    assert view['claims'][0]['status']=='conflict' and view['allow_historical_join'] is False
    s.close()


def test_source_tampering_and_invalid_claim_roll_back(tmp_path,monkeypatch):
    batch,p,expected=fixture(tmp_path,monkeypatch)
    expected['claims'].append({'source_id':'transfer','claim':{**expected['claims'][0]['claim'],'claimed_effective_date':'invalid'}})
    batch['claims']=copy.deepcopy(expected['claims']);p.write_text(json.dumps(batch))
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with pytest.raises(ValueError):identity.admit(s,batch,p)
    assert s.query(LATER)==[] and s.db.execute('SELECT count(*) FROM sources').fetchone()[0]==0
    (tmp_path/'primary.txt').write_text('Tampered synthetic content')
    with pytest.raises(ValueError,match='manifest'):identity.admit(s,batch,p)
    s.close()


def test_transfer_parser_requires_specific_notice_symbol_and_effective_date():
    text='''NSE/CML/74703 June 15, 2026 Further to NSE/CML/74659
series: BE to Series: EQ June 30, 2026
VAML Vedanta Aluminium Metal Limited
'''
    assert identity.transfer_claim(text)['claimed_isin'] is None
    for bad in [text.replace('June 30','July 30'),text.replace('VAML','OTHER'),text.replace('series: BE','series: EQ')]:
        with pytest.raises(ValueError):identity.transfer_claim(bad)
