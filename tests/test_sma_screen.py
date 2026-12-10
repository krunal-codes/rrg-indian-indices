"""Daily SMA screen counts actual observations without Stage 2 gates."""
from pathlib import Path
import sys
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from sma_screen import above_sma200_status
from generate_stage2_stocks import _analyze_stock_series


def series(values):
    return pd.Series(values, index=pd.bdate_range('2024-01-01', periods=len(values)), dtype=float)


def test_above_falling_sma_is_included_and_counts_from_daily_crossing():
    prices = series([200] * 100 + [100] * 100 + [160, 161])
    result = above_sma200_status(prices)
    assert prices.rolling(200).mean().iloc[-1] < prices.rolling(200).mean().iloc[-3]
    assert result['above200Sma'] is True
    assert result['daysAbove200Sma'] == 2
    assert result['above200SmaSince'] == str(prices.index[-2].date())
    assert result['above200SmaAsOf'] == str(prices.index[-1].date())
    assert result['above200SmaStartKnown'] is True


def test_reentry_resets_run_and_equal_close_does_not_pass():
    assert above_sma200_status(series([100] * 200))['above200Sma'] is False
    assert above_sma200_status(series([100] * 200))['daysAbove200Sma'] == 0
    result = above_sma200_status(series([100] * 200 + [110, 90, 110]))
    assert result['daysAbove200Sma'] == 1
    result = above_sma200_status(series([100] * 200 + [110, 90]))
    assert result['above200Sma'] is False
    assert result['above200SmaSince'] is None


@pytest.mark.parametrize('count', [0, 199])
def test_insufficient_history_is_unavailable(count):
    result = above_sma200_status(series([100] * count))
    assert result['above200Sma'] is None
    assert result['daysAbove200Sma'] is None


def test_history_beginning_above_sma_is_a_lower_bound_not_a_claimed_crossing():
    prices = series(range(1, 206))
    result = above_sma200_status(prices)
    assert result['daysAbove200Sma'] == 6
    assert result['above200SmaStartKnown'] is False


def test_custom_stock_analysis_supplies_independent_sma_screen_fields():
    prices = series([200] * 150 + [100] * 100 + [160, 161])
    row = _analyze_stock_series('TEST', prices, prices.resample('W-FRI').last(),
                                dict(name='Test', sector='Test', subIndustry='Test'))
    assert row['stage'] != 'Stage 2'
    assert row['above200Sma'] is True
    assert row['daysAbove200Sma'] == 2
