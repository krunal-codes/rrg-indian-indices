import copy
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.top_down import completed, sector_signal, detect_base, stock_signal, heading, PRIORITIES

CFG=json.loads((Path(__file__).parents[1]/'config/top_down.json').read_text())


def fixture():
    # Test fixture only: long decline, repeated bounded base, initial breakout.
    values=np.r_[np.linspace(180,100,65), np.tile([97,101,99,102,98,100],7), [105,107,108]]
    weeks=pd.date_range('2023-01-06',periods=len(values),freq='W-FRI')
    days=pd.date_range(weeks[0]-pd.Timedelta(days=4),weeks[-1],freq='B')
    daily=pd.Series(np.repeat(values,5),index=days)
    bench=pd.Series(100.,index=days)
    volume=pd.Series(1000.,index=days)
    return daily,bench,volume,str((weeks[-1]+pd.Timedelta(days=3)).date())


def test_priority_matrix_and_eight_headings():
    assert list(PRIORITIES.values())==['P1','P2','P3','P4']
    assert ('Improving','Weakening') not in PRIORITIES
    assert [heading(x,y) for x,y in [(1,1),(-1,1),(1,-1),(-1,-1),(1,0),(-1,0),(0,1),(0,-1)]]==['Northeast','Northwest','Southeast','Southwest','East','West','North','South']


def test_incomplete_periods_and_short_window_withheld():
    days=pd.date_range('2026-01-01','2026-12-16',freq='B')
    s=pd.Series(np.arange(len(days))+100.,index=days)
    assert completed(s,'W-FRI','2026-12-16').index[-1]==pd.Timestamp('2026-12-11')
    assert completed(s,'ME','2026-12-16').index[-1]==pd.Timestamp('2026-11-30')
    assert sector_signal(s,s,'ME','2026-12-16')['quadrant'] is None


def test_mrs_sma_relative_volume_and_daily_average_are_separate():
    daily,bench,volume,asof=fixture()
    row=stock_signal(daily,bench,volume,asof,CFG)
    weekly=daily.resample('W-FRI').last()
    ma=weekly.rolling(30).mean()
    assert np.isclose(row['sma30'],ma.iloc[-1])
    assert np.isclose(row['slope'],(ma.iloc[-1]/ma.iloc[-5]-1)*100)
    assert np.isclose(row['mrs'],(weekly.iloc[-1]/weekly.tail(52).mean()-1)*100)
    assert np.isclose(row['mrsChange'],row['mrs']-row['mrs4'])
    assert row['relativeVolume']==1
    assert np.isclose(row['sma200'],daily.tail(200).mean())
    assert row['sma30']!=row['sma200']


def test_original_breakout_resistance_and_age_are_frozen():
    daily,bench,volume,asof=fixture()
    row=stock_signal(daily,bench,volume,asof,CFG)
    prior=stock_signal(daily.iloc[:-5],bench,volume,str(daily.index[-6].date()+pd.Timedelta(days=3)),CFG)
    assert row['stage']=='Early Stage 2'
    assert row['resistance']==prior['resistance']==102
    assert row['breakoutDate']==prior['breakoutDate']
    assert row['breakoutAge']==prior['breakoutAge']+1
    assert row['distance']==(row['price']/102-1)*100


def test_future_rows_never_change_past_signal_and_missing_volume_not_zero():
    daily,bench,volume,asof=fixture()
    original=stock_signal(daily,bench,volume,asof,CFG)
    future=pd.Series(9999.,index=pd.date_range(pd.Timestamp(asof)+pd.Timedelta(days=1),periods=10,freq='B'))
    result=stock_signal(pd.concat([daily,future]),pd.concat([bench,future]),pd.concat([volume,future]),asof,CFG)
    assert result==original
    volume.iloc[-2]=np.nan
    row=stock_signal(daily,bench,volume,asof,CFG)
    assert row['relativeVolume'] is None
    assert 'Weekly volume' in row['missing']


def test_no_base_fabrication_and_failed_breakout():
    assert detect_base(pd.Series(np.linspace(50,200,26),index=pd.date_range('2020-01-03',periods=26,freq='W-FRI')),CFG) is None
    daily,bench,volume,asof=fixture()
    daily.iloc[-5:]=80
    row=stock_signal(daily,bench,volume,asof,CFG)
    assert row['stage']=='Failed breakout'
    assert row['breakoutDate'] is not None
    assert row['resistance']==102


