"""Synthetic IDEA inline contexts, negative equity and issuer-isolated scope views."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_idea_scope as idea
import dvmg_bse_scope as shared
from dvmg_store import EvidenceStore,utc
from test_dvmg_second_issuer_window import document as base_document

OLD='2026-12-10T00:00:00Z';FIRST='2026-12-11T20:00:00Z';PAST='2026-12-11T19:59:59Z';LATER='2026-12-12T00:00:00Z'


def document():
    raw=base_document().replace(b'542652',b'532822').replace(b'POLYCAB',b'IDEA').replace(b'INE455K01017',b'INE669E01016')
    raw=raw.replace(b'scheme="fixture"',b'scheme="http://www.bseindia.com/in-capmkt/ScripCode"')
    raw=raw.replace(b'<xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate>',
                    b'<xbrli:instant>2026-03-31</xbrli:instant>')
    prior=b'<ix:nonFraction name="in-capmkt:RevenueFromOperations" contextRef="annual" unitRef="INR">0</ix:nonFraction>'
    facts=''.join(f'<ix:nonFraction name="in-capmkt:{c}" contextRef="annual" unitRef="INR" scale="7"'+
        (' sign="-"' if c=='EquityAttributableToOwnersOfParent' else '')+f'>{v}</ix:nonFraction>'
        for c,v in [('Assets','10'),('Liabilities','12'),('EquityAttributableToOwnersOfParent','2')])
    return raw.replace(prior,facts.encode())


def test_negative_equity_and_semantic_instant_not_context_id():
    f=idea.source_facts(document())
    assert f['EquityAttributableToOwnersOfParent']['value_inr_crore']=='-2'
    assert all(r['source_context_id']=='annual' and r['reviewed_source_period_kind']=='instant' for r in f.values())
    assert f['Assets']['value_inr_crore']=='10'


@pytest.mark.parametrize('old,new',[(b'iso4217:INR',b'iso4217:USD'),
    (b'<xbrli:instant>2026-03-31</xbrli:instant>',b'<xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate>'),
    (b'2026-03-31',b'2025-03-31'),(b'532822',b'532540'),(b'INE669E01016',b'INE000A01011'),
    (b'>Consolidated<',b'>Standalone<'),(b'http://www.bseindia.com/in-capmkt/ScripCode',b'http://www.bseindia.com/in-capmkt/Symbol')])
def test_wrong_unit_duration_date_identity_basis_and_scheme_fail(old,new):
    with pytest.raises(ValueError):idea.source_facts(document().replace(old,new))


def fixture(tmp_path,monkeypatch,*,module=idea,symbol='IDEA',raw=None,basis='consolidated',model='non_financial'):
    monkeypatch.setattr(module,'ROOT',tmp_path)
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=OLD)
    raw=document() if raw is None else raw;p=tmp_path/'source.html';p.write_bytes(raw)
    source={'local_path':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'url':'https://example.invalid/idea.html','retrieved_at':OLD}
    original=s.source('original',source,artifact_sha=s.artifact(p.name));records=[]
    for concept,fact in module.source_facts(raw).items():
        f={'metric':concept,'metric_definition':concept,'statement_basis':basis,'accounting_model':model,
            'accounting_regime':'fixture','period_start':'2025-04-01','period_end':'2026-03-31','period_kind':'annual',
            'source_concept':concept,'value_inr_crore':fact['value_inr_crore'],'public_available_at':None,'point_in_time_ready':False}
        key=s.observe('financial','pilot:'+symbol,concept,f,links=[(original,'original')],quality=[])
        old=dict(s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone())
        claim={'record_type':'financial_scope_claim','observation_key':key,'source_sha256':source['sha256'],
            'metric':concept,'value_inr_crore':f['value_inr_crore'],'stored_period_kind':'annual',
            'stored_period_start':'2025-04-01','period_end':'2026-03-31','source_context_id':'annual',
            'source_url':source['url'],'public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:'+symbol,'natural_key':'scope:'+key,'payload':claim,
            'target':{'observation':old,'original_sources':[original]},'quality':[]})
    s.db.commit();s.observed_at=utc(FIRST)
    expected={'source':source,'records':records,'inputs':[source]}
    monkeypatch.setattr(module,'reconstruct',lambda:deepcopy(expected))
    batch={'schema_version':1,'scope':module.SCOPE,'reviewed_at':FIRST,**deepcopy(expected)}
    path=tmp_path/'batch.json';path.write_text(json.dumps(batch))
    return s,batch,path,expected


def test_admission_preserves_negative_values_and_does_not_leak_to_bse(tmp_path,monkeypatch):
    from dvmg_readiness_matrix import matrix
    s,batch,path,_=fixture(tmp_path,monkeypatch);old=s.query(PAST,kind='financial')
    result=idea.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==old
    assert not idea.scope_view(s,PAST)['rows']
    view=idea.scope_view(s,FIRST);assert view['supported_scope_count']==3
    assert any(r['value_inr_crore']=='-2' for r in view['rows'])
    assert shared.scope_view(s,LATER)['supported_scope_count']==0
    assert not idea.scope_view(s,LATER,mode='original-vintage')['rows']
    assert matrix(s,FIRST)['summary']['balance_scope_reviews_pending']==0
    s.observed_at=utc(LATER)
    assert idea.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');assert idea.scope_view(s,LATER)['supported_scope_count']==3
    s.close()


def test_future_review_and_late_failure_rollback(tmp_path,monkeypatch):
    s,batch,path,expected=fixture(tmp_path,monkeypatch);before=s.snapshot()['logical_sha256']
    future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Future'):idea.import_batch(s,future,path)
    expected['records'][-1]['payload']['point_in_time_ready']=True
    batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='certify'):idea.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
