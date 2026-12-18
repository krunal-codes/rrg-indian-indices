"""Weekly calculation, backfill, and query pipeline for Emerging Stock Leaders (ERS)."""
from __future__ import annotations

import math
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ers_data import (
    SUPPORTED_BENCHMARKS,
    load_benchmark_series,
    load_daily_prices,
    load_daily_volumes,
    load_stock_master,
)
from ers_engine import (
    ErsConfig,
    completed_weekly_frame,
    compute_ers_for_week,
    load_ers_config,
)
from ers_store import (
    DEFAULT_DB_PATH,
    get_connection,
    get_latest_refresh_log,
    get_stored_dates,
    init_db,
    load_symbol_history,
    load_week_scores,
    log_refresh_finish,
    log_refresh_start,
    save_config_version,
    upsert_weekly_scores,
)


def _compute_200dma_metrics(daily_prices: pd.DataFrame, ref_date: pd.Timestamp) -> tuple[dict[str, float], dict[str, int]]:
    sub = daily_prices.loc[daily_prices.index <= ref_date]
    if len(sub) < 200:
        return {}, {}
    tail = sub.tail(220)
    sma200 = tail.rolling(200, min_periods=150).mean().iloc[-1]
    last_close = tail.ffill(limit=5).iloc[-1]
    dist_map: dict[str, float] = {}
    above_map: dict[str, int] = {}
    for sym in sub.columns:
        c = last_close.get(sym)
        m = sma200.get(sym)
        if pd.notna(c) and pd.notna(m) and m > 0:
            dist_map[sym] = round((float(c) / float(m) - 1.0) * 100.0, 2)
            above_map[sym] = 1 if float(c) > float(m) else 0
    return dist_map, above_map


def _compute_liquidity_cr(daily_prices: pd.DataFrame, daily_volumes: pd.DataFrame, ref_date: pd.Timestamp) -> dict[str, float]:
    if daily_volumes.empty:
        return {}
    p = daily_prices.loc[daily_prices.index <= ref_date].tail(20)
    v = daily_volumes.loc[daily_volumes.index <= ref_date].tail(20)
    common = [c for c in p.columns if c in v.columns]
    if not common:
        return {}
    turnover_cr = (p[common] * v[common]).mean(skipna=True) / 1e7
    return {sym: round(float(val), 4) for sym, val in turnover_cr.items() if pd.notna(val) and math.isfinite(float(val))}


def filter_eligible_symbols(
    symbols: list[str],
    master: dict[str, dict[str, Any]],
    cfg: ErsConfig,
    liquidity_map: dict[str, float] | None = None,
) -> set[str]:
    eligible: set[str] = set()
    for sym in symbols:
        meta = master.get(sym)
        if cfg.exclude_non_equity:
            if meta and not meta.get("is_equity", True):
                continue
        mcap = meta.get("market_cap_cr") if meta else None
        if cfg.min_market_cap_cr is not None or cfg.max_market_cap_cr is not None:
            if mcap is None:
                continue
            if cfg.min_market_cap_cr is not None and mcap < cfg.min_market_cap_cr:
                continue
            if cfg.max_market_cap_cr is not None and mcap > cfg.max_market_cap_cr:
                continue
        if cfg.min_liquidity_cr > 0 and liquidity_map is not None:
            liq = liquidity_map.get(sym)
            if liq is None or liq < cfg.min_liquidity_cr:
                continue
        eligible.add(sym)
    return eligible


