"""Synthetic statement diagnostics distinguish tax, equity, debt and cash scopes."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_apar_definitions import diagnostics,pair


def pages():
    rows=[('TOTAL ASSETS','10.00'),('Total non current assets','2.00'),('Total current assets','8.00'),
        ('Total Equity','4.00'),('(a) Equity share capital 21','1.00'),('(b) Other equity 22','3.00'),
        ('Total liabilities','6.00'),('Total non-current liabilities','2.00'),('Total current liabilities','4.00'),
        ('Revenue from operations 32','10.00'),('Other income 33','2.00'),('Total Income','12.00'),
        ('Profit before tax','5.00'),('Total tax expenses','1.00'),('Profit for the year','4.00'),('Total other comprehensive income/(loss)','1.00')]
    balance='\n'.join(label+' '+v+' '+v for label,v in rows)+'\nTotal comprehensive income/(loss) for the year 5.01 5.00'
    cashrows=[('Profit before share of profit/(loss) of an associates','5.00'),('Depreciation/amortisation on expense','1.00'),
        ('Losses/(Gains) on account of property, plant and equipment','0.50'),('Interest expenses','0.50'),
        ('Interest incomes on surplus funds','(0.10)'),('Provision for doubtful debts/advances (net)','0.20'),
        ('Unrealised exchange loss/(gain)','0.10'),('Equity settled share based payment expense','0.20'),
        ('Profit on sale of investments','(0.20)'),('(Increase)/decrease in trade and other receivables','(1.00)'),
        ('(Increase)/decrease in inventories','(1.00)'),('Increase/(decrease) in trade and other payables','0.30'),('Tax paid','(1.00)'),
        ('Net cash generated from/(used in) operating activities','4.50')]
    cash='\n'.join(label+' '+v+' '+v for label,v in cashrows)+'\nCash flow from investing activities\nInterest received on investment\nCash flow from financing activities\nInterest paid'
    return {185:balance,186:cash}


def test_source_diagnostics_preserve_printed_difference():
    d=diagnostics(pages())
    assert d['assets_equal_equity_plus_liabilities']['matches']
    assert d['net_operating_cash_after_working_capital_and_tax']['current_inr_crore']=='4.50'
    assert d['printed_profit_plus_oci_difference']['current_inr_crore']=='0.01'
    assert not d['printed_profit_plus_oci_difference']['financial_correction_allowed']


@pytest.mark.parametrize('problem',['liabilities','tax','cash','interest_scope','oci_difference','ambiguous'])
def test_changed_endpoints_or_layout_refused(problem):
    p=pages()
    if problem=='liabilities':p[185]=p[185].replace('Total liabilities 6.00','Total liabilities 5.00')
    elif problem=='tax':p[185]=p[185].replace('Total tax expenses 1.00','Total tax expenses 2.00')
    elif problem=='cash':p[186]=p[186].replace('Tax paid (1.00)','Tax paid (0.00)')
    elif problem=='interest_scope':p[186]=p[186].replace('Cash flow from financing activities','Other classification')
    elif problem=='oci_difference':p[185]=p[185].replace('5.01 5.00','5.02 5.00')
    else:p[185]+='\nTOTAL ASSETS 10.00 10.00'
    with pytest.raises(ValueError):diagnostics(p)
