import numpy as np
import pandas as pd
from scripts.basket_history import build_group_baskets


def metadata(symbols,group='Industry A'):
    return pd.DataFrame({'Symbol':symbols,'SubIndustry':[group]*len(symbols)})


def test_observed_seed_and_equal_weight_returns_have_no_flat_prelisting_history():
    dates=pd.bdate_range('2024-01-01',periods=5)
    prices=pd.DataFrame({'A.NS':[np.nan,np.nan,100,110,121],'B.NS':[np.nan,np.nan,200,240,264]},index=dates)
    item=build_group_baskets(prices,metadata(['A','B']))['Industry A']
    assert item['series'].index[0]==dates[2]
    assert np.allclose(item['series'],[100,115,126.5])
    assert item['observedReturns']==2 and item['coverage']==1


def test_one_member_cannot_create_industry_history_while_second_has_no_quotes():
    dates=pd.bdate_range('2024-01-01',periods=5)
    prices=pd.DataFrame({'A.NS':[100,110,120,130,140],'B.NS':[np.nan,np.nan,np.nan,200,220]},index=dates)
    item=build_group_baskets(prices,metadata(['A','B']))['Industry A']
    assert item['series'].index[0]==dates[3]
    assert len(item['series'])==2


def test_unknown_return_gaps_restart_history_and_trailing_missing_preserves_observations():
    dates=pd.bdate_range('2024-01-01',periods=7)
    prices=pd.DataFrame({'A.NS':[100,110,120,130,140,150,160],'B.NS':[200,220,240,np.nan,260,280,300]},index=dates)
    item=build_group_baskets(prices,metadata(['A','B']))['Industry A']
    assert item['series'].index[0]==dates[4]
    assert item['series'].iloc[0]==100
    prices.loc[dates[-1],'B.NS']=np.nan
    missing=build_group_baskets(prices,metadata(['A','B']))['Industry A']
    assert list(missing['series'].index)==list(dates[4:6]) and missing['observedReturns']==1
    assert missing['asOf']==str(dates[5].date()) and missing['latestSession']==str(dates[6].date())
    assert 'valid member returns' in missing['reason']


def test_single_company_and_duplicate_metadata_cannot_pass_two_member_gate():
    dates=pd.bdate_range('2024-01-01',periods=3)
    prices=pd.DataFrame({'A.NS':[100,110,120]},index=dates)
    item=build_group_baskets(prices,metadata(['A','A']))['Industry A']
    assert item['memberCount']==1 and item['series'].empty
    assert item['reason']=='Single-stock sub-industry excluded'


def test_coverage_uses_only_members_observed_so_far_and_is_configurable():
    dates=pd.bdate_range('2024-01-01',periods=4)
    prices=pd.DataFrame({'A.NS':[100,110,120,130],'B.NS':[100,110,120,130],'C.NS':[np.nan,np.nan,np.nan,100]},index=dates)
    item=build_group_baskets(prices,metadata(['A','B','C']),min_coverage=.6)['Industry A']
    assert item['series'].index[0]==dates[0]
    assert item['activeMembers']==3 and item['observedReturns']==2
    strict=build_group_baskets(prices,metadata(['A','B','C']),min_coverage=1)['Industry A']
    assert strict['series'].index[-1]==dates[2] and strict['reason']


def test_partial_latest_session_does_not_erase_long_observed_history():
    dates=pd.bdate_range('2020-01-01',periods=1200)
    prices=pd.DataFrame({'A.NS':100.,'B.NS':200.},index=dates)
    prices.loc[dates[-1],'B.NS']=np.nan
    basket=build_group_baskets(prices,metadata(['A','B']))['Industry A']
    assert len(basket['series'])==1199 and basket['asOf']==str(dates[-2].date())
    assert basket['series'].index[-1]<dates[-1] and basket['reason']


def test_truncated_period_never_uses_a_later_benchmark_endpoint():
    from scripts.basket_history import aligned_basket_periods
    dates=pd.bdate_range('2026-11-02','2026-12-14')
    benchmark=pd.Series(100.,index=dates)
    stock=pd.Series(200.,index=dates[dates<='2026-11-20'])
    monthly,_=aligned_basket_periods(stock,benchmark,'ME')
    assert monthly.dropna().empty  # November's basket never observed the final session.
    weekly,_=aligned_basket_periods(stock,benchmark,'W-FRI')
    assert weekly.dropna().index[-1]==pd.Timestamp('2026-11-20')
