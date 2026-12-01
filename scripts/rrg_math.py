#!/usr/bin/env python3
"""Shared RRG-style calculation and FX normalization utilities."""

from __future__ import annotations

import pandas as pd


def classify_quadrant(ratio: float, momentum: float) -> str:
    """Classify (RS-Ratio, RS-Momentum) into the four RRG-style quadrants.

    Boundary rule: values exactly equal to 100.00 are treated as >= 100.
    """
    if ratio >= 100.0 and momentum >= 100.0:
        return "Leading"
    if ratio >= 100.0 and momentum < 100.0:
        return "Weakening"
    if ratio < 100.0 and momentum < 100.0:
        return "Lagging"
    return "Improving"


def compute_rrg_style_series(
    market_series: pd.Series,
    benchmark_series: pd.Series,
) -> tuple[pd.Series, pd.Series, bool]:
    """Compute RRG-style RS-Ratio = SMA(10)/SMA(30)*100 and RS-Momentum = Ratio/SMA(9)*100.

    Returns (rs_ratio, rs_momentum, is_short_window).
    """
    valid = pd.concat([market_series, benchmark_series], axis=1).dropna()
    if valid.empty:
        empty = pd.Series(dtype=float)
        return empty, empty, False

    rs = 100.0 * (valid.iloc[:, 0] / valid.iloc[:, 1])
    n = len(rs)
    if n >= 39:
        fast, slow, mom_win = 10, 30, 9
        ratio = (rs.rolling(fast).mean() / rs.rolling(slow).mean()) * 100.0
        momentum = (ratio / ratio.rolling(mom_win).mean()) * 100.0
        return ratio, momentum, False

    # Short-history fallback (< 39 observations) explicitly flagged for transparency
    slow = max(6, n // 2)
    fast = max(3, slow // 3)
    mom_win = max(3, min(9, max(3, n - slow)))
    ratio = (
        rs.rolling(fast, min_periods=fast).mean()
        / rs.rolling(slow, min_periods=slow).mean()
    ) * 100.0
    momentum = (ratio / ratio.rolling(mom_win, min_periods=mom_win).mean()) * 100.0
    return ratio, momentum, True


def convert_to_usd(
    local_prices: pd.Series,
    fx_series: pd.Series | None,
    fx_quote: str,
) -> pd.Series:
    """Convert a local-currency price series to USD.

    fx_quote:
      - 'USD': already USD-denominated (no conversion)
      - 'USD_PER_LOCAL': quote is USD per 1 unit of local currency (e.g. EURUSD=X, GBPUSD=X) -> multiply
      - 'LOCAL_PER_USD': quote is local currency per 1 USD (e.g. INR=X, JPY=X) -> divide
    """
    if fx_quote == "USD" or fx_series is None:
        return local_prices.dropna().astype(float)

    aligned = pd.concat([local_prices, fx_series], axis=1).dropna()
    if aligned.empty:
        return pd.Series(dtype=float, index=local_prices.index[:0])

    px = aligned.iloc[:, 0].astype(float)
    fx = aligned.iloc[:, 1].astype(float).replace(0.0, float("nan"))

    if fx_quote == "USD_PER_LOCAL":
        return (px * fx).dropna()
    if fx_quote == "LOCAL_PER_USD":
        return (px / fx).dropna()
    raise ValueError(f"Unsupported fx_quote: {fx_quote}")


def distinct_pct_1d(series: pd.Series) -> float:
    """Compute 1-day percentage change across the last two distinct observations.

    Avoids artificial 0.0% changes when multi-timezone or weekend calendars are
    forward-filled across non-trading days for a given asset.
    """
    s = series.dropna()
    if len(s) < 2:
        return 0.0
    distinct = s.loc[s.ne(s.shift())]
    if len(distinct) >= 2:
        prev = float(distinct.iloc[-2])
        curr = float(distinct.iloc[-1])
    else:
        prev = float(s.iloc[-2])
        curr = float(s.iloc[-1])
    if prev == 0.0:
        return 0.0
    return round(((curr / prev) - 1.0) * 100.0, 2)


def compute_stocks_above_dma_series(
    close_df: pd.DataFrame,
    window: int = 200,
    min_coverage: int | None = None,
) -> list[dict]:
    """Compute daily count of stocks trading strictly above their N-day SMA.

    Only stocks with at least ``window`` valid non-NaN closes on a given date
    are included in that date's ``evaluatedCount`` denominator.
    """
    if close_df.empty or close_df.shape[1] == 0:
        return []

    df = close_df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]

    threshold = (
        min_coverage
        if min_coverage is not None
        else max(1, min(100, df.shape[1] // 3))
    )
    row_valid = df.notna().sum(axis=1)
    df = df.loc[row_valid >= threshold]
    if df.empty:
        return []

    above_series: dict[str, pd.Series] = {}
    for col in df.columns:
        s = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(s) < window:
            continue
        sma = s.rolling(window=window, min_periods=window).mean()
        above_series[col] = (s > sma).where(sma.notna())

    if not above_series:
        return []

    above_df = pd.DataFrame(above_series, index=df.index)
    eval_counts = above_df.notna().sum(axis=1)
    above_counts = (above_df == True).sum(axis=1)  # noqa: E712

    out: list[dict] = []
    for dt in df.index:
        ev = int(eval_counts.loc[dt])
        if ev <= 0:
            continue
        out.append({
            "date": str(pd.Timestamp(dt).date()),
            "aboveCount": int(above_counts.loc[dt]),
            "evaluatedCount": ev,
        })
    return out


