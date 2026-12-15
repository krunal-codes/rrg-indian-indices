"""ATH mini charts show the real previous peak and the current observed quote."""
import json
from pathlib import Path
import sys
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ath_trend import build_ath_trend


def test_long_base_history_is_not_truncated_to_two_years():
    series = pd.Series(range(1, 3001), index=pd.bdate_range('2015-01-01', periods=3000), dtype=float)
    result = build_ath_trend(series, '2016-03', as_of='2026-01-07')
    assert result['points'][0]['date'].startswith('2016-01')
    assert result['points'][-1]['date'] == '2026-01-07'
    assert len(result['points']) > 100
    assert result['points'][-1]['close'] == series.loc['2026-01-07']


def test_empty_history_is_unavailable():
    assert build_ath_trend(pd.Series(dtype=float), '2020-01') is None


def test_snapshot_quotes_and_peak_markers_match_dated_history():
    payload = json.loads((Path(__file__).resolve().parents[1] / 'src/data/athBreakouts.json').read_text())
    for stock in payload['stocks']:
        points = stock['athTrend']['points']
        peak = next((point for point in points if point['date'].startswith(stock['priorAthMonth'])), None)
        if peak:
            assert peak['close'] == pytest.approx(stock['priorAth'], abs=.02)
        else:
            assert stock['priorAthMonth'] < points[0]['date'][:7]  # Actual prior peak is outside the ten-year window.
        assert points[-1]['close'] == pytest.approx(stock['currentPrice'], abs=.02)
        assert points[-1]['date'] <= payload['asOfDate']
        dates = [point['date'] for point in points]
        assert dates == sorted(set(dates))


def test_recent_peak_still_shows_ten_years_and_short_listings_are_not_extended():
    series=pd.Series(range(1,3101), index=pd.bdate_range('2015-01-01', periods=3100), dtype=float)
    trend=build_ath_trend(series, '2025-12', as_of='2026-01-07')
    assert trend['points'][0]['date'].startswith('2016-01')
    short=series.loc['2024-01-01':]
    trend=build_ath_trend(short, '2025-12', as_of='2026-01-07')
    assert trend['points'][0]['date'].startswith('2024-01')
    assert all(point['date']<='2026-01-07' for point in trend['points'])
