"""Emerging Stock Leaders (ERS) — Independent Quantitative Scoring Engine.

Calculates rolling 12-completed-week benchmark-relative strength, 3-period
4-week relative strength acceleration, cross-sectional percentile scores,
final composite ERS score, and raw-value opportunity classifications.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "config" / "ers.json"

OPPORTUNITY_CATEGORIES = (
    "Emerging Leader",
    "Early Recovery",
    "Losing Momentum",
    "Underperformer",
    "Neutral",
)


@dataclass(frozen=True)
class ErsConfig:
    benchmark: str = "NIFTY_500_TRI"
    universe_id: str = "india_eq_500_50000"
    min_market_cap_cr: float | None = 500.0
    max_market_cap_cr: float | None = 50000.0
    min_liquidity_cr: float = 0.0
    exclude_non_equity: bool = True
    rs_weight: float = 0.50
    accel_weight: float = 0.50
    latest_accel_weight: float = 0.70
    prev_accel_weight: float = 0.30
    config_version: str = "v1_rs50_ac50_la70_pa30"
    ers_high_threshold: float = 80.0
    max_stale_sessions: int = 10

    def validate(self) -> None:
        if not math.isclose(self.rs_weight + self.accel_weight, 1.0, abs_tol=1e-6):
            raise ValueError(
                f"RS weight ({self.rs_weight}) + Acceleration weight ({self.accel_weight}) must sum to 1.0."
            )
        if not math.isclose(self.latest_accel_weight + self.prev_accel_weight, 1.0, abs_tol=1e-6):
            raise ValueError(
                f"Latest acceleration weight ({self.latest_accel_weight}) + Previous acceleration weight ({self.prev_accel_weight}) must sum to 1.0."
            )
        if self.rs_weight < 0 or self.accel_weight < 0 or self.latest_accel_weight < 0 or self.prev_accel_weight < 0:
            raise ValueError("All weights must be non-negative.")
        if self.min_market_cap_cr is not None and self.max_market_cap_cr is not None:
            if self.min_market_cap_cr > self.max_market_cap_cr:
                raise ValueError("min_market_cap_cr cannot exceed max_market_cap_cr.")

    def canonical_version(self) -> str:
        rs_pct = int(round(self.rs_weight * 100))
        ac_pct = int(round(self.accel_weight * 100))
        la_pct = int(round(self.latest_accel_weight * 100))
        pa_pct = int(round(self.prev_accel_weight * 100))
        return f"v1_rs{rs_pct}_ac{ac_pct}_la{la_pct}_pa{pa_pct}"


def load_ers_config(path: Path | None = None) -> ErsConfig:
    cfg_path = path or DEFAULT_CONFIG_PATH
    if not cfg_path.exists():
        cfg = ErsConfig()
        cfg.validate()
        return cfg
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg = ErsConfig(
        benchmark=str(raw.get("benchmark", "NIFTY_500_TRI")),
        universe_id=str(raw.get("universe_id", "india_eq_500_50000")),
        min_market_cap_cr=raw.get("min_market_cap_cr", 500.0),
        max_market_cap_cr=raw.get("max_market_cap_cr", 50000.0),
        min_liquidity_cr=float(raw.get("min_liquidity_cr", 0.0) or 0.0),
        exclude_non_equity=bool(raw.get("exclude_non_equity", True)),
        rs_weight=float(raw.get("rs_weight", 0.50)),
        accel_weight=float(raw.get("accel_weight", 0.50)),
        latest_accel_weight=float(raw.get("latest_accel_weight", 0.70)),
        prev_accel_weight=float(raw.get("prev_accel_weight", 0.30)),
        config_version=str(raw.get("config_version", "v1_rs50_ac50_la70_pa30")),
        ers_high_threshold=float(raw.get("ers_high_threshold", 80.0)),
        max_stale_sessions=int(raw.get("max_stale_sessions", 10)),
    )
    cfg.validate()
    return cfg


def save_ers_config(cfg: ErsConfig, path: Path | None = None) -> None:
    cfg.validate()
    cfg_path = path or DEFAULT_CONFIG_PATH
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cfg_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(cfg), indent=2), encoding="utf-8")
    tmp.replace(cfg_path)


def completed_weekly_series(
    daily: pd.Series,
    reference_date: pd.Timestamp | str | None = None,
) -> pd.Series:
    """Resample a daily price series to completed W-FRI trading weeks.

    - Excludes the current incomplete week if `reference_date` is before Friday.
    - When Friday is a market holiday, uses the final available trading session
      of that week as the weekly close, indexed by the actual trading date.
    """
    s = pd.to_numeric(daily, errors="coerce").dropna().sort_index()
    s = s[s > 0]
    if s.empty:
        return pd.Series(dtype=float)

    ref = pd.Timestamp(reference_date).normalize() if reference_date is not None else s.index[-1].normalize()
    s = s.loc[s.index.normalize() <= ref]
    if s.empty:
        return pd.Series(dtype=float)

    # Group each trading day by its week-ending Friday
    week_fridays = s.index.to_series().apply(lambda d: d.normalize() + pd.Timedelta(days=(4 - d.weekday())))
    grouped = s.groupby(week_fridays)

    dates: list[pd.Timestamp] = []
    values: list[float] = []
    for friday, grp in grouped:
        if friday > ref:
            # Week has not reached Friday yet -> incomplete current week
            continue
        dates.append(grp.index[-1])
        values.append(float(grp.iloc[-1]))

    if not dates:
        return pd.Series(dtype=float)
    return pd.Series(values, index=pd.DatetimeIndex(dates), dtype=float).sort_index()


def completed_weekly_frame(
    daily_df: pd.DataFrame,
    benchmark_daily: pd.Series,
    reference_date: pd.Timestamp | str | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Align a daily stock matrix and benchmark series to completed weekly closes.

    Returns (weekly_stocks_df, weekly_benchmark_series) indexed by the benchmark's
    completed weekly trading dates. If a stock missed the final trading day of a
    completed week (e.g. stock-specific halt), its last observed close inside that
    same week is used; if it had zero trades in that week, it remains NaN.
    """
    bench_w = completed_weekly_series(benchmark_daily, reference_date=reference_date)
    if bench_w.empty:
        return pd.DataFrame(), bench_w

    ref = pd.Timestamp(reference_date).normalize() if reference_date is not None else pd.Timestamp(benchmark_daily.index.max()).normalize()
    df = daily_df.loc[daily_df.index.normalize() <= ref].sort_index()
    if df.empty:
        return pd.DataFrame(index=bench_w.index), bench_w

    week_fridays = df.index.to_series().apply(lambda d: d.normalize() + pd.Timedelta(days=(4 - d.weekday())))
    # Aggregate each week by taking the last non-null observation per column within that week
    weekly_raw = df.groupby(week_fridays).last()
    # Map benchmark's completed week-ending Fridays to benchmark's actual trading date
    bench_fridays = bench_w.index.to_series().apply(lambda d: d.normalize() + pd.Timedelta(days=(4 - d.weekday())))
    friday_to_actual = dict(zip(bench_fridays, bench_w.index))

    valid_fridays = [f for f in weekly_raw.index if f in friday_to_actual]
    weekly_aligned = weekly_raw.loc[valid_fridays].copy()
    weekly_aligned.index = pd.DatetimeIndex([friday_to_actual[f] for f in valid_fridays])
    weekly_aligned = weekly_aligned.sort_index()
    bench_w = bench_w.loc[weekly_aligned.index]
    return weekly_aligned, bench_w


