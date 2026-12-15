"""Definition worklists preserve provenance, missing definitions and cutoff clocks."""
import hashlib
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_store import EvidenceStore,utc
from dvmg_definition_inventory import inventory,html_report

OLD='2026-12-10T00:00:00Z';LATER='2026-12-11T00:00:00Z'


def fixture(tmp_path,bind=True):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    path=tmp_path/'synthetic.pdf';path.write_bytes(b'Synthetic source bytes, never production analytics')
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    p={'metric':'profit_after_tax','value_inr_crore':'10','statement_basis':'consolidated','period_end':'2026-03-31','pdf_page_1_based':1,'source_sha256':sha if bind else '0'*64}
    prior=tmp_path/'unbound.html';prior.write_bytes(b'Synthetic prior original')
    original=s.source('prior',{'url':'https://example.invalid/prior.html'},artifact_sha=s.artifact(prior.name))
    key=s.observe('financial','pilot:EXAMPLE','missing',p,links=[(original,'original')],quality=[])
    s.observe('financial','pilot:EXAMPLE','defined',{**p,'metric_definition':'source definition already recorded'},links=[(original,'original')],quality=[])
    s.db.commit();s.observed_at=utc(LATER)
    source=s.source('late',{'url':'https://example.invalid/test.pdf'},artifact_sha=s.artifact(path.name))
    s.db.execute('INSERT INTO evidence_links VALUES (?,?,?,?)',(key,source,'original',s.observed_at));s.db.commit()
    return s,path


def test_definition_source_route_cannot_leak_before_clock_or_infer_support(tmp_path):
    s,_=fixture(tmp_path);before=s.snapshot()['logical_sha256']
    earlier=inventory(s,OLD);current=inventory(s,LATER)
    assert earlier['rows'][0]['review_route']=='resolve_exact_source_or_locator'
    assert current['rows'][0]['review_route']=='review_preserved_pdf_page'
    assert current['summary']['stored_definition_missing']==1
    assert current['summary']['definition_reviews_pending']==1
    assert not current['rows'][0]['definition_claim_supported']
    assert current['rows'][0]['reviewed_definition'] is None
    assert '1 pending reviews' in html_report(current)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_wrong_original_hash_cannot_supply_definition_review_route(tmp_path):
    s,_=fixture(tmp_path,bind=False)
    assert inventory(s,LATER)['rows'][0]['review_route']=='resolve_exact_source_or_locator'
    s.close()


def test_tampered_source_refused_without_write(tmp_path):
    s,path=fixture(tmp_path);before=s.snapshot()['logical_sha256'];path.write_bytes(b'altered')
    with pytest.raises(ValueError):inventory(s,LATER)
    assert s.snapshot()['logical_sha256']==before
    s.close()
