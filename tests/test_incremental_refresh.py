"""Network-window selection, history preservation, revisions, and idempotent refresh."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import incremental_cache as cache
import registry
import yfinance as yf


def test_world_downloads_only_new_ticker_history_and_old_ticker_delta(monkeypatch,tmp_path):
    target=pd.Timestamp('2026-12-14')
    monkeypatch.setattr(cache,'settled_session',lambda **_:target)
    path=tmp_path/'prices.csv.gz'
    old=pd.DataFrame({'A':[100.,101.],'KEEP':[50.,None]},index=pd.to_datetime(['2026-12-10','2026-12-11']))
    cache.save_frame(path,old)
    calls=[]
    def download(ticker,**kwargs):
        calls.append((ticker,kwargs))
        return pd.DataFrame({'Close':[101.,102.] if ticker=='A' else [20.,21.]},index=pd.to_datetime(['2026-12-11','2026-12-14']))
    monkeypatch.setattr(yf,'download',download)
    result,warnings=registry.fetch_yfinance_incremental(['A','NEW'],path)
    assert not warnings
    assert calls[0][1]['start']=='2026-12-06'
    assert calls[1][1]['start']=='2020-01-01'
    assert all('period' not in kwargs for _,kwargs in calls)
    assert result.loc['2026-12-10','A']==100 and 'KEEP' in result
    assert pd.isna(result.loc['2026-12-14','KEEP'])
    before=path.read_bytes();mtime=path.stat().st_mtime_ns
    registry.fetch_yfinance_incremental(['A','NEW'],path)
    assert len(calls)==2 and before==path.read_bytes() and mtime==path.stat().st_mtime_ns


def test_recent_ipo_does_not_force_existing_series_to_redownload_history(monkeypatch,tmp_path):
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    path=tmp_path/'prices.csv.gz'
    cache.save_frame(path,pd.DataFrame({'IPO':[10.,11.]},index=pd.to_datetime(['2026-12-10','2026-12-11'])))
    calls=[]
    monkeypatch.setattr(yf,'download',lambda ticker,**kw:calls.append(kw) or pd.DataFrame({'Close':[11.,12.]},index=pd.to_datetime(['2026-12-11','2026-12-14'])))
    registry.fetch_yfinance_incremental(['IPO'],path,start_date='2000-01-01')
    assert calls[0]['start']=='2026-12-06'


def test_provider_adjustment_reloads_only_the_revised_symbol(monkeypatch,tmp_path):
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    path=tmp_path/'prices.csv.gz'
    cache.save_frame(path,pd.DataFrame({'A':[100.,100.],'CURRENT':[30.,31.]},index=pd.to_datetime(['2026-12-11','2026-12-14'])))
    # A needs a later session; the unaffected symbol already covers it.
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-15'))
    old=cache.read_frame(path);old.loc[pd.Timestamp('2026-12-15'),'CURRENT']=32.;cache.save_frame(path,old)
    calls=[]
    def download(ticker,**kwargs):
        calls.append((ticker,kwargs))
        return pd.DataFrame({'Close':[50.,50.,51.]},index=pd.to_datetime(['2026-12-11','2026-12-14','2026-12-15']))
    monkeypatch.setattr(yf,'download',download)
    result,_=registry.fetch_yfinance_incremental(['A','CURRENT'],path)
    assert [ticker for ticker,_ in calls]==['A','A']
    assert calls[0][1]['start']=='2026-12-09' and calls[1][1]['start']=='2020-01-01'
    assert result.loc['2026-12-11','A']==50


def test_failed_delta_retains_history_and_does_not_retry_same_session(monkeypatch,tmp_path):
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    path=tmp_path/'prices.csv.gz';cache.save_frame(path,pd.DataFrame({'A':[100.]},index=pd.to_datetime(['2026-12-11'])))
    before=path.read_bytes();calls=[]
    monkeypatch.setattr(yf,'download',lambda *a,**k:calls.append(a) or pd.DataFrame())
    _,warnings=registry.fetch_yfinance_incremental(['A'],path)
    assert warnings and path.read_bytes()==before
    registry.fetch_yfinance_incremental(['A'],path)
    assert len(calls)==1


def test_india_indices_keep_cached_columns_and_skip_current_series(monkeypatch,tmp_path):
    import generate_rrg_data as india
    path=tmp_path/'indices.csv.gz'
    cache.save_frame(path,pd.DataFrame({'A':[100.,101.],'B':[200.,None]},index=pd.to_datetime(['2026-12-11','2026-12-14'])))
    monkeypatch.setattr(india,'CACHE_PATH',path)
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    monkeypatch.setattr(india,'parse_markets_yaml',lambda _:dict(benchmark={'ticker':'A','name':'Index A'},groups={'Sectoral':['Index B']},yahoo_symbols={}))
    monkeypatch.setattr(india,'slug_ticker',lambda name:'B')
    catalogs=[]
    monkeypatch.setattr(india,'_official_catalog',lambda:catalogs.append(True) or {'A':'Index A','B':'Index B'})
    monkeypatch.setattr(india,'_normal_name',lambda name:'A' if name=='Index A' else 'B')
    calls=[]
    monkeypatch.setattr(india,'_fetch_official_index',lambda name,start:calls.append((name,start)) or pd.Series([201.],index=pd.to_datetime(['2026-12-14'])))
    monkeypatch.setattr(india,'_fetch_india_stocks',lambda:pd.DataFrame())
    frame,_=india.refresh_official_prices()
    assert len(calls)==1 and calls[0][0]=='Index B' and calls[0][1]==pd.Timestamp('2026-12-06')
    assert frame.loc['2026-12-11','B']==200 and frame.loc['2026-12-14','A']==101
    india.refresh_official_prices()
    assert len(calls)==len(catalogs)==1


def test_macro_http_reuses_response_and_revalidates_etag(monkeypatch,tmp_path):
    import provider_snapshots as snapshots
    monkeypatch.setattr(snapshots,'CACHE',tmp_path)
    clock=[1000.];monkeypatch.setattr(snapshots.time,'time',lambda:clock[0])
    calls=[]
    def get(url,**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(status_code=200 if len(calls)==1 else 304,content=b'observed report' if len(calls)==1 else b'',headers={'ETag':'v1','Set-Cookie':'not persisted'},encoding='utf-8')
    assert snapshots.cached_get(get,'https://provider.test/report').text=='observed report'
    assert snapshots.cached_get(get,'https://provider.test/report').text=='observed report' and len(calls)==1
    clock[0]+=3601
    assert snapshots.cached_get(get,'https://provider.test/report').text=='observed report'
    assert calls[1]['headers']['If-None-Match']=='v1'
    assert 'Set-Cookie' not in next(tmp_path.glob('*.json')).read_text()


def test_same_day_stock_refresh_is_a_noop_and_preserves_cache_bytes(monkeypatch,tmp_path):
    from refresh_stock_prices import refresh_stock_prices
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    path=tmp_path/'nse_expanded_adj_daily.csv.gz'
    cache.save_frame(path,pd.DataFrame({'A.NS':[100.]},index=pd.to_datetime(['2026-12-11'])))
    calls=[]
    def download(symbols,**kwargs):
        calls.append(kwargs)
        return pd.DataFrame({('Adj Close','A.NS'):[101.]},index=pd.to_datetime(['2026-12-14']))
    refresh_stock_prices(download,tmp_path)
    before=path.read_bytes();mtime=path.stat().st_mtime_ns
    assert refresh_stock_prices(download,tmp_path)==[]
    assert len(calls)==1 and before==path.read_bytes() and mtime==path.stat().st_mtime_ns


def test_missing_risk_series_does_not_reset_other_series_to_full_history(monkeypatch,tmp_path):
    import risk_regime_engine as risk
    path=tmp_path/'tri.csv.gz'
    cache.save_frame(path,pd.DataFrame({'A':[100.],'GOLD_BEES_TR':[20.],'INDIA_VIX':[15.]},index=pd.to_datetime(['2026-12-14'])))
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    monkeypatch.setattr(risk,'TRI_CACHE_PATH',path)
    monkeypatch.setattr(risk,'TRI_INDEX_SPECS',{'A':{'officialName':'Index A'},'NEW':{'officialName':'New Index'}})
    calls=[]
    monkeypatch.setattr(risk,'fetch_official_tri_series',lambda name,start:calls.append((name,start)) or pd.Series([200.],index=pd.to_datetime(['2026-12-14'])))
    monkeypatch.setattr(risk,'fetch_gold_bees_complete',lambda *a:(_ for _ in ()).throw(AssertionError('Current gold refetched')))
    monkeypatch.setattr(risk,'fetch_yahoo_close',lambda *a:(_ for _ in ()).throw(AssertionError('Current VIX refetched')))
    frame,_=risk.refresh_risk_regime_tri_cache()
    assert calls==[('New Index',risk.HISTORY_START)] and frame.iloc[0]['A']==100


def test_fred_requests_only_recent_window_and_preserves_older_observations(monkeypatch,tmp_path):
    import generate_terminal_intelligence as macro
    monkeypatch.setattr(macro,'ROOT',tmp_path)
    path=tmp_path/'data/terminal-provider/fred-TEST.csv.gz'
    cache.save_frame(path,pd.DataFrame({'TEST':[1.,2.]},index=pd.to_datetime(['2020-01-01','2026-12-01'])))
    import os
    os.utime(path,(0,0))
    calls=[]
    monkeypatch.setattr(macro,'cached_get',lambda get,url,**kwargs:calls.append(kwargs) or SimpleNamespace(text='DATE,TEST\n2026-12-01,2.5\n2026-12-14,3\n',raise_for_status=lambda:None))
    result=macro._fetch_fred_series('TEST')
    assert calls[0]['params']['cosd']=='2026-09-02'
    assert result.loc['2020-01-01']==1 and result.loc['2026-12-01']==2.5


def test_failed_or_available_fundamentals_are_checked_once_per_day_without_standalone_fallback():
    from business_fundamentals import checked_today
    assert checked_today({'state':'unavailable','lastAttemptOn':'2026-12-15'},'2026-12-15')
    assert not checked_today({'state':'unavailable','lastAttemptOn':'2026-12-14'},'2026-12-15')
    assert checked_today({'state':'available','retrievedOn':'2026-12-15','financialType':'consolidated'},'2026-12-15')
    assert not checked_today({'state':'available','retrievedOn':'2026-12-15','financialType':'standalone'},'2026-12-15')


def test_macro_provider_retry_after_is_honored_without_repeat_request(monkeypatch,tmp_path):
    import provider_snapshots as snapshots
    monkeypatch.setattr(snapshots,'CACHE',tmp_path)
    clock=[1000.];monkeypatch.setattr(snapshots.time,'time',lambda:clock[0])
    calls=[]
    def get(url,**kwargs):
        calls.append(url)
        return SimpleNamespace(status_code=429,content=b'rate limited',headers={'Retry-After':'7200'},encoding='utf-8')
    assert snapshots.cached_get(get,'https://provider.test/rate').status_code==429
    clock[0]+=4000
    assert snapshots.cached_get(get,'https://provider.test/rate').status_code==429 and len(calls)==1


def test_daily_stock_refresh_updates_india_rrg_overlay_without_refetching_current_base(monkeypatch,tmp_path):
    import refresh_stock_prices as stocks
    monkeypatch.setattr(stocks,'ROOT',tmp_path)
    proc=tmp_path/'processed';proc.mkdir();monkeypatch.setattr(stocks,'PROC',proc)
    (tmp_path/'config').mkdir();(tmp_path/'config/india_rrg.json').write_text(json.dumps({'price_overlay':'data/overlay.csv.gz'}))
    base=proc/'nse_expanded_adj_daily.csv.gz';overlay=tmp_path/'data/overlay.csv.gz'
    cache.save_frame(base,pd.DataFrame({'A.NS':[100.]},index=pd.to_datetime(['2026-12-14'])))
    cache.save_frame(overlay,pd.DataFrame({'B.NS':[20.]},index=pd.to_datetime(['2026-12-11'])))
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    calls=[];before=base.read_bytes()
    def download(symbols,**kwargs):
        calls.append(symbols)
        return pd.DataFrame({('Adj Close','B.NS'):[21.]},index=pd.to_datetime(['2026-12-14']))
    stocks.refresh_stock_prices(download,proc)
    assert calls==[['B.NS']] and base.read_bytes()==before
    assert cache.read_frame(overlay).loc['2026-12-11','B.NS']==20
    assert cache.read_frame(overlay).loc['2026-12-14','B.NS']==21


def test_overlay_consolidation_never_replaces_newer_daily_updates_with_old_archives(monkeypatch,tmp_path):
    import collect_india_rrg_prices as collector
    monkeypatch.setattr(collector,'ROOT',tmp_path)
    directory=tmp_path/'data/india-rrg/prices';directory.mkdir(parents=True)
    monkeypatch.setattr(collector,'DIRECTORY',directory)
    target=tmp_path/'data/india-rrg/adjusted-daily.csv.gz'
    cache.save_frame(target,pd.DataFrame({'A.NS':[100.,110.]},index=pd.to_datetime(['2026-12-11','2026-12-14'])))
    cache.save_frame(directory/'A.csv.gz',pd.DataFrame({'A.NS':[90.]},index=pd.to_datetime(['2026-12-11'])))
    cache.save_frame(directory/'B.csv.gz',pd.DataFrame({'B.NS':[20.]},index=pd.to_datetime(['2026-12-11'])))
    collector.consolidate()
    result=cache.read_frame(target)
    assert result.loc['2026-12-11','A.NS']==100 and result.loc['2026-12-14','A.NS']==110
    assert result.loc['2026-12-11','B.NS']==20


def test_custom_stock_history_is_saved_once_then_served_locally(monkeypatch,tmp_path):
    import custom_prices
    monkeypatch.setattr(custom_prices,'DIRECTORY',tmp_path/'custom')
    monkeypatch.setattr(cache,'settled_session',lambda **_:pd.Timestamp('2026-12-14'))
    calls=[]
    def download(symbols,**kwargs):
        calls.append(kwargs)
        return pd.DataFrame({(field,'NEW.NS'):[10. if field!='Volume' else 100.] for field in ('Adj Close','Close','Volume')},index=pd.to_datetime(['2026-12-14']))
    monkeypatch.setattr(yf,'download',download)
    first=custom_prices.load_custom_prices(['NEW.NS'])
    second=custom_prices.load_custom_prices(['NEW.NS'])
    assert len(calls)==1 and calls[0]['start']=='2015-12-01'
    pd.testing.assert_frame_equal(first['Adj Close'],second['Adj Close'])


def test_network_timeout_is_cached_without_repeated_source_requests(monkeypatch,tmp_path):
    import provider_snapshots as snapshots
    monkeypatch.setattr(snapshots,'CACHE',tmp_path)
    calls=[]
    def get(url,**kwargs):
        calls.append(url);raise TimeoutError('Provider transport timed out')
    assert snapshots.cached_get(get,'https://provider.test/slow').status_code==503
    assert snapshots.cached_get(get,'https://provider.test/slow').status_code==503
    assert len(calls)==1
