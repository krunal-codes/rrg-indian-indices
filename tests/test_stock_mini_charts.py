"""Mini charts must follow each selected RRG date, including volume and SMA warmup."""
from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import stock_mini_charts as charts
import api_server as api


@pytest.fixture
def cache(tmp_path, monkeypatch):
    dates = pd.bdate_range('2023-01-02', periods=600)
    prices = pd.Series(range(100, 700), index=dates, dtype=float)
    volume = pd.Series(100., index=dates)
    volume.iloc[550] = 300
    volume.iloc[590] = 1000
    primary, expanded, vol = (tmp_path / name for name in ('prices.csv.gz', 'expanded.csv.gz', 'vol.csv.gz'))
    pd.DataFrame({'DLF.NS': prices}).rename_axis('Date').to_csv(primary, compression='gzip')
    pd.DataFrame({'DLF.NS': prices * 2, 'EXTRA.NS': prices}).rename_axis('Date').to_csv(expanded, compression='gzip')
    pd.DataFrame({'DLF.NS': volume}).rename_axis('Date').to_csv(vol, compression='gzip')
    monkeypatch.setattr(charts, 'PRICE_PATHS', (primary, expanded))
    monkeypatch.setattr(charts, 'VOLUME_CACHE', vol)
    charts._read_frame.cache_clear()
    yield dates, prices, primary
    charts._read_frame.cache_clear()


def test_historical_cutoff_prevents_future_prices_and_volume_and_keeps_sma_warmup(cache):
    dates, prices, _ = cache
    cutoff = str(dates[560].date())
    payload = charts.build_stock_mini_charts([{'id': 'DLF', 'symbol': 'DLF.NS', 'asOf': cutoff}])['charts']['DLF']
    assert payload['asOfDate'] == cutoff
    points = payload['trend1y']['points']
    assert points[-1]['close'] == prices.iloc[560]  # Uses the same primary cache as the RRG drilldown.
    assert points[-1]['sma200'] == prices.iloc[361:561].mean()
    assert all(point['date'] <= cutoff for point in points)
    assert pd.Timestamp(points[0]['date']) >= dates[560] - pd.DateOffset(years=1)
    assert [event['date'] for event in payload['volumeSignal']['spikes1y']] == [str(dates[550].date())]
    assert payload['volumeSignal']['sourceAsOf'] <= cutoff


def test_each_stock_uses_its_own_reference_date_and_weekends_resolve_backwards(cache):
    dates, _, _ = cache
    friday = next(date for date in dates[550:] if date.day_of_week == 4)
    sunday = str((friday + pd.Timedelta(days=2)).date())
    result = charts.build_stock_mini_charts([
        {'id': 'old', 'symbol': 'DLF.NS', 'asOf': str(dates[540].date())},
        {'id': 'weekend', 'symbol': 'DLF.NS', 'asOf': sunday},
    ])['charts']
    assert result['old']['asOfDate'] == str(dates[540].date())
    assert result['weekend']['asOfDate'] == str(friday.date())


def test_unavailable_and_pre_listing_history_are_not_replaced_by_current_data(cache):
    result = charts.build_stock_mini_charts([
        {'id': 'missing', 'symbol': 'MISSING.NS', 'asOf': '2024-01-01'},
        {'id': 'early', 'symbol': 'DLF.NS', 'asOf': '2020-01-01'},
        {'id': 'short', 'symbol': 'EXTRA.NS', 'asOf': '2023-03-01'},
    ])['charts']
    assert result['missing']['trend1y'] is None
    assert result['early']['trend1y'] is None
    assert result['early']['asOfDate'] is None
    assert all(point['sma200'] is None for point in result['short']['trend1y']['points'])


@pytest.mark.parametrize('item', [
    {'id': 'x', 'symbol': '../file', 'asOf': '2024-01-01'},
    {'id': 'x', 'symbol': 'DLF.NS', 'asOf': 'today'},
    {'id': 'x', 'symbol': 'DLF.NS', 'asOf': '2024-02-31'},
])
def test_rejects_invalid_requests_before_loading_caches(cache, item):
    with pytest.raises(ValueError):
        charts.build_stock_mini_charts([item])


def test_endpoint_returns_the_dated_chart_payload(cache):
    dates, _, _ = cache
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/india/stock-mini-charts'
    handler._read_json_body = lambda: {'requests': [{'id': 'DLF', 'symbol': 'DLF.NS', 'asOf': str(dates[560].date())}]}
    responses = []
    handler._send_json = lambda status, body: responses.append((status, body))
    handler.do_POST()
    assert responses[0][0] == 200
    assert responses[0][1]['charts']['DLF']['asOfDate'] == str(dates[560].date())
