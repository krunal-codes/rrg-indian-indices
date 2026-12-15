import numpy as np
import pandas as pd
import pytest
import scripts.nse_industry_rrg as engine


def test_official_levels_share_members_and_tri_with_singletons_and_short_periods_withheld(monkeypatch):
    dates=pd.bdate_range('2020-01-01',periods=450)
    prices=pd.DataFrame({'A.NS':np.linspace(100,170,len(dates)),'B.NS':np.linspace(100,140,len(dates)),'SOLO.NS':np.linspace(100,200,len(dates))},index=dates)
    indices=pd.DataFrame({'NIFTY_50_TRI':np.linspace(100,120,len(dates))},index=dates)
    meta=pd.DataFrame([{'Symbol':s,'Company Name':s,'Sector':name,'SectorCode':('IN0101' if s!='SOLO' else 'IN0102'),'Industry':name,'SubIndustry':name,'IndustryCode':code,'BasicIndustryCode':code+'001'} for s,name,code in [('A','Parts','IN010101'),('B','Parts','IN010101'),('SOLO','Solo','IN010102')]])
    source={'source':'NSE classification fixture','observedOn':'2026-12-14','catalog':[{'sectorCode':'IN0101','industryCode':'IN010101','basicIndustryCode':'IN010101001'},{'sectorCode':'IN0102','industryCode':'IN010102','basicIndustryCode':'IN010102001'}]}
    monkeypatch.setattr(engine,'load_inputs',lambda *_:(source,meta,prices,indices,4))
    engine._build_nse_rrg.cache_clear()
    for level,prefix in [('sector','SEC_NSE_'),('basic','SUB_NSE_'),('industry','IND_NSE_')]:
        output=engine._build_nse_rrg(level,(),'2026-12-14')
        assert output['benchmark']=='NIFTY_50_TRI' and output['mappedStocks']==3 and output['unmappedStocks']==1
        assert output['benchmarks'][0]['id']=='NIFTY_50_TRI'
        assert output['benchmarks'][0]['returnBasis']=='TR'
        assert output['benchmarks'][0]['price']==float(indices['NIFTY_50_TRI'].iloc[-1])
        assert output['singleStockGroups']==1 and len(output['instruments'])==1
        item=output['instruments'][0]
        assert item['id'].startswith(prefix) and item['constituentCount']==2
        assert item['series']['weekly'] and item['series']['monthly']==[]
        assert item['dataStatus']=='short_window'
    engine._build_nse_rrg.cache_clear()
    with pytest.raises(ValueError,match='level must be'):
        engine.columns('invalid')


def test_vendor_only_sessions_are_removed_without_filling_known_exchange_gaps():
    dates=pd.to_datetime(['2026-10-19','2026-10-20','2026-10-21'])
    prices=pd.DataFrame({'A.NS':[100.,None,102.],'B.NS':[100.,101.,102.]},index=dates)
    official=pd.DataFrame({'NIFTY_50':[100.,102.]},index=dates[[0,2]])
    aligned=engine.align_price_sessions(prices,official)
    assert list(aligned.index)==list(dates[[0,2]])
    # A genuine recorded NSE session is retained even when a member is missing.
    official.loc[dates[1]]=101.
    aligned=engine.align_price_sessions(prices,official)
    assert pd.isna(aligned.loc[dates[1],'A.NS'])
    assert aligned.loc[dates[1],'B.NS']==101.


def test_etf_only_holiday_cannot_restart_nse_basket_history():
    dates=pd.to_datetime(['2026-01-14','2026-01-15','2026-01-16'])
    prices=pd.DataFrame({'A.NS':[100.,None,102.]},index=dates)
    indices=pd.DataFrame({'NIFTY_50_TRI':[100.,None,101.],'GOLD_BEES':[10.,11.,12.]},index=dates)
    assert list(engine.align_price_sessions(prices,indices).index)==list(dates[[0,2]])
    indices['NIFTY_50']=[100.,100.5,101.]
    assert pd.isna(engine.align_price_sessions(prices,indices).loc[dates[1],'A.NS'])


