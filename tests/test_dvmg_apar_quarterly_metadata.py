"""Synthetic first-quarter-column mapping cannot borrow half-year/standalone."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_apar_quarterly_metadata import parse_quarter,PROFILES


def texts(source_id):
    p=PROFILES[source_id];n=p['columns']
    data='APAR INDUSTRIES LIMITED Consolidated Standalone For the quarter ended '+p['short_date']
    if n==6:data+=' For the half year ended'
    dates=([p['short_date'],'Mar 31, 2026','Jun 30, 2025','Mar 31, 2026'] if n==4 else [p['short_date'],'Jun 30, 2026','Sep 30, 2025',p['short_date'],'Sep 30, 2025','Mar 31, 2026'])
    data+='\n'+'  '.join(dates)+'\n'
    data+='\n'+' '.join(['100.00','90.00','80.00','190.00','170.00','360.00'][:n])+' 3 Revenue from operations 999.00 998.00\n'
    data+=' '.join(['10.00','9.00','8.00','19.00','17.00','36.00'][:n])+' 13 Profit after tax 99.00 98.00\n'
    if n==4:
        data+='10.00 9.00 8.00 19.00 (a) Owners of the Company 99.00\n'
        data+='(1.00) (1.00) (1.00) (1.00) (a) Owners of the Company (2.00)\n'
        data+='9.00 8.00 7.00 18.00 (a) Owners of the Company 97.00\n'
    notes='Notes to published results consolidated Indian Accounting Standard Rules 2015'
    audit='Consolidated Financial Results Apar Industries Limited '+p['long_date']+' Indian Accounting Standard 34 Ind AS'
    return data,notes,audit


@pytest.mark.parametrize('source_id',PROFILES)
def test_first_consolidated_column_is_not_half_year_or_standalone(source_id):
    facts=parse_quarter(*texts(source_id),PROFILES[source_id])
    assert facts['revenue_from_operations']=='100.00'
    assert facts['profit_after_tax']=='10.00'
    assert ('profit_attributable_to_parent' in facts)==(source_id=='apar-q1')


@pytest.mark.parametrize('mutation',['basis_order','missing_column','wrong_review_basis','wrong_review_date','duplicate_row','wrong_column_date'])
def test_ambiguous_column_or_review_refused(mutation):
    data,notes,audit=texts('apar-q2')
    if mutation=='basis_order':data=data.replace('Consolidated Standalone','Standalone Consolidated')
    if mutation=='missing_column':data=data.replace('190.00 ','')
    if mutation=='wrong_review_basis':audit=audit.replace('Consolidated','Standalone')
    if mutation=='wrong_review_date':audit=audit.replace('September 30, 2026','June 30, 2026')
    if mutation=='wrong_column_date':data=data.replace('Sep 30, 2026  Jun 30, 2026','Jun 30, 2026  Sep 30, 2026')
    if mutation=='duplicate_row':data+='\n1.00 2.00 3.00 4.00 5.00 6.00 3 Revenue from operations'
    with pytest.raises(ValueError):parse_quarter(data,notes,audit,PROFILES['apar-q2'])
