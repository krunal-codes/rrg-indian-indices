"""Synthetic fixtures prevent identity and context leakage between issuers."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_tcs_window import window_periods,primary_facts,compare_period
from test_dvmg_tcs_window import response


def test_second_issuer_window_requires_its_own_explicit_identity():
    r=response();r['data'].update(isin='INE455K01017',nse_symbol='POLYCAB')
    assert len(window_periods(r,symbol='POLYCAB',isin='INE455K01017'))==3
    with pytest.raises(ValueError,match='issuer'):window_periods(r)
    r['data']['periods'][0]['basis_fallback']=True
    with pytest.raises(ValueError,match='fallback'):window_periods(r,symbol='POLYCAB',isin='INE455K01017')


def document():
    return b'''<html xmlns:in-capmkt="http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt"
      xmlns:ixt3="http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"
      xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:iso4217="http://www.xbrl.org/2003/iso4217">
      <xbrli:context id="annual"><xbrli:entity><xbrli:identifier scheme="fixture">542652</xbrli:identifier></xbrli:entity>
      <xbrli:period><xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate></xbrli:period></xbrli:context>
      <xbrli:unit id="INR"><xbrli:measure>iso4217:INR</xbrli:measure></xbrli:unit>
      <ix:nonNumeric name="in-capmkt:ISIN">INE455K01017</ix:nonNumeric>
      <ix:nonNumeric name="in-capmkt:Symbol">POLYCAB</ix:nonNumeric>
      <ix:nonNumeric name="in-capmkt:ScripCode">542652</ix:nonNumeric>
      <ix:nonNumeric name="in-capmkt:NatureOfReportStandaloneConsolidated">Consolidated</ix:nonNumeric>
      <ix:nonFraction name="in-capmkt:RevenueFromOperations" contextRef="annual" unitRef="INR">0</ix:nonFraction></html>'''


def test_primary_identity_and_numeric_context_cannot_borrow_tcs_defaults():
    raw=document();facts=primary_facts(raw,'2026',symbol='POLYCAB',isin='INE455K01017',scrip_code='542652')
    with pytest.raises(ValueError,match='identity'):primary_facts(raw,'2026')
    with pytest.raises(ValueError,match='identity'):
        primary_facts(raw,'2026',symbol='POLYCAB',isin='INE455K01017',scrip_code='532540')
    period={'period_start':'2025-04-01','period_end':'2026-03-31','income':{'revenue_from_operations':0}}
    assert compare_period(facts,period,scrip_code='542652')[0]['status']=='exact_match'
    assert compare_period(facts,period)[0]['status']=='unavailable'