def test_member_directory_retains_unpriced_and_unclassified_stock_identities(monkeypatch):
    dates=pd.bdate_range('2024-01-01',periods=450)
    prices=pd.DataFrame({'A.NS':np.linspace(100,150,len(dates))},index=dates)
    indices=pd.DataFrame({'NIFTY_50_TRI':np.linspace(100,120,len(dates))},index=dates)
    meta=pd.DataFrame([{'Symbol':s,'Company Name':s,'Sector':'Sector','SectorCode':'IN01','Industry':'Parts','SubIndustry':'Parts','IndustryCode':'IN010101','BasicIndustryCode':'IN010101001'} for s in ['A','MISSING']])
    source={'pending':[{'symbol':'UNKNOWN','reason':'Not classified'}],'universe':[{'Symbol':'UNKNOWN','Company Name':'Unknown'}]}
    monkeypatch.setattr(engine,'signature',lambda:((),'2026-12-14'))
    monkeypatch.setattr(engine,'load_inputs',lambda *_:(source,meta,prices,indices,3))
    import nifty500_screener
    monkeypatch.setattr(nifty500_screener,'_build_group_stocks_rrg_payload',lambda *args,**kwargs:{'instruments':[]})
    result=engine.build_nse_group_stocks('basic','IN010101001')
    assert [r['symbol'] for r in result['members']]==['A','MISSING']
    assert result['members'][1]['priceAsOf'] is None
    result=engine.build_nse_group_stocks('unclassified','')
    assert result['members'][0]['symbol']=='UNKNOWN'
    assert result['members'][0]['basicIndustry'] is None


def test_split_official_pdf_cell_is_completed_before_exact_hierarchy_admission():
    from scripts.build_nse_classifications import correct_split_taxonomy_rows
    from scripts.industry_classification import official_classification_source
    row={'macro':'Industrials','macroCode':'IN07','sector':'Capital Goods','sectorCode':'IN0702',
         'industry':'Agricultural, Commercial & Construction Vehicles','industryCode':'IN070202',
         'basicIndustry':'Dealers– Commercial Vehicles, Tractors,','basicIndustryCode':'IN070202004'}
    taxonomy={'rows':[row]}
    quote={'requestedSymbol':'FIXTURE','symbol':'FIXTURE','isin':'INE000A01010','macro':row['macro'],
           'sector':row['sector'],'industry':row['industry'],'basicIndustry':'Dealers\ufffdCommercial Vehicles Tractors Construction Vehicles'}
    metadata={'FIXTURE':{'ISIN Code':'INE000A01010'}}
    assert official_classification_source(taxonomy,[quote],metadata,'2026-12-14')['stocks']==[]
    correct_split_taxonomy_rows(taxonomy)
    assert len(official_classification_source(taxonomy,[quote],metadata,'2026-12-14')['stocks'])==1
    assert taxonomy['extractionCorrections'][0]['pages']==[15,16]


def test_universe_uses_all_official_lists_without_top_down_dependency(tmp_path,monkeypatch):
    import json
    import scripts.nse_universe as universe
    monkeypatch.setattr(universe,'SOURCES',tmp_path)
    monkeypatch.setattr(universe,'UNIVERSE',tmp_path/'universe.json')
    (tmp_path/'EQUITY_L.csv').write_text('SYMBOL,NAME OF COMPANY,SERIES,ISIN NUMBER\nA,Main company,EQ,INE000A01010\n')
    (tmp_path/'SME_EQUITY_L.csv').write_text('SYMBOL,NAME_OF_COMPANY,SERIES,ISIN_NUMBER\nB,SME company,SM,INE001A01010\n')
    (tmp_path/'NSE_TRUSTS.csv').write_text('SYMBOL,SERIES\nTRUST,RR\n')
    (tmp_path/'INVITS_L.csv').write_text('SYMBOL,NAME OF COMPANY, SERIES, ISIN NUMBER\nNEWTRUST,Thinly traded trust,IV,INE003A01010\n,,,,\nNote : footer,,,\n')
    (tmp_path/'quotes').mkdir()
    (tmp_path/'quotes/TRUST.json').write_text(json.dumps({'symbol':'TRUST','isin':'INE002A01010','name':'Trust company'}))
    result=universe.build_universe()
    assert [r['Symbol'] for r in result['stocks']]==['A','B','NEWTRUST','TRUST']
    assert next(r for r in result['stocks'] if r['Symbol']=='NEWTRUST')['ISIN Code']=='INE003A01010'
    assert result['stocks'][-1]['ISIN Code']=='INE002A01010'
    assert result['stocks'][-1]['segment']=='REIT'
    (tmp_path/'REITS_L.csv').write_text('SYMBOL,NAME OF COMPANY, SERIES, ISIN NUMBER\nTRUST,Conflicting trust,RR,INE009A01010\n')
    import pytest
    with pytest.raises(ValueError,match='Conflicting NSE trust identity'):
        universe.build_universe()


