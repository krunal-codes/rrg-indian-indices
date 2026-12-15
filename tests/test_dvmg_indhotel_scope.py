"""Synthetic issuer/context isolation and atomic INDHOTEL scope admission."""
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))

import pytest

import dvmg_indhotel_scope as hotel
import dvmg_idea_scope as idea
from dvmg_readiness_matrix import matrix
from dvmg_store import utc
from test_dvmg_idea_scope import document as idea_document,fixture,OLD,FIRST,PAST,LATER


def document():
    return idea_document().replace(b'IDEA',b'INDHOTEL').replace(b'532822',b'500850').replace(b'INE669E01016',b'INE053A01029')


def test_explicit_identity_and_semantic_instant():
    facts=hotel.source_facts(document())
    assert {f['source_entity_identifier'] for f in facts.values()}=={'500850'}
    assert {f['source_context_id'] for f in facts.values()}=={'annual'}
    assert {f['reviewed_source_period_kind'] for f in facts.values()}=={'instant'}
    with pytest.raises(ValueError):idea.source_facts(document())
    with pytest.raises(ValueError):hotel.source_facts(idea_document())


@pytest.mark.parametrize('old,new',[(b'iso4217:INR',b'iso4217:USD'),
    (b'INE053A01029',b'INE669E01016'),(b'500850',b'532822'),
    (b'<xbrli:instant>2026-03-31</xbrli:instant>',b'<xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate>'),
    (b'>Consolidated<',b'>Standalone<'),
    (b'</xbrli:entity>',b'<xbrli:segment>extra</xbrli:segment></xbrli:entity>')])
def test_wrong_identity_unit_duration_basis_and_extra_context_refused(old,new):
    with pytest.raises(ValueError):hotel.source_facts(document().replace(old,new))


def test_admission_cutoffs_replay_and_issuer_isolation(tmp_path,monkeypatch):
    s,batch,path,_=fixture(tmp_path,monkeypatch,module=hotel,symbol='INDHOTEL',raw=document())
    before=s.query(PAST,kind='financial');pending=matrix(s,PAST)['summary']['balance_scope_reviews_pending']
    result=hotel.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==before
    assert not hotel.scope_view(s,PAST)['rows']
    assert hotel.scope_view(s,FIRST)['supported_scope_count']==3
    assert not hotel.scope_view(s,LATER,mode='original-vintage')['rows']
    assert idea.scope_view(s,LATER)['supported_scope_count']==0
    assert pending-matrix(s,FIRST)['summary']['balance_scope_reviews_pending']==3
    s.observed_at=utc(LATER)
    assert hotel.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');assert hotel.scope_view(s,LATER)['supported_scope_count']==3
    s.close()


def test_future_claim_and_cross_issuer_batch_roll_back(tmp_path,monkeypatch):
    s,batch,path,expected=fixture(tmp_path,monkeypatch,module=hotel,symbol='INDHOTEL',raw=document())
    before=s.snapshot()['logical_sha256']
    future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Future'):hotel.import_batch(s,future,path)
    expected['records'][-1]['entity_ref']='pilot:IDEA'
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='issuer'):hotel.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
