"""Synthetic unit fixtures only; no invented observations enter production files."""
import copy
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_current_engine import CONFIG, calculate
from dvmg_lender_inputs import lender_inputs
from build_dvmg_current import choose_model


def source():
    rows=[]
    for i,year in enumerate(range(2023,2027)):
        rows.append({'period_end':f'{year}-03-31','period_start':f'{year-1}-04-01',
            'months':12,'flow_basis':'annual','data_basis':'as_filed',
            'filed_at':f'{year}-05-01','balance_sheet_as_of':f'{year}-03-31',
            'source_document_url':'https://example.invalid/synthetic-unit-fixture',
            'income':{'net_income':10+i*3,'net_income_owners':10+i*3,
                'net_interest_income':100+i*20,'attribution_status':'reconciled'},
            'balance_sheet':{'total_assets':1000+i*100,'stockholders_equity':100+i*10,
                'stockholders_equity_basis':'owners_equity'},
            'asset_quality':{'gross_npa_pct':4-i*.5,'net_npa_pct':2-i*.25}})
    return {'status':'success','data':{'isin':'TESTISIN','nse_symbol':'TEST',
        'period_type':'annual','currency':'INR','statement_type':'consolidated','periods':rows}}


def inputs(payload,**changes):
    args={'symbol':'TEST','isin':'TESTISIN','model':'bank','as_of':'2026-12-12'}
    args.update(changes)
    return lender_inputs(payload,**args)


def test_explicit_roa_roe_npa_units_and_three_year_growth():
    f,c=inputs(source())
    assert f['lender_roa']['value']==pytest.approx(19/1250)
    assert f['lender_roe']['value']==pytest.approx(19/125)
    assert f['gnpa']['value']==.025 and f['nnpa']['value']==.0125
    assert f['lender_nii_cagr_3y']['value']==pytest.approx(1.6**(1/3)-1)
    assert f['lender_nii_cr']['value']==160/10_000_000
    assert c['annual_endpoints']==['2023-03-31','2024-03-31','2025-03-31','2026-03-31']
    assert f['capital_adequacy']['value'] is None and f['liquidity_coverage']['value'] is None


@pytest.mark.parametrize('key,value',[('isin','wrong'),('nse_symbol','wrong'),('currency','USD'),('statement_type','auto'),('period_type','quarterly')])
def test_wrong_identity_currency_or_scope_never_yields_inputs(key,value):
    p=source();p['data'][key]=value
    f,c=inputs(p)
    assert c['status']=='unavailable' and all(v['value'] is None for v in f.values())


@pytest.mark.parametrize('field,value',[('months',15),('statement_type','standalone'),('basis_fallback',True),('flow_basis','ttm'),('data_basis','estimated'),('filed_at','2027-01-01')])
def test_noncomparable_latest_period_not_used_as_current(field,value):
    p=source();p['data']['periods'][-1][field]=value
    f,c=inputs(p)
    assert '2026-03-31' not in c['annual_endpoints']
    assert f['lender_roa']['period_end']=='2025-03-31'


def test_missing_year_or_opening_balance_is_not_filled():
    p=source();p['data']['periods'].pop(-2)
    f,_=inputs(p)
    assert f['lender_roa']['value'] is None
    assert f['lender_nii_acceleration']['value'] is None
    assert f['lender_nii_cagr_3y']['value'] is None
    p=source();p['data']['periods'][-2]['balance_sheet'].pop('total_assets')
    assert inputs(p)[0]['lender_roa']['value'] is None


def test_three_endpoints_do_not_become_three_year_cagr():
    p=source();p['data']['periods']=p['data']['periods'][1:]
    f,_=inputs(p)
    assert f['lender_nii_cagr_3y']['value'] is None
    assert f['lender_pat_cagr_3y']['value'] is None
    assert f['lender_nii_yoy']['value'] is not None


@pytest.mark.parametrize('kind',['not_disclosed','failed_reconciliation','ambiguous_equity'])
def test_consolidated_owners_attribution_is_never_inferred(kind):
    p=source()
    if kind=='ambiguous_equity':
        p['data']['periods'][-1]['balance_sheet']['stockholders_equity_basis']='derived_capital_plus_reserves'
    else:p['data']['periods'][-1]['income']['attribution_status']=kind
    f,_=inputs(p)
    assert f['lender_roe']['value'] is None
    assert f['lender_roa']['value'] is not None


def test_nbfc_stage3_never_aliases_to_npa_but_explicit_npa_is_allowed():
    p=source();p['data']['periods'][-1]['asset_quality']={'gross_stage3_pct':2,'net_stage3_pct':1}
    f,_=inputs(p,model='nbfc')
    assert f['gnpa']['value'] is None and f['nnpa']['value'] is None
    assert inputs(source(),model='nbfc')[0]['gnpa']['value']==.025


