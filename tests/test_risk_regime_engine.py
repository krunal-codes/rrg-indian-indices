"""Stage 2+4 unit tests for Indian Market Risk Regime composite math, alignment, scoring & anti-lookahead."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from risk_regime_engine import (  # noqa: E402
    DEFAULT_BASKETS,
    build_composite_series,
    build_regime_explanation,
    classify_risk_regime,
    compute_timeframe_payload,
    score_basket_quadrant,
)


def test_weight_validation_and_missing_columns():
    dates = pd.date_range("2024-01-31", periods=4, freq="ME")
    df = pd.DataFrame({"A": [100.0, 110.0, 121.0, 133.1], "B": [200.0, 200.0, 220.0, 242.0]}, index=dates)
    with pytest.raises(ValueError, match="sum to 100%"):
        build_composite_series(df, {"A": 0.6, "B": 0.5})
    with pytest.raises(ValueError, match="Missing constituent"):
        build_composite_series(df, {"A": 0.5, "MISSING": 0.5})


def test_composite_decimal_return_compounding_vs_raw_price_average():
    # Two constituents with vastly different base prices (10000 vs 100)
    # Month 1->2: A +10%, B +0% -> equal-wt 50/50 return = +5.0% -> index = 105.0
    # Month 2->3: A +0%, B +20% -> equal-wt 50/50 return = +10.0% -> index = 105 * 1.10 = 115.5
    dates = pd.date_range("2024-01-31", periods=3, freq="ME")
    df = pd.DataFrame(
        {
            "A": [10000.0, 11000.0, 11000.0],
            "B": [100.0, 100.0, 120.0],
        },
        index=dates,
    )
    comp, contribs, notes = build_composite_series(df, {"A": 0.5, "B": 0.5}, base_value=100.0)
    assert notes == []
    assert len(comp) == 3
    assert math.isclose(comp.iloc[0], 100.0, rel_tol=1e-9)
    assert math.isclose(comp.iloc[1], 105.0, rel_tol=1e-9)
    assert math.isclose(comp.iloc[2], 115.5, rel_tol=1e-9)
    assert math.isclose(contribs["A"].iloc[0], 0.05, rel_tol=1e-9)
    assert math.isclose(contribs["B"].iloc[1], 0.10, rel_tol=1e-9)


def test_missing_data_is_not_filled_with_zero_and_emits_coverage_note():
    dates = pd.date_range("2024-01-31", periods=5, freq="ME")
    df = pd.DataFrame(
        {
            "EARLY": [100.0, 110.0, 120.0, 132.0, 145.2],
            "LATE": [np.nan, np.nan, 500.0, 550.0, 605.0],
        },
        index=dates,
    )
    comp, contribs, notes = build_composite_series(df, {"EARLY": 0.5, "LATE": 0.5}, base_value=100.0)
    assert len(notes) == 1 and "LATE" in notes[0]
    # Common start is 2024-03-31 -> returns computed only for Apr & May -> 3 index levels
    assert comp.index[0] == pd.Timestamp("2024-03-31")
    assert len(comp) == 3
    assert len(contribs) == 2
    assert math.isclose(comp.iloc[1], 110.0, rel_tol=1e-9)
    assert math.isclose(comp.iloc[2], 121.0, rel_tol=1e-9)


def test_default_basket_weights_sum_strictly_to_one():
    assert len(DEFAULT_BASKETS) == 4  # Silver excluded
    assert all("SILVER" not in b["id"] for b in DEFAULT_BASKETS)
    for b in DEFAULT_BASKETS:
        total = sum(c["weight"] for c in b["constituents"])
        assert math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9), b["id"]


def test_scoring_matrix_and_all_regime_thresholds():
    expected_regimes = {
        8: "Risk-On",
        7: "Risk-On",
        6: "Risk-On",
        5: "Risk-On",
        4: "Mild Risk-On",
        3: "Mild Risk-On",
        2: "Mild Risk-On",
        1: "Neutral / Mixed",
        0: "Neutral / Mixed",
        -1: "Neutral / Mixed",
        -2: "Mild Risk-Off",
        -3: "Mild Risk-Off",
        -4: "Mild Risk-Off",
        -5: "Risk-Off",
        -6: "Risk-Off",
        -7: "Risk-Off",
        -8: "Risk-Off",
    }
    for s, reg in expected_regimes.items():
        got, interp = classify_risk_regime(s)
        assert got == reg
        assert len(interp) > 10

    assert score_basket_quadrant("Leading", "risk_on_asset") == 2
    assert score_basket_quadrant("Improving", "risk_on_asset") == 1
    assert score_basket_quadrant("Weakening", "risk_on_asset") == -1
    assert score_basket_quadrant("Lagging", "risk_on_asset") == -2

    assert score_basket_quadrant("Leading", "defensive_asset") == -2
    assert score_basket_quadrant("Improving", "defensive_asset") == -1
    assert score_basket_quadrant("Weakening", "defensive_asset") == 1
    assert score_basket_quadrant("Lagging", "defensive_asset") == 2

    txt = build_regime_explanation(
        "Risk-On",
        8,
        {"RISK_APPETITE": "Leading", "CYCLICALS": "Leading", "DEFENSIVES": "Lagging", "GOLD_ETF": "Lagging"},
    )
    assert "Score +8/8" in txt and "Risk Appetite is Leading" in txt and "Gold ETF is Lagging" in txt


def test_anti_lookahead_incomplete_month_and_forward_window():
    # Build 42 completed months (Jan 2020 - Jun 2023) + 1 partial July day (2023-07-05)
    bdays = pd.bdate_range("2020-01-01", "2023-07-05")
    t = np.arange(len(bdays), dtype=float)
    cols = {
        "NIFTY_50_TRI": 100.0 + 0.05 * t,
        "NIFTY_MIDCAP_150_TRI": 100.0 + 0.08 * t,
        "NIFTY_SMALLCAP_250_TRI": 100.0 + 0.09 * t,
        "NIFTY_BANK_TRI": 100.0 + 0.07 * t,
        "NIFTY_AUTO_TRI": 100.0 + 0.07 * t,
        "NIFTY_METAL_TRI": 100.0 + 0.06 * t,
        "NIFTY_REALTY_TRI": 100.0 + 0.06 * t,
        "NIFTY_INDIA_MANUFACTURING_TRI": 100.0 + 0.07 * t,
        "NIFTY_CAPITAL_GOODS_TRI": 100.0 + 0.07 * t,
        "NIFTY_FMCG_TRI": 100.0 + 0.03 * t,
        "NIFTY_PHARMA_TRI": 100.0 + 0.03 * t,
        "NIFTY100_LOW_VOLATILITY_30_TRI": 100.0 + 0.03 * t,
        "GOLD_BEES_TR": 100.0 + 0.02 * t,
        "INDIA_VIX": np.full(len(bdays), 14.0),
    }
    daily = pd.DataFrame(cols, index=bdays)
    payload = compute_timeframe_payload(daily, timeframe="monthly")

    # Confirmed date must be 30th Jun 2023 (never partial Jul 2023!)
    assert payload["summary"]["confirmedIsoDate"] == "2023-06-30"
    assert payload["summary"]["provisional"] is not None
    assert payload["summary"]["provisional"]["isPartial"] is True
    assert payload["summary"]["provisional"]["isoDate"] == "2023-07-31"
    # Backtest only counts confirmed months
    conf_months = [r for r in payload["timeline"] if not r["isPartial"]]
    assert payload["backtest"]["fullSample"]["monthsAnalyzed"] == len(conf_months)
