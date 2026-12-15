"""Synthetic-only review gating, frozen curation and conflict regressions."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import import_dvmg_tcs_window as admission
from dvmg_store import utc
from dvmg_tcs_reconciliation import reconciliation_view
from test_dvmg_tcs_admission import fixture as admission_fixture,PAST,FIRST,LATER


def fixture(tmp_path,monkeypatch):
    s,batch,path,expected,_,_=admission_fixture(tmp_path,monkeypatch)
    event={'record_type':'financial_window_reconciliation','comparative_presentations':[],
           'provider_history_limits':{'clipped_by_plan':True},'point_in_time_ready':False,'public_available_at':None}
    expected['review_event']=event;batch['review_event']=deepcopy(event);path.write_text(json.dumps(batch))
    s.observed_at=utc(FIRST)
    admission.import_batch(s,batch,path)
    return s,batch,path


def test_review_gate_aliases_instants_and_no_database_mutation(tmp_path,monkeypatch):
    s,batch,path=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    early=reconciliation_view(s,PAST)
    assert early['rows']==[] and early['status']=='review_not_observed'
    assert 'comparative_presentations' not in early  # No future review data leaks.
    current=reconciliation_view(s,FIRST)
    assert current['summary']['available_cells']==21
    assert current['summary']['stored_metric_aliases']==2
    assert current['summary']['legacy_definitions_unrecorded']==5
    assert all(row['value_inr_crore']=='0' for row in current['rows'])
    assert all(row['period_start'] is None for row in current['rows'] if row['period_kind']=='instant')
    assert not current['global_alias_merge_allowed'] and not current['uniform_feature_inputs_certified']
    assert not current['historical_backtest_allowed']
    assert reconciliation_view(s,LATER,mode='original-vintage')['rows']==[]
    assert s.snapshot()['logical_sha256']==before
    # Live review edits cannot alter the frozen admitted batch.
    path.write_text('{}')
    assert reconciliation_view(s,LATER)['summary']['available_cells']==21
    s.close()


def test_missing_late_support_is_unavailable_not_borrowed(tmp_path,monkeypatch):
    s,batch,_=fixture(tmp_path,monkeypatch)
    key=batch['reconciliations'][0]['legacy']['observation']['observation_key']
    original=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda k,t:[r for r in original(k,t) if not(k==key and r['role']=='supporting')])
    result=reconciliation_view(s,LATER)
    row=next(r for r in result['rows'] if r['observation_key']==key)
    assert row['status']=='review_evidence_unavailable' and row['value_inr_crore'] is None
    assert result['summary']['available_cells']==20
    s.close()


def add_conflict(s,batch):
    s.observed_at=utc(LATER)
    record=batch['records'][0];p=deepcopy(record['payload']);p['value_inr_crore']='1'
    path=s.root/'conflict.txt';path.write_text('Synthetic conflicting source')
    sha=s.artifact('conflict.txt');source=s.source('conflict',{'url':'https://example.invalid/conflict'},artifact_sha=sha)
    key=s.observe('financial','pilot:TCS','conflicting-source',p,links=[(source,'original')],quality=[],
                  period_start=p['period_start'],period_end=p['period_end'])
    s.db.commit()
    return key,source


def test_later_same_scope_conflict_is_withheld_at_its_cutoff(tmp_path,monkeypatch):
    s,batch,_=fixture(tmp_path,monkeypatch);add_conflict(s,batch)
    assert reconciliation_view(s,FIRST)['summary']['available_cells']==21
    result=reconciliation_view(s,LATER)
    assert result['summary']['available_cells']==20
    assert sum(r['status']=='financial_scope_conflict' and r['value_inr_crore'] is None for r in result['rows'])==1
    s.close()


def test_explicit_supersession_does_not_display_the_old_reviewed_value(tmp_path,monkeypatch):
    s,batch,_=fixture(tmp_path,monkeypatch);_,source=add_conflict(s,batch)
    p=batch['records'][0]['payload']
    old=next(r for r in s.query(LATER,kind='financial') if r['natural_key']==batch['records'][0]['natural_key'])
    original=next(r['source_key'] for r in s.evidence_at(old['observation_key'],LATER) if r['role']=='original')
    s.record_version(original,source,'supersedes',{'comparison_source':source,'metadata_source':source})
    s.db.commit()
    result=reconciliation_view(s,LATER)
    assert result['summary']['available_cells']==20
    assert any(r['status']=='financial_scope_superseded' and r['value_inr_crore'] is None for r in result['rows'])
    s.close()


def test_corrupt_frozen_curation_fails_closed(tmp_path,monkeypatch):
    s,_,_=fixture(tmp_path,monkeypatch)
    event=next(r for r in s.query(LATER,kind='event'))
    source=next(r for r in s.evidence_at(event['observation_key'],LATER) if r['role']=='curation')
    artifact=s.db.execute('SELECT local_path FROM artifacts WHERE sha256=?',(source['artifact_sha256'],)).fetchone()
    (s.root/artifact['local_path']).write_text('Corrupt synthetic curation')
    with pytest.raises(ValueError,match='hash/length'):reconciliation_view(s,LATER)
    s.close()