def test_stock_drilldown_does_not_pair_an_old_stock_close_with_later_month_end():
    from scripts.nifty500_screener import _build_group_stocks_rrg_payload
    dates=pd.bdate_range('2019-01-01','2026-11-30')
    prices=pd.DataFrame({'A.NS':range(100,100+len(dates))},index=dates,dtype=float)
    prices.loc[prices.index>'2026-11-20','A.NS']=float('nan')
    indices=pd.DataFrame({'NIFTY_50':100.,'NIFTY_50_TRI':200.},index=dates)
    members=pd.DataFrame([{'Symbol':'A','Company Name':'Company A'}])
    result=_build_group_stocks_rrg_payload(members,'Test','sector',benchmark='NIFTY_50_TRI',caches=(prices,indices,members))
    points=result['instruments'][0]['series']['monthly']
    assert points[-1]['date']=='31st Oct 2026'


def test_stale_member_quote_keeps_short_history_warning_and_observation_date(monkeypatch):
    import scripts.nse_industry_rrg as nse
    dates=pd.bdate_range('2025-01-01','2026-11-30')
    prices=pd.DataFrame({'A.NS':range(100,100+len(dates))},index=dates,dtype=float)
    prices.loc[prices.index>'2026-11-20','A.NS']=float('nan')
    indices=pd.DataFrame({'NIFTY_50':100.,'NIFTY_50_TRI':200.},index=dates)
    members=pd.DataFrame([{'Symbol':'A','Company Name':'Company A','Sector':'Test','SectorCode':'S','Industry':'Industry','SubIndustry':'Basic'}])
    monkeypatch.setattr(nse,'signature',lambda:((),'2026-12-01'))
    monkeypatch.setattr(nse,'load_inputs',lambda *args:({'pending':[]},members,prices,indices,1))
    result=nse.build_nse_group_stocks('sector','S')
    instrument=result['instruments'][0]
    assert instrument['dataStatus']=='short_window'
    assert instrument['observationAsOf']=='2026-11-20'
    assert '2026-11-30' in instrument['coverageNote']


def test_india_rrg_classification_change_remains_isolated_from_top_down():
    import json
    from pathlib import Path
    import scripts.top_down as top_down
    root=Path(__file__).resolve().parents[1]
    india_cfg=json.loads((root/'config/india_rrg.json').read_text())
    td_cfg=json.loads((root/'config/top_down.json').read_text())
    assert india_cfg['classification_file']!=td_cfg['classification_file']
    td_paths={str(p.relative_to(root)) for p in top_down.input_paths() if p.exists()}
    assert 'config/india_rrg.json' not in td_paths
    assert india_cfg['classification_file'] not in td_paths
    assert td_cfg['classification_file'] in td_paths
    engine._build_nse_rrg.cache_clear()
    res=engine.build_nse_rrg('sector')
    assert res['totalStocks']==3275 and res['mappedStocks']==3273 and res['unmappedStocks']==2
    unclassified=engine.build_nse_group_stocks('unclassified','')
    assert [m['symbol'] for m in unclassified['members']]==['MEHTAHITEC','MILEGEARS']
    assert all(m['priceStatus']=='unavailable' and m['priceAsOf'] is None for m in unclassified['members'])

