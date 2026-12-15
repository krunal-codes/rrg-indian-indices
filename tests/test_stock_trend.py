"""One-year mini charts preserve daily 200-day SMA math and observation dates."""
import json
from pathlib import Path
import sys
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from stock_trend import build_stock_trend


def test_sma_is_computed_before_weekly_downsampling_and_cutoff():
    series = pd.Series(range(1, 501), index=pd.bdate_range('2023-01-02', periods=500), dtype=float)
    cutoff = str(series.index[-20].date())
    result = build_stock_trend(series, cutoff)
    daily_sma = series.loc[:cutoff].rolling(200).mean()
    assert 50 <= len(result['points']) <= 54
    assert result['points'][-1]['date'] == cutoff
    for point in result['points']:
        assert point['sma200'] == pytest.approx(daily_sma.loc[point['date']], abs=.005)
    assert result['points'][-1]['close'] == series.loc[cutoff]


def test_short_history_never_invents_a_200_day_average():
    series = pd.Series(range(1, 101), index=pd.bdate_range('2026-01-01', periods=100), dtype=float)
    result = build_stock_trend(series)
    assert all(point['sma200'] is None for point in result['points'])
    assert result['points'][-1]['date'] == str(series.index[-1].date())
    assert build_stock_trend(pd.Series(dtype=float)) is None


def test_snapshot_chart_endpoints_match_quotes_and_dates():
    payload = json.loads((Path(__file__).resolve().parents[1] / 'src/data/stage2Stocks.json').read_text())
    charts = 0
    for stock in payload['stocks']:
        trend = stock.get('trend1y')
        if trend is None:
            continue
        charts += 1
        points = trend['points']
        assert points[-1]['close'] == pytest.approx(stock['price'], abs=max(.02, stock['price'] * .0001))
        dates = [point['date'] for point in points]
        assert dates == sorted(set(dates))
        assert dates[-1] <= payload['asOfDate']
        assert 2 <= len(points) <= 263
        assert trend['years'] == 5
    assert charts > 0


def test_five_year_stage_chart_keeps_daily_sma_warmup_and_one_year_default():
    series=pd.Series(range(1,2001), index=pd.bdate_range('2019-01-01', periods=2000),dtype=float)
    cutoff=str(series.index[-10].date())
    trend=build_stock_trend(series,cutoff,years=5)
    assert trend['years']==5
    assert 259<=len(trend['points'])<=263
    expected=series.loc[:cutoff].rolling(200).mean()
    for point in trend['points']:
        assert point['sma200']==pytest.approx(expected.loc[point['date']],abs=.005)
    assert len(build_stock_trend(series,cutoff)['points'])<=54
    assert trend['points'][-1]['date']==cutoff