def test_extended_trend_is_not_rediscovered_as_initial_breakout():
    daily,bench,volume,asof=fixture()
    extra=pd.Series(np.repeat(np.r_[np.linspace(110,160,30),np.tile([155,160,158],5),165],5),index=pd.date_range(daily.index[-1]+pd.Timedelta(days=3),periods=230,freq='B'))
    daily=pd.concat([daily,extra]);bench=bench.reindex(daily.index,fill_value=100);volume=volume.reindex(daily.index,fill_value=1000)
    row=stock_signal(daily,bench,volume,str((daily.index[-1]+pd.Timedelta(days=3)).date()),CFG)
    assert row['stage']=='Established Stage 2'
    assert row['resistance']==102
    assert row['breakoutAge']>4


def test_gap_does_not_compress_30_week_clock():
    daily,bench,volume,asof=fixture()
    daily=daily.drop(daily.index[-15:-10])
    assert stock_signal(daily,bench,volume,asof,CFG)['stage']=='Insufficient data'


def test_candles_validate_input_before_any_provider_call():
    from scripts.top_down import load_candles
    import pytest
    for symbol,date in [('../BAD','2026-12-11'),('TCS','not-a-date'),('TCS','2099-01-01')]:
        with pytest.raises(ValueError):load_candles(symbol,date)


def test_candle_cache_needs_no_provider_and_preserves_real_ohlc(tmp_path,monkeypatch):
    import scripts.top_down as engine
    monkeypatch.setattr(engine,'ROOT',tmp_path)
    path=tmp_path/'data/top-down/candles/TCS-2026-12-11.json';path.parent.mkdir(parents=True)
    expected={'source':'test fixture, not production','points':[{'date':'2026-12-11','open':100,'high':110,'low':90,'close':105}]}
    path.write_text(json.dumps(expected))
    assert engine.load_candles('TCS','2026-12-11')==expected


