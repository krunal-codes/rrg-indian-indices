"""Historical validation and multi-configuration backtest for Emerging Stock Leaders (ERS).

Compares Configurations A-F (RS:Accel weights 100:0, 70:30, 60:40, 50:50, 40:60, 30:70)
across development and out-of-sample periods on:
- Early identification of future multibaggers (>= 100% forward 12M/24M return)
- Forward returns over 3M, 6M, 12M, and 24M (top decile / ERS >= 80)
- Maximum drawdown of top-ERS picks
- False positives & missed multibaggers
- Weekly ranking turnover & signal stability
- Performance across market-cap categories, market regimes, and unclassified stocks.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from ers_data import load_benchmark_series, load_daily_prices, load_stock_master
from ers_engine import ErsConfig, completed_weekly_frame, compute_ers_for_week
from ers_pipeline import filter_eligible_symbols

BACKTEST_CACHE = ROOT / "data" / "ers" / "backtest_report.json"

CONFIGURATIONS = [
    ("A", "100% RS / 0% Accel", 1.00, 0.00),
    ("B", "70% RS / 30% Accel", 0.70, 0.30),
    ("C", "60% RS / 40% Accel", 0.60, 0.40),
    ("D", "50% RS / 50% Accel (Default)", 0.50, 0.50),
    ("E", "40% RS / 60% Accel", 0.40, 0.60),
    ("F", "30% RS / 70% Accel", 0.30, 0.70),
]

HORIZONS = {
    "3m": 13,
    "6m": 26,
    "12m": 52,
    "24m": 104,
}


def _max_drawdown(series: np.ndarray) -> float | None:
    if len(series) < 2 or not np.isfinite(series).all():
        return None
    peak = np.maximum.accumulate(series)
    dd = (series / peak - 1.0) * 100.0
    return float(np.min(dd))


def run_ers_backtest(
    sample_step_weeks: int = 4,
    top_n: int = 25,
    ers_threshold: float = 80.0,
    save: bool = True,
) -> dict[str, Any]:
    """Run comparative backtest across Configurations A-F using full weekly history."""
    bench_daily = load_benchmark_series("NIFTY_500_TRI", refresh=False)
    daily_prices = load_daily_prices()
    master = load_stock_master()

    ref_date = min(pd.Timestamp(bench_daily.index.max()), pd.Timestamp(daily_prices.index.max()))
    weekly_stocks, weekly_bench = completed_weekly_frame(daily_prices, bench_daily, reference_date=ref_date)

    # Use broader equity universe (all equities, no current-cap lookahead filter for historical universe,
    # while recording current market-cap bucket for breakdown)
    all_eq_cfg = ErsConfig(min_market_cap_cr=None, max_market_cap_cr=None)
    eligible_syms = filter_eligible_symbols(list(weekly_stocks.columns), master, all_eq_cfg)

    # Market regime: Nifty 500 TRI vs 40-week SMA (Bull if >= 40W SMA else Bear/Correction)
    bench_sma40 = weekly_bench.rolling(40, min_periods=20).mean()

    total_weeks = len(weekly_bench)
    # Require at least 12 weeks lookback and 26 weeks forward for basic evaluation; evaluate up to 104 weeks forward where available
    eval_indices = list(range(12, total_weeks - 13, sample_step_weeks))
    split_idx = eval_indices[len(eval_indices) // 2] if eval_indices else 0

    # Precompute forward returns and max drawdowns per (idx, sym)
    # Also compute base RS and Accel once per eval_idx (since raw RS and Accel percentiles don't depend on RS/Accel weights!)
    base_cfg = ErsConfig(rs_weight=0.50, accel_weight=0.50, min_market_cap_cr=None, max_market_cap_cr=None)
    weekly_panels: list[tuple[int, str, str, pd.DataFrame]] = []

    for idx in eval_indices:
        calc_date = str(pd.Timestamp(weekly_bench.index[idx]).date())
        regime = "Bull" if (pd.notna(bench_sma40.iloc[idx]) and weekly_bench.iloc[idx] >= bench_sma40.iloc[idx]) else "Bear/Correction"
        recent_active = weekly_stocks.iloc[max(0, idx - 1): idx + 1].notna().any(axis=0)
        active_syms = {s for s in eligible_syms if bool(recent_active.get(s, False))}
        df_w = compute_ers_for_week(weekly_stocks, weekly_bench, idx, base_cfg, eligible_symbols=active_syms)
        if df_w.empty:
            continue

        # Attach forward returns & drawdowns
        syms = df_w["symbol"].tolist()
        p_now = df_w["price"].to_numpy(dtype=float)

        for label, h_weeks in HORIZONS.items():
            if idx + h_weeks < total_weeks:
                p_fwd = pd.to_numeric(weekly_stocks[syms].iloc[idx + h_weeks], errors="coerce").to_numpy(dtype=float)
                fwd_ret = np.where((p_now > 0) & (p_fwd > 0), (p_fwd / p_now - 1.0) * 100.0, np.nan)
                df_w[f"fwd_{label}"] = fwd_ret
            else:
                df_w[f"fwd_{label}"] = np.nan

        if idx + 52 < total_weeks:
            window_mat = weekly_stocks[syms].iloc[idx: idx + 53].to_numpy(dtype=float)
            mdds = [_max_drawdown(window_mat[:, j]) for j in range(len(syms))]
            df_w["mdd_12m"] = mdds
        else:
            df_w["mdd_12m"] = np.nan

        df_w["mcap_cr"] = [master.get(s, {}).get("market_cap_cr") for s in syms]
        df_w["cls_avail"] = [bool(master.get(s, {}).get("classification_available")) for s in syms]
        weekly_panels.append((idx, calc_date, regime, df_w))

    results = []
    for code, name, w_rs, w_ac in CONFIGURATIONS:
        prev_top: set[str] | None = None
        turnovers: list[float] = []
        all_picks: list[pd.DataFrame] = []
        dev_picks: list[pd.DataFrame] = []
        oos_picks: list[pd.DataFrame] = []

        total_future_mb_12m = 0
        captured_mb_12m = 0
        false_positives_12m = 0
        total_picks_12m = 0

        for idx, calc_date, regime, df_w in weekly_panels:
            scores = (w_rs * df_w["rs_score"] + w_ac * df_w["accel_score"]).clip(0.0, 100.0)
            panel = df_w.copy()
            panel["cfg_ers"] = scores
            panel["regime"] = regime
            panel["period"] = "Development" if idx < split_idx else "Out-of-Sample"

            top_df = panel.sort_values("cfg_ers", ascending=False).head(top_n).copy()
            top_syms = set(top_df["symbol"])
            if prev_top is not None:
                overlap = len(top_syms & prev_top)
                turnovers.append((1.0 - overlap / max(1, top_n)) * 100.0)
            prev_top = top_syms

            # Multibagger identification (>= 100% 12M forward return)
            has_12m = panel["fwd_12m"].notna()
            if has_12m.any():
                mb_universe = set(panel.loc[has_12m & (panel["fwd_12m"] >= 100.0), "symbol"])
                high_ers_syms = set(panel.loc[has_12m & (panel["cfg_ers"] >= ers_threshold), "symbol"])
                total_future_mb_12m += len(mb_universe)
                captured_mb_12m += len(mb_universe & high_ers_syms)
                total_picks_12m += len(high_ers_syms)
                false_positives_12m += int((panel.loc[has_12m & (panel["cfg_ers"] >= ers_threshold), "fwd_12m"] < 0).sum())

            all_picks.append(top_df)
            if idx < split_idx:
                dev_picks.append(top_df)
            else:
                oos_picks.append(top_df)

        all_df = pd.concat(all_picks, ignore_index=True) if all_picks else pd.DataFrame()
        dev_df = pd.concat(dev_picks, ignore_index=True) if dev_picks else pd.DataFrame()
        oos_df = pd.concat(oos_picks, ignore_index=True) if oos_picks else pd.DataFrame()

        def _agg_returns(frame: pd.DataFrame) -> dict[str, float | None]:
            if frame.empty:
                return {f"fwd_{h}": None for h in HORIZONS} | {"mdd_12m": None}
            out = {}
            for h in HORIZONS:
                col = f"fwd_{h}"
                v = frame[col].dropna()
                out[f"fwd_{h}"] = round(float(v.mean()), 2) if not v.empty else None
            m = frame["mdd_12m"].dropna()
            out["mdd_12m"] = round(float(m.mean()), 2) if not m.empty else None
            return out

        def _bucket_breakdown(frame: pd.DataFrame) -> dict[str, Any]:
            if frame.empty:
                return {}
            mc = frame["mcap_cr"]
            buckets = {
                "Small (<5,000 Cr)": frame[mc.notna() & (mc < 5000)],
                "Mid (5,000-50,000 Cr)": frame[mc.notna() & (mc >= 5000) & (mc <= 50000)],
                "Large (>50,000 Cr)": frame[mc.notna() & (mc > 50000)],
                "Unclassified": frame[~frame["cls_avail"]],
                "Bull Regime": frame[frame["regime"] == "Bull"],
                "Bear/Correction Regime": frame[frame["regime"] == "Bear/Correction"],
            }
            return {
                k: {
                    "count": len(sub),
                    "fwd_12m": round(float(sub["fwd_12m"].dropna().mean()), 2) if sub["fwd_12m"].notna().any() else None,
                }
                for k, sub in buckets.items()
            }

        mb_capture_pct = round(captured_mb_12m / total_future_mb_12m * 100.0, 2) if total_future_mb_12m else None
        missed_mb_pct = round(100.0 - mb_capture_pct, 2) if mb_capture_pct is not None else None
        fp_rate = round(false_positives_12m / total_picks_12m * 100.0, 2) if total_picks_12m else None

        results.append(
            {
                "code": code,
                "name": name,
                "rsWeight": w_rs,
                "accelWeight": w_ac,
                "overall": _agg_returns(all_df),
                "development": _agg_returns(dev_df),
                "outOfSample": _agg_returns(oos_df),
                "multibaggerCaptureRatePct": mb_capture_pct,
                "missedMultibaggersPct": missed_mb_pct,
                "falsePositiveRatePct": fp_rate,
                "weeklyTurnoverPct": round(float(np.mean(turnovers)), 2) if turnovers else None,
                "breakdowns": _bucket_breakdown(all_df),
            }
        )

    report = {
        "generatedAt": str(pd.Timestamp.now().isoformat()),
        "benchmark": "NIFTY_500_TRI",
        "sampleStepWeeks": sample_step_weeks,
        "topN": top_n,
        "ersThreshold": ers_threshold,
        "evalWeeksCount": len(weekly_panels),
        "historyStart": weekly_panels[0][1] if weekly_panels else None,
        "historyEnd": weekly_panels[-1][1] if weekly_panels else None,
        "splitDate": str(pd.Timestamp(weekly_bench.index[split_idx]).date()) if weekly_panels else None,
        "methodologyNotes": [
            "Evaluates Configurations A-F on rolling completed weekly closes using Nifty 500 TRI.",
            "Development vs Out-of-Sample split at midpoint of evaluation history.",
            "Limitation: Historical market-cap buckets use latest available market capitalization; survivorship/delisted stocks not in current price cache are absent.",
        ],
        "configurations": results,
    }
    if save:
        BACKTEST_CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = BACKTEST_CACHE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
        tmp.replace(BACKTEST_CACHE)
    return report


if __name__ == "__main__":
    rep = run_ers_backtest()
    for r in rep["configurations"]:
        print(
            r["code"], r["name"],
            "12M:", r["overall"]["fwd_12m"],
            "OOS 12M:", r["outOfSample"]["fwd_12m"],
            "MB%:", r["multibaggerCaptureRatePct"],
            "Turnover%:", r["weeklyTurnoverPct"],
        )
