"""Pipeline & API Data Orchestrator for VLRT and Bandhan Strategy Engines."""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from bandhan_engine import (
    compute_bandhan_snapshot,
    load_analyst_evidence,
    save_analyst_evidence,
)
from ers_data import (
    TRI_INDICES_CSV,
    TOPDOWN_JSON,
    load_benchmark_series,
    load_daily_prices,
    load_daily_volumes,
    load_stock_master,
)
from screener_fundamentals import extract_pit_metrics, load_all_screener_fundamentals
from strategy_backtest import BACKTEST_REPORT_PATH, run_full_backtest_suite
from strategy_common import (
    ROOT,
    STRATEGIES_DB_PATH,
    PortfolioSimulator,
    VlrtConfig,
    _init_strategy_db,
    classify_sector_type,
    compute_strategy_stage2_series,
    load_bandhan_config,
    load_vlrt_config,
    save_portfolio_and_signals,
)
from vlrt_engine import compute_vlrt_snapshot
from vlrt_live_context import build_live_context, select_stock_session
from vlrt_official_session import supplement_official_sessions
from vlrt_pe_history import PE_CHART_CACHE, summarize_pe_history
from vlrt_allocation import build_vlrt_allocation

TERMINAL_INTEL_JSON = ROOT / "src" / "data" / "terminalIntelligence.json"
INDIA_RRG_JSON = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
VLRT_SNAPSHOT_PATH = ROOT / "data" / "strategies" / "vlrt_snapshot.json"
BANDHAN_SNAPSHOT_PATH = ROOT / "data" / "strategies" / "bandhan_snapshot.json"
COMPARISON_SNAPSHOT_PATH = ROOT / "data" / "strategies" / "comparison_snapshot.json"
AMFI_SMALLCAP_PATH = ROOT / "data" / "strategies" / "amfi_smallcap.json"


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda _: None)
    except Exception:
        return {}


