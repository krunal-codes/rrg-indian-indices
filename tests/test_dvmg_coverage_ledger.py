"""Synthetic coverage fixtures; counts never imply complete financial history."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_coverage_ledger as coverage
from dvmg_store import EvidenceStore

FIRST='2026-12-11T10:00:00Z';LATER='2026-12-12T10:00:00Z'


def fixture(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    sources=[]
    with s.db:
        for name in ['first','second']:
            p=tmp_path/(name+'.txt');p.write_text('Synthetic '+name+' source')
            sources.append(s.source(name,{},artifact_sha=s.artifact(p.name)))
        f={'symbol':'FIXTURE','metric':'revenue','metric_definition':'reported','period_start':'2025-04-01',
            'period_end':'2026-03-31','period_kind':'annual','statement_basis':'consolidated',
            'accounting_regime':'fixture','accounting_model':'non_financial','value_inr_crore':'0'}
        for src in sources:s.observe('financial','pilot:FIXTURE','revenue',f,links=[(src,'original')],quality=['uncertified_publication'])
        s.observe('financial','pilot:FIXTURE','missing',{**f,'metric':'cfo','value_inr_crore':None},
            links=[(sources[0],'original')],quality=['missing_fixture_field'])
    return s,sources


def cohort(isin='INE000A01011'):
    return [{'cohort_isin':isin,'symbols':['FIXTURE'],'vendor_claimed_membership':{'2026-09-29':'FIXTURE'}}]


def test_duplicate_source_observations_and_zero_are_not_extra_periods_or_statements(tmp_path):
    s,_=fixture(tmp_path);before=s.snapshot()['logical_sha256']
    result=coverage.ledger(s,LATER,cohort(),'fixture')
    row=result['cohort_rows'][0]
    assert row['financial_observations']==3 and row['numeric_observations']==2
    assert row['unavailable_financial_observations']==1
    assert row['reported_period_basis_groups']==row['reviewed_annual_scope_groups']==1
    assert row['complete_statements_verified'] is False
    assert row['selected_group_status_counts']=={'unavailable':1,'consistent_observations':1}
    assert result['summary']['certified_original_vintage_financial_observations']==0
    assert result['phase4_ready'] is False
    assert coverage.ledger(s,'2026-12-11T09:59:59Z',cohort(),'fixture')['summary']['financial_issuers']==0
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_same_vendor_symbol_for_two_isins_is_ambiguous_not_two_financial_joins(tmp_path):
    s,_=fixture(tmp_path)
    result=coverage.ledger(s,LATER,cohort()+cohort('INE000B01011'),'fixture')
    assert all(r['candidate_association_status']=='ambiguous_cohort_symbol' for r in result['cohort_rows'])
    assert all(r['financial_observations']==0 for r in result['cohort_rows'])
    assert result['summary']['financial_issuers']==1
    assert result['supplementary_issuers'][0]['entity_ref']=='pilot:FIXTURE'
    s.close()


def test_recovery_is_visible_only_after_its_own_clock_and_preserves_original_issue(tmp_path):
    s,sources=fixture(tmp_path)
    with s.db:
        key=s.observe('evidence_issue','pilot:FIXTURE','missing',{'reason':'synthetic missing'},links=[(sources[0],'curation')],quality=[])
    s.close();s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=LATER)
    with s.db:s.observe('event','pilot:FIXTURE','recovery',{'record_type':'evidence_resolution','resolved_issue_key':key},links=[(sources[0],'original')],quality=[])
    assert coverage.ledger(s,FIRST,cohort(),'fixture')['evidence_issues'][0]['status']=='unresolved'
    current=coverage.ledger(s,LATER,cohort(),'fixture')
    assert current['evidence_issues'][0]['status']=='recovery_evidence_recorded'
    assert current['evidence_issues'][0]['observation_key']==key
    assert current['summary']['observation_counts']['evidence_issue']==1
    s.close()


def test_cohort_is_not_visible_before_its_capture_clock(tmp_path,monkeypatch):
    monkeypatch.setattr(coverage,'ROOT',tmp_path)
    p=tmp_path/'research/dvmg/reports/phase-3/nifty100/capture-manifest.json';p.parent.mkdir(parents=True)
    p.write_text(json.dumps({'captured_no_later_than':LATER,'artifacts':[]}))
    assert coverage.cohort_at(FIRST)==([], 'unavailable_at_knowledge_cutoff')
    with pytest.raises(ValueError):coverage.cohort_at('2026-12-11T10:00:00')


def test_full_report_writer_creates_consistent_ledger_csv_and_acquisition_queue(tmp_path,monkeypatch):
    s,_=fixture(tmp_path);monkeypatch.setattr(coverage,'ROOT',tmp_path)
    p=tmp_path/'research/dvmg/reports/phase-3/nifty100/capture-manifest.json';p.parent.mkdir(parents=True);p.write_text('{}')
    monkeypatch.setattr(coverage,'cohort_at',lambda cutoff:(cohort(),'synthetic_fixture'))
    output=tmp_path/'reports';result=coverage.write_ledger(s,LATER,output)
    saved=json.loads((output/'coverage.json').read_text());plan=json.loads((output/'acquisition-gaps.json').read_text())
    assert saved['summary']==result['summary']
    assert plan['completed_bounded_publication_probe']['observations']==0
    assert plan['completed_bounded_publication_probe']['result']=='not_observed_at_cutoff'
    assert (output/'cohort-coverage.csv').read_text().count('\n')==2
    assert s.snapshot()['logical_sha256']==result['database_logical_sha256']
    s.close()