def relative_return_pct(
    stock_end: float,
    stock_start: float,
    bench_end: float,
    bench_start: float,
) -> float | None:
    """Compute [(S_end / S_start) / (B_end / B_start) - 1] * 100."""
    if any(v is None or not math.isfinite(v) or v <= 0 for v in (stock_end, stock_start, bench_end, bench_start)):
        return None
    stock_ratio = stock_end / stock_start
    bench_ratio = bench_end / bench_start
    if bench_ratio <= 0:
        return None
    return (stock_ratio / bench_ratio - 1.0) * 100.0


def percentile_rank_series(values: pd.Series) -> pd.Series:
    """Convert raw cross-sectional values to [0, 100] percentile scores.

    Methodology:
    - Missing / non-finite values are excluded from the ranking denominator and remain NaN.
    - Ties receive the average mid-rank (`method='average'`).
    - Scaled via `(rank - 1) / (N - 1) * 100` so the lowest value is 0.0 and highest is 100.0.
    - If only 1 valid observation exists, its percentile score is 50.0.
    """
    clean = pd.to_numeric(values, errors="coerce").replace([np.inf, -np.inf], np.nan)
    valid = clean.dropna()
    out = pd.Series(np.nan, index=values.index, dtype=float)
    n = len(valid)
    if n == 0:
        return out
    if n == 1:
        out.loc[valid.index] = 50.0
        return out
    ranks = valid.rank(method="average", ascending=True)
    out.loc[valid.index] = ((ranks - 1.0) / (n - 1.0)) * 100.0
    return out


def classify_opportunity(raw_rs_12w: float, weighted_accel: float) -> str:
    """Classify directional opportunity using raw values; zero is explicit Neutral."""
    if not (math.isfinite(raw_rs_12w) and math.isfinite(weighted_accel)):
        return "Neutral"
    if raw_rs_12w == 0.0 or weighted_accel == 0.0:
        return "Neutral"
    if raw_rs_12w > 0.0 and weighted_accel > 0.0:
        return "Emerging Leader"
    if raw_rs_12w < 0.0 and weighted_accel > 0.0:
        return "Early Recovery"
    if raw_rs_12w > 0.0 and weighted_accel < 0.0:
        return "Losing Momentum"
    return "Underperformer"