def test_suspect_npa_pair_and_duplicate_endpoints_are_withheld():
    p=source();p['data']['periods'][-1]['asset_quality']['net_npa_pct']=20
    f,_=inputs(p);assert f['gnpa']['value'] is None and f['nnpa']['value'] is None
    p=source();p['data']['periods'].append(copy.deepcopy(p['data']['periods'][-1]))
    assert all(v['value'] is None for v in inputs(p)[0].values())


def test_provider_stale_flag_withholds_but_preserves_reported_values():
    p=source();p['stale']=True
    f,c=inputs(p)
    assert c['status']=='stale' and f['lender_roa']['value'] is None
    assert f['lender_roa']['reported_value']==pytest.approx(19/1250)


def test_negative_and_small_starting_base_not_ranked_as_extraordinary_growth():
    for start in (-5,.001):
        p=source();p['data']['periods'][0]['income']['net_income']=start
        assert inputs(p)[0]['lender_pat_cagr_3y']['value'] is None


def test_business_classification_precedes_broad_nbfc_registration():
    for industry,model in [('Stockbroking & Allied','broker'),('Investment Company','other_financial'),('Holding Company','other_financial'),('Housing Finance Company','nbfc')]:
        assert choose_model({'company_type':'nbfc','business_industry':industry,'nse_symbol':'TEST'},'Capital Markets')==model


def test_partial_lender_history_cannot_publish_d_or_g_and_growth_does_not_change_d():
    config=json.loads(CONFIG.read_text());rows=[]
    for i in range(6):
        p=source();p['data']['periods']=p['data']['periods'][1:]
        f,_=inputs(p)
        rows.append({'symbol':f'TEST{i}','isin':f'TEST{i}','name':'Synthetic fixture',
            'exchange':'NSE','security_type':'company','model':'bank','industry':'Synthetic banks',
            'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11',
            'annual_revenue_cr':500,'annual_revenue_cr_as_of':'2026-03-31','annual_months':12,
            'features':f})
    a=calculate(copy.deepcopy(rows),as_of='2026-12-12',universe='Synthetic unit',config=config)
    assert all(r['scores']['D']['value'] is None and r['scores']['G']['value'] is None for r in a['stocks'])
    assert all(r['scores']['D']['partial_value'] is not None and r['scores']['G']['partial_value'] is not None for r in a['stocks'])
    for row in rows:
        for key in config['models']['bank']['G']:row['features'].pop(key,None)
    b=calculate(rows,as_of='2026-12-12',universe='Synthetic unit',config=config)
    assert [r['scores']['D'] for r in a['stocks']]==[r['scores']['D'] for r in b['stocks']]


def test_momentum_is_independent_of_financial_accounting_classification():
    config=json.loads(CONFIG.read_text());rows=[]
    for i in range(8):
        rows.append({'symbol':f'TEST{i}','isin':f'TEST{i}','name':'Synthetic fixture','exchange':'NSE','security_type':'company',
            'model':'bank' if i<4 else 'nbfc','industry':'Synthetic industry',
            'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11','annual_revenue_cr':500,
            'annual_revenue_cr_as_of':'2026-03-31','annual_months':12,
            'features':{k:{'value':i/10,'status':'available','period_end':'2026-12-10'} for k in [*config['momentum'],'return_12m']}})
    a=calculate(copy.deepcopy(rows),as_of='2026-12-12',universe='Synthetic unit')
    for r in rows:r['model']='other_financial'
    b=calculate(rows,as_of='2026-12-12',universe='Synthetic unit')
    assert [r['scores']['M'] for r in a['stocks']]==[r['scores']['M'] for r in b['stocks']]


def test_blocked_base_growth_never_becomes_an_industry_value_or_peer_shortage():
    rows=[]
    for i in range(5):
        f,_=inputs(source())
        f['lender_nii_yoy']['value']=i/10
        rows.append({'symbol':f'TEST{i}','isin':f'TEST{i}','name':'Synthetic fixture',
            'exchange':'NSE','security_type':'company','model':'bank','industry':'Synthetic banks',
            'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11','annual_revenue_cr':500,
            'annual_revenue_cr_as_of':'2026-03-31','annual_months':12,'features':f})
    blocked=rows[0]['features']['lender_nii_yoy']
    blocked.update(value=None,reported_value=.99,status='non_comparable',reason='Synthetic issuer annual comparison break')
    result=calculate(rows,as_of='2026-12-12',universe='Synthetic test only')
    feature=result['stocks'][0]['features']['lender_industry_nii']
    assert feature['value'] is None and 'reported_value' not in feature
    assert feature['peer_count']==4 and feature['industry_median']==pytest.approx(.25)
    assert 'non-comparable' in feature['reason'] and 'Synthetic issuer' in feature['reason']
    # The blocked issuer is excluded from otherwise sufficient peer populations.
    assert result['stocks'][1]['features']['lender_industry_nii']['peer_count']==3
