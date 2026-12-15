"""Synthetic PDF cells verify period columns, native whitespace and auditor scope."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_suzlon_metadata import row_value,check_auditor


def test_annual_column_four_and_consolidated_cash_column_three():
    assert row_value('a) Revenue from operations     5.00     4.00     3.00     16,679.11     10.00',r'a\) Revenue from operations',5,3)=='16679.11'
    assert row_value('Net operating cash     1,291.01     915.51     1 202.06     1,091.96','Net operating cash',4,2)=='1202.06'


def test_quarter_column_excludes_half_year():
    assert row_value('Profit     394.15     305.22     1,279.44     699.37     1,603.76     3,163.39','Profit',6,0)=='394.15'


@pytest.mark.parametrize('text',['Profit     1.00     2.00','Profit     1.00     2.00\nProfit     1.00     2.00','Profit     abc     2.00     3.00'])
def test_missing_ambiguous_or_malformed_columns_refused(text):
    with pytest.raises(ValueError):row_value(text,'Profit',3,0)


def review():return 'Suzlon Energy Indian Accounting Standard 34 Ind AS 34 Consolidated Unaudited Quarterly Financial Results quarter ended 30 September 2026 1 April2026 to 30 September2026'


def test_explicit_consolidated_interim_framework():check_auditor(review(),'q2')


@pytest.mark.parametrize('wrong',[('Consolidated','Standalone'),('30 September 2026','30 June 2026'),('Indian Accounting Standard 34','NBFC taxonomy')])
def test_wrong_auditor_scope_period_or_standard_refused(wrong):
    with pytest.raises(ValueError):check_auditor(review().replace(*wrong),'q2')
