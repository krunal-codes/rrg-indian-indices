"""Integration tests for ERS storage, versioning, failure recovery, and representative stock verification."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ers_data import load_benchmark_series, load_daily_prices
from ers_engine import ErsConfig, completed_weekly_frame
from ers_pipeline import get_ers_snapshot, get_ers_stock_detail, run_ers_refresh
from ers_store import get_latest_refresh_log, get_stored_dates, load_week_scores, upsert_weekly_scores


def test_store_prevents_duplicate_snapshots_and_preserves_versions(tmp_path):
    db = tmp_path / "ers_test.db"
    df1 = pd.DataFrame(
        [
            {
                "calc_date": "2026-12-11",
                "symbol": "TESTA",
                "benchmark": "NIFTY_500_TRI",
                "universe_id": "india_eq_500_50000",
                "config_version": "v1_rs50_ac50_la70_pa30",
                "price": 100.0,
                "market_cap_cr": 1500.0,
                "liquidity_cr": 5.0,
                "dist_200dma_pct": 10.0,
                "above_200dma": 1,
                "stock_ret_12w": 20.0,
                "bench_ret_12w": 5.0,
                "raw_rs_12w": 14.29,
                "rs_p1": 2.0,
                "rs_p2": 5.0,
                "rs_p3": 7.0,
                "prev_accel": 3.0,
                "latest_accel": 2.0,
                "weighted_accel": 2.3,
                "rs_score": 80.0,
                "accel_score": 70.0,
                "ers_score": 75.0,
                "opportunity_category": "Emerging Leader",
                "stage_label": "Pre-Stage 2",
                "sector": "Unclassified",
                "industry": "Unclassified",
                "sub_industry": "Unclassified",
                "classification_available": 0,
            }
        ]
    )
    upsert_weekly_scores(df1, db_path=db)
    upsert_weekly_scores(df1, db_path=db)  # Duplicate insert
    rows = load_week_scores("2026-12-11", "v1_rs50_ac50_la70_pa30", "india_eq_500_50000", db_path=db)
    assert len(rows) == 1
    assert rows[0]["classification_available"] == 0
    assert rows[0]["ers_score"] == 75.0

    # Different config version does not overwrite v1
    df2 = df1.copy()
    df2["config_version"] = "v1_rs70_ac30_la70_pa30"
    df2["ers_score"] = 77.0
    upsert_weekly_scores(df2, db_path=db)
    assert len(load_week_scores("2026-12-11", "v1_rs50_ac50_la70_pa30", "india_eq_500_50000", db_path=db)) == 1
    assert len(load_week_scores("2026-12-11", "v1_rs70_ac30_la70_pa30", "india_eq_500_50000", db_path=db)) == 1


def test_refresh_failure_retains_last_valid_results(tmp_path, monkeypatch):
    db = tmp_path / "ers_fail.db"
    # Seed valid week
    res = run_ers_refresh(backfill_weeks=2, refresh_benchmark=False, db_path=db)
    assert res["ok"] is True
    dates_before = get_stored_dates("v1_rs50_ac50_la70_pa30", "india_eq_500_50000", db_path=db)
    assert len(dates_before) >= 1

    # Simulate failure on next refresh
    import ers_pipeline
    monkeypatch.setattr(ers_pipeline, "load_benchmark_series", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("Simulated outage")))
    with pytest.raises(RuntimeError, match="Simulated outage"):
        run_ers_refresh(backfill_weeks=2, refresh_benchmark=False, db_path=db)

    log = get_latest_refresh_log(db_path=db)
    assert log is not None
    assert log["status"] == "failed"
    assert log["lastSuccess"] is not None
    assert get_stored_dates("v1_rs50_ac50_la70_pa30", "india_eq_500_50000", db_path=db) == dates_before


def test_manual_verification_of_representative_stock_against_raw_prices():
    """Verify the top-ranked stock in the live ERS DB matches independent raw price math."""
    snap = get_ers_snapshot()
    assert snap["summary"]["totalEligible"] > 1000
    top = snap["stocks"][0]
    sym = top["symbol"]
    calc_date = snap["asOfDate"]

    bench_daily = load_benchmark_series("NIFTY_500_TRI", refresh=False)
    daily_prices = load_daily_prices()
    w_stocks, w_bench = completed_weekly_frame(daily_prices[[sym]], bench_daily, reference_date=calc_date)

    # Independent 13-point calculation
    s_13 = w_stocks[sym].tail(13).to_numpy(dtype=float)
    b_13 = w_bench.tail(13).to_numpy(dtype=float)
    expected_rs12w = ((s_13[12] / s_13[0]) / (b_13[12] / b_13[0]) - 1.0) * 100.0
    expected_p1 = ((s_13[4] / s_13[0]) / (b_13[4] / b_13[0]) - 1.0) * 100.0
    expected_p2 = ((s_13[8] / s_13[4]) / (b_13[8] / b_13[4]) - 1.0) * 100.0
    expected_p3 = ((s_13[12] / s_13[8]) / (b_13[12] / b_13[8]) - 1.0) * 100.0
    expected_wa = 0.70 * (expected_p3 - expected_p2) + 0.30 * (expected_p2 - expected_p1)

    assert top["rawRs12w"] == pytest.approx(expected_rs12w, abs=0.02)
    assert top["rsP1"] == pytest.approx(expected_p1, abs=0.02)
    assert top["rsP2"] == pytest.approx(expected_p2, abs=0.02)
    assert top["rsP3"] == pytest.approx(expected_p3, abs=0.02)
    assert top["weightedAccel"] == pytest.approx(expected_wa, abs=0.02)

    detail = get_ers_stock_detail(sym, weeks=26)
    assert detail["symbol"] == sym
    assert len(detail["history"]) >= 10
    assert len(detail["normalizedPerformance"]) >= 10