def compute_ers_for_week(
    weekly_stocks: pd.DataFrame,
    weekly_bench: pd.Series,
    week_idx: int,
    cfg: ErsConfig,
    eligible_symbols: set[str] | None = None,
) -> pd.DataFrame:
    """Compute ERS metrics for all eligible stocks at `week_idx` (requires >= 12 prior weeks).

    Uses 13 weekly closing observations: indices `week_idx - 12` through `week_idx`.
    - Period 1 (oldest, W1-4): t-12 -> t-8
    - Period 2 (middle, W5-8): t-8 -> t-4
    - Period 3 (latest, W9-12): t-4 -> t
    """
    cfg.validate()
    if week_idx < 12 or week_idx >= len(weekly_bench):
        return pd.DataFrame()

    b_t0 = float(weekly_bench.iloc[week_idx - 12])
    b_t4 = float(weekly_bench.iloc[week_idx - 8])
    b_t8 = float(weekly_bench.iloc[week_idx - 4])
    b_t12 = float(weekly_bench.iloc[week_idx])
    if any(not math.isfinite(b) or b <= 0 for b in (b_t0, b_t4, b_t8, b_t12)):
        return pd.DataFrame()

    bench_ret_12w = (b_t12 / b_t0 - 1.0) * 100.0
    calc_date = str(pd.Timestamp(weekly_bench.index[week_idx]).date())

    cols = list(weekly_stocks.columns)
    if eligible_symbols is not None:
        cols = [c for c in cols if c in eligible_symbols]
    if not cols:
        return pd.DataFrame()

    sub = weekly_stocks[cols]
    p_t0 = pd.to_numeric(sub.iloc[week_idx - 12], errors="coerce")
    p_t4 = pd.to_numeric(sub.iloc[week_idx - 8], errors="coerce")
    p_t8 = pd.to_numeric(sub.iloc[week_idx - 4], errors="coerce")
    p_t12 = pd.to_numeric(sub.iloc[week_idx], errors="coerce")

    valid_mask = (p_t0 > 0) & (p_t4 > 0) & (p_t8 > 0) & (p_t12 > 0)
    if not valid_mask.any():
        return pd.DataFrame()

    p0 = p_t0[valid_mask]
    p4 = p_t4[valid_mask]
    p8 = p_t8[valid_mask]
    p12 = p_t12[valid_mask]

    stock_ret_12w = (p12 / p0 - 1.0) * 100.0
    raw_rs_12w = ((p12 / p0) / (b_t12 / b_t0) - 1.0) * 100.0
    rs_p1 = ((p4 / p0) / (b_t4 / b_t0) - 1.0) * 100.0
    rs_p2 = ((p8 / p4) / (b_t8 / b_t4) - 1.0) * 100.0
    rs_p3 = ((p12 / p8) / (b_t12 / b_t8) - 1.0) * 100.0

    prev_accel = rs_p2 - rs_p1
    latest_accel = rs_p3 - rs_p2
    weighted_accel = (cfg.latest_accel_weight * latest_accel) + (cfg.prev_accel_weight * prev_accel)

    rs_score = percentile_rank_series(raw_rs_12w)
    accel_score = percentile_rank_series(weighted_accel)
    ers_score = ((cfg.rs_weight * rs_score) + (cfg.accel_weight * accel_score)).clip(0.0, 100.0)

    df_out = pd.DataFrame(
        {
            "calc_date": calc_date,
            "symbol": p12.index,
            "benchmark": cfg.benchmark,
            "price": p12.values.round(4),
            "stock_ret_12w": stock_ret_12w.values.round(4),
            "bench_ret_12w": round(bench_ret_12w, 4),
            "raw_rs_12w": raw_rs_12w.values.round(4),
            "rs_p1": rs_p1.values.round(4),
            "rs_p2": rs_p2.values.round(4),
            "rs_p3": rs_p3.values.round(4),
            "prev_accel": prev_accel.values.round(4),
            "latest_accel": latest_accel.values.round(4),
            "weighted_accel": weighted_accel.values.round(4),
            "rs_score": rs_score.values.round(2),
            "accel_score": accel_score.values.round(2),
            "ers_score": ers_score.values.round(2),
        }
    )
    df_out["opportunity_category"] = [
        classify_opportunity(float(r), float(a))
        for r, a in zip(df_out["raw_rs_12w"], df_out["weighted_accel"])
    ]
    df_out["universe_id"] = cfg.universe_id
    df_out["config_version"] = cfg.canonical_version()
    return df_out.sort_values("ers_score", ascending=False).reset_index(drop=True)
