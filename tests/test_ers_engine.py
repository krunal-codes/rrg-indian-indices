"""Unit tests for the Emerging Stock Leaders (ERS) quantitative scoring engine."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ers_engine import (
    ErsConfig,
    classify_opportunity,
    completed_weekly_frame,
    completed_weekly_series,
    compute_ers_for_week,
    percentile_rank_series,
    relative_return_pct,
)


def test_relative_return_formula_matches_example():
    # Stock 12W return +25%, Benchmark 12W return +5% -> (1.25 / 1.05 - 1) * 100 = 19.0476%
    rs = relative_return_pct(125.0, 100.0, 105.0, 100.0)
    assert rs is not None
    assert round(rs, 2) == 19.05


def test_relative_return_handles_invalid_inputs():
    assert relative_return_pct(100.0, 0.0, 100.0, 100.0) is None
    assert relative_return_pct(100.0, 100.0, 100.0, -5.0) is None
    assert relative_return_pct(float("nan"), 100.0, 100.0, 100.0) is None


def test_percentile_rank_ties_and_missing_data():
    s = pd.Series([10.0, 20.0, 20.0, 30.0, np.nan], index=["A", "B", "C", "D", "E"])
    p = percentile_rank_series(s)
    assert p["A"] == pytest.approx(0.0)
    assert p["B"] == pytest.approx(50.0)
    assert p["C"] == pytest.approx(50.0)
    assert p["D"] == pytest.approx(100.0)
    assert pd.isna(p["E"])


def test_percentile_rank_single_item():
    s = pd.Series([15.0], index=["ONLY"])
    p = percentile_rank_series(s)
    assert p["ONLY"] == pytest.approx(50.0)


def test_opportunity_classification_and_zero_boundaries():
    assert classify_opportunity(5.0, 2.0) == "Emerging Leader"
    assert classify_opportunity(-5.0, 2.0) == "Early Recovery"
    assert classify_opportunity(5.0, -2.0) == "Losing Momentum"
    assert classify_opportunity(-5.0, -2.0) == "Underperformer"
    assert classify_opportunity(0.0, 2.0) == "Neutral"
    assert classify_opportunity(5.0, 0.0) == "Neutral"
    assert classify_opportunity(0.0, 0.0) == "Neutral"


def test_completed_weekly_series_excludes_incomplete_week_and_handles_holiday():
    # Week 1: Mon 2026-12-07 .. Fri 2026-12-11 (Friday present)
    # Week 2: Mon 2026-12-14 .. Thu 2026-12-17 (Thursday only, Friday 2026-12-18 not yet reached)
    dates = pd.to_datetime(
        ["2026-12-07", "2026-12-08", "2026-12-11", "2026-12-14", "2026-12-17"]
    )
    daily = pd.Series([100, 101, 105, 106, 108], index=dates, dtype=float)

    # On Thursday 2026-12-17, Week 2 is incomplete -> only 2026-12-11 returned
    w_thu = completed_weekly_series(daily, reference_date="2026-12-17")
    assert list(w_thu.index.strftime("%Y-%m-%d")) == ["2026-12-11"]
    assert w_thu.iloc[0] == 105.0

    # On Saturday 2026-12-19 (e.g. if Friday 2026-12-18 was a market holiday), Week 2 is completed using Thu 2026-12-17
    w_sat = completed_weekly_series(daily, reference_date="2026-12-19")
    assert list(w_sat.index.strftime("%Y-%m-%d")) == ["2026-12-11", "2026-12-17"]
    assert w_sat.iloc[1] == 108.0


def test_ers_acceleration_and_composite_score():
    # 13 weekly closes (indices 0..12)
    dates = pd.date_range("2026-09-04", periods=13, freq="W-FRI")
    bench = pd.Series([100.0] * 13, index=dates)  # Flat benchmark (0% return in every period)

    # Stock A: P1=+2%, P2=+6%, P3=+15%
    p0 = 100.0
    p4 = p0 * 1.02
    p8 = p4 * 1.06
    p12 = p8 * 1.15
    vals_a = np.linspace(p0, p4, 5).tolist()[:-1] + np.linspace(p4, p8, 5).tolist()[:-1] + np.linspace(p8, p12, 5).tolist()

    # Stock B: flat 0%
    vals_b = [100.0] * 13

    # Stock C: insufficient history (NaN at t=0)
    vals_c = [np.nan] * 3 + [100.0] * 10

    weekly_df = pd.DataFrame({"A": vals_a, "B": vals_b, "C": vals_c}, index=dates)
    cfg = ErsConfig()
    res = compute_ers_for_week(weekly_df, bench, week_idx=12, cfg=cfg)

    assert set(res["symbol"]) == {"A", "B"}  # C excluded due to insufficient history
    row_a = res.loc[res["symbol"] == "A"].iloc[0]
    assert row_a["rs_p1"] == pytest.approx(2.0, abs=1e-3)
    assert row_a["rs_p2"] == pytest.approx(6.0, abs=1e-3)
    assert row_a["rs_p3"] == pytest.approx(15.0, abs=1e-3)
    assert row_a["prev_accel"] == pytest.approx(4.0, abs=1e-3)
    assert row_a["latest_accel"] == pytest.approx(9.0, abs=1e-3)
    assert row_a["weighted_accel"] == pytest.approx(7.5, abs=1e-3)
    assert row_a["rs_score"] == pytest.approx(100.0)
    assert row_a["accel_score"] == pytest.approx(100.0)
    assert row_a["ers_score"] == pytest.approx(100.0)
    assert row_a["opportunity_category"] == "Emerging Leader"

    row_b = res.loc[res["symbol"] == "B"].iloc[0]
    assert row_b["ers_score"] == pytest.approx(0.0)
    assert row_b["opportunity_category"] == "Neutral"


def test_weight_validation_must_sum_to_one():
    with pytest.raises(ValueError):
        ErsConfig(rs_weight=0.6, accel_weight=0.6).validate()
    with pytest.raises(ValueError):
        ErsConfig(latest_accel_weight=0.8, prev_accel_weight=0.1).validate()


def test_completed_weekly_frame_alignment():
    dates = pd.date_range("2026-09-01", periods=25, freq="B")
    bench = pd.Series(np.linspace(100, 110, len(dates)), index=dates)
    stocks = pd.DataFrame({"S1": np.linspace(50, 60, len(dates))}, index=dates)
    w_df, w_bench = completed_weekly_frame(stocks, bench, reference_date=dates[-1])
    assert len(w_df) == len(w_bench)
    assert list(w_df.index) == list(w_bench.index)
