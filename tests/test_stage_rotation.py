"""Connected rotation must use the sector, respect dates and expose unavailable mapping."""
import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import stage_rotation as rotation

@pytest.fixture
def caches(tmp_path, monkeypatch):
    cache = tmp_path / 'cache'
    cache.mkdir()
    (tmp_path / 'data').mkdir()
    dates = pd.bdate_range('2020-01-01', periods=1200)
    stock = pd.Series([100 * 1.002**i for i in range(len(dates))], index=dates)
    sector = stock.copy()
    market = pd.Series(100., index=dates)
    pd.DataFrame({'NIFTY_500':market, 'NIFTY_REALTY':sector, 'NIFTY_50':stock*3}).rename_axis('date').to_csv(cache/'official_daily_prices.csv.gz')
    pd.DataFrame({'DLF.NS':stock, 'UNKNOWN.NS':stock}).rename_axis('Date').to_csv(cache/'nse_expanded_adj_daily.csv.gz')
    pd.DataFrame({'Symbol':['DLF','UNKNOWN'], 'Industry':['Realty','NSE Broader Market']}).to_csv(tmp_path/'data/nse_expanded_constituents.csv',index=False)
    monkeypatch.setattr(rotation, 'CACHE', cache)
    monkeypatch.setattr(rotation, 'ROOT', tmp_path)
    return dates, cache

def test_stock_compares_to_sector_while_sector_compares_to_market(caches):
    dates, _ = caches
    data = rotation.build_stage_rotation(['DLF','UNKNOWN'], str(dates[-1].date()))
    assert data['stocks']['DLF']['benchmark'] == 'NIFTY_REALTY'
    assert data['sectors'][0]['benchmark'] == 'NIFTY_500'
    for tf in ('weekly','monthly'):
        point = data['stocks']['DLF']['series'][tf]['points'][-1]
        assert point['rsRatio'] == pytest.approx(100)
        assert point['rsMomentum'] == pytest.approx(100)
        assert data['sectors'][0]['series'][tf]['points'][-1]['rsRatio'] > 100
    assert data['stocks']['UNKNOWN']['benchmark'] is None
    assert data['stocks']['UNKNOWN']['series'] == {}

def test_historical_and_missing_prices_do_not_use_future_or_proxy(caches):
    dates, _ = caches
    cutoff = str(dates[600].date())
    result = rotation.build_stage_rotation(['DLF'], cutoff)
    for tf in ('weekly','monthly'):
        series = result['stocks']['DLF']['series'][tf]
        assert all(p['date'] <= cutoff for p in series['points'])
        assert series['asOf'] <= cutoff
    assert rotation.rotation_series(pd.Series(dtype=float), pd.Series(dtype=float), dates[-1])['weekly']['status'] == 'unavailable'

@pytest.mark.parametrize('symbols,date', [(['../x'],'2026-01-01'),(['DLF'],'bad'),(['DLF'],'2026-02-31')])
def test_reject_invalid_inputs(caches, symbols, date):
    with pytest.raises(ValueError):
        rotation.build_stage_rotation(symbols,date)

def test_short_history_is_explicit():
    dates = pd.bdate_range('2026-01-01',periods=95)
    a = pd.Series(range(100,195),index=dates)
    result = rotation.rotation_series(a, a, dates[-1])
    assert result['weekly']['status'] == 'short_window'
    assert result['monthly']['status'] == 'unavailable'

def test_benchmark_lag_bounds_stock_series_to_shared_observation():
    dates = pd.bdate_range('2023-01-01',periods=600)
    stock = pd.Series(range(100,700),index=dates,dtype=float)
    benchmark = stock.iloc[:500]
    result = rotation.rotation_series(stock, benchmark, dates[-1])
    for tf in ('weekly','monthly'):
        assert result[tf]['asOf'] == str(dates[499].date())
        assert all(p['date'] <= str(dates[499].date()) for p in result[tf]['points'])

def test_api_exposes_connected_benchmarks(caches):
    import api_server
    dates, _ = caches
    handler = object.__new__(api_server.RrgApiHandler)
    handler.path = '/api/india/stage-rotation'
    handler._read_json_body = lambda: {'symbols':['DLF'], 'asOf':str(dates[-1].date())}
    responses = []
    handler._send_json = lambda status, body: responses.append((status,body))
    handler.do_POST()
    status, data = responses[0]
    assert status == 200
    assert data['stocks']['DLF']['benchmark'] == 'NIFTY_REALTY'
    assert data['sectors'][0]['benchmark'] == 'NIFTY_500'
