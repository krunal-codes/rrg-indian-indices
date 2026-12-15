"""Framework-note boundaries: standalone, dates and unreconciled tables fail."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_rec_metadata import check_framework


def pages():
    return {18:'Audited Consolidated Financial Results crores 31-03-2026 31-03-2026 31-12-2025 31-03-2025 31-03-2026 31-03-2025 16,308.17',
        20:'Notes to the Consolidated financial results April 28, 2026 The consolidated financial results have been prepared in accordance Indian Accounting Standard (Ind-AS) notified under Section 133 Indian Accounting Standards) Rules, 2015',
        22:'Standalone Consolidated crores 6,40,158.00 85,054.41',23:'Standalone Consolidated crores 5,971.57'}


def test_exact_consolidated_framework():check_framework(pages())


@pytest.mark.parametrize('problem',['standalone','no_framework','wrong_period','wrong_amount'])
def test_framework_source_must_match_exact_statement(problem):
    data=pages()
    if problem=='standalone':data[20]=data[20].replace('Consolidated','Standalone').replace('consolidated','standalone')
    if problem=='no_framework':data[20]=data[20].replace('Indian Accounting Standard (Ind-AS)','NBFC taxonomy')
    if problem=='wrong_period':data[18]=data[18].replace('31-03-2026','31-03-2025')
    if problem=='wrong_amount':data[23]=data[23].replace('5,971.57','5,913.63')
    with pytest.raises(ValueError):check_framework(data)