def _sanitize_json(obj: Any) -> Any:
    import math
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json(v) for v in obj]
    return obj


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(_sanitize_json(payload), allow_nan=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def _load_tri_series(col: str) -> pd.Series:
    if TRI_INDICES_CSV.exists():
        df = pd.read_csv(TRI_INDICES_CSV, parse_dates=["date"], index_col="date").sort_index()
        if col in df.columns:
            values = pd.to_numeric(df[col], errors="coerce")
            series = values[values.gt(0) & values.lt(float("inf"))]
            if not series.empty:
                return series
    if col == "NIFTY_50_TRI":
        return load_benchmark_series(col, refresh=False)
    raise ValueError(f"Official {col} history is missing from the local TRI cache")


def _load_amfi_smallcap(path: Path = AMFI_SMALLCAP_PATH) -> tuple[dict[str, Any], set[str]]:
    source = _read_json(path)
    isins = source.get("isins")
    if not isinstance(isins, list) or not isins or any(
        not isinstance(isin, str) or not re.fullmatch(r"IN[A-Z0-9]{9}\d", isin) for isin in isins
    ):
        raise ValueError("AMFI small-cap classification is missing or invalid")
    if len(set(isins)) != len(isins):
        raise ValueError("AMFI small-cap classification contains duplicate ISINs")
    as_of = date.fromisoformat(source["asOfDate"])
    metadata = {"asOfDate": as_of.isoformat(), "sourceUrl": source["sourceUrl"], "publishedCount": len(isins)}
    return metadata, set(isins)


def build_current_vlrt_snapshot(
    *,
    daily_prices: pd.DataFrame,
    daily_volumes: pd.DataFrame,
    benchmark_tri: pd.Series,
    master: dict[str, dict[str, Any]],
    screener_by_sym: dict[str, dict[str, Any]],
    top_down_payload: dict[str, Any],
    raw_regime_label: str,
    cfg: VlrtConfig,
    held_symbols: set[str],
    terminal: dict[str, Any],
) -> dict[str, Any]:
    universe, smallcap_isins = _load_amfi_smallcap()
    if daily_prices.empty or benchmark_tri.empty:
        raise ValueError(f"VLRT requires stock prices and {cfg.benchmark} observations")
    amfi_identities = {
        symbol: str(meta.get("isin") or "").strip().upper()
        for symbol, meta in master.items()
        if meta.get("is_equity", True) and str(meta.get("isin") or "").strip().upper() in smallcap_isins
    }
    daily_prices, daily_volumes, exchange_updates = supplement_official_sessions(
        daily_prices, daily_volumes, benchmark_tri, amfi_identities, ROOT / ".runtime/vlrt-nse",
    )
    stock_coverage = select_stock_session(daily_prices, daily_volumes, benchmark_tri, set(amfi_identities))
    as_of = stock_coverage["asOf"]
    context = build_live_context(as_of, terminal, top_down_payload, _read_json(INDIA_RRG_JSON), cfg)
    context["stockCoverage"] = {**stock_coverage, "exchangeUpdates": exchange_updates}
    snapshot = compute_vlrt_snapshot(
        daily_prices, daily_volumes, benchmark_tri, master, screener_by_sym,
        top_down_payload, raw_regime_label, cfg, held_symbols=held_symbols,
        as_of_date=as_of, amfi_smallcap_isins=smallcap_isins, live_context=context,
    )
    if snapshot["asOfDate"] < universe["asOfDate"]:
        raise ValueError("AMFI small-cap classification is newer than the VLRT market snapshot")
    valuation_cache = _read_json(ROOT / "data/business-fundamentals/cache.json")
    pe_charts = _read_json(PE_CHART_CACHE)
    session_date = date.fromisoformat(as_of)
    for row in snapshot["stocks"]:
        if row["valMetric"] == "P/E":
            row["fiveYearPe"] = summarize_pe_history(pe_charts.get(row["symbol"], {}), session_date)
        if row["status"] != "AWAITING_VALUATION":
            continue
        source = valuation_cache.get(row["symbol"], {})
        if not isinstance(source, dict):
            continue
        row["valuationReview"] = {
            "checkedOn": source.get("lastAttemptOn") or source.get("retrievedOn"),
            "financialPeriod": source.get("financialPeriod") if source.get("financialType") == "consolidated" else None,
            "sourceUrl": source.get("sourceUrl"),
        }
    snapshot["liveContext"] = context
    snapshot["universe"] = {**universe, "matchedNseEquities": snapshot.pop("matchedAmfiEquities")}
    return snapshot


def _load_held_symbols(strategy: str, db_path: Path = STRATEGIES_DB_PATH) -> set[str]:
    if not db_path.exists():
        return set()
    conn = sqlite3.connect(str(db_path))
    _init_strategy_db(conn)
    rows = conn.execute(
        "SELECT symbol FROM portfolio_positions WHERE strategy = ?",
        (strategy,),
    ).fetchall()
    conn.close()
    return {r[0] for r in rows}


def _restore_or_create_sim(strategy: str, cfg: Any, db_path: Path = STRATEGIES_DB_PATH) -> PortfolioSimulator:
    sim = PortfolioSimulator(strategy=strategy, cfg=cfg.portfolio, rule_version=cfg.config_version)
    if not db_path.exists():
        return sim
    conn = sqlite3.connect(str(db_path))
    _init_strategy_db(conn)
    st = conn.execute(
        "SELECT cash_inr, initial_cash_inr FROM portfolio_state WHERE strategy = ?",
        (strategy,),
    ).fetchone()
    if st:
        sim.cash_inr = float(st[0])
        sim.initial_cash_inr = float(st[1])
    pos_rows = conn.execute(
        """
        SELECT symbol, sector, shares, entry_signal_date, entry_exec_date, entry_price,
               cost_basis_inr, current_price, peak_price, sma200, status, reentry_count, rule_version
        FROM portfolio_positions WHERE strategy = ?
        """,
        (strategy,),
    ).fetchall()
    for r in pos_rows:
        sim.positions[r[0]] = {
            "strategy": strategy,
            "symbol": r[0],
            "sector": r[1],
            "shares": float(r[2]),
            "entry_signal_date": r[3],
            "entry_exec_date": r[4],
            "entry_price": float(r[5]),
            "cost_basis_inr": float(r[6]),
            "current_price": float(r[7]),
            "peak_price": float(r[8]),
            "sma200": float(r[9]) if r[9] is not None else None,
            "status": r[10],
            "reentry_count": int(r[11]),
            "rule_version": r[12],
        }
    conn.close()
    return sim


def apply_vlrt_portfolio(
    snapshot: dict[str, Any], cfg: VlrtConfig, terminal: dict[str, Any], top_down: dict[str, Any],
) -> PortfolioSimulator:
    allocation = build_vlrt_allocation(snapshot["asOfDate"], terminal, top_down, _read_json(INDIA_RRG_JSON), cfg)
    portfolio_cfg = replace(cfg.portfolio, target_cash_reserve_pct=allocation["targetCashPct"])
    sim = _restore_or_create_sim("vlrt", replace(cfg, portfolio=portfolio_cfg))
    closes = {r["symbol"]: r["price"] for r in snapshot["stocks"] if r.get("price") is not None}
    sma200 = {r["symbol"]: r.get("sma200") for r in snapshot["stocks"]}
    sim.mark_to_market(closes, sma200)
    snapshot["portfolio"] = sim.summary(closes)
    nav = sim.total_nav(closes)
    cash_pct = 100 * sim.cash_inr / nav if nav > 0 else None
    snapshot["allocation"] = {
        **allocation,
        "actualCashPct": round(cash_pct, 2) if cash_pct is not None else None,
        "actualEquityPct": round(100 - cash_pct, 2) if cash_pct is not None else None,
        "availableForEntriesInr": round(sim.available_entry_cash(nav), 2),
    }
    return sim


def run_strategies_refresh(run_backtest: bool = False) -> dict[str, Any]:
    """Recompute both VLRT and Bandhan snapshots, portfolios, and overlap."""
    vlrt_cfg = load_vlrt_config()
    bandhan_cfg = load_bandhan_config()

    daily_prices = load_daily_prices()
    daily_volumes = load_daily_volumes()
    master = load_stock_master()
    screener_by_sym = load_all_screener_fundamentals()
    top_down = _read_json(TOPDOWN_JSON)
    term_intel = _read_json(TERMINAL_INTEL_JSON)

    raw_regime = (term_intel.get("marketRisk") or {}).get("regimeLabel", "Neutral")
    fii_dii_daily = ((term_intel.get("institutionalFlows") or {}).get("fiiDiiDaily") or [])[:10]

    bench_n50_tri = _load_tri_series("NIFTY_50_TRI")
    bench_sc250_tri = _load_tri_series("NIFTY_SMALLCAP_250_TRI")

    held_vlrt = _load_held_symbols("vlrt")
    held_bandhan = _load_held_symbols("bandhan")

    vlrt_snap = build_current_vlrt_snapshot(
        daily_prices=daily_prices,
        daily_volumes=daily_volumes,
        benchmark_tri=bench_sc250_tri if vlrt_cfg.benchmark == "NIFTY_SMALLCAP_250_TRI" else _load_tri_series(vlrt_cfg.benchmark),
        master=master,
        screener_by_sym=screener_by_sym,
        top_down_payload=top_down,
        raw_regime_label=raw_regime,
        cfg=vlrt_cfg,
        held_symbols=held_vlrt,
        terminal=term_intel,
    )

    bandhan_snap = compute_bandhan_snapshot(
        daily_prices=daily_prices,
        daily_volumes=daily_volumes,
        master=master,
        screener_by_sym=screener_by_sym,
        raw_regime_label=raw_regime,
        cfg=bandhan_cfg,
        held_symbols=held_bandhan,
        bench_series=bench_n50_tri,
    )

    # Mark the model to market and apply the cash reserve to its simulated entry budget.
    vlrt_sim = apply_vlrt_portfolio(vlrt_snap, vlrt_cfg, term_intel, top_down)
    vlrt_snap["institutionalFlows"] = fii_dii_daily
    save_portfolio_and_signals(vlrt_sim, vlrt_snap["asOfDate"], vlrt_snap["stocks"], vlrt_snap["regime"])
    _write_json_atomic(VLRT_SNAPSHOT_PATH, vlrt_snap)

    bandhan_sim = _restore_or_create_sim("bandhan", bandhan_cfg)
    bandhan_close_map = {r["symbol"]: r["price"] for r in bandhan_snap["stocks"] if r.get("price") is not None}
    bandhan_sma_map = {r["symbol"]: r.get("sma200") for r in bandhan_snap["stocks"]}
    bandhan_sim.mark_to_market(bandhan_close_map, bandhan_sma_map)
    bandhan_snap["portfolio"] = bandhan_sim.summary(bandhan_close_map)
    save_portfolio_and_signals(bandhan_sim, bandhan_snap["asOfDate"], bandhan_snap["stocks"], bandhan_snap["regime"])
    _write_json_atomic(BANDHAN_SNAPSHOT_PATH, bandhan_snap)

    # Strategy overlap & comparison
    v_by_sym = {r["symbol"]: r for r in vlrt_snap["stocks"]}
    b_by_sym = {r["symbol"]: r for r in bandhan_snap["stocks"]}
    overlap_rows = []
    for sym in sorted(set(v_by_sym) & set(b_by_sym)):
        vr = v_by_sym[sym]
        br = b_by_sym[sym]
        if vr["status"] in ("ENTRY_SIGNAL", "WATCH", "HOLD", "EXIT_PENDING") or br["status"] in ("ENTRY_SIGNAL", "WATCH", "HOLD", "EXIT_PENDING"):
            overlap_rows.append(
                {
                    "symbol": sym,
                    "name": vr["name"],
                    "sector": vr["sector"],
                    "price": vr["price"],
                    "vlrtStatus": vr["status"],
                    "vlrtScore": vr["score"],
                    "vlrtPriority": vr["priority"],
                    "bandhanStatus": br["status"],
                    "bandhanScore": br["score"],
                    "bandhanQualityTier": br["qualityTier"],
                    "bandhanRoutes": br["routes"],
                    "bothActive": vr["status"] in ("ENTRY_SIGNAL", "HOLD") and br["status"] in ("ENTRY_SIGNAL", "HOLD"),
                }
            )

    comp_payload = {
        "asOfDate": vlrt_snap["asOfDate"],
        "regime": vlrt_snap["regime"],
        "vlrtCounts": vlrt_snap["counts"],
        "bandhanCounts": bandhan_snap["counts"],
        "vlrtPortfolio": vlrt_snap["portfolio"],
        "bandhanPortfolio": bandhan_snap["portfolio"],
        "overlapCount": sum(1 for o in overlap_rows if o["bothActive"]),
        "overlap": overlap_rows,
    }
    _write_json_atomic(COMPARISON_SNAPSHOT_PATH, comp_payload)

    if run_backtest:
        run_full_backtest_suite(
            close_prices=daily_prices,
            bench_nifty50_tri=bench_n50_tri,
            bench_smallcap250_tri=bench_sc250_tri,
            master=master,
            screener_by_sym=screener_by_sym,
            save=True,
        )

    return {
        "ok": True,
        "asOfDate": vlrt_snap["asOfDate"],
        "vlrtCounts": vlrt_snap["counts"],
        "bandhanCounts": bandhan_snap["counts"],
    }


def get_vlrt_snapshot() -> dict[str, Any]:
    if not VLRT_SNAPSHOT_PATH.exists():
        run_strategies_refresh(run_backtest=False)
    return _read_json(VLRT_SNAPSHOT_PATH)


def get_bandhan_snapshot() -> dict[str, Any]:
    if not BANDHAN_SNAPSHOT_PATH.exists():
        run_strategies_refresh(run_backtest=False)
    return _read_json(BANDHAN_SNAPSHOT_PATH)


def get_comparison_snapshot() -> dict[str, Any]:
    if not COMPARISON_SNAPSHOT_PATH.exists():
        run_strategies_refresh(run_backtest=False)
    comp = _read_json(COMPARISON_SNAPSHOT_PATH)
    comp["backtest"] = _read_json(BACKTEST_REPORT_PATH)
    return comp


def get_strategy_stock_detail(symbol: str) -> dict[str, Any]:
    """Return full detail for one stock: SMA 50/150/200 chart, VLRT & Bandhan checklists,
    fundamentals, 4Y scenarios, analyst evidence, and decision history.
    """
    sym = symbol.upper().strip()
    vlrt = get_vlrt_snapshot()
    bandhan = get_bandhan_snapshot()

    v_row = next((r for r in vlrt.get("stocks", []) if r["symbol"] == sym), None)
    b_row = next((r for r in bandhan.get("stocks", []) if r["symbol"] == sym), None)

    daily_prices = load_daily_prices()
    chart_points: list[dict[str, Any]] = []
    if sym in daily_prices.columns:
        s = pd.to_numeric(daily_prices[sym], errors="coerce").dropna()
        st2_df = compute_strategy_stage2_series(s)
        tail = st2_df.iloc[-252:]
        for dt, r in tail.iterrows():
            chart_points.append(
                {
                    "date": str(dt.date()),
                    "close": round(float(r["close"]), 2),
                    "sma50": round(float(r["sma50"]), 2) if pd.notna(r["sma50"]) else None,
                    "sma150": round(float(r["sma150"]), 2) if pd.notna(r["sma150"]) else None,
                    "sma200": round(float(r["sma200"]), 2) if pd.notna(r["sma200"]) else None,
                }
            )

    screener_by_sym = load_all_screener_fundamentals()
    master = load_stock_master()
    meta = master.get(sym, {})
    stype = classify_sector_type(meta.get("sector"), meta.get("industry"), meta.get("sub_industry"))
    fund = (
        extract_pit_metrics(screener_by_sym[sym], current_price=(v_row or b_row or {}).get("price"), is_lender=(stype in ("bank", "nbfc")))
        if sym in screener_by_sym
        else None
    )

    history: list[dict[str, Any]] = []
    if STRATEGIES_DB_PATH.exists():
        conn = sqlite3.connect(str(STRATEGIES_DB_PATH))
        rows = conn.execute(
            """
            SELECT strategy, signal_date, status, score, stage_label, regime, rule_version
            FROM daily_signal_history
            WHERE symbol = ?
            ORDER BY signal_date DESC, strategy ASC
            LIMIT 60
            """,
            (sym,),
        ).fetchall()
        conn.close()
        history = [
            {
                "strategy": r[0],
                "signalDate": r[1],
                "status": r[2],
                "score": r[3],
                "stageLabel": r[4],
                "regime": r[5],
                "ruleVersion": r[6],
            }
            for r in rows
        ]

    ev = load_analyst_evidence().get(sym)
    return _sanitize_json({
        "ok": True,
        "symbol": sym,
        "vlrt": v_row,
        "bandhan": b_row,
        "fundamentals": fund,
        "analystEvidence": ev,
        "chart": chart_points,
        "decisionHistory": history,
    })
