import pytest
from scripts.audit_business_growth import audit_growth


def evidence(sales='29%',profit='11%',basis='true'):
    return f'''<div id="company-info" data-consolidated="{basis}"></div>
<a href="https://www.nseindia.com/get-quotes/equity?symbol=TEST">NSE</a>
<section id="quarters"><table class="data-table"><thead><th></th><th>Sep 2026</th></thead></table></section>
<section id="profit-loss"><table class="ranges-table"><th>Compounded Sales Growth</th><tr><td>3 Years:</td><td>99%</td></tr><tr><td>TTM:</td><td>{sales}</td></tr></table>
<table class="ranges-table"><th>Compounded Profit Growth</th><tr><td>TTM:</td><td>{profit}</td></tr></table></section>'''


def snapshot():
    return {'sourceUrl':'https://www.screener.in/company/TEST/consolidated/','financialType':'consolidated','financialPeriod':'Sep 2026',
        'highlights':[{'id':key,'comparison':value,'positive':True,'evidence':'Screener source'} for key,value in [('sales','29%'),('profit','11%')]]}


def test_auditor_uses_exact_source_ttm_instead_of_other_growth_windows():
    metrics=audit_growth('TEST',snapshot(),evidence())
    assert metrics['sales']=={'sourceTTM':'29%','displayedPositive':'29%','status':'match'}
    assert metrics['profit']['status']=='match'


def test_wrong_sales_or_profit_is_reported_not_silently_accepted():
    row=snapshot();row['highlights'][0]['comparison']='99%';row['highlights'][1]['comparison']='69%'
    metrics=audit_growth('TEST',row,evidence())
    assert all(m['status']=='mismatch' for m in metrics.values())


def test_negative_and_missing_ratios_are_distinct_and_must_not_be_displayed():
    row=snapshot();row['highlights']=[]
    metrics=audit_growth('TEST',row,evidence('-31%','—'))
    assert metrics['sales']['status']=='omitted_nonpositive'
    assert metrics['profit']['status']=='unavailable_source'
    assert audit_growth('TEST',snapshot(),evidence('-31%','—'))['sales']['status']=='mismatch'


def test_source_basis_identity_and_period_must_match():
    with pytest.raises(ValueError,match='Consolidated'):audit_growth('TEST',snapshot(),evidence(basis='false'))
    with pytest.raises(ValueError,match='identity'):audit_growth('OTHER',snapshot(),evidence())
    row=snapshot();row['financialPeriod']='Jun 2026'
    with pytest.raises(ValueError,match='period'):audit_growth('TEST',row,evidence())
