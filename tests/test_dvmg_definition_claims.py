"""Synthetic definition claims test clocks, immutable originals and source binding."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_store import EvidenceStore,utc
import dvmg_apar_annual_definitions as annual
from dvmg_definition_claims import definition_view,SCOPE_FIELDS
from dvmg_definition_inventory import inventory
from dvmg_readiness_matrix import matrix

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-12T00:00:00Z';PAST='2026-12-11T23:59:59Z';LATER='2026-12-13T00:00:00Z'


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(annual,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    path=tmp_path/'source.pdf';path.write_bytes(b'Synthetic source bytes, never production financials')
    source={'local_path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'url':'https://example.invalid/source.pdf'}
    original=s.source('original',source,artifact_sha=s.artifact(path.name))
    financial={'metric':'assets','statement_basis':'consolidated','period_end':'2026-03-31','period_start':None,
        'value_inr_crore':'10','source_sha256':source['sha256']}
    key=s.observe('financial','pilot:APARINDS','old',financial,links=[(original,'original')],quality=[])
    old=dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone())
    note=tmp_path/'notes.json';note.write_text('{"synthetic":true}')
    descriptor={'local_path':note.name,'sha256':hashlib.sha256(note.read_bytes()).hexdigest(),'bytes':note.stat().st_size}
    scope={k:financial.get(k) for k in SCOPE_FIELDS}
    claim={'record_type':'financial_definition_claim','observation_key':key,'metric':'assets','value_inr_crore':'10',
        'source_sha256':source['sha256'],'source_url':source['url'],'pdf_page_1_based':1,'source_label':'TOTAL ASSETS',
        'stored_definition':None,'stored_scope':scope,'reviewed_scope':{**scope,'period_kind':'instant','accounting_model':'non_financial','accounting_regime':'Ind AS'},
        'reviewed_definition':'Synthetic source-specific total assets; no metric alias.',
        'global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,'public_available_at':None,'point_in_time_ready':False}
    expected={'sources':[source],'candidate_reviewed_at':FIRST,'inputs':[source,descriptor],
        'records':[{'entity_ref':'pilot:APARINDS','natural_key':'definition:'+key,'payload':claim,
            'target':{'observation':old,'original_sources':[original]},'quality':[]}]}
    monkeypatch.setattr(annual,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':annual.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    batch_path=tmp_path/'batch.json';batch_path.write_text(json.dumps(batch));s.db.commit();s.observed_at=utc(FIRST)
    return s,batch,batch_path,expected,note


def test_cutoffs_frozen_evidence_readiness_and_replay(tmp_path,monkeypatch):
    s,batch,path,_,note=fixture(tmp_path,monkeypatch);old=s.query(FIRST,kind='financial')
    result=annual.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==old
    assert not definition_view(s,PAST)['rows']
    row=definition_view(s,FIRST)['rows'][0]
    assert row['status']=='current_period_definition_supported' and row['stored_definition'] is None
    assert row['reviewed_scope']['period_kind']=='instant' and row['stored_scope']['period_kind'] is None
    assert not definition_view(s,LATER,mode='original-vintage')['rows']
    assert matrix(s,PAST)['summary']['definition_reviews_pending']==1
    assert matrix(s,FIRST)['summary']['definition_reviews_pending']==0
    assert inventory(s,FIRST)['summary']['validated_separate_definition_supports']==1
    s.observed_at=utc(LATER)
    assert annual.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');note.write_text('{}')
    assert definition_view(s,LATER)['supported_definition_count']==1
    s.close()


@pytest.mark.parametrize('problem',['future','wrong_issuer','wrong_source','global_alias','scope_change','wrong_definition','changed_provenance'])
def test_invalid_definition_claim_is_atomic(tmp_path,monkeypatch,problem):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256'];record=expected['records'][0];p=record['payload']
    if problem=='future':batch['reviewed_at']=LATER
    elif problem=='wrong_issuer':record['entity_ref']='pilot:HDFCBANK'
    elif problem=='wrong_source':p['source_sha256']='0'*64
    elif problem=='global_alias':p['global_alias_merge_allowed']=True
    elif problem=='scope_change':p['reviewed_scope']['statement_basis']='standalone'
    elif problem=='wrong_definition':p['stored_definition']='Invented original definition'
    else:record['target']['original_sources']=[]
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError):annual.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_missing_curation_or_multiple_claims_withhold(tmp_path,monkeypatch):
    s,batch,path,_,_=fixture(tmp_path,monkeypatch);result=annual.import_batch(s,batch,path);original=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda k,t:[e for e in original(k,t) if e['role']!='curation'])
    assert definition_view(s,FIRST)['supported_definition_count']==0
    monkeypatch.setattr(s,'evidence_at',original);s.observed_at=utc(LATER)
    p=deepcopy(batch['records'][0]['payload']);p['reviewed_definition']='Conflicting definition'
    links=[(e['source_key'],e['role']) for e in original(result['batch_observation_keys'][0],FIRST)]
    s.observe('event','pilot:APARINDS','conflict',p,links=links,quality=[]);s.db.commit()
    assert definition_view(s,FIRST)['supported_definition_count']==1
    assert definition_view(s,LATER)['supported_definition_count']==0
    s.close()


def test_late_wrong_issuer_rolls_back_earlier_claim(tmp_path,monkeypatch):
    s,batch,path,expected,_=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    bad=deepcopy(expected['records'][0]);bad['entity_ref']='pilot:HDFCBANK';bad['natural_key']='late-bad'
    expected['records'].append(bad);batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError):annual.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()


def test_superseded_original_withholds_after_edge_clock(tmp_path,monkeypatch):
    s,batch,path,_,_=fixture(tmp_path,monkeypatch);annual.import_batch(s,batch,path);s.observed_at=utc(LATER)
    old=batch['records'][0]['target']['original_sources'][0]
    revised=tmp_path/'revision.pdf';revised.write_bytes(b'Synthetic revision evidence')
    new=s.source('new',{'url':'https://example.invalid/revision'},artifact_sha=s.artifact(revised.name))
    s.record_version(old,new,'supersedes',{'comparison_source':new,'metadata_source':new});s.db.commit()
    assert definition_view(s,FIRST)['supported_definition_count']==1
    assert definition_view(s,LATER)['supported_definition_count']==0
    s.close()
