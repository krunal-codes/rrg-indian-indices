"""Point-in-Time Strategy Backtest & Quality Control Engine.

Replays VLRT, Bandhan, and simpler baselines (Stage 2-only, RRG-only,
Fundamentals-only, Buy-and-Hold) using as-of-date prices, fundamentals,
and regime classifications without lookahead leakage.

Explicitly surfaces all unavailable historical inputs and separates
2021-2023 development from 2024+ out-of-sample evaluation.
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from strategy_common import (
    ROOT,
    BandhanConfig,
    PortfolioConfig,
    PortfolioSimulator,
    REGIME_MILD_RISK_ON,
    REGIME_NEUTRAL,
    REGIME_RISK_OFF,
    REGIME_RISK_ON,
    VlrtConfig,
    compute_strategy_stage2_series,
)

BACKTEST_REPORT_PATH = ROOT / "data" / "strategies" / "backtest_report.json"


def compute_portfolio_metrics(
    nav_series: pd.Series,
    trades: list[dict[str, Any]],
    cash_pct_series: pd.Series,
    risk_free_rate_pct: float = 6.5,
) -> dict[str, Any]:
    """Compute comprehensive risk, return, trade, and rolling metrics."""
    if nav_series.empty or len(nav_series) < 2:
        return {"valid": False, "reason": "Insufficient NAV observations"}

    s = nav_series.dropna().sort_index()
    start_val = float(s.iloc[0])
    end_val = float(s.iloc[-1])
    days = (s.index[-1] - s.index[0]).days
    years = max(days / 365.25, 1.0 / 252.0)

    cagr_pct = (((end_val / start_val) ** (1.0 / years)) - 1.0) * 100.0 if start_val > 0 and end_val > 0 else None
    total_ret_pct = ((end_val / start_val) - 1.0) * 100.0 if start_val > 0 else None

    daily_ret = s.pct_change().dropna()
    vol_pct = float(daily_ret.std() * math.sqrt(252.0) * 100.0) if len(daily_ret) > 1 else 0.0
    rf_daily = (risk_free_rate_pct / 100.0) / 252.0
    excess_mean = float(daily_ret.mean() - rf_daily) if len(daily_ret) > 0 else 0.0
    sharpe = (
        (excess_mean * 252.0) / (vol_pct / 100.0)
        if vol_pct > 1e-6
        else None
    )

    peak = s.cummax()
    dd = (s / peak - 1.0) * 100.0
    max_dd_pct = float(dd.min())

    # Rolling 252-trading-day (1Y) returns
    rolling_1y = ((s / s.shift(252)) - 1.0).dropna() * 100.0
    rolling_stats = {
        "count": int(len(rolling_1y)),
        "medianPct": round(float(rolling_1y.median()), 2) if not rolling_1y.empty else None,
        "minPct": round(float(rolling_1y.min()), 2) if not rolling_1y.empty else None,
        "maxPct": round(float(rolling_1y.max()), 2) if not rolling_1y.empty else None,
        "pctPositive": round(float((rolling_1y > 0).mean() * 100.0), 1) if not rolling_1y.empty else None,
    }

    sells = [t for t in trades if t["action"] == "SELL"]
    buys = [t for t in trades if t["action"] == "BUY"]
    wins = [t for t in sells if (t.get("realized_pnl_inr") or 0) > 0]
    losses = [t for t in sells if (t.get("realized_pnl_inr") or 0) <= 0]
    gross_profit = sum(t["realized_pnl_inr"] for t in wins)
    gross_loss = abs(sum(t["realized_pnl_inr"] for t in losses))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (999.0 if gross_profit > 0 else None)

    hit_rate_pct = (len(wins) / len(sells) * 100.0) if sells else None
    multibaggers = [t for t in sells if (t.get("realized_return_pct") or 0) >= 100.0]
    avg_captured_pct = float(np.mean([t["realized_return_pct"] for t in sells])) if sells else None
    avg_peak_pct = float(np.mean([t["peak_return_pct"] for t in sells if t.get("peak_return_pct") is not None])) if sells else None

    total_traded_notional = sum(t["notional_inr"] for t in trades)
    avg_nav = float(s.mean())
    annual_turnover = (total_traded_notional / (2.0 * avg_nav * years)) if avg_nav > 0 and years > 0 else 0.0

    avg_cash_pct = float(cash_pct_series.mean()) if not cash_pct_series.empty else None

    return {
        "valid": True,
        "startDate": str(s.index[0].date()),
        "endDate": str(s.index[-1].date()),
        "totalReturnPct": round(total_ret_pct, 2) if total_ret_pct is not None else None,
        "cagrPct": round(cagr_pct, 2) if cagr_pct is not None else None,
        "maxDrawdownPct": round(max_dd_pct, 2),
        "volatilityPct": round(vol_pct, 2),
        "sharpeRatio": round(sharpe, 2) if sharpe is not None else None,
        "riskFreeRatePct": risk_free_rate_pct,
        "annualTurnover": round(annual_turnover, 2),
        "buysCount": len(buys),
        "exitsCount": len(sells),
        "hitRatePct": round(hit_rate_pct, 1) if hit_rate_pct is not None else None,
        "multibaggerCount": len(multibaggers),
        "profitFactor": round(profit_factor, 2) if profit_factor is not None else None,
        "avgCapturedReturnPct": round(avg_captured_pct, 2) if avg_captured_pct is not None else None,
        "avgPeakReturnPct": round(avg_peak_pct, 2) if avg_peak_pct is not None else None,
        "avgCashPct": round(avg_cash_pct, 1) if avg_cash_pct is not None else None,
        "rolling1y": rolling_stats,
    }


def classify_pit_market_regime(bench_series: pd.Series) -> pd.Series:
    """Point-in-time market regime from benchmark vs 200 DMA and 20D slope.
    Returns series indexed by date with {Risk-On, Mild Risk-On, Neutral, Risk-Off}.
    """
    s = pd.to_numeric(bench_series, errors="coerce").dropna().sort_index()
    sma200 = s.rolling(200, min_periods=200).mean()
    sma50 = s.rolling(50, min_periods=50).mean()
    slope200 = sma200 / sma200.shift(20) - 1.0

    regime = pd.Series(REGIME_NEUTRAL, index=s.index, dtype=object)
    risk_on = (s > sma200) & (s > sma50) & (slope200 > 0.005)
    mild_on = (s > sma200) & (~risk_on)
    risk_off = (s < sma200) & (slope200 < 0.0)
    regime.loc[mild_on] = REGIME_MILD_RISK_ON
    regime.loc[risk_on] = REGIME_RISK_ON
    regime.loc[risk_off] = REGIME_RISK_OFF
    return regime


def run_pit_simulation(
    strategy_name: str,
    close_prices: pd.DataFrame,
    open_prices: pd.DataFrame | None,
    bench_nifty50_tri: pd.Series,
    master: dict[str, dict[str, Any]],
    portfolio_cfg: PortfolioConfig,
    start_date: str = "2021-01-01",
    end_date: str | None = None,
    slippage_bps: float = 0.0,
    signal_generator_fn: Any = None,
    rule_version: str = "v1.0",
) -> dict[str, Any]:
    """Run a clean point-in-time daily replay with next-tradable-open execution.

    - Signals are evaluated on completed daily bar ``t``.
    - Execution occurs on ``t+1`` at ``open_prices[t+1]`` (or ``close_prices[t+1]``
      only if ``open_prices`` is not provided, explicitly labeled).
    - Mandatory 200 DMA exit: ``close < sma200`` on day ``t`` sets ``EXIT_PENDING``
      and executes at ``t+1`` open (or carries forward if untradeable).
    - Transaction costs / slippage (``slippage_bps`` per side) applied to fill price.
    """
    px = close_prices.sort_index()
    if px.empty:
        return {"valid": False, "reason": "Empty price matrix"}

    all_dates = px.index
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date) if end_date else all_dates[-1]

    eval_mask = (all_dates >= start_ts) & (all_dates <= end_ts)
    eval_dates = list(all_dates[eval_mask])
    if len(eval_dates) < 5:
        return {"valid": False, "reason": "Fewer than 5 trading days in backtest window"}

    # Precompute Stage 2 and SMA200 matrices once (purely causal rolling windows!)
    sma200_df = px.rolling(200, min_periods=200).mean()
    stage2_map: dict[str, pd.DataFrame] = {}
    for sym in px.columns:
        s = px[sym].dropna()
        if len(s) >= 220:
            stage2_map[sym] = compute_strategy_stage2_series(s)

    pit_regime = classify_pit_market_regime(bench_nifty50_tri)
    sim = PortfolioSimulator(strategy=strategy_name, cfg=portfolio_cfg, rule_version=rule_version)

    nav_records: list[tuple[pd.Timestamp, float, float, str]] = []
    slip_mult_buy = 1.0 + (slippage_bps / 10000.0)
    slip_mult_sell = 1.0 - (slippage_bps / 10000.0)

    # Precompute weekly rebalance dates (Fridays or last trading day of week) to evaluate new entries
    # while checking mandatory 200 DMA exits EVERY single trading day!
    eval_set_weekly = set(pd.Series(eval_dates, index=eval_dates).resample("W-FRI").last().dropna().values)

    for i, dt_ts in enumerate(eval_dates):
        sig_date_str = str(dt_ts.date())
        next_ts = eval_dates[i + 1] if (i + 1) < len(eval_dates) else None
        exec_date_str = str(next_ts.date()) if next_ts is not None else None

        close_row = px.loc[dt_ts].dropna().to_dict()
        sma_row = sma200_df.loc[dt_ts].dropna().to_dict()

        next_open_row: dict[str, float] = {}
        tradeable_on_exec: set[str] | None = None
        if next_ts is not None:
            raw_next = (open_prices.loc[next_ts] if open_prices is not None else px.loc[next_ts]).dropna()
            tradeable_on_exec = set(raw_next.index)
            for sym, val in raw_next.items():
                if val > 0:
                    # Apply slippage: sell gets lower price, buy gets higher price
                    if sym in sim.pending_exits or (sym in sim.positions and close_row.get(sym, 0) < sma_row.get(sym, -1)):
                        next_open_row[sym] = float(val) * slip_mult_sell
                    else:
                        next_open_row[sym] = float(val) * slip_mult_buy

        regime_today = str(pit_regime.asof(dt_ts)) if dt_ts >= pit_regime.index[0] else REGIME_NEUTRAL

        # Generate entry candidates on weekly cadence (or custom signal_generator_fn)
        candidates: list[dict[str, Any]] = []
        if next_ts is not None and (dt_ts in eval_set_weekly):
            if signal_generator_fn is not None:
                candidates = signal_generator_fn(dt_ts, regime_today, close_row, stage2_map)
            else:
                # Default Stage 2-only baseline
                if regime_today != REGIME_RISK_OFF:
                    for sym, st_df in stage2_map.items():
                        if dt_ts in st_df.index and bool(st_df.loc[dt_ts, "early_stage2"]):
                            candidates.append({
                                "symbol": sym,
                                "sector": master.get(sym, {}).get("sector", "Unclassified"),
                                "score": 100.0,
                            })

        step_res = sim.step_day(
            signal_date=sig_date_str,
            exec_date=exec_date_str,
            close_prices=close_row,
            next_open_prices=next_open_row,
            sma200_map=sma_row,
            entry_candidates=candidates,
            tradeable_on_exec=tradeable_on_exec,
        )
        nav_val = step_res["nav_inr"]
        cash_pct = (step_res["cash_inr"] / nav_val * 100.0) if nav_val > 0 else 100.0
        nav_records.append((dt_ts, nav_val, cash_pct, regime_today))

    nav_df = pd.DataFrame(nav_records, columns=["date", "nav", "cash_pct", "regime"]).set_index("date")
    full_metrics = compute_portfolio_metrics(nav_df["nav"], sim.trades, nav_df["cash_pct"])

    # Dev (2021-2023) vs Eval (2024+) split
    dev_df = nav_df.loc[nav_df.index < pd.Timestamp("2024-01-01")]
    eval_df = nav_df.loc[nav_df.index >= pd.Timestamp("2024-01-01")]
    dev_trades = [t for t in sim.trades if t["exec_date"] < "2024-01-01"]
    eval_trades = [t for t in sim.trades if t["exec_date"] >= "2024-01-01"]

    # Regime breakdown (annualized return & days in each regime)
    regime_stats: dict[str, dict[str, Any]] = {}
    daily_ret = nav_df["nav"].pct_change()
    for reg in (REGIME_RISK_ON, REGIME_MILD_RISK_ON, REGIME_NEUTRAL, REGIME_RISK_OFF):
        sub_r = daily_ret[nav_df["regime"] == reg].dropna()
        if not sub_r.empty:
            ann_ret = ((1.0 + float(sub_r.mean())) ** 252.0 - 1.0) * 100.0
            regime_stats[reg] = {
                "days": int(len(sub_r)),
                "annReturnPct": round(ann_ret, 2),
            }

    return {
        "strategy": strategy_name,
        "ruleVersion": rule_version,
        "slippageBps": slippage_bps,
        "executionBasis": "Next-tradable-open (OHLC)" if open_prices is not None else "Next-tradable-session close proxy (historical Open unavailable in local cache)",
        "fullPeriod": full_metrics,
        "devPeriod_2021_2023": compute_portfolio_metrics(dev_df["nav"], dev_trades, dev_df["cash_pct"]) if len(dev_df) >= 20 else {"valid": False, "reason": "Insufficient dev days"},
        "evalPeriod_2024_plus": compute_portfolio_metrics(eval_df["nav"], eval_trades, eval_df["cash_pct"]) if len(eval_df) >= 20 else {"valid": False, "reason": "Insufficient eval days"},
        "regimePerformance": regime_stats,
        "finalSummary": sim.summary(px.iloc[-1].dropna().to_dict()),
    }


def run_full_backtest_suite(
    close_prices: pd.DataFrame,
    bench_nifty50_tri: pd.Series,
    bench_smallcap250_tri: pd.Series,
    master: dict[str, dict[str, Any]],
    screener_by_sym: dict[str, dict[str, Any]],
    start_date: str = "2021-01-01",
    end_date: str | None = None,
    save: bool = True,
) -> dict[str, Any]:
    """Run comparative backtests for Stage 2-only baseline, VLRT-price-proxy,
    Bandhan-PIT-proxy, and Buy-and-Hold benchmarks, with slippage sensitivity.
    """
    from ers_engine import completed_weekly_frame

    port_cfg = PortfolioConfig()

    # Precompute weekly RS12 & Accel for VLRT signal generator in backtest
    weekly_px, weekly_bench = completed_weekly_frame(close_prices, bench_nifty50_tri)
    rel_weekly = weekly_px.div(weekly_bench, axis=0)
    rs12_w = (rel_weekly / rel_weekly.shift(12) - 1.0) * 100.0
    rs6_w = (rel_weekly / rel_weekly.shift(6) - 1.0) * 100.0
    prior_rs6_w = (rel_weekly.shift(6) / rel_weekly.shift(12) - 1.0) * 100.0
    accel_w = rs6_w - prior_rs6_w

    def vlrt_bt_signals(dt_ts: pd.Timestamp, regime: str, close_row: dict[str, float], stage2_map: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
        if regime == REGIME_RISK_OFF:
            return []
        w_dates = rs12_w.index[rs12_w.index <= dt_ts]
        if len(w_dates) == 0:
            return []
        w_dt = w_dates[-1]
        r12 = rs12_w.loc[w_dt].dropna()
        acc = accel_w.loc[w_dt].dropna()
        common_syms = sorted(set(r12.index) & set(acc.index) & set(stage2_map.keys()))
        cands = []
        for sym in common_syms:
            st_df = stage2_map[sym]
            if dt_ts not in st_df.index or not bool(st_df.loc[dt_ts, "early_stage2"]):
                continue
            if r12[sym] > 0 and acc[sym] > 0:
                cands.append({
                    "symbol": sym,
                    "sector": master.get(sym, {}).get("sector", "Unclassified"),
                    "score": float(0.6 * r12[sym] + 0.4 * acc[sym]),
                })
        cands.sort(key=lambda x: -x["score"])
        return cands

    # Bandhan PIT signal generator (checks PIT annual/quarterly Screener where available as of dt_ts)
    from screener_fundamentals import extract_pit_metrics
    from strategy_common import classify_sector_type

    def bandhan_bt_signals(dt_ts: pd.Timestamp, regime: str, close_row: dict[str, float], stage2_map: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
        if regime == REGIME_RISK_OFF:
            return []
        dt_d = dt_ts.date()
        cands = []
        for sym, st_df in stage2_map.items():
            if dt_ts not in st_df.index or not bool(st_df.loc[dt_ts, "early_stage2"]):
                continue
            parsed = screener_by_sym.get(sym)
            if not parsed or parsed.get("financialType") != "consolidated":
                continue
            meta = master.get(sym, {})
            stype = classify_sector_type(meta.get("sector"), meta.get("industry"), meta.get("sub_industry"))
            is_lender = stype in ("bank", "nbfc")
            m = extract_pit_metrics(parsed, as_of_date=dt_d, current_price=close_row.get(sym), is_lender=is_lender)
            if not m.get("consolidatedAvailable"):
                continue
            # Check core PIT fundamental quality
            roce = m.get("roeLatestPct") if is_lender else m.get("roceLatestPct")
            sc3 = m.get("salesCagr3yPct")
            ec3 = m.get("epsCagr3yPct")
            if roce is not None and roce > 15.0 and sc3 is not None and sc3 > 10.0 and ec3 is not None and ec3 > 12.0:
                cands.append({
                    "symbol": sym,
                    "sector": meta.get("sector", "Unclassified"),
                    "score": float(roce + ec3),
                })
        cands.sort(key=lambda x: -x["score"])
        return cands

    stage2_base = run_pit_simulation(
        "Stage 2 Only (Baseline)", close_prices, None, bench_nifty50_tri, master, port_cfg,
        start_date=start_date, end_date=end_date, slippage_bps=20.0, signal_generator_fn=None, rule_version="stage2_v1"
    )
    vlrt_20bps = run_pit_simulation(
        "VLRT (T+Stage2 PIT, 20bps)", close_prices, None, bench_nifty50_tri, master, port_cfg,
        start_date=start_date, end_date=end_date, slippage_bps=20.0, signal_generator_fn=vlrt_bt_signals, rule_version="vlrt_bt_v1"
    )
    vlrt_50bps = run_pit_simulation(
        "VLRT (T+Stage2 PIT, 50bps)", close_prices, None, bench_nifty50_tri, master, port_cfg,
        start_date=start_date, end_date=end_date, slippage_bps=50.0, signal_generator_fn=vlrt_bt_signals, rule_version="vlrt_bt_v1"
    )
    bandhan_20bps = run_pit_simulation(
        "Bandhan GARP (PIT, 20bps)", close_prices, None, bench_nifty50_tri, master, port_cfg,
        start_date=start_date, end_date=end_date, slippage_bps=20.0, signal_generator_fn=bandhan_bt_signals, rule_version="bandhan_bt_v1"
    )

    # Buy-and-hold benchmarks over same window
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date) if end_date else close_prices.index[-1]
    b50 = bench_nifty50_tri.loc[(bench_nifty50_tri.index >= start_ts) & (bench_nifty50_tri.index <= end_ts)]
    bsc = bench_smallcap250_tri.loc[(bench_smallcap250_tri.index >= start_ts) & (bench_smallcap250_tri.index <= end_ts)]

    report = {
        "generatedAt": pd.Timestamp.utcnow().isoformat() + "Z",
        "window": {"start": start_date, "end": str(end_ts.date()), "devEnd": "2023-12-31", "evalStart": "2024-01-01"},
        "strategies": [vlrt_20bps, vlrt_50bps, bandhan_20bps, stage2_base],
        "benchmarks": {
            "NIFTY_SMALLCAP_250_TRI": compute_portfolio_metrics(bsc, [], pd.Series(dtype=float)),
            "NIFTY_50_TRI": compute_portfolio_metrics(b50, [], pd.Series(dtype=float)),
        },
        "unavailableHistoricalInputs": [
            "Historical daily Open prices are not stored in nse_expanded_adj_daily.csv.gz; backtest uses next-session close proxy when OHLC is absent.",
            "Historical point-in-time market-cap series (daily shares outstanding * price) is unavailable; current-only market-cap filter was intentionally NOT applied to historical replay to avoid lookahead bias.",
            "Delisted NSE securities are not present in the local active-symbol price cache (survivorship bias limitation).",
            "Screener.in #quarters table only retains ~13 trailing quarters (from ~Sep 2023); 2021-2023 Bandhan backtest relies on annual #profit-loss / #ratios with conservative 60-day reporting lag.",
            "Historical analyst qualitative Execution & Governance scores (L1/L2/L3 dimensions 4-5) are unavailable historically and omitted from automated replay.",
        ],
    }

    if save:
        BACKTEST_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = BACKTEST_REPORT_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
        tmp.replace(BACKTEST_REPORT_PATH)
    return report
