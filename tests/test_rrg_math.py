"""Automated unit & integrity tests for RRG-style math, FX normalization, and generated payloads."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from rrg_math import (
    classify_market_phase,
    classify_quadrant,
    compute_nifty500_phase_series,
    compute_rotation_analytics,
    compute_rotation_heading,
    compute_rrg_style_series,
    compute_stocks_above_dma_series,
    convert_to_usd,
    distinct_pct_1d,
)


def test_classify_quadrant_handles_boundaries_consistently():
    assert classify_quadrant(100.0, 100.0) == "Leading"
    assert classify_quadrant(105.0, 100.0) == "Leading"
    assert classify_quadrant(100.0, 99.99) == "Weakening"
    assert classify_quadrant(99.99, 99.99) == "Lagging"
    assert classify_quadrant(99.99, 100.0) == "Improving"


def test_compute_rrg_style_series_exact_sma_formula():
    idx = pd.date_range("2020-01-31", periods=50, freq="ME")
    bench = pd.Series(np.full(50, 100.0), index=idx)
    market = pd.Series(np.linspace(100.0, 150.0, 50), index=idx)

    ratio, mom, is_short = compute_rrg_style_series(market, bench)
    assert is_short is False

    rs = 100.0 * (market / bench)
    expected_ratio = (rs.rolling(10).mean() / rs.rolling(30).mean()) * 100.0
    expected_mom = (expected_ratio / expected_ratio.rolling(9).mean()) * 100.0

    valid_idx = ratio.dropna().index
    assert np.allclose(ratio.loc[valid_idx], expected_ratio.loc[valid_idx])
    valid_m = mom.dropna().index
    assert np.allclose(mom.loc[valid_m], expected_mom.loc[valid_m])


def test_compute_rrg_style_series_flags_short_history():
    idx = pd.date_range("2024-01-31", periods=28, freq="ME")
    bench = pd.Series(np.linspace(100, 120, 28), index=idx)
    market = pd.Series(np.linspace(100, 140, 28), index=idx)
    ratio, mom, is_short = compute_rrg_style_series(market, bench)
    assert is_short is True
    assert ratio.dropna().shape[0] > 0
    assert mom.dropna().shape[0] > 0


def test_convert_to_usd_supports_both_quote_directions():
    idx = pd.date_range("2025-01-31", periods=3, freq="ME")
    local_eur = pd.Series([100.0, 110.0, 120.0], index=idx)
    eurusd = pd.Series([1.10, 1.05, 1.20], index=idx)
    usd_from_eur = convert_to_usd(local_eur, eurusd, "USD_PER_LOCAL")
    assert np.allclose(usd_from_eur.values, [110.0, 115.5, 144.0])

    local_inr = pd.Series([8000.0, 8500.0, 9000.0], index=idx)
    usdinr = pd.Series([80.0, 85.0, 90.0], index=idx)
    usd_from_inr = convert_to_usd(local_inr, usdinr, "LOCAL_PER_USD")
    assert np.allclose(usd_from_inr.values, [100.0, 100.0, 100.0])


def test_generated_bootstraps_have_real_metadata_and_no_nans():
    india = json.loads((ROOT / "src" / "data" / "indianIndicesBootstrap.json").read_text())
    world = json.loads((ROOT / "src" / "data" / "worldIndicesBootstrap.json").read_text())

    stocks = [i for i in india["instruments"] if i["assetType"] == "Stock"]
    assert len(stocks) == 33
    assert all(s["provider"] == "Yahoo Finance" and s["currency"] == "INR" for s in stocks)
    fmcg_ids = {s["id"] for s in stocks if s["watchlist"] == "FMCG Leaders"}
    assert {"ITC_NS", "HINDUNILVR_NS", "NESTLEIND_NS", "BRITANNIA_NS"}.issubset(fmcg_ids)
    itc = next(s for s in stocks if s["id"] == "ITC_NS")
    assert "NIFTY_FMCG" in itc.get("seriesByBenchmark", {})

    etf_ids = {i["id"] for i in india["instruments"] if i["assetType"] == "ETF"}
    assert {"GOLD_BEES", "SILVER_BEES"}.issubset(etf_ids)

    ai_cat = next(i for i in india["instruments"] if i["id"] == "NIFTY_AI_CATALYSTS")
    assert ai_cat["dataStatus"] == "short_window"

    assert len(world["instruments"]) == 51
    assert "benchmarksLocal" in world
    for inst in world["instruments"]:
        assert "localSeries" in inst
        assert inst["returnBasis"] in {"PR", "TR", "ETF", "FX", "FUT"}
        for tf in ("weekly", "monthly"):
            for pt in inst["series"][tf]:
                assert math.isfinite(pt["rsRatio"]) and math.isfinite(pt["rsMomentum"]) and math.isfinite(pt["price"])


def test_terminal_and_crisis_payloads():
    intel = json.loads((ROOT / "src" / "data" / "terminalIntelligence.json").read_text())
    assert len(intel["indicators"]) >= 12
    flows = intel["institutionalFlows"]
    assert len(flows["cumulativeHorizons"]) == 5
    assert "nseStockDisclosures" not in flows
    nsdl_sec = flows["nsdlSectorFpi"]
    assert nsdl_sec["fortnightsCount"] >= 20
    assert len(nsdl_sec["sectors"]) >= 20
    for sec in nsdl_sec["sectors"]:
        assert len(sec["series"]) == nsdl_sec["fortnightsCount"]
        assert isinstance(sec["matchedRrgIds"], list)
    assert len(flows["nsdlMonthly2026"]) >= 10
    assert len(flows["nsdlDailyMtd"]) >= 1
    mr = intel["marketRisk"]
    assert len(mr["globalStress"]) >= 2 and len(mr["indianStress"]) >= 2
    assert len(mr["valuations"]) == 4
    assert mr["regimeLabel"].startswith(("1.", "2.", "3.", "4.", "5."))
    nb = mr["breadth"].get("nifty500Above200Dma")
    assert nb is not None and nb["constituentCount"] == 500 and len(nb["series"]) >= 2000
    by_idx = mr["breadth"].get("byIndex", {})
    assert set(by_idx.keys()) == {"NIFTY_500", "NIFTY_50", "NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250"}
    assert by_idx["NIFTY_50"]["constituentCount"] == 50
    assert by_idx["NIFTY_MIDCAP_150"]["constituentCount"] == 150
    assert by_idx["NIFTY_SMALLCAP_250"]["constituentCount"] == 250
    for pt in nb["series"]:
        assert 0 <= pt["aboveCount"] <= pt["evaluatedCount"]

    np5 = intel.get("nifty500Phase")
    assert np5 is not None and len(np5["series"]) >= 2000
    assert np5["currentPhase"] in {"Trending Market", "Sideways Market", "Distribution Phase", "Downtrend"}
    assert np5["latestSma200"] > 0 and np5["latestClose"] > 0

    rot = intel.get("rotationIntelligence")
    assert rot is not None and rot["benchmark"] == "NIFTY 50"
    assert rot["rotationCharacter"]["timeframe"] == "Monthly RRG"
    assert len(rot["sectors"]) >= 30
    for sr in rot["sectors"]:
        assert 0.0 <= sr["headingDeg"] < 360.0
        assert sr["quadrant"] in {"Leading", "Weakening", "Lagging", "Improving"}

    crisis = json.loads((ROOT / "src" / "data" / "crisisReplay.json").read_text())
    assert len(crisis["crises"]) == 5
    for c in crisis["crises"]:
        assert "pitMacro" in c and "subsequentOutcomes" in c
        for snap in c["rrgSnapshot"]:
            assert math.isfinite(snap["rsRatio"]) and math.isfinite(snap["rsMomentum"])
            assert snap["quadrant"] in {"Leading", "Weakening", "Lagging", "Improving"}


def test_distinct_pct_1d_ignores_trailing_ffill_repeats():
    idx = pd.date_range("2026-11-26", periods=4, freq="D")
    s = pd.Series([150.0, 151.5, 151.5, 151.5], index=idx)
    assert distinct_pct_1d(s) == 1.0


def test_compute_stocks_above_dma_series_counts_correctly_and_handles_short_histories():
    idx = pd.date_range("2026-01-01", periods=10, freq="B")
    df = pd.DataFrame(
        {
            "UP.NS": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19],      # always above 5-DMA from day 5
            "DOWN.NS": [20, 19, 18, 17, 16, 15, 14, 13, 12, 11],    # always below 5-DMA from day 5
            "LATE.NS": [np.nan, np.nan, np.nan, np.nan, 10, 10, 10, 10, 11, 12],  # 5-DMA valid only on last 2 days
        },
        index=idx,
    )
    res = compute_stocks_above_dma_series(df, window=5, min_coverage=2)
    # First 4 days have <5 valid points for all stocks -> skipped (6 output rows)
    assert len(res) == 6
    # Early days evaluate 2 stocks (UP above, DOWN below)
    assert res[0]["aboveCount"] == 1
    assert res[0]["evaluatedCount"] == 2
    # Last 2 days evaluate 3 stocks (UP + LATE above, DOWN below)
    assert res[-1]["aboveCount"] == 2
    assert res[-1]["evaluatedCount"] == 3


def test_classify_market_phase_all_four_regimes():
    assert classify_market_phase(10.0, 2.0, 2.5, 4.0, 22000, 20000, -1.0, 10.0) == "Trending Market"
    assert classify_market_phase(1.0, 0.2, -1.0, -2.0, 22500, 22000, -6.0, -3.5) == "Distribution Phase"
    assert classify_market_phase(-8.0, -0.5, -1.5, -4.0, 21000, 22500, -14.0, -10.0) == "Downtrend"
    assert classify_market_phase(1.5, 0.05, 0.1, 0.5, 22050, 22000, -2.0, 0.5) == "Sideways Market"

    idx = pd.date_range("2024-01-01", periods=300, freq="B")
    s_up = pd.Series(np.linspace(18000, 24000, 300), index=idx)
    res_up = compute_nifty500_phase_series(s_up)
    assert res_up is not None and res_up["currentPhase"] == "Trending Market"


def test_rotation_heading_and_analytics_exclude_partial_and_detect_transition():
    # North (+dy) = 0 deg, East (+dx) = 90 deg, South (-dy) = 180 deg, SW = 225 deg
    assert compute_rotation_heading(0.0, 1.0) == 0.0
    assert compute_rotation_heading(1.0, 0.0) == 90.0
    assert compute_rotation_heading(0.0, -1.0) == 180.0
    assert compute_rotation_heading(-1.0, -1.0) == 225.0

    weekly = [
        {"date": "6th Nov 2026", "rsRatio": 98.0, "rsMomentum": 100.2},
        {"date": "13th Nov 2026", "rsRatio": 99.0, "rsMomentum": 100.8},
        {"date": "20th Nov 2026", "rsRatio": 99.7, "rsMomentum": 101.3},
        {"date": "27th Nov 2026", "rsRatio": 100.6, "rsMomentum": 102.2},
        {"date": "1st Dec 2026", "rsRatio": 98.0, "rsMomentum": 98.0, "isPartial": True},
    ]
    res = compute_rotation_analytics(weekly)
    assert res is not None
    assert res["asOfCompletedDate"] == "27th Nov 2026"
    assert res["quadrant"] == "Leading" and res["prevQuadrant"] == "Improving"
    assert 0.0 < res["headingDeg"] <= 90.0
    assert res["neStreakWeeks"] == 3
    assert "Improving → Leading" in res["patterns"]
    assert "Persistent NE Heading" in res["patterns"]
