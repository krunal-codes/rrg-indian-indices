"""Synthetic-only exact XML context checks and separately timed BSE scope claims."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_bse_scope as scope
from dvmg_store import EvidenceStore,utc

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-11T18:00:00Z';PAST='2026-12-11T17:59:59Z';LATER='2026-12-12T00:00:00Z'


def document():
    return ('''<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"
      xmlns:in="http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt" xmlns:iso4217="http://www.xbrl.org/2003/iso4217">
      <xbrli:context id="I"><xbrli:entity><xbrli:identifier scheme="http://www.sebi.gov.in/in-capmkt/Symbol">BSE</xbrli:identifier></xbrli:entity>
      <xbrli:period><xbrli:instant>2026-03-31</xbrli:instant></xbrli:period></xbrli:context>
      <xbrli:unit id="INR"><xbrli:measure>iso4217:INR</xbrli:measure></xbrli:unit>
      <in:ISIN contextRef="I">INE118H01025</in:ISIN><in:Symbol contextRef="I">BSE</in:Symbol>
      <in:NatureOfReportStandaloneConsolidated contextRef="I">Consolidated</in:NatureOfReportStandaloneConsolidated>'''+
      ''.join(f'<in:{c} contextRef="I" unitRef="INR" decimals="0">0</in:{c}>' for c in sorted(scope.CONCEPTS))+'</xbrli:xbrl>').encode()


def test_exact_instant_identity_unit_and_zero():
    facts=scope.source_facts(document())
    assert len(facts)==3 and all(f['value_inr_crore']=='0' for f in facts.values())
    assert all(f['reviewed_source_period_kind']=='instant' for f in facts.values())


@pytest.mark.parametrize('old,new',[
    (b'<xbrli:instant>2026-03-31</xbrli:instant>',b'<xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate>'),
    (b'iso4217:INR',b'iso4217:USD'),(b'/in-capmkt/Symbol',b'/other/Symbol'),
    (b'>Consolidated<',b'>Standalone<'),(b'>INE118H01025<',b'>INE000A01011<'),
    (b'</xbrli:identifier>',b'</xbrli:identifier><xbrli:segment/>')])
def test_nearby_wrong_scope_identity_or_units_are_not_accepted(old,new):
    with pytest.raises(ValueError):scope.source_facts(document().replace(old,new))


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(scope,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    p=tmp_path/'source.xml';p.write_bytes(document());raw=p.read_bytes()
    source={'local_path':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'url':'https://example.invalid/fixture.xml','retrieved_at':OLD}
    original=s.source('original',source,artifact_sha=s.artifact(p.name));records=[]
    for concept in sorted(scope.CONCEPTS):
        f={'source_concept':concept,'metric':concept,'metric_definition':concept,'accounting_model':'non_financial',
            'accounting_regime':'fixture','statement_basis':'consolidated','period_kind':'annual',
            'period_start':'2025-04-01','period_end':'2026-03-31','value_inr_crore':'0',
            'public_available_at':None,'point_in_time_ready':False}
        key=s.observe('financial','pilot:BSE',concept,f,links=[(original,'original')],quality=[])
        old=dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone())
        claim={'record_type':'financial_scope_claim','observation_key':key,'source_sha256':source['sha256'],
            'metric':concept,'value_inr_crore':'0','stored_period_kind':'annual','stored_period_start':'2025-04-01',
            'period_end':'2026-03-31','source_context_id':'I','source_url':source['url'],
            'reviewed_source_period_kind':'instant','public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:BSE','natural_key':'scope:'+key,'payload':claim,
                        'target':{'observation':old,'original_sources':[original]},'quality':[]})
    s.db.commit();s.observed_at=utc(FIRST)
    expected={'source':source,'records':records,'inputs':[source]}
    monkeypatch.setattr(scope,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':scope.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch))
    return s,batch,path,expected


def test_admission_preserves_facts_cutoffs_and_readiness(tmp_path,monkeypatch):
    from dvmg_readiness_matrix import matrix
    s,batch,path,_=fixture(tmp_path,monkeypatch);old=s.query(PAST,kind='financial')
    result=scope.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==old and len(s.query(LATER,kind='event'))==3
    assert scope.scope_view(s,PAST)['supported_scope_count']==0
    assert scope.scope_view(s,FIRST)['supported_scope_count']==3
    assert scope.scope_view(s,LATER,mode='original-vintage')['rows']==[]
    assert matrix(s,PAST)['summary']['balance_scope_reviews_pending']==3
    assert matrix(s,FIRST)['summary']['balance_scope_reviews_pending']==0
    s.observed_at=utc(LATER)
    assert scope.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');assert scope.scope_view(s,LATER)['supported_scope_count']==3
    s.close()


def test_missing_evidence_and_ambiguous_claims_withhold_support(tmp_path,monkeypatch):
    s,batch,path,_=fixture(tmp_path,monkeypatch);scope.import_batch(s,batch,path)
    original=s.evidence_at
    monkeypatch.setattr(s,'evidence_at',lambda k,t:[e for e in original(k,t) if e['role']!='curation'])
    assert scope.scope_view(s,LATER)['supported_scope_count']==0
    monkeypatch.setattr(s,'evidence_at',original)
    event=s.query(LATER,kind='event')[0];links=[(e['source_key'],e['role']) for e in original(event['observation_key'],LATER)]
    s.observe('event','pilot:BSE','second-claim',json.loads(event['payload_json']),links=links,quality=[]);s.db.commit()
    assert scope.scope_view(s,LATER)['supported_scope_count']==2
    s.close()


def test_late_failure_and_future_review_do_not_mutate_store(tmp_path,monkeypatch):
    s,batch,path,expected=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Future'):scope.import_batch(s,future,path)
    expected['records'][-1]['payload']['point_in_time_ready']=True
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='certify'):scope.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