def run_ers_refresh(
    cfg: ErsConfig | None = None,
    backfill_weeks: int = 156,
    refresh_benchmark: bool = False,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Run incremental weekly ERS calculation (and backfill missing weeks up to `backfill_weeks`)."""
    t0 = time.monotonic()
    cfg = cfg or load_ers_config()
    cfg.validate()
    version = cfg.canonical_version()
    init_db(db_path)
    save_config_version(version, asdict(cfg), db_path=db_path)
    log_id = log_refresh_start(cfg.universe_id, version, db_path=db_path)

    try:
        bench_daily = load_benchmark_series(cfg.benchmark, refresh=refresh_benchmark)
        daily_prices = load_daily_prices()
        daily_volumes = load_daily_volumes()
        master = load_stock_master()

        ref_date = min(pd.Timestamp(bench_daily.index.max()), pd.Timestamp(daily_prices.index.max()))
        weekly_stocks, weekly_bench = completed_weekly_frame(daily_prices, bench_daily, reference_date=ref_date)
        if len(weekly_bench) < 13:
            raise RuntimeError(f"Insufficient completed weekly benchmark observations ({len(weekly_bench)} < 13).")

        liquidity_map = _compute_liquidity_cr(daily_prices, daily_volumes, ref_date)
        eligible_syms = filter_eligible_symbols(list(weekly_stocks.columns), master, cfg, liquidity_map)
        if not eligible_syms:
            raise RuntimeError("No eligible stocks found under current universe configuration.")

        existing_dates = set(get_stored_dates(version, cfg.universe_id, benchmark=cfg.benchmark, db_path=db_path))
        start_idx = max(12, len(weekly_bench) - max(1, backfill_weeks))

        # Precompute 200-DMA on latest ref_date; for historical dates, compute lightweight rolling 200-DMA once
        sma200_df = daily_prices[list(eligible_syms)].rolling(200, min_periods=150).mean()

        weeks_computed = 0
        latest_calc_date: str | None = None
        latest_eligible_count = 0
        latest_unclassified_count = 0

        for idx in range(start_idx, len(weekly_bench)):
            calc_dt = pd.Timestamp(weekly_bench.index[idx])
            calc_date_str = str(calc_dt.date())
            latest_calc_date = calc_date_str

            if calc_date_str in existing_dates and idx < len(weekly_bench) - 1:
                continue

            # Ensure stock was actively traded near calc_dt (within last 2 completed weeks)
            recent_active = weekly_stocks.iloc[max(0, idx - 1): idx + 1].notna().any(axis=0)
            active_syms = {s for s in eligible_syms if bool(recent_active.get(s, False))}

            df_week = compute_ers_for_week(weekly_stocks, weekly_bench, idx, cfg, eligible_symbols=active_syms)
            if df_week.empty:
                continue

            # Attach metadata & 200-DMA at calc_dt
            dma_row = sma200_df.loc[sma200_df.index <= calc_dt].iloc[-1] if not sma200_df.loc[sma200_df.index <= calc_dt].empty else pd.Series(dtype=float)

            mcap_list, liq_list, dist_list, above_list = [], [], [], []
            stage_list, sec_list, ind_list, sub_list, cls_list = [], [], [], [], []
            for sym, px in zip(df_week["symbol"], df_week["price"]):
                meta = master.get(sym, {})
                mcap_list.append(meta.get("market_cap_cr"))
                liq_list.append(liquidity_map.get(sym))
                m200 = dma_row.get(sym)
                if pd.notna(m200) and m200 > 0 and pd.notna(px):
                    dist = round((float(px) / float(m200) - 1.0) * 100.0, 2)
                    dist_list.append(dist)
                    above_list.append(1 if float(px) > float(m200) else 0)
                else:
                    dist_list.append(None)
                    above_list.append(None)
                stage_list.append(meta.get("stage_label", "Unavailable"))
                sec_list.append(meta.get("sector", "Unclassified"))
                ind_list.append(meta.get("industry", "Unclassified"))
                sub_list.append(meta.get("sub_industry", "Unclassified"))
                cls_list.append(1 if meta.get("classification_available") else 0)

            df_week["market_cap_cr"] = mcap_list
            df_week["liquidity_cr"] = liq_list
            df_week["dist_200dma_pct"] = dist_list
            df_week["above_200dma"] = above_list
            df_week["stage_label"] = stage_list
            df_week["sector"] = sec_list
            df_week["industry"] = ind_list
            df_week["sub_industry"] = sub_list
            df_week["classification_available"] = cls_list

            upsert_weekly_scores(df_week, db_path=db_path)
            weeks_computed += 1
            if idx == len(weekly_bench) - 1:
                latest_eligible_count = len(df_week)
                latest_unclassified_count = int((df_week["classification_available"] == 0).sum())

        if latest_eligible_count == 0 and latest_calc_date:
            latest_rows = load_week_scores(latest_calc_date, version, cfg.universe_id, benchmark=cfg.benchmark, db_path=db_path)
            latest_eligible_count = len(latest_rows)
            latest_unclassified_count = sum(1 for r in latest_rows if not r.get("classification_available"))

        duration_ms = int((time.monotonic() - t0) * 1000)
        log_refresh_finish(
            log_id,
            status="success",
            calc_date=latest_calc_date,
            eligible_count=latest_eligible_count,
            unclassified_count=latest_unclassified_count,
            weeks_computed=weeks_computed,
            duration_ms=duration_ms,
            db_path=db_path,
        )
        return {
            "ok": True,
            "calcDate": latest_calc_date,
            "eligibleCount": latest_eligible_count,
            "unclassifiedCount": latest_unclassified_count,
            "weeksComputed": weeks_computed,
            "durationMs": duration_ms,
            "configVersion": version,
        }
    except Exception as exc:
        duration_ms = int((time.monotonic() - t0) * 1000)
        log_refresh_finish(
            log_id,
            status="failed",
            duration_ms=duration_ms,
            error_message=str(exc),
            db_path=db_path,
        )
        raise


def get_ers_snapshot(
    cfg: ErsConfig | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Return latest completed-week ERS snapshot enriched with 1W/4W/12W deltas & 8W trails."""
    cfg = cfg or load_ers_config()
    version = cfg.canonical_version()
    dates = get_stored_dates(version, cfg.universe_id, benchmark=cfg.benchmark, db_path=db_path)
    if not dates:
        run_ers_refresh(cfg=cfg, db_path=db_path)
        dates = get_stored_dates(version, cfg.universe_id, benchmark=cfg.benchmark, db_path=db_path)

    latest_date = dates[-1]
    d_1w = dates[-2] if len(dates) >= 2 else None
    d_4w = dates[-5] if len(dates) >= 5 else None
    d_12w = dates[-13] if len(dates) >= 13 else None
    trail_dates = dates[-8:]

    rows = load_week_scores(latest_date, version, cfg.universe_id, benchmark=cfg.benchmark, db_path=db_path)
    master = load_stock_master()

    # Load historical lookups in one SQL query for speed
    hist_dates = list({d for d in [d_1w, d_4w, d_12w, *trail_dates] if d is not None})
    placeholders = ",".join(["?"] * len(hist_dates))
    hist_by_sym_date: dict[str, dict[str, dict[str, Any]]] = {}
    if hist_dates:
        with get_connection(db_path) as conn:
            hrows = conn.execute(
                f"""
                SELECT calc_date, symbol, ers_score, rs_score, accel_score, raw_rs_12w, weighted_accel, opportunity_category
                FROM ers_weekly_scores
                WHERE config_version = ? AND universe_id = ? AND benchmark = ? AND calc_date IN ({placeholders})
                ORDER BY calc_date ASC
                """,
                (version, cfg.universe_id, cfg.benchmark, *hist_dates),
            ).fetchall()
        for hr in hrows:
            hist_by_sym_date.setdefault(hr["symbol"], {})[hr["calc_date"]] = dict(hr)

    enriched: list[dict[str, Any]] = []
    new_emerging_count = 0
    for idx, r in enumerate(rows, start=1):
        sym = r["symbol"]
        meta = master.get(sym, {})
        sym_hist = hist_by_sym_date.get(sym, {})

        prev_1w = sym_hist.get(d_1w) if d_1w else None
        prev_4w = sym_hist.get(d_4w) if d_4w else None
        prev_12w = sym_hist.get(d_12w) if d_12w else None

        ers_chg_1w = round(r["ers_score"] - prev_1w["ers_score"], 2) if prev_1w else None
        ers_chg_4w = round(r["ers_score"] - prev_4w["ers_score"], 2) if prev_4w else None
        ers_chg_12w = round(r["ers_score"] - prev_12w["ers_score"], 2) if prev_12w else None

        prev_cat = prev_1w["opportunity_category"] if prev_1w else None
        is_new_em = r["opportunity_category"] == "Emerging Leader" and prev_cat is not None and prev_cat != "Emerging Leader"
        if is_new_em:
            new_emerging_count += 1

        # Consecutive weeks of ERS improvement within available trail
        streak = 0
        trail_pts = []
        for td_str in trail_dates:
            pt = sym_hist.get(td_str)
            if pt:
                trail_pts.append(
                    {
                        "date": td_str,
                        "rawRs12w": pt["raw_rs_12w"],
                        "weightedAccel": pt["weighted_accel"],
                        "ersScore": pt["ers_score"],
                        "category": pt["opportunity_category"],
                    }
                )
        for k in range(len(trail_pts) - 1, 0, -1):
            if trail_pts[k]["ersScore"] > trail_pts[k - 1]["ersScore"]:
                streak += 1
            else:
                break

        enriched.append(
            {
                "rank": idx,
                "symbol": sym,
                "name": meta.get("name", sym),
                "marketCapCr": r["market_cap_cr"],
                "liquidityCr": r["liquidity_cr"],
                "sector": r["sector"] or "Unclassified",
                "industry": r["industry"] or "Unclassified",
                "subIndustry": r["sub_industry"] or "Unclassified",
                "classificationAvailable": bool(r["classification_available"]),
                "price": r["price"],
                "dist200DmaPct": r["dist_200dma_pct"],
                "above200Dma": None if r["above_200dma"] is None else bool(r["above_200dma"]),
                "stockRet12w": r["stock_ret_12w"],
                "benchRet12w": r["bench_ret_12w"],
                "rawRs12w": r["raw_rs_12w"],
                "rsP1": r["rs_p1"],
                "rsP2": r["rs_p2"],
                "rsP3": r["rs_p3"],
                "prevAccel": r["prev_accel"],
                "latestAccel": r["latest_accel"],
                "weightedAccel": r["weighted_accel"],
                "rsScore": r["rs_score"],
                "accelScore": r["accel_score"],
                "ersScore": r["ers_score"],
                "ersChange1w": ers_chg_1w,
                "ersChange4w": ers_chg_4w,
                "ersChange12w": ers_chg_12w,
                "consecutiveImprovementWeeks": streak,
                "opportunityCategory": r["opportunity_category"],
                "prevOpportunityCategory": prev_cat,
                "isNewEmergingLeader": is_new_em,
                "stage": r["stage_label"] or "Unavailable",
                "trail": trail_pts,
            }
        )

    summary = {
        "totalEligible": len(enriched),
        "emergingLeaders": sum(1 for x in enriched if x["opportunityCategory"] == "Emerging Leader"),
        "earlyRecovery": sum(1 for x in enriched if x["opportunityCategory"] == "Early Recovery"),
        "losingMomentum": sum(1 for x in enriched if x["opportunityCategory"] == "Losing Momentum"),
        "underperformers": sum(1 for x in enriched if x["opportunityCategory"] == "Underperformer"),
        "ersAbove80": sum(1 for x in enriched if x["ersScore"] >= cfg.ers_high_threshold),
        "preStage2": sum(1 for x in enriched if x["stage"] == "Pre-Stage 2"),
        "earlyStage2": sum(1 for x in enriched if x["stage"] == "Early Stage 2"),
        "unclassified": sum(1 for x in enriched if not x["classificationAvailable"]),
        "newlyEmergingThisWeek": new_emerging_count,
    }

    refresh_log = get_latest_refresh_log(db_path=db_path)
    bench_meta = SUPPORTED_BENCHMARKS.get(cfg.benchmark, {"label": cfg.benchmark, "is_tri": True})

    return {
        "asOfDate": latest_date,
        "timeframe": "Rolling 12 Completed Trading Weeks (Weekly)",
        "benchmark": cfg.benchmark,
        "benchmarkLabel": bench_meta["label"],
        "universeId": cfg.universe_id,
        "config": asdict(cfg),
        "configVersion": version,
        "availableDatesCount": len(dates),
        "historyStartDate": dates[0],
        "summary": summary,
        "refreshStatus": refresh_log,
        "disclosure": (
            "Corporate-action-adjusted stock closes compared against Nifty 500 TRI (Total Return Index). "
            "Where adjusted stock prices reflect split/bonus adjustments without cash dividend reinvestment, "
            "benchmark TRI includes reinvested dividends. Historical backfill applies current active equity universe."
        ),
        "stocks": enriched,
    }


def get_ers_stock_detail(
    symbol: str,
    cfg: ErsConfig | None = None,
    weeks: int = 52,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Return full historical ERS & Stock-vs-Benchmark performance detail for one symbol."""
    cfg = cfg or load_ers_config()
    version = cfg.canonical_version()
    sym = symbol.strip().upper()
    history = load_symbol_history(sym, version, cfg.universe_id, benchmark=cfg.benchmark, limit=max(weeks, 52), db_path=db_path)
    master = load_stock_master()
    meta = master.get(sym, {"symbol": sym, "name": sym, "sector": "Unclassified", "industry": "Unclassified", "sub_industry": "Unclassified"})

    # Compute category transitions & consecutive improvement
    transitions = []
    for i in range(1, len(history)):
        if history[i]["opportunity_category"] != history[i - 1]["opportunity_category"]:
            transitions.append(
                {
                    "date": history[i]["calc_date"],
                    "from": history[i - 1]["opportunity_category"],
                    "to": history[i]["opportunity_category"],
                }
            )

    streak = 0
    for i in range(len(history) - 1, 0, -1):
        if history[i]["ers_score"] > history[i - 1]["ers_score"]:
            streak += 1
        else:
            break

    latest = history[-1] if history else None
    ers_1w = round(latest["ers_score"] - history[-2]["ers_score"], 2) if len(history) >= 2 else None
    ers_4w = round(latest["ers_score"] - history[-5]["ers_score"], 2) if len(history) >= 5 else None
    ers_12w = round(latest["ers_score"] - history[-13]["ers_score"], 2) if len(history) >= 13 else None

    # Normalized Stock vs Benchmark weekly chart (base 100 over last `weeks` weeks)
    norm_series = []
    try:
        bench_daily = load_benchmark_series(cfg.benchmark, refresh=False)
        daily_prices = load_daily_prices()
        if sym in daily_prices.columns and latest:
            ref_dt = pd.Timestamp(latest["calc_date"])
            w_df, w_bench = completed_weekly_frame(daily_prices[[sym]], bench_daily, reference_date=ref_dt)
            s_w = w_df[sym].dropna().tail(weeks)
            b_w = w_bench.reindex(s_w.index).dropna()
            common_idx = s_w.index.intersection(b_w.index)
            if len(common_idx) >= 2:
                s0 = float(s_w.loc[common_idx[0]])
                b0 = float(b_w.loc[common_idx[0]])
                if s0 > 0 and b0 > 0:
                    for dt in common_idx:
                        norm_series.append(
                            {
                                "date": str(dt.date()),
                                "stockNorm": round(float(s_w.loc[dt]) / s0 * 100.0, 2),
                                "benchNorm": round(float(b_w.loc[dt]) / b0 * 100.0, 2),
                            }
                        )
    except Exception:
        norm_series = []

    return {
        "symbol": sym,
        "name": meta.get("name", sym),
        "marketCapCr": latest["market_cap_cr"] if latest else meta.get("market_cap_cr"),
        "sector": (latest["sector"] if latest else meta.get("sector")) or "Unclassified",
        "industry": (latest["industry"] if latest else meta.get("industry")) or "Unclassified",
        "subIndustry": (latest["sub_industry"] if latest else meta.get("sub_industry")) or "Unclassified",
        "classificationAvailable": bool(latest["classification_available"]) if latest else bool(meta.get("classification_available")),
        "stage": (latest["stage_label"] if latest else meta.get("stage_label")) or "Unavailable",
        "latest": latest,
        "ersChange1w": ers_1w,
        "ersChange4w": ers_4w,
        "ersChange12w": ers_12w,
        "consecutiveImprovementWeeks": streak,
        "transitions": transitions[-10:],
        "history": [
            {
                "date": h["calc_date"],
                "ersScore": h["ers_score"],
                "rsScore": h["rs_score"],
                "accelScore": h["accel_score"],
                "rawRs12w": h["raw_rs_12w"],
                "weightedAccel": h["weighted_accel"],
                "rsP1": h["rs_p1"],
                "rsP2": h["rs_p2"],
                "rsP3": h["rs_p3"],
                "category": h["opportunity_category"],
            }
            for h in history
        ],
        "normalizedPerformance": norm_series,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run ERS weekly calculation / backfill")
    parser.add_argument("--weeks", type=int, default=156, help="Weeks to backfill (default 156)")
    parser.add_argument("--refresh-benchmark", action="store_true", help="Refresh Nifty 500 TRI from niftyindices")
    args = parser.parse_args()
    res = run_ers_refresh(backfill_weeks=args.weeks, refresh_benchmark=args.refresh_benchmark)
    print(res)
