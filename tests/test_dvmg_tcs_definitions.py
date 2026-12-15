"""Synthetic fixtures: line-item scope, ambiguous rows and signed CFO layouts."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_tcs_definitions import pair,diagnostics


def pdf():
    return '''Cash flows generated from operations 100 90
        Taxes paid (net of refunds) (20) (10)
        Net cash flows generated from operating activities 80 80'''


def bse(interest_sign='-',tax='20',duplicate=False):
    fields=[('CashFlowsFromUsedInOperations','110',None),
        ('InterestReceivedClassifiedAsOperatingActivities','7',interest_sign),
        ('DividendsReceivedClassifiedAsOperatingActivities','3','-'),
        ('IncomeTaxesPaidRefundClassifiedAsOperatingActivities',tax,None)]
    facts=[]
    for name,value,sign in fields:
        attrs=f" sign='{sign}'" if sign else ''
        facts.append(f"<ix:nonFraction name='in-capmkt:{name}' contextRef='annual' unitRef='INR' scale='7'{attrs}>{value}</ix:nonFraction>")
    if duplicate:facts.append(facts[0])
    # A nearby wrong-quarter fact is excluded, even if its value looks plausible.
    facts.append("<ix:nonFraction name='in-capmkt:CashFlowsFromUsedInOperations' contextRef='quarter' unitRef='INR' scale='7'>999</ix:nonFraction>")
    return ''.join(facts).encode()


def test_pdf_row_matching_preserves_columns_and_refuses_ambiguity():
    assert pair('TOTAL ASSETS 1,234 900',r'TOTAL ASSETS\s+([\d,]+)\s+([\d,]+)')==['1234','900']
    for text in ('No matching row','TOTAL ASSETS 1,234 900 TOTAL ASSETS 1,234 900'):
        with pytest.raises(ValueError,match='ambiguous'):pair(text,r'TOTAL ASSETS\s+([\d,]+)\s+([\d,]+)')


def test_net_endpoint_matches_despite_different_operating_subtotals():
    result=diagnostics(pdf(),bse(),'annual')
    assert result['layout_bridge_matches']
    assert result['pdf_cash_generated_subtotal_inr_crore']=='100'
    assert result['bse_reported_signed_values_inr_crore']['CashFlowsFromUsedInOperations']=='110'
    assert result['shared_net_operating_cash_flow_inr_crore']=='80'
    assert result['production_financial_observations_added']==0


@pytest.mark.parametrize('kwargs',[{'interest_sign':None},{'tax':'21'},{'duplicate':True}])
def test_wrong_sign_tax_or_ambiguous_context_cannot_validate_layout(kwargs):
    with pytest.raises(ValueError):diagnostics(pdf(),bse(**kwargs),'annual')
