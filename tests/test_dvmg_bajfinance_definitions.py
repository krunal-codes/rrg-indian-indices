"""Synthetic NBFC statements distinguish income, attribution, liabilities and cash."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_bajfinance_definitions import parse_pages


def fixture():
    def lines(items):return '\n'.join(f'{name}  {a}  {b}' for name,a,b in items)
    def same(items):return [(name,value,value) for name,value in items]
    bshead='Consolidated Balance Sheet\n(C in crore)\nAs at 31 March\n2026  2025\n'
    plhead='Consolidated Statement\n(C in crore)\nFor the year ended 31 March\n2026  2025\n'
    bs=bshead+'Financial assets\n'+lines(same([('asset '+str(i),'1.00') for i in range(7)]))+ '\n7.00  7.00\nNon-financial assets\n'+lines(same([('asset '+str(i),'1.00') for i in range(8)]))+'\n8.00  8.00\nTotal assets  15.00  15.00\nFinancial liabilities\n'+lines(same([('liability '+str(i),'0.50') for i in range(10)]))+'\n5.00  5.00'
    eq=bshead+'Non-financial liabilities\n'+lines(same([('liability '+str(i),'0.50') for i in range(3)]))+'\n1.50  1.50\nEquity\n'+lines(same([('Equity share capital','1.00'),('Other equity','5.50'),('Equity attributable to owners of the Company','6.50'),('Non-controlling interest','2.00'),('Total Equity','8.50'),('Total liabilities and equity','15.00')]))
    pl=plhead+lines(same([('Interest income','10.00'),('Fees and commission income','1.00'),('Net gain on fair value changes','1.00'),('Sale of services','1.00'),('Income on derecognised (assigned) loans','1.00'),('Other operating income','1.00'),('Total revenue from operations','15.00'),('Other income','1.00'),('Total income','16.00'),('Total expenses','8.00'),('Share of profit/(loss) from associates','1.00'),('Profit before exceptional items and tax','9.00')]))+'\n'+lines([('Exceptional items','(1.00)','-'),('Profit before tax','8.00','9.00')])+'\n'+lines(same([('Current year','3.00'),('Earlier years','(0.50)'),('Deferred tax (credit)/charge','(0.50)'),('Total tax expense','2.00')]))+'\n'+lines([('Profit after tax','6.00','7.00'),('Total other comprehensive income for the year (net of tax)','1.00','1.00'),('Total comprehensive income','7.00','8.00')])
    attr=plhead+'Profit after tax attributable to\n'+lines([("Owner's of the Company",'5.00','6.00'),('Non-controlling interest','1.00','1.00')])+'\nOther comprehensive income attributable to\n'+lines(same([("Owner's of the Company",'1.00'),('Non-controlling interest','0.00')]))+'\nTotal comprehensive income attributable to\n'+lines([("Owner's of the Company",'6.00','7.00'),('Non-controlling interest','1.00','1.00')])
    adjustments=[('Interest income','(10.00)'),('Depreciation and amortisation expenses','1.00'),('Impairment','1.00'),('Disposal','1.00'),('Finance costs','1.00'),('Share based payment','1.00'),('Fair value','(1.00)'),('Service','(1.00)'),('Derecognition','(1.00)'),('Dividend','(1.00)'),('Associates','(1.00)')]
    cash=plhead+'(I) Operating activities\n'+lines([('Profit before tax','8.00','9.00')])+'\n'+lines(same(adjustments))+'\n(2.00)  (1.00)\n'+lines(same([('Cash inflow from interest on loans','4.00'),('Cash inflow from interest on investments','1.00'),('Cash inflow from servicing of assigned loans','1.00'),('Cash outflow towards finance cost','(2.00)')]))+'\n'+lines([('Cash generated from operation before working capital changes','2.00','3.00')])+'\nWorking capital changes:\n'+lines(same([('working capital '+str(i),'(1.00)') for i in range(12)]))+'\n(12.00)  (12.00)\nIncome tax paid (net of refunds)  (1.00)  (1.00)\nNet cash used in operating activities (I)  (11.00)  (10.00)\n(II) Investing activities'
    return {13:bs,14:eq,15:pl,16:attr,19:cash}


def test_all_nbfc_endpoints_and_signed_cash():
    values,checks=parse_pages(fixture())
    assert len(values)==16
    assert values['profit_after_tax']=='6.00' and values['profit_attributable_to_parent']=='5.00'
    assert values['total_equity']=='8.50' and values['financial_liabilities']=='5.00'
    assert values['exceptional_items_signed']=='-1.00' and values['cash_flow_from_operations']=='-11.00'
    assert not checks['exceptional_item']['comparative_financial_zero_inferred']


@pytest.mark.parametrize('problem',['unit','standalone','year_order','liability','nci','exception_sign','tax','cash_sign','subtotal_layout'])
def test_wrong_scope_endpoints_signs_and_layout_refused(problem):
    p=fixture()
    if problem=='unit':p[15]=p[15].replace('in crore','in million')
    elif problem=='standalone':p[13]=p[13].replace('Consolidated','Standalone')
    elif problem=='year_order':p[16]=p[16].replace('2026  2025','2025  2026')
    elif problem=='liability':p[13]=p[13].replace('5.00  5.00','4.00  5.00')
    elif problem=='nci':p[16]=p[16].replace('Non-controlling interest  1.00  1.00','Non-controlling interest  2.00  1.00',1)
    elif problem=='exception_sign':p[15]=p[15].replace('Exceptional items  (1.00)','Exceptional items  1.00')
    elif problem=='tax':p[15]=p[15].replace('Earlier years  (0.50)','Earlier years  0.50')
    elif problem=='cash_sign':p[19]=p[19].replace('(I)  (11.00)','(I)  11.00')
    else:p[13]+='\n5.00  5.00'
    with pytest.raises(ValueError):parse_pages(p)
