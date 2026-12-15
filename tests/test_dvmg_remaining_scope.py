"""Synthetic profile, basis, XML scheme and per-issuer admission checks."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_remaining_scope import IssuerScope,ISSUERS
from dvmg_readiness_matrix import matrix
from dvmg_store import utc
from audit_dvmg_bse_scope import html_report
from test_dvmg_idea_scope import document as inline_document,fixture,FIRST,PAST,LATER
from test_dvmg_bse_scope import document as xml_document


def document(symbol):
    p=ISSUERS[symbol].profile
    if p['format']=='xml':
        raw=xml_document().replace(b'>BSE</xbrli:identifier>',b'>532955</xbrli:identifier>')
        raw=raw.replace(b'>BSE<',b'>RECLTD<').replace(b'INE118H01025',p['isin'].encode())
        raw=raw.replace(b'/in-capmkt/Symbol',b'/in-capmkt/ScripCode')
        return raw.replace(b'</xbrli:xbrl>',b'<in:ScripCode contextRef="I">532955</in:ScripCode></xbrli:xbrl>')
    return inline_document().replace(b'>IDEA<',('>'+symbol+'<').encode()).replace(b'532822',p['scrip'].encode()).replace(
        b'INE669E01016',p['isin'].encode()).replace(b'>Consolidated<',('>'+p['basis'].capitalize()+'<').encode())


@pytest.mark.parametrize('symbol',ISSUERS)
def test_exact_profile_and_basis(symbol):
    module=ISSUERS[symbol];facts=module.source_facts(document(symbol))
    assert len(facts)==3
    assert {f['source_entity_identifier'] for f in facts.values()}=={module.profile['scrip']}
    assert {f['reviewed_source_period_kind'] for f in facts.values()}=={'instant'}
    opposite=b'>Consolidated<' if module.profile['basis']=='standalone' else b'>Standalone<'
    raw=document(symbol).replace(('>'+module.profile['basis'].capitalize()+'<').encode(),opposite)
    with pytest.raises(ValueError):module.source_facts(raw)


@pytest.mark.parametrize('symbol',ISSUERS)
@pytest.mark.parametrize('mutation',['isin','currency','scheme','duration'])
def test_wrong_scope_and_identity_refused(symbol,mutation):
    module=ISSUERS[symbol];p=module.profile;raw=document(symbol)
    if mutation=='isin':raw=raw.replace(p['isin'].encode(),b'INE000A01011')
    if mutation=='currency':raw=raw.replace(b'iso4217:INR',b'iso4217:USD')
    if mutation=='scheme':raw=raw.replace(b'/in-capmkt/ScripCode',b'/in-capmkt/Symbol')
    if mutation=='duration':raw=raw.replace(b'<xbrli:instant>2026-03-31</xbrli:instant>',b'<xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate>')
    with pytest.raises(ValueError):module.source_facts(raw)


@pytest.mark.parametrize('symbol',ISSUERS)
def test_separate_admission_cutoff_and_replay(tmp_path,monkeypatch,symbol):
    module=IssuerScope(symbol);p=module.profile
    s,batch,path,_=fixture(tmp_path,monkeypatch,module=module,symbol=symbol,raw=document(symbol),basis=p['basis'],model=p['model'])
    old=s.query(PAST,kind='financial');before=matrix(s,PAST)['summary']['balance_scope_reviews_pending']
    result=module.import_batch(s,batch,path)
    assert s.query(LATER,kind='financial')==old
    assert not module.scope_view(s,PAST)['rows']
    view=module.scope_view(s,FIRST);assert view['supported_scope_count']==3
    assert view['accounting_model']==p['model'] and view['statement_basis']==p['basis']
    assert ('for this '+p['basis']+' filing') in html_report(view)
    assert not module.scope_view(s,LATER,mode='original-vintage')['rows']
    assert before-matrix(s,FIRST)['summary']['balance_scope_reviews_pending']==3
    other=ISSUERS['UNITDSPR' if symbol!='UNITDSPR' else 'LODHA']
    assert not other.scope_view(s,FIRST)['rows']
    s.observed_at=utc(LATER)
    assert module.import_batch(s,batch,path)['logical_sha256']==result['logical_sha256']
    path.write_text('{}');assert module.scope_view(s,LATER)['supported_scope_count']==3
    s.close()


def test_profile_future_claim_and_cross_issuer_atomicity(tmp_path,monkeypatch):
    module=IssuerScope('LODHA')
    s,batch,path,expected=fixture(tmp_path,monkeypatch,module=module,symbol='LODHA',raw=document('LODHA'))
    before=s.snapshot()['logical_sha256'];future=deepcopy(batch);future['reviewed_at']=LATER;path.write_text(json.dumps(future))
    with pytest.raises(ValueError,match='Future'):module.import_batch(s,future,path)
    expected['records'][-1]['entity_ref']='pilot:POWERINDIA';batch['records']=deepcopy(expected['records']);path.write_text(json.dumps(batch))
    with pytest.raises(ValueError,match='issuer'):module.import_batch(s,batch,path)
    assert s.snapshot()['logical_sha256']==before
    s.close()
