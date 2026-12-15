"""Synthetic fixtures for source isolation, accounting scope and date boundaries."""
import copy
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import build_dvmg_allowed as allowed
from dvmg_current_engine import validate_config, calculate


def config():return json.loads(allowed.CONFIG.read_text())


def test_source_profile_has_only_supported_features_and_no_unsupported_financial_fallback():
    c=config();validate_config(c)
    assert c['allowed_sources']==['Screener.in MCP','yfinance']
    assert not {'dilution','capital_adequacy','liquidity_coverage','lender_nii_cagr_3y'} & set(c['features'])
    assert c['models']['bank']['D']==[] and c['models']['bank']['G']==[]
    assert c['minimum_weight_coverage']==.8
    assert all('M' not in p['minimum'] for p in c['patterns'] if p['id'] in ('quality_growth','garp','improving_quality'))


def row(model='non_financial'):
    return {'symbol':'TEST','model':model,'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11',
            'annual_revenue_cr':None,'annual_months':None,'warnings':[],
            'features':{'pe':{'value':20,'status':'available'},'pb':{'value':2,'status':'available'}}}


def statements(monkeypatch, *, cash_basis='consolidated', financing_identity=True, endpoints=6):
    dates=[f'{year}-03-31' for year in range(2027-endpoints,2027)]
    def series(value):return dict.fromkeys(dates,value)
    pl={k:series(v) for k,v in {'Sales':200,'EPS in Rs':10,'Net Profit':20,'Operating Profit':50,'Depreciation':5,'Other Income':2,
                              'Revenue':100,'Interest':30,'Expenses':40,'Financing Profit':30 if financing_identity else 90,'Profit before tax':27}.items()}
    bs={k:series(v) for k,v in {'Equity Capital':10,'Reserves':90,'Borrowings':20}.items()}
    cf={'Free Cash Flow':series(10),'Cash from Operating Activity':series(30)}
    ratios={'ROCE %':series(20),'P/E (year-end)':dict(zip(dates,range(10,10+endpoints))),'P/B (year-end)':series(2)}
    def statement(symbol,kind):
        basis=cash_basis if kind=='cash_flow' else 'consolidated'
        return {'profit_loss':pl,'balance_sheet':bs,'cash_flow':cf,'ratios':ratios}[kind],{}, {'data':{'financial_type':basis}}
    monkeypatch.setattr(allowed.normalizer,'statement',statement)
    monkeypatch.setattr(allowed,'load',lambda _: {'stocks':{},'benchmark':[]})


def test_cash_flow_from_different_reporting_scope_cannot_create_fcf_yield(monkeypatch):
    statements(monkeypatch,cash_basis='standalone')
    r=allowed.enrich([row()],config())[0]
    assert r['features']['fcf_yield']['value'] is None
    assert r['features']['risk_cfo_sum_3y']['value'] is None


def test_five_year_cagr_requires_six_endpoints(monkeypatch):
    statements(monkeypatch,endpoints=5)
    assert allowed.enrich([row()],config())[0]['features']['sales_cagr_5y']['value'] is None
    statements(monkeypatch,endpoints=6)
    assert allowed.enrich([row()],config())[0]['features']['sales_cagr_5y']['value']==0


def test_historical_pe_uses_five_year_end_observations_not_daily_average(monkeypatch):
    statements(monkeypatch)
    feature=allowed.enrich([row()],config())[0]['features']['historical_pe_5y']
    assert feature['historical_median']==13
    assert feature['value']==20/13
    assert len(feature['historical_periods'])==5
    assert 'not a daily' in feature['historical_basis']


def test_lender_total_income_requires_both_financing_and_pbt_identities(monkeypatch):
    statements(monkeypatch)
    assert allowed.enrich([row('bank')],config())[0]['annual_revenue_cr']==102
    statements(monkeypatch,financing_identity=False)
    assert allowed.enrich([row('bank')],config())[0]['annual_revenue_cr'] is None


def test_source_profile_does_not_change_scores_when_risk_decision_is_added():
    from dvmg_risk_filter import apply_risk_filter
    c=config();rows=[]
    for i in range(7):
        r={'symbol':str(i),'name':'Unit fixture','isin':'ISIN'+str(i),'model':'non_financial','exchange':'NSE','security_type':'company',
           'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11','annual_revenue_cr':200,'annual_revenue_cr_as_of':'2026-03-31',
           'annual_months':12,'industry':'Fixture','warnings':[], 'features':{k:{'value':i+1,'status':'available'} for k in c['features']}}
        rows.append(r)
    payload=calculate(rows,as_of='2026-12-12',universe='Unit fixtures only',config=c)
    before=copy.deepcopy([r['scores'] for r in payload['stocks']])
    apply_risk_filter(payload,c['downside_policy'])
    assert [r['scores'] for r in payload['stocks']]==before


def test_no_pledge_flag_is_unknown_not_zero_or_clearance():
    c=allowed.ownership_context({'status':'ok','data':{'symbol':'TEST','screener_analysis':{'cons':[]}}},'TEST')
    assert c['flagged_pledge_pct'] is None and c['underlying_filing_period'] is None


def test_only_explicit_source_pledge_and_quarter_change_are_parsed():
    c=allowed.ownership_context({'status':'ok','data':{'symbol':'TEST','screener_analysis':{'cons':['Promoters have pledged 42.8% of their holding.','Promoter holding has decreased over last quarter: -2.87%','Promoter holding has decreased over last 3 years: -15.0%']}}},'TEST')
    assert c['flagged_pledge_pct']==42.8 and c['flagged_promoter_change_pp']==-2.87
    assert len(c['source_notes'])==2


def test_capital_structure_trends_require_valid_prior_denominators(monkeypatch):
    statements(monkeypatch)
    r=allowed.enrich([row()],config())[0]
    assert r['features']['interest_coverage_improvement']['value']==0
    assert r['features']['leverage_improvement']['value']==0
    assert r['features']['cfo_yield']['value']==.03


def test_single_annual_label_cannot_certify_twelve_month_eligibility(monkeypatch):
    statements(monkeypatch,endpoints=1)
    r=allowed.enrich([row()],config())[0]
    assert r['annual_months'] is None


def test_nullable_analysis_does_not_invent_ownership_information():
    c=allowed.ownership_context({'status':'ok','data':{'symbol':'TEST','about':None,'screener_analysis':{'cons':None}}},'TEST')
    assert c['flagged_pledge_pct'] is None and c['source_notes']==[]


def test_explicit_screener_reit_classification_overrides_generic_company_name(tmp_path,monkeypatch):
    monkeypatch.setattr(allowed,'BASE',tmp_path)
    (tmp_path/'overviews').mkdir()
    (tmp_path/'universe-metadata.csv').write_text('Company Name,Symbol,ISIN Code,SubIndustry,YahooSector\nFixture Real Estate Trust,TEST,TESTISIN,Real Estate Services,Real Estate\n')
    (tmp_path/'overviews/TEST.json').write_text(json.dumps({'status':'ok','data':{'symbol':'TEST','nse_code':'TEST','about':None,'sectors':['Real Estate Investment Trusts (REITs)'],'key_ratios':{'Market Cap':1000},'price_freshness':{'price_as_of':'2026-12-11'}}}))
    assert allowed.assemble_universe()['data']['results'][0]['company_type']=='reit'
