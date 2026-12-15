"""Synthetic fixtures; production evidence is never fabricated."""
import copy
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_filing_sample import envelope, validate_period, InlineIdentity, unique_text, compare_bse


def response():
    return {'status':'success','stale':False,'data':{'isin':'FIXTURE','statement_type':'consolidated',
        'statement_scope':{'served':'consolidated'},'currency':'INR','truncated':False,
        'periods':[{'statement_type':'consolidated','basis_fallback':False,'period_start':'2025-04-01',
                    'period_end':'2026-03-31','months':12,'flow_basis':'annual'}]}}


def test_unavailable_envelopes_do_not_parse_error_text_as_financial_data():
    assert envelope({'isError':True,'content':[{'type':'text','text':'Connection failed'}]})==(None,'tool_unavailable')
    d=response();d['stale']=True
    assert envelope({'content':[{'type':'text','text':json.dumps(d)}]})==(None,'provider_unavailable_or_stale')


def test_exact_identity_basis_window_and_pagination_are_required():
    d=response();assert validate_period(d,'FIXTURE','consolidated')['months']==12
    for mutate in [lambda d:d['data'].update(isin='OTHER'),
        lambda d:d['data']['periods'][0].update(basis_fallback=True),
        lambda d:d['data']['periods'][0].update(period_start='2026-01-01',months=3),
        lambda d:d['data'].update(has_more=True)]:
        bad=copy.deepcopy(d);mutate(bad)
        with pytest.raises(ValueError):validate_period(bad,'FIXTURE','consolidated')
    d['data']['periods']=[]
    assert validate_period(d,'FIXTURE','consolidated') is None


def test_inline_identity_text_is_not_a_general_numeric_parser():
    p=InlineIdentity();p.feed('<ix:nonNumeric name="fixture:ISIN">SYNTHETIC</ix:nonNumeric><ix:nonFraction name="fixture:Amount" scale="7">10</ix:nonFraction>')
    assert unique_text(p.facts,'ISIN')=='SYNTHETIC'
    with pytest.raises(ValueError):unique_text(p.facts,'Amount')
    with pytest.raises(ValueError):unique_text(p.facts+[('ISIN','OTHER')],'ISIN')


def primary_fixture():
    mappings=[('RevenueFromOperations','income','revenue_from_operations',False),
        ('ProfitLossForPeriod','income','net_income',False),
        ('ProfitOrLossAttributableToOwnersOfParent','income','net_income_owners',False),
        ('Assets','balance_sheet','total_assets',True),('Liabilities','balance_sheet','total_liabilities',True),
        ('EquityAttributableToOwnersOfParent','balance_sheet','stockholders_equity',True),
        ('CashFlowsFromUsedInOperatingActivities','cash_flow','operating_cash_flow',False)]
    facts=[];period={}
    for n,(concept,block,key,instant) in enumerate(mappings,1):
        period.setdefault(block,{})[key]=n
        dates=[['{x}instant',{},'2026-03-31',[]]] if instant else [
            ['{x}startDate',{},'2025-04-01',[]],['{x}endDate',{},'2026-03-31',[]]]
        facts.append({'state':'numeric','value':str(n),'context_id':'fixture',
            'aspects':{'concept':'{fixture}'+concept,'context':['{x}context',{},None,[
                ['{x}entity',{},None,[['{x}identifier',{},'BSE',[]]]],['{x}period',{},None,dates]]],
                'unit':['{x}unit',{},None,[['{x}measure',{},'{http://www.xbrl.org/2003/iso4217}INR',[]]]]}})
    return facts,period


def test_primary_comparison_requires_annual_context_and_currency_and_exposes_difference():
    facts,period=primary_fixture()
    assert all(x['matches_exactly'] for x in compare_bse(facts,period))
    period['income']['net_income_owners']=99
    results=compare_bse(facts,period)
    assert sum(not x['matches_exactly'] for x in results)==1
    bad=copy.deepcopy(facts);bad[0]['aspects']['context'][3][1][3][0][2]='2026-01-01'
    with pytest.raises(ValueError,match='context'):compare_bse(bad,period)
    bad=copy.deepcopy(facts);bad[0]['aspects']['unit'][3][0][2]='shares'
    with pytest.raises(ValueError,match='unit'):compare_bse(bad,period)
