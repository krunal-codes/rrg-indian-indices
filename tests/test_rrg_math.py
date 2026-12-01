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

from rrg_math import classify_quadrant, compute_rrg_style_series, convert_to_usd, distinct_pct_1d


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
    assert len(stocks) == 10
    assert all(s["provider"] == "Yahoo Finance" and s["currency"] == "INR" for s in stocks)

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


def test_multi_asset_ratios_terminal_and_crisis_payloads():
    ma = json.loads((ROOT / "src" / "data" / "multiAssetBootstrap.json").read_text())
    assert len(ma["global"]["instruments"]) == 15
    assert len(ma["india"]["instruments"]) == 14
    assert any(b["id"] == "SYNTH_60_40" for b in ma["global"]["benchmarks"])
    assert any(b["id"] == "INDIA_SYNTH_60_40" for b in ma["india"]["benchmarks"])
    india_ids = {i["id"] for i in ma["india"]["instruments"]}
    assert {"AMFI_LIQUID_143269", "AMFI_CORP_118987", "NIFTY_REITS_REALTY"}.issubset(india_ids)

    ratios = json.loads((ROOT / "src" / "data" / "crossAssetRatios.json").read_text())
    assert len(ratios["ratios"]) == 14
    for r in ratios["ratios"]:
        assert math.isfinite(r["currentValue"])
        assert 0.0 <= r["percentile"] <= 100.0
        assert r["trend"] in {"Uptrend", "Downtrend", "Neutral / Inflecting"}

    intel = json.loads((ROOT / "src" / "data" / "terminalIntelligence.json").read_text())
    assert len(intel["macro"]) >= 25
    assert len(intel["stressMonitor"]) == 8
    assert intel["regime"]["currentRegime"]
    assert len(intel["capitalFlows"]["etfTurnover"]) >= 4

    crisis = json.loads((ROOT / "src" / "data" / "crisisReplay.json").read_text())
    assert len(crisis["crises"]) == 10
    for c in crisis["crises"]:
        assert "pitMacro" in c and "subsequentOutcomes" in c
        for snap in c["rrgSnapshot"]:
            assert math.isfinite(snap["rsRatio"]) and math.isfinite(snap["rsMomentum"])
            assert snap["quadrant"] in {"Leading", "Weakening", "Lagging", "Improving"}


def test_distinct_pct_1d_ignores_trailing_ffill_repeats():
    idx = pd.date_range("2026-11-26", periods=4, freq="D")
    s = pd.Series([150.0, 151.5, 151.5, 151.5], index=idx)
    assert distinct_pct_1d(s) == 1.0
