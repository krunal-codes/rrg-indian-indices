"""Legacy PDF metadata keeps parent/group profit and equity/NCI distinct."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_polycab_metadata import parse_pages


def pages():
    return {4:'Polycab India Limited Consolidated Annual Financial Results Indian Accounting Standards',
      8:'''Polycab India Limited CONSOLIDATED FINANCIAL RESULTS million Year ended
31 Mar 26 31 Dec 25 31 Mar 25 31 Mar 26 31 Mar 25
(a) Revenue from operations 10.00 20.00 30.00 100.00 80.00
Profit for the period (5-6) 1.00 2.00 3.00 10.00 8.00
Profit for the period attributable to:
Equity shareholders of parent company 0.90 1.80 2.70 9.00 7.00
Non controlling interests 0.10 0.20 0.30 1.00 1.00
Other comprehensive income''',
      9:'Wires and Cables',10:'''CONSOLIDATED STATEMENT million 31 Mar 26 31 Mar 25
Total Assets 200.00 180.00
100.00 90.00
Non-controlling interests 5.00 4.00
105.00 94.00
Total Non-Current liabilities 10.00 11.00
3.00 2.00
85.00 75.00
200.00 180.00''',
      11:'''CONSOLIDATED STATEMENT million 31 Mar 26 31 Mar 25
Net cash generated from operating activities (A) 12.00 11.00''',
      12:'Indian Accounting Standards Ind AS 103'}


def test_selected_annual_columns_do_not_alias_parent_group_or_equity_nci():
    values=parse_pages(pages())
    assert len(values)==8
    assert values['revenue_from_operations']=='10.00'
    assert values['profit_attributable_to_parent']=='0.90'
    assert values['profit_after_tax_including_nci']=='1.00'
    assert values['total_equity_including_nci']=='10.50'
    assert values['current_liabilities']=='8.50'


@pytest.mark.parametrize('mutation',['unit','date','audit_basis','owner_alias','equity_nci','extra_unlabeled_row'])
def test_scope_or_layout_diagnostics_refuse_ambiguous_totals(mutation):
    data=pages()
    if mutation=='unit':data[8]=data[8].replace('million','crore')
    if mutation=='date':data[8]=data[8].replace('31 Mar 26 31 Dec 25','31 Dec 25 31 Mar 26')
    if mutation=='audit_basis':data[4]=data[4].replace('Consolidated','Standalone')
    if mutation=='owner_alias':data[8]=data[8].replace('2.70 9.00','2.70 10.00')
    if mutation=='equity_nci':data[10]=data[10].replace('105.00 94.00','100.00 94.00')
    if mutation=='extra_unlabeled_row':data[10]+='\n1.00 2.00'
    with pytest.raises(ValueError):parse_pages(data)
