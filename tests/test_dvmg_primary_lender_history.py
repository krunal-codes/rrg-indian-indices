"""Synthetic fixtures for reviewed primary bank annual history integrity."""
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_primary_lender_history as primary


@pytest.fixture
def reviewed(tmp_path,monkeypatch):
    raw=b'PROFIT & LOSS ACCOUNT FOR THE YEAR ENDED 31 MARCH, 2026\nINR in thousand YEAR ENDED 31.03.2026 31.03.2025\nInterest Earned 13 100,00,00 90,00,00\nInterest Expended 15 60,00,00 50,00,00\nNet Profit / loss(-) for the year 10,00,00 9,00,00\nBank has no subsidiaries\n'
    claim={'symbol':'TEST','isin':'TESTISIN','review_status':'visual_pages_reviewed','statement_basis':'standalone','source_unit':'INR thousand','pdf_page':1,
        'page_guards':['INR in thousand','YEAR ENDED'],'annual_columns':['2026-03-31','2025-03-31'],
        'reviewed_cells':{'interest_earned':['100,00,00','90,00,00'],'interest_expended':['60,00,00','50,00,00'],'net_profit':['10,00,00','9,00,00']},
        'source_url':'https://example.invalid/synthetic-fixture'}
    for key,content in [('pdf',b'synthetic PDF'),('text',raw),('render',b'synthetic visual review')]:
        (tmp_path/key).write_bytes(content);claim[key]={'path':key,'sha256':hashlib.sha256(content).hexdigest()}
    claim['scope_reviews']=[{'pdf_page':1,'render':claim['render'],'guards':['Bank has no subsidiaries']}]
    monkeypatch.setattr(primary.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=raw))
    return tmp_path,claim


def test_schedule_numbers_are_not_money_and_nii_has_explicit_formula(reviewed):
    base,claim=reviewed
    rows=primary.reconstruct_document(base,claim,symbol='TEST',isin='TESTISIN')
    assert rows[0]['interest_earned']==1000000000
    assert rows[0]['net_interest_income']==400000000
    assert rows[0]['net_profit']==100000000
    assert rows[0]['original_filing_availability_certified'] is False


@pytest.mark.parametrize('field,value',[
    ('symbol','WRONG'),('isin','WRONG'),('review_status','pending'),('statement_basis','consolidated'),('source_unit','INR crore'),
    ('pdf_page',3),('annual_columns',['2025-03-31','2026-03-31']),('annual_columns',['2026-03-31','2024-03-31']),
    ('scope_reviews',[]),('page_guards',['quarter ended'])])
def test_unbound_or_changed_claim_is_rejected(reviewed,field,value):
    base,claim=reviewed;claim[field]=value
    with pytest.raises(ValueError):primary.reconstruct_document(base,claim,symbol='TEST',isin='TESTISIN')


def test_changed_cells_and_native_bytes_are_rejected(reviewed,monkeypatch):
    base,claim=reviewed;claim['reviewed_cells']['net_profit'][0]='11,00,00'
    with pytest.raises(ValueError,match='cells changed'):primary.reconstruct_document(base,claim,symbol='TEST',isin='TESTISIN')
    monkeypatch.setattr(primary.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=b'changed'))
    with pytest.raises(ValueError,match='Native text changed'):primary.reconstruct_document(base,claim,symbol='TEST',isin='TESTISIN')


def test_four_endpoint_chain_requires_exact_overlap_and_identity(reviewed):
    base,claim=reviewed;r=primary.reconstruct_document(base,claim,symbol='TEST',isin='TESTISIN')
    newest,prior=r
    oldest=copy.deepcopy(prior);oldest['period_end']='2023-03-31'
    middle=copy.deepcopy(prior);middle['period_end']='2024-03-31'
    docs=[[middle,oldest],[prior,copy.deepcopy(middle)],[newest,copy.deepcopy(prior)]]
    rows,checks=primary.reconcile_series(docs)
    assert len(rows)==4 and len(checks)==2
    with pytest.raises(ValueError,match='ordered'):primary.reconcile_series(list(reversed(docs)))
    docs[1][1]['interest_earned']+=1000
    with pytest.raises(ValueError,match='differs'):primary.reconcile_series(docs)
    with pytest.raises(ValueError,match='Overlapping'):primary.reconcile_series([r])
