"""Synthetic fixtures for the restricted exchange-source comparator."""
from decimal import Decimal
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_exchange_sample import inline_number, inline_facts, comparisons


def document(value='2,88,837.92',extra=''):
    return f'''<html xmlns:xbrli="http://www.xbrl.org/2003/instance"
      xmlns:in-capmkt="http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt"
      xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
      xmlns:ixt3="http://www.xbrl.org/inlineXBRL/transformation/2020-02-12">
      <xbrli:context id="annual"><xbrli:entity><xbrli:identifier scheme="fixture">123</xbrli:identifier></xbrli:entity>
      <xbrli:period><xbrli:startDate>2025-04-01</xbrli:startDate><xbrli:endDate>2026-03-31</xbrli:endDate></xbrli:period></xbrli:context>
      <xbrli:unit id="money"><xbrli:measure>iso4217:INR</xbrli:measure></xbrli:unit>
      <ix:nonFraction name="in-capmkt:RevenueFromOperations" contextRef="annual" unitRef="money" scale="6" format="ixt3:numdotdecimalin">{value}</ix:nonFraction>
      {extra}</html>'''.encode()


def test_indian_grouping_scale_sign_and_literal_zero():
    assert inline_number('2,88,837.92',{'format':'ixt3:numdotdecimalin','scale':'6'})==Decimal('288837920000')
    assert inline_number('34,548.00',{'format':'ixt3:numdotdecimalin','scale':'7','sign':'-'})==Decimal('-345480000000')
    assert inline_number('0.00',{'scale':'5'})==0


@pytest.mark.parametrize('text,attrs',[
    ('1,2,3',{'format':'ixt3:numdotdecimalin'}),('NaN',{}),('-10',{'sign':'-'}),
    ('10',{'format':'unknown'}),('10',{'scale':'99'}),('10',{'xsi:nil':'true'}),
    ('10',{'continuedat':'other'}),('1,000',{})])
def test_unsupported_numeric_spellings_and_transforms_fail_closed(text,attrs):
    with pytest.raises(ValueError):inline_number(text,attrs)


def test_context_and_currency_selection_never_borrows_a_quarter_or_fills_missing():
    facts=inline_facts(document());period={'income':{'revenue_from_operations':288837920000}}
    result=comparisons(facts,period,'123')
    assert result[0]['status']=='exact_match'
    assert all(r['status']=='unavailable' for r in result[1:])
    quarter=inline_facts(document().replace(b'2025-04-01',b'2026-01-01'))
    assert comparisons(quarter,period,'123')[0]['status']=='unavailable'
    wrong=inline_facts(document().replace(b'iso4217:INR',b'iso4217:USD'))
    with pytest.raises(ValueError,match='unit'):comparisons(wrong,period,'123')


def test_duplicate_audited_facts_and_namespace_rebinding_are_rejected():
    raw=document();fact=raw[raw.index(b'<ix:nonFraction'):raw.index(b'</ix:nonFraction>')+len(b'</ix:nonFraction>')]
    with pytest.raises(ValueError,match='Duplicate audited'):inline_facts(document(extra=fact.decode()))
    with pytest.raises(ValueError,match='Namespace rebinding'):
        inline_facts(document(extra='<div xmlns:iso4217="wrong"></div>'))
    with pytest.raises(ValueError,match='transform namespace'):
        inline_facts(document().replace(b'transformation/2020-02-12',b'transformation/unknown'))
