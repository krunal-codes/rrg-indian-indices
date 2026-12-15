"""Incomplete metadata stays unrecorded despite source availability."""
import hashlib
from pathlib import Path
import sys

import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_store import EvidenceStore,utc
from dvmg_metadata_inventory import inventory,html_report

OLD='2026-12-10T00:00:00Z';LATER='2026-12-11T00:00:00Z'


def fixture(tmp_path,*,bind=True):
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    path=tmp_path/'synthetic.pdf';path.write_bytes(b'synthetic byte fixture, never a real financial report')
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    prior=tmp_path/'unbound.html';prior.write_bytes(b'synthetic older original')
    original=store.source('old-original',{'url':'https://example.invalid/unbound.html'},artifact_sha=store.artifact(prior.name))
    key=store.observe('financial','pilot:HDFCBANK','old',{'metric':'assets','statement_basis':'consolidated',
        'period_end':'2026-03-31','pdf_page_1_based':2,'source_sha256':sha if bind else '0'*64},links=[(original,'original')],quality=[])
    store.db.commit();store.observed_at=utc(LATER)
    source=store.source('late-original',{'url':'https://example.invalid/fixture.pdf','retrieved_at':OLD},artifact_sha=store.artifact(path.name))
    store.db.execute('INSERT INTO evidence_links VALUES (?,?,?,?)',(key,source,'original',store.observed_at));store.db.commit()
    return store,path


def test_late_original_evidence_cannot_leak_into_earlier_worklist(tmp_path):
    store,_=fixture(tmp_path);before=store.snapshot()['logical_sha256']
    earlier=inventory(store,OLD);current=inventory(store,LATER)
    assert len(earlier['rows'][0]['original_sources'])==1
    assert not earlier['rows'][0]['original_sources'][0]['matches_observation_source_sha']
    assert earlier['rows'][0]['review_route']=='resolve_exact_source_or_locator'
    assert current['rows'][0]['review_route']=='review_preserved_pdf_page'
    assert current['rows'][0]['accounting_model_stored'] is None
    assert current['rows'][0]['metadata_claim_supported'] is False
    assert 'Unrecorded' in html_report(current)
    assert current['summary']['new_claims']==0
    assert store.snapshot()['logical_sha256']==before
    store.close()


def test_unbound_original_hash_does_not_supply_exact_source_route(tmp_path):
    store,_=fixture(tmp_path,bind=False)
    result=inventory(store,LATER)
    assert result['rows'][0]['review_route']=='resolve_exact_source_or_locator'
    assert result['summary']['unique_visible_original_artifacts_checked']==2
    assert not any(s['matches_observation_source_sha'] for s in result['rows'][0]['original_sources'])
    store.close()


def test_preserved_source_hash_tamper_fails_without_database_write(tmp_path):
    store,path=fixture(tmp_path);before=store.snapshot()['logical_sha256'];path.write_bytes(b'changed')
    with pytest.raises(ValueError):inventory(store,LATER)
    assert store.snapshot()['logical_sha256']==before
    store.close()
