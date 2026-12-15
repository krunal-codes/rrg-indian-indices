"""Synthetic readiness fixtures: counts never certify investment or feature quality."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_readiness_matrix as readiness
from dvmg_store import EvidenceStore,utc

FIRST='2026-12-11T10:00:00Z';PAST='2026-12-11T09:59:59Z';LATER='2026-12-12T10:00:00Z'


def fixture(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    p=tmp_path/'source.txt';p.write_text('Synthetic source')
    with s.db:
        source=s.source('synthetic',{},artifact_sha=s.artifact(p.name))
        f={'metric':'total_assets','source_concept':'Assets','period_start':'2025-04-01','period_end':'2026-03-31',
            'period_kind':'annual','statement_basis':'consolidated','accounting_model':'non_financial',
            'accounting_regime':'fixture','metric_definition':None,'value_inr_crore':'0'}
        s.observe('financial','pilot:FIXTURE','assets',f,links=[(source,'original')],quality=[])
        s.observe('financial','pilot:FIXTURE','missing',{**f,'metric':'revenue','source_concept':'RevenueFromOperations',
            'period_kind':None,'accounting_model':None,'value_inr_crore':None},links=[(source,'original')],quality=[])
    return s,source


def test_zero_missing_scope_and_definition_counts_stay_distinct(tmp_path):
    s,_=fixture(tmp_path);before=s.snapshot()['logical_sha256']
    result=readiness.matrix(s,LATER);row=result['rows'][0]
    assert row['financial_observations']==2 and row['numeric_observations']==1 and row['missing_value_observations']==1
    assert row['observations_with_incomplete_scope']==1
    assert row['missing_scope_fields']=={'accounting_model':1,'period_kind':1}
    assert row['stored_definition_missing']==row['definition_reviews_pending']==2
    assert row['balance_scope_candidates']==row['balance_scope_reviews_pending']==1
    assert not row['phase4_ready'] and not row['uniform_feature_inputs_certified']
    assert result['summary']['validated_three_period_windows']==0
    assert readiness.matrix(s,PAST)['summary']['financial_observations']==0
    assert s.snapshot()['logical_sha256']==before
    with pytest.raises(ValueError):readiness.matrix(s,'2026-12-11T10:00:00')
    s.close()


def test_unvalidated_claim_event_never_promotes_scope_or_definition(tmp_path):
    s,source=fixture(tmp_path);target=s.query(LATER,kind='financial')[0]['observation_key']
    s.observed_at=utc(LATER)
    with s.db:
        for record_type in ('financial_scope_claim','financial_definition_claim'):
            s.observe('event','pilot:FIXTURE',record_type,{'record_type':record_type,'observation_key':target},
                      links=[(source,'curation')],quality=[])
    early=readiness.matrix(s,FIRST)['rows'][0];current=readiness.matrix(s,LATER)['rows'][0]
    assert early['visible_scope_claim_events']==0 and current['visible_scope_claim_events']==1
    assert current['visible_definition_claim_events']==1
    assert current['validated_separate_instant_supports']==current['validated_separate_definition_supports']==0
    assert current['balance_scope_reviews_pending']==1
    s.close()


def test_ambiguous_cohort_and_specialized_models_are_not_merged(tmp_path):
    s,source=fixture(tmp_path)
    p=json.loads(s.query(LATER,kind='financial')[0]['payload_json']);p.update(accounting_model='nbfc',metric_definition='fixture')
    with s.db:s.observe('financial','pilot:NBFC','nbfc',p,links=[(source,'original')],quality=[])
    cohort=[{'cohort_isin':isin,'symbols':['FIXTURE'],'vendor_claimed_membership':{'2026-09-29':'FIXTURE'}}
            for isin in ('INE000A01011','INE000B01011')]
    result=readiness.matrix(s,LATER,cohort=cohort,cohort_status='fixture')
    by_entity={r['entity_ref']:r for r in result['rows']}
    assert by_entity['pilot:FIXTURE']['cohort_candidate_isins']==[]
    assert by_entity['pilot:NBFC']['specialized_model_required']
    assert result['summary']['specialized_accounting_model_entities']==1
    s.close()


def test_validated_scope_overlay_is_counted_only_after_admission(tmp_path,monkeypatch):
    from test_dvmg_polycab_admission import fixture as polycab_fixture,FIRST as ADMITTED,PAST as BEFORE
    import dvmg_polycab_admission as admission
    s,batch,path,expected,_,_=polycab_fixture(tmp_path,monkeypatch)
    metadata={'financial_period_ends':['2024-03-31','2025-03-31','2026-03-31'],
              'new_financial_observations':14,'existing_observations_supported':7}
    batch['review_event'].update(metadata);expected['review_event'].update(metadata)
    path.write_text(json.dumps(batch))
    admission.import_batch(s,batch,path)
    early=readiness.matrix(s,BEFORE);current=readiness.matrix(s,ADMITTED)
    assert early['summary']['validated_separate_instant_supports']==0
    assert early['summary']['balance_scope_reviews_pending']==3
    assert current['summary']['validated_separate_instant_supports']==3
    assert current['summary']['balance_scope_reviews_pending']==0
    assert current['summary']['validated_three_period_windows']==1
    assert current['rows'][0]['balance_scope_candidates']==3  # Stored labels remain unchanged.
    assert current['rows'][0]['stored_instant_observations']==6
    s.close()


def test_writer_exports_consistent_json_csv_and_queue(tmp_path,monkeypatch):
    s,_=fixture(tmp_path);monkeypatch.setattr(readiness,'cohort_at',lambda cutoff:([],'synthetic_fixture'))
    result=readiness.write_matrix(s,LATER,tmp_path/'out')
    saved=json.loads((tmp_path/'out/readiness.json').read_text())
    queue=json.loads((tmp_path/'out/acquisition-queue.json').read_text())
    assert saved['summary']==result['summary'] and queue['as_of']==result['as_of']
    assert (tmp_path/'out/readiness.csv').read_text().count('\n')==2
    assert 'not stock scores' in (tmp_path/'out/readiness.html').read_text()
    assert s.snapshot()['logical_sha256']==saved['database_logical_sha256']
    s.close()
