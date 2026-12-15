import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh_stock_prices import merge_observations,revised_symbols,refresh_stock_prices
from data_freshness import payload_freshness,target_session
from datetime import datetime
from zoneinfo import ZoneInfo


def test_nse_volume_alias_uses_one_exchange_qualified_request_and_keeps_cache_keys(tmp_path):
    dates=pd.to_datetime(['2026-12-03','2026-12-04'])
    pd.DataFrame({'A.NS':[10.,11.]},index=dates).to_csv(tmp_path/'nse_expanded_adj_daily.csv.gz',compression='gzip')
    pd.DataFrame({'A':[800.,900.]},index=dates).to_csv(tmp_path/'nse_expanded_vol_daily.csv.gz',compression='gzip')
    calls=[]
    def download(symbols,**kwargs):
        calls.append(symbols)
        return pd.DataFrame({('Adj Close','A.NS'):[11.,13.],('Volume','A.NS'):[900.,1200.]},index=pd.to_datetime(['2026-12-04','2026-12-11']))
    assert refresh_stock_prices(download,tmp_path)==[]
    assert calls==[['A.NS']]
    adj=pd.read_csv(tmp_path/'nse_expanded_adj_daily.csv.gz',index_col=0)
    vol=pd.read_csv(tmp_path/'nse_expanded_vol_daily.csv.gz',index_col=0)
    assert list(vol.columns)==['A'] and vol.loc['2026-12-11','A']==1200.
    assert adj.loc['2026-12-11','A.NS']==13.


def test_merge_does_not_fill_missing_prices_or_remove_history():
    old=pd.DataFrame({'A':[10.,11.]},index=pd.to_datetime(['2026-12-03','2026-12-04']))
    fresh=pd.DataFrame({'A':[None,13.],'B':[20.,None]},index=pd.to_datetime(['2026-12-04','2026-12-11']))
    result=merge_observations(old,fresh)
    assert result.loc['2026-12-04','A']==11
    assert result.loc['2026-12-11','A']==13
    assert pd.isna(result.loc['2026-12-11','B'])
    assert '2026-12-03' in result.index
    assert revised_symbols(old,pd.DataFrame({'A':[5.5]},index=pd.to_datetime(['2026-12-04'])))=={'A'}


def test_failed_provider_preserves_cache_bytes(tmp_path):
    old=pd.DataFrame({'A.NS':[10.,11.]},index=pd.to_datetime(['2026-12-03','2026-12-04']))
    path=tmp_path/'nse_expanded_adj_daily.csv.gz';old.to_csv(path,compression='gzip');before=path.read_bytes()
    with pytest.raises(RuntimeError,match='existing caches preserved'):
        refresh_stock_prices(lambda *a,**k:pd.DataFrame(),tmp_path)
    assert path.read_bytes()==before


def test_updates_real_observations_and_uses_full_provider_history_for_revisions(tmp_path):
    index=pd.bdate_range('2025-01-01',periods=300)
    old=pd.DataFrame({'A.NS':100.},index=index)
    path=tmp_path/'nse_expanded_adj_daily.csv.gz';old.to_csv(path,compression='gzip')
    calls=[]
    def download(symbols,**kwargs):
        calls.append(kwargs)
        dates=index if len(calls)>1 else index[-3:]
        return pd.DataFrame({('Adj Close','A.NS'):50.},index=dates)
    warnings=refresh_stock_prices(download,tmp_path)
    result=pd.read_csv(path,index_col=0)
    assert len(calls)==2
    assert calls[1]['start']==str(index[0].date())
    assert result['A.NS'].eq(50).all()
    assert warnings==[]


def test_observation_date_not_generation_date_and_release_lag_is_explicit():
    rows=payload_freshness('terminal',{'asOfDate':'13th Dec 2026','nifty500Phase':{'latestDate':'2026-12-11'},'marketRisk':{'breadth':{'nifty500Above200Dma':{'latestDate':'2026-12-01'}}},'indicators':[{'name':'Weekly series','freq':'Weekly','observationDate':'2026-12-09'}]},'2026-12-11')
    assert rows[0]['status']=='Current'
    assert rows[1]['status']=='Stale' and rows[1]['date']=='2026-12-01'
    assert rows[-2]['status']=='Release lag'
    assert target_session(datetime(2026,12,13,12,tzinfo=ZoneInfo('Asia/Kolkata')))=='2026-12-11'


def test_unresolved_stock_histories_are_visible_in_freshness_report(tmp_path):
    import json
    from data_freshness import freshness_report
    (tmp_path/'.runtime').mkdir();(tmp_path/'src/data').mkdir(parents=True)
    (tmp_path/'.runtime/stock-refresh-report.json').write_text(json.dumps({'unresolvedRevisions':['A.NS'],'missingOrOlderSymbols':['A.NS']}))
    (tmp_path/'src/data/stage2Stocks.json').write_text(json.dumps({'asOfDate':'2026-12-11','stocks':[{'symbol':'A','above200SmaAsOf':'2026-12-04'}]}))
    result=freshness_report(tmp_path,datetime(2026,12,13,12,tzinfo=ZoneInfo('Asia/Kolkata')))
    row=next(row for row in result['rows'] if row['label'].startswith('A:'))
    assert row['date']=='2026-12-04' and row['status']=='Partial'
