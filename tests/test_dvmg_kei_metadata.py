"""KEI million units, annual fourth-column selection and wrong-scope refusal."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_kei_metadata import parse_pages,PROFILES


def pages(source_id):
    p=PROFILES[source_id];n=len(p['dates']);amounts=' '.join(['100.00','200.00','300.00','400.00','500.00','600.00'][:n])
    # A phone number must never be mistaken for a statement date.
    statement='KEI INDUSTRIES LIMITED Phone 91-11-26818840 CONSOLIDATED FINANCIAL RESULTS in Million\n'
    statement+=' '.join(p['dates'])+'\n(a) Revenue from operations '+amounts+'\nProfit for the period (7-8) '+amounts+'\nSegment - Cables & Wires'
    result={p['statement']:statement,p['notes']:'These consolidated financial results have been prepared in accordance with Indian Accounting Standard Rules 2015 Ind AS 110'}
    if p['kind']=='annual':
        head='CONSOLIDATED STATEMENT in Million 31-03-2026 31-03-2025\n'
        result[6]=head+'Total Assets 100.00 90.00\nTotal Equity 50.00 40.00\nTotal Non-Current Liabilities 10.00 9.00\nTotal Current Liabilities 40.00 41.00\nTotal Equity and Liabilities 100.00 90.00'
        result[7]=head+'Net cash flows from/(used in) operating activities (A) 20.00 18.00'
    return result


@pytest.mark.parametrize('source_id',PROFILES)
def test_million_scale_and_exact_annual_or_quarter_column(source_id):
    values=parse_pages(pages(source_id),PROFILES[source_id])
    assert values['revenue_from_operations']==('40.00' if source_id=='kei-annual' else '10.00')
    if source_id=='kei-annual':
        assert values['total_equity']=='5.00'
        assert values['net_operating_cash_flow']=='2.00'
        assert len(values)==7
    else:assert len(values)==2


@pytest.mark.parametrize('mutation',['unit','date','basis','regime','column_count'])
def test_wrong_unit_scope_and_columns_fail(mutation):
    p=PROFILES['kei-q2'];data=pages('kei-q2')
    if mutation=='unit':data[5]=data[5].replace('in Million','in Lakh')
    if mutation=='date':data[5]=data[5].replace('30-09-2026 30-06-2026','30-06-2026 30-09-2026')
    if mutation=='basis':data[5]=data[5].replace('CONSOLIDATED','STANDALONE')
    if mutation=='regime':data[8]=data[8].replace('Ind AS 110','other framework')
    if mutation=='column_count':data[5]=data[5].replace('400.00 ','')
    with pytest.raises(ValueError):parse_pages(data,p)
