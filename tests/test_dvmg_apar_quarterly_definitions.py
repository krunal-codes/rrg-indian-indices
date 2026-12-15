"""Quarter source endpoints and exact reviewed native-text gap handling."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_apar_quarterly_definitions import diagnostics,values_before


def page():
    rows=[('Sales','10.00'),('Other operating income','2.00'),('Revenue from operations','12.00'),('Other income','3.00'),
        ('Total income','15.00'),('Profit after tax','4.00'),('Profit before tax (9+10)','7.00'),('Current tax','2.00'),('Deferred tax','1.00'),
        ('Owners of the Company','4.00'),('Owners of the Company','1.00'),('Owners of the Company','5.00')]
    return '\n'.join('     '.join([value]*4)+'     '+label for label,value in rows)+'\n- - - - (b) Non-controlling interest\n- - - - (b) Non-controlling interest\n- - - - (b) Non-controlling interest\n- - - - (c) Current tax in respect of earlier years'


def test_group_owner_and_comprehensive_endpoints_are_distinct():
    d=diagnostics(page(),4)
    assert d['current_owner_profit_matches_group']
    assert d['owner_profit_columns'][0]=='4.00'
    assert d['owner_comprehensive_columns'][0]=='5.00'
    assert not d['missing_markers_converted_to_financial_zero']


@pytest.mark.parametrize('mutation',['owner','revenue','tax','nci','duplicate_owner'])
def test_changed_endpoints_refused(mutation):
    t=page()
    if mutation=='owner':t=t.replace('4.00     4.00     4.00     4.00     Owners','3.00     4.00     4.00     4.00     Owners',1)
    elif mutation=='revenue':t=t.replace('10.00','11.00',1)
    elif mutation=='tax':t=t.replace('2.00     2.00     2.00     2.00     Current tax','3.00     2.00     2.00     2.00     Current tax')
    elif mutation=='nci':t=t.replace('- - - - (b) Non-controlling','1.00 - - - (b) Non-controlling',1)
    else:t+='\n4.00 4.00 4.00 4.00 Owners of the Company'
    with pytest.raises(ValueError):diagnostics(t,4)


def test_exact_non_selected_sales_gap_does_not_invent_comparative():
    t='1.00 3.00 4.00 5.00 6.00 Sales\n o,5a6.az'
    with pytest.raises(ValueError):values_before(t,'Sales',6)
    values=values_before(t,'Sales',6,allow_reviewed_sales_gap=True)
    assert len(values)==5 and str(values[0])=='1.00'
    with pytest.raises(ValueError):values_before(t.replace('o,5a6.az','different missing cell'),'Sales',6,allow_reviewed_sales_gap=True)