def test_market_caps_withhold_standalone_and_future_knowledge(tmp_path,monkeypatch):
    import scripts.top_down as engine
    import hashlib
    monkeypatch.setattr(engine,'ROOT',tmp_path)
    base=tmp_path/'data/dvmg/current';overviews=base/'v1/overviews';overviews.mkdir(parents=True)
    snapshot=base/'v1/snapshot.json';snapshot.write_text('{}')
    (base/'active.json').write_text(json.dumps({'snapshot':'v1/snapshot.json','sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest()}))
    response={'status':'ok','_retrieved_at':'2026-12-12T10:00:00+00:00','data':{'symbol':'TCS','nse_code':'TCS','financial_type':'consolidated','key_ratios':{'Market Cap':1234},'price_freshness':{'price_as_of':'2026-12-11'}}}
    path=overviews/'TCS.json';path.write_text(json.dumps(response))
    assert engine.screener_caps('2026-12-11')=={}
    assert engine.screener_caps('2026-12-14')['TCS']['marketCapCr']==1234
    response['data']['financial_type']='standalone';path.write_text(json.dumps(response))
    assert engine.screener_caps('2026-12-14')=={}


def test_stale_quotes_are_pending_and_not_in_current_breadth():
    daily,bench,volume,asof=fixture()
    row=stock_signal(daily.iloc[:-5],bench,volume,asof,CFG)
    assert row['stage']=='Insufficient data'
    assert row['reason'].startswith('Stale quote:')
    assert row['dist200'] is None


def test_sector_catalog_is_independent_of_broad_stock_mapping(monkeypatch):
    import scripts.top_down as engine
    monkeypatch.setattr(engine,'parse_markets_yaml',lambda path:{'groups':{'Sectoral':['Nifty Bank','Nifty Private Bank','Nifty Missing']}})
    dates=pd.date_range('2020-01-01','2026-12-11',freq='B')
    benchmark=pd.Series(np.linspace(100,200,len(dates)),index=dates)
    indices=pd.DataFrame({'NIFTY_BANK':np.linspace(100,300,len(dates)),'NIFTY_PRIVATE_BANK':np.linspace(100,250,len(dates)),'NIFTY_50':benchmark},index=dates)
    rows=engine.sector_catalog(indices,benchmark,'2026-12-14')
    assert [s['id'] for s in rows]==['NIFTY_BANK','NIFTY_PRIVATE_BANK','NIFTY_MISSING']
    assert all(s[tf]['dashboardFormulaMatch'] for s in rows[:2] for tf in ['monthly','weekly'])
    assert rows[2]['monthly']['quadrant'] is None
    assert rows[2]['monthly']['reason']=='Official sector price history unavailable'


def test_official_bank_memberships_do_not_use_all_financial_services(tmp_path,monkeypatch):
    import scripts.top_down as engine
    monkeypatch.setattr(engine,'ROOT',tmp_path)
    path=tmp_path/'data/top-down/memberships/NIFTY_PRIVATE_BANK.json';path.parent.mkdir(parents=True)
    path.write_text(json.dumps({'index':'NIFTY_PRIVATE_BANK','source':'NSE Indices membership via DalalOS','sourceUrl':'https://www.niftyindices.com/','retrievedOn':'2026-12-14','membershipAsOf':'2026-12-13','symbols':['HDFCBANK','NOT_IN_SAVED_UNIVERSE']}))
    metadata={'HDFCBANK':{'Industry':'Financial Services'},'BANKBARODA':{'Industry':'Financial Services'},'BAJFINANCE':{'Industry':'Financial Services'}}
    sectors=[{'id':'NIFTY_PRIVATE_BANK','index':'NIFTY_PRIVATE_BANK'},{'id':'NIFTY_PSU_BANK','index':'NIFTY_PSU_BANK'},{'id':'NIFTY_FINANCIAL_SERVICES','index':'NIFTY_FINANCIAL_SERVICES'}]
    membership=engine.sector_memberships(sectors,metadata,'2026-12-14')
    assert membership['HDFCBANK']==['NIFTY_PRIVATE_BANK','NIFTY_FINANCIAL_SERVICES']
    assert membership['BANKBARODA']==['NIFTY_FINANCIAL_SERVICES']
    assert membership['BAJFINANCE']==['NIFTY_FINANCIAL_SERVICES']
    assert sectors[0]['membersOutsideUniverse']==1
    assert sectors[1]['membershipStatus']=='unavailable'
    assert sectors[2]['membershipStatus']=='industry'
    earlier=[{'id':'NIFTY_PRIVATE_BANK','index':'NIFTY_PRIVATE_BANK'}]
    assert engine.sector_memberships(earlier,metadata,'2026-12-12')['HDFCBANK']==[]


def test_subindustry_catalog_excludes_singletons_and_withholds_short_monthly_history():
    from scripts.top_down import subindustry_catalog
    dates=pd.bdate_range('2024-01-01',periods=350)
    prices=pd.DataFrame({'A.NS':np.linspace(100,130,len(dates)),'B.NS':np.linspace(100,160,len(dates)),'SOLO.NS':np.linspace(50,100,len(dates))},index=dates)
    meta=pd.DataFrame({'Symbol':['A','B','SOLO'],'SubIndustry':['Parts','Parts','Single']})
    asof=str((dates[-1]+pd.Timedelta(days=3)).date())
    groups,members,coverage=subindustry_catalog(prices,meta,pd.Series(100.,index=dates),asof,{**CFG,'basket_min_coverage':.8})
    assert len(groups)==1 and coverage['excludedSingleStockGroups']==1
    assert groups[0]['monthly']['quadrant'] is None
    assert groups[0]['priority'] is None
    assert members['A']==members['B']==['SUB_PARTS'] and members['SOLO']==[]


def test_subindustry_catalog_never_uses_future_basket_quotes():
    from scripts.top_down import subindustry_catalog
    dates=pd.bdate_range('2019-01-01',periods=1500)
    prices=pd.DataFrame({'A.NS':np.linspace(100,150,len(dates)),'B.NS':np.linspace(100,170,len(dates))},index=dates)
    meta=pd.DataFrame({'Symbol':['A','B'],'SubIndustry':['Parts','Parts']})
    asof=str(dates[1300].date());benchmark=pd.Series(np.linspace(100,120,len(dates)),index=dates)
    before=subindustry_catalog(prices,meta,benchmark,asof,{**CFG,'basket_min_coverage':.8})
    prices.loc[dates[1300]:]=9999
    after=subindustry_catalog(prices,meta,benchmark,asof,{**CFG,'basket_min_coverage':.8})
    assert before==after


def test_current_stock_industry_baskets_use_only_verified_saved_members():
    from scripts.top_down import current_stock_industry_catalog
    dates=pd.bdate_range('2019-01-01',periods=1800)
    prices=pd.DataFrame({'A.NS':np.linspace(100,200,len(dates)), 'B.NS':np.linspace(100,300,len(dates)), 'UNMAPPED.NS':np.linspace(100,1000,len(dates))},index=dates)
    meta={'A':{},'B':{},'UNMAPPED':{},'SOLO':{}}
    source={'observedOn':'2026-12-14','sourceUrl':'https://example.test/classification', 'catalog':[{'name':'Parts'},{'name':'Single'},{'name':'Empty'}], 'stocks':[{'symbol':'A','industry':'Parts'},{'symbol':'B','industry':'Parts'},{'symbol':'SOLO','industry':'Single'}]}
    groups,members,coverage,admitted=current_stock_industry_catalog(prices,meta,pd.Series(100.,index=dates),'2026-12-14',CFG,source)
    assert [g['name'] for g in groups]==['Parts']
    assert set(admitted)=={'A','B','SOLO'}
    assert coverage['totalGroups']==3 and coverage['mappedStocks']==3 and coverage['unmappedStocks']==1
    assert coverage['groupsWithoutCurrentStocks']==1 and coverage['excludedSingleStockGroups']==1
    assert members['A']==members['B'] and members['SOLO']==[] and 'UNMAPPED' not in members
    assert groups[0]['monthly']['quadrant'] is not None
    prices['UNMAPPED.NS']=1e9
    again=current_stock_industry_catalog(prices,meta,pd.Series(100.,index=dates),'2026-12-14',CFG,source)
    assert again[0]==groups


def test_nse_hierarchy_priorities_use_independent_group_baskets_and_stable_memberships():
    from scripts.top_down import nse_opportunity_catalog, PRIORITIES
    dates=pd.bdate_range('2019-01-01',periods=1800)
    prices=pd.DataFrame({'A.NS':np.linspace(100,350,len(dates)),
                         'B.NS':np.linspace(100,250,len(dates)),
                         'SOLO.NS':np.linspace(100,150,len(dates))},index=dates)
    benchmark=pd.Series(np.linspace(100,200,len(dates)),index=dates)
    frame=pd.DataFrame([dict(Symbol=s,Sector='Sector',SectorCode='S',Industry='Industry',IndustryCode='I',SubIndustry=basic,BasicIndustryCode=code)
                        for s,basic,code in [('A','Parts','B'),('B','Parts','B'),('SOLO','Solo','SOLO')]])
    source={'observedOn':'2026-12-14','catalog':[
        dict(sectorCode='S',sector='Sector',industryCode='I',industry='Industry',basicIndustryCode='B',basicIndustry='Parts'),
        dict(sectorCode='S',sector='Sector',industryCode='I',industry='Industry',basicIndustryCode='SOLO',basicIndustry='Solo'),
        dict(sectorCode='EMPTY',sector='Empty sector',industryCode='EMPTY',industry='Empty industry',basicIndustryCode='EMPTY',basicIndustry='Empty basic'),
    ]}
    for level,prefix in [('sector','SEC_NSE_'),('industry','IND_NSE_'),('basic','SUB_NSE_')]:
        groups,memberships=nse_opportunity_catalog(level,source,frame,prices,benchmark,'2026-12-14')
        assert all(g['id'].startswith(prefix) for g in groups)
        assert sum(g['fullIndexMembers'] for g in groups)==3
        assert all(len(ids)==1 for ids in memberships.values())
        empty=next(g for g in groups if g['classificationCode']=='EMPTY')
        assert empty['fullIndexMembers']==0 and empty['priority'] is None
        assert empty['monthly']['reason']=='No verified current members'
        assert empty['weekly']['quadrant'] is None
        assert len({g['classificationCode'] for g in groups})==len(groups)
        for group in groups:
            assert group['priority']==PRIORITIES.get((group['monthly']['quadrant'],group['weekly']['quadrant']))
        if level=='basic':
            solo=next(g for g in groups if g['name']=='Solo')
            assert solo['priority'] is None and solo['weekly']['quadrant'] is None
            assert 'Single-stock' in solo['weekly']['reason']


def test_retained_older_periods_are_labelled_stale_and_cannot_receive_current_priority():
    from scripts.top_down import nse_opportunity_catalog
    dates=pd.bdate_range('2019-01-01','2026-11-30')
    prices=pd.DataFrame({'A.NS':np.linspace(100,350,len(dates)), 'B.NS':np.linspace(100,300,len(dates))},index=dates)
    prices.loc[dates>'2026-11-20',:]=np.nan
    benchmark=pd.Series(np.linspace(100,200,len(dates)),index=dates)
    frame=pd.DataFrame([dict(Symbol=s,Sector='Sector',SectorCode='S',Industry='Industry',IndustryCode='I',SubIndustry='Parts',BasicIndustryCode='B') for s in ('A','B')])
    source={'observedOn':'2026-12-01','catalog':[dict(sectorCode='S',sector='Sector',industryCode='I',industry='Industry',basicIndustryCode='B',basicIndustry='Parts')]}
    groups,_=nse_opportunity_catalog('sector',source,frame,prices,benchmark,'2026-12-01')
    assert groups[0]['monthly']['asOf']=='2026-10-31'
    assert groups[0]['weekly']['asOf']=='2026-11-20'
    assert groups[0]['monthly']['isStale'] and groups[0]['weekly']['isStale']
    assert groups[0]['priority'] is None
