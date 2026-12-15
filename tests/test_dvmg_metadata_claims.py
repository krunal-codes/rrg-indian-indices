"""Synthetic metadata claims: clocks, provenance, conflicts and frozen curation."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_store import EvidenceStore,utc
import dvmg_apar_annual_metadata as annual
from dvmg_metadata_claims import metadata_view
from dvmg_readiness_matrix import matrix
from dvmg_metadata_inventory import inventory
from audit_dvmg_apar_metadata import parse_pages

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-11T20:00:00Z';PAST='2026-12-11T19:59:59Z';LATER='2026-12-12T00:00:00Z'


def pages():
    common='Consolidated March 31, 2026 2025 crore '
    return {185:common+'Consolidated Balance sheet as at March 31, 2026 Consolidated Statement of Profit and Loss for the year ended March 31, 2026 TOTAL ASSETS 10.00 9.00 Total Equity 3.00 2.00 Total liabilities 7.00 7.00 Revenue from operations 32 12.00 11.00 Profit for the year 1.00 0.50',
        186:common+'Consolidated Statement of Cash Flows Ind AS 7 Net cash generated from/(used in) operating activities 0.90 0.40',
        187:common+'Apar Industries Limited Indian Accounting Standards (Ind AS) to comply with Section 133 electrical and metallurgical engineering manufacturing plants Power & Telecom Cables'}


@pytest.mark.parametrize('mutation',['quarter','standalone','duplicate','wrong_standard'])
def test_wrong_pdf_heading_ambiguous_row_or_missing_standard_fails(mutation):
    data=pages()
    if mutation=='quarter':data[185]=data[185].replace('for the year ended','for the quarter ended')
    if mutation=='standalone':data={k:v.replace('Consolidated','Standalone') for k,v in data.items()}
    if mutation=='duplicate':data[185]+=' TOTAL ASSETS 10.00 9.00'
    if mutation=='wrong_standard':data[187]=data[187].replace('Ind AS','Other')
    with pytest.raises(ValueError):parse_pages(data)


def test_pdf_parser_separates_instant_and_duration():
    facts=parse_pages(pages());assert len(facts)==6
    assert facts['total_assets']['period_kind']=='instant'
    assert facts['net_operating_cash_flow']['period_kind']=='annual'
    assert facts['profit_after_tax']['value_inr_crore']=='1.00'


def fixture(tmp_path,monkeypatch,financial_overrides=None):
    monkeypatch.setattr(annual,'ROOT',tmp_path)
    store=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    path=tmp_path/'source.pdf';path.write_bytes(b'Synthetic source bytes, never production financials')
    source={'local_path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'url':'https://example.invalid/source.pdf','retrieved_at':OLD}
    original=store.source('original',source,artifact_sha=store.artifact(path.name))
    payload={'metric':'assets','statement_basis':'consolidated','accounting_model':None,'accounting_regime':None,
        'period_kind':None,'period_start':None,'period_end':'2026-03-31','value_inr_crore':'10','source_sha256':source['sha256']}
    payload.update(financial_overrides or {})
    key=store.observe('financial','pilot:APARINDS','old',payload,links=[(original,'original')],quality=[])
    old=dict(store.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone())
    note=tmp_path/'notes.json';note.write_text('{"synthetic": true}')
    descriptor={'local_path':note.name,'sha256':hashlib.sha256(note.read_bytes()).hexdigest(),'bytes':note.stat().st_size}
    claim={'record_type':'financial_metadata_claim','observation_key':key,'metric':'assets','value_inr_crore':'10',
        'source_sha256':source['sha256'],'source_url':source['url'],'pdf_page_1_based':1,'classification_basis':'Synthetic research classification',
        'reviewed_metadata':{'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
            'period_kind':'instant','period_start':None,'period_end':'2026-03-31'},'public_available_at':None,'point_in_time_ready':False}
    expected={'sources':[source],'candidate_reviewed_at':FIRST,'inputs':[source,descriptor],
        'records':[{'entity_ref':'pilot:APARINDS','natural_key':'metadata:'+key,'payload':claim,
            'target':{'observation':old,'original_sources':[original]},'quality':[]}]}
    monkeypatch.setattr(annual,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':annual.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    batch_path=tmp_path/'batch.json';batch_path.write_text(json.dumps(batch));store.db.commit();store.observed_at=utc(FIRST)
    return store,batch,batch_path,expected,note


def test_metadata_admission_cutoffs_frozen_inputs_and_replay(tmp_path,monkeypatch):
    s,batch,path,_,note=fixture(tmp_path,monkeypatch);old=s.query(PAST,kind='financial')
    result=annual.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==old
    assert not metadata_view(s,PAST)['rows']
    current=metadata_view(s,FIRST);assert current['supported_metadata_count']==1
    assert current['rows'][0]['stored_metadata']['accounting_model'] is None
    assert current['rows'][0]['reviewed_metadata']['accounting_model']=='non_financial'
    assert not metadata_view(s,LATER,mode='original-vintage')['rows']
    assert matrix(s,PAST)['summary']['metadata_reviews_pending']==1
    assert matrix(s,FIRST)['summary']['metadata_reviews_pending']==0
    assert matrix(s,FIRST)['summary']['observations_with_incomplete_scope']==1
    assert inventory(s,FIRST)['summary']['validated_separate_metadata_supports']==1
    s.observed_at=utc(LATER)
    assert annual.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');note.write_text('{}');assert metadata_view(s,LATER)['supported_metadata_count']==1
    s.close()


@pytest.mark.parametrize('problem',['future','wrong_issuer','incompatible_scope'])
def test_invalid_claim_rolls_back(tmp_path,monkeypatch,problem):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    if problem=='future':batch['reviewed_at']=LATER
    elif problem=='wrong_issuer':expected['records'][0]['entity_ref']='pilot:HDFCBANK';batch['records']=deepcopy(expected['records'])
    else:expected['records'][0]['payload']['reviewed_metadata']['statement_basis']='standalone';batch['records']=deepcopy(expected['records'])
    path.write_text(json.dumps(batch))
    with pytest.raises(ValueError):annual.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_missing_curation_or_conflicting_claim_withholds_metadata(tmp_path,monkeypatch):
    s,batch,path,_,_=fixture(tmp_path,monkeypatch);result=annual.import_batch(s,batch,path);original=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda key,t:[e for e in original(key,t) if e['role']!='curation'])
    assert metadata_view(s,FIRST)['supported_metadata_count']==0
    monkeypatch.setattr(s,'evidence_at',original);s.observed_at=utc(LATER)
    p=deepcopy(batch['records'][0]['payload']);p['reviewed_metadata']['accounting_regime']='other'
    links=[(e['source_key'],e['role']) for e in original(result['batch_observation_keys'][0],FIRST)]
    s.observe('event','pilot:APARINDS','conflicting',p,links=links,quality=[]);s.db.commit()
    assert metadata_view(s,FIRST)['supported_metadata_count']==1
    assert metadata_view(s,LATER)['supported_metadata_count']==0
    s.close()


def test_late_wrong_issuer_rolls_back_an_earlier_claim(tmp_path,monkeypatch):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    bad=deepcopy(expected['records'][0]);bad['entity_ref']='pilot:HDFCBANK';bad['natural_key']='late-invalid'
    expected['records'].append(bad);batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='issuer'):annual.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    assert not s.query(LATER,kind='event')
    s.close()


def test_explicit_later_supersession_withholds_original_metadata(tmp_path,monkeypatch):
    s,batch,path,_,_=fixture(tmp_path,monkeypatch);annual.import_batch(s,batch,path);s.observed_at=utc(LATER)
    old=batch['records'][0]['target']['original_sources'][0]
    revised=tmp_path/'revision.pdf';revised.write_bytes(b'Synthetic explicit revision witness')
    new=s.source('revision',{'url':'https://example.invalid/revision.pdf'},artifact_sha=s.artifact(revised.name))
    s.record_version(old,new,'supersedes',{'comparison_source':new,'metadata_source':new});s.db.commit()
    assert metadata_view(s,FIRST)['supported_metadata_count']==1
    assert metadata_view(s,LATER)['supported_metadata_count']==0
    s.close()


@pytest.mark.parametrize('missing_value',[False,True])
def test_regime_only_claim_preserves_model_scope_and_missing_financial(tmp_path,monkeypatch,missing_value):
    overrides={'accounting_model':'nbfc','period_kind':'annual','period_start':'2025-04-01'}
    if missing_value:overrides['value_inr_crore']=None
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch,overrides)
    record=expected['records'][0]
    record['payload']['reviewed_metadata']={'accounting_regime':'Ind AS'}
    if missing_value:record['payload']['value_inr_crore']=None
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    old_rows=s.query(FIRST,kind='financial');annual.import_batch(s,batch,path)
    row=metadata_view(s,FIRST)['rows'][0]
    assert row['reviewed_metadata']=={'accounting_regime':'Ind AS'}
    assert row['stored_metadata']['accounting_model']=='nbfc'
    assert row['stored_metadata']['period_kind']=='annual'
    assert row['financial_status']==('unavailable' if missing_value else 'selected')
    assert row['value_inr_crore']==(None if missing_value else '10')
    assert matrix(s,FIRST)['summary']['metadata_reviews_pending']==0
    assert inventory(s,FIRST)['summary']['metadata_reviews_pending']==0
    assert s.query(FIRST,kind='financial')==old_rows
    from audit_dvmg_apar_metadata_admission import html_report
    assert 'Not reviewed in this claim' in html_report(metadata_view(s,FIRST))
    s.close()


def test_partial_claim_does_not_close_other_missing_fields(tmp_path,monkeypatch):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch)
    expected['records'][0]['payload']['reviewed_metadata']={'accounting_regime':'Ind AS'}
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch));annual.import_batch(s,batch,path)
    assert metadata_view(s,FIRST)['supported_metadata_count']==1
    assert matrix(s,FIRST)['summary']['metadata_reviews_pending']==1
    assert inventory(s,FIRST)['summary']['metadata_reviews_pending']==1
    s.close()


@pytest.mark.parametrize('metadata',[{}, {'unknown':'x'}, {'accounting_regime':None}])
def test_empty_unknown_or_null_partial_fields_refused(tmp_path,monkeypatch,metadata):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    expected['records'][0]['payload']['reviewed_metadata']=metadata
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError):annual.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
