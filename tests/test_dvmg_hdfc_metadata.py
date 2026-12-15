"""Synthetic banking scope/regime and OCR-cell checks, separate from Ind AS."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_hdfc_metadata import parse_pages,REGIME


def pages():
    statement='''HDFC BANK LIMITED UNAUDITED CONSOLIDATED FINANCIAL RESULTS FOR THE QUARTER AND HALF YEAR in crore
Quarter ended Half year ended Year ended
30.09.2026 30.06.2026 30.09.2025 30.09.2026 30.09.2025 31.03.2026
1 Interest earned (a)+(b)+(c)+(d) 100.00 90.00 80.00 190.00 170.00 360.00
14 Net profit for the period before minority interest (12)-(13) 10.00 9.00 8.00 19.00 17.00 36.00
15 Less: Minority Interest 1.00 1.00 1.00 2.00 2.00 4.00
16 Net profit for the period (14)-(15) 9.00 8.00 7.00 17.00 15.00 32.00'''
    notes='''consolidated financial results of HDFC Bank Limited Accounting Standards Section 133 of the Companies Act, 2013 Banking Regulation Act, 1949 Reserve Bank of India Insurance Regulatory and Development Authority of India to the extent applicable for insurance entities'''
    return statement,notes


def test_banking_first_quarter_and_regime_are_separate():
    result=parse_pages(*pages())
    assert result=={'interest_earned':'100.00','profit_after_minority_interest':'9.00'}
    assert 'Ind AS' not in REGIME and 'RBI' in REGIME and 'IRDAI' in REGIME


def test_numeric_ocr_zero_is_normalized_only_in_cells():
    statement,notes=pages();statement=statement.replace('100.00','1OO.OO').replace('30.06.2026','3O.O6.2O26')
    assert parse_pages(statement,notes)['interest_earned']=='100.00'


@pytest.mark.parametrize('mutation',['basis','date','rbi','insurance','wrong_profit','column_count','duplicate'])
def test_wrong_banking_source_scope_or_framework_fails(mutation):
    statement,notes=pages()
    if mutation=='basis':statement=statement.replace('CONSOLIDATED','STANDALONE')
    if mutation=='date':statement=statement.replace('30.09.2026 30.06.2026','30.06.2026 30.09.2026')
    if mutation=='rbi':notes=notes.replace('Reserve Bank of India','other regulator')
    if mutation=='insurance':notes=notes.replace('Insurance Regulatory and Development Authority of India','other regulator')
    if mutation=='wrong_profit':statement=statement.replace('9.00 8.00 7.00 17.00','10.00 8.00 7.00 17.00')
    if mutation=='column_count':statement=statement.replace('190.00 ','')
    if mutation=='duplicate':statement+='\n1 Interest earned (a)+(b)+(c)+(d) 100.00 90.00 80.00 190.00 170.00 360.00'
    with pytest.raises(ValueError):parse_pages(statement,notes)
