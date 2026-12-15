"""Fail-closed annual-window and context-selection regressions (synthetic inputs)."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_exchange_sample import inline_facts
from audit_dvmg_tcs_window import compare_period, window_periods


def response():
    return {'data':{'isin':'INE467B01029','nse_symbol':'TCS','currency':'INR','period_type':'annual',
        'statement_type':'consolidated','statement_scope':{'served':'consolidated'},
        'periods':[{'period_start':f'{y-1}-04-01','period_end':f'{y}-03-31',
            'balance_sheet_as_of':f'{y}-03-31','months':12,'flow_basis':'annual',
            'statement_type':'consolidated','basis_fallback':False,
            'filed_at':f'{y}-04-12T18:00:00+05:30'} for y in (2024,2025,2026)]}}


@pytest.mark.parametrize('field,value',[
    ('period_start','2024-01-01'),('months',3),('flow_basis','quarterly'),
    ('statement_type','standalone'),('basis_fallback',True),('balance_sheet_as_of','2025-03-31'),
    ('filed_at','2024-04-12T18:00:00')])
def test_incorrect_scope_or_naive_clock_fails(field,value):
    r=response();r['data']['periods'][0][field]=value
    with pytest.raises(ValueError):window_periods(r)


def test_exact_window_duplicates_clipping_and_pagination():
    r=response();assert len(window_periods(r))==3
    # Plan clipping is retained, without treating it as evidence of a missing row.
    r['meta']={'history':{'clipped_by_plan':True}}
    assert len(window_periods(r))==3
    for bad in ('has_more','next_cursor','truncated'):
        candidate=deepcopy(r);candidate['data'][bad]=True
        with pytest.raises(ValueError,match='Incomplete'):window_periods(candidate)
    r['data']['periods'][0]=r['data']['periods'][1]
    with pytest.raises(ValueError,match='duplicate'):window_periods(r)


def test_period_comparison_does_not_borrow_another_year_quarter_or_entity():
    ns='http://www.xbrl.org/2003/instance'
    ctx=ET.fromstring(f'''<context xmlns="{ns}"><entity><identifier>532540</identifier></entity>
      <period><startDate>2023-04-01</startDate><endDate>2024-03-31</endDate></period></context>''')
    unit=ET.fromstring(f'<unit xmlns="{ns}"><measure>\u007bhttp://www.xbrl.org/2003/iso4217\u007dINR</measure></unit>')
    fact={'concept':'RevenueFromOperations','context':ctx,'context_id':'annual',
          'unit':unit,'value':Decimal('0')}
    p={'period_start':'2023-04-01','period_end':'2024-03-31','income':{'revenue_from_operations':0}}
    assert compare_period([fact],p)[0]['status']=='exact_match'
    # Genuine zero is retained; an unreported comparative remains unavailable.
    later={**p,'period_start':'2024-04-01','period_end':'2025-03-31'}
    assert compare_period([fact],later)[0]['status']=='unavailable'
    ctx.find(f'{{{ns}}}period/{{{ns}}}startDate').text='2024-01-01'
    assert compare_period([fact],p)[0]['status']=='unavailable'
    ctx.find(f'{{{ns}}}period/{{{ns}}}startDate').text='2023-04-01'
    ctx.find(f'{{{ns}}}entity/{{{ns}}}identifier').text='other'
    assert compare_period([fact],p)[0]['status']=='unavailable'


def test_older_inline_namespace_requires_explicit_supported_version():
    raw=b'''<html xmlns:in-capmkt="http://www.sebi.gov.in/xbrl/2025-01-31/in-capmkt"
      xmlns:ixt3="http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"></html>'''
    with pytest.raises(ValueError,match='concept namespace'):inline_facts(raw)
    assert inline_facts(raw,concept_namespace='http://www.sebi.gov.in/xbrl/2025-01-31/in-capmkt')==[]
    with pytest.raises(ValueError,match='concept namespace'):
        inline_facts(raw,concept_namespace='http://example.org/unknown')
