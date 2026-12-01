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


def classify_market_phase(
    dist200_pct: float,
    slope200_pct: float,
    slope50_pct: float,
    dist50_pct: float,
    sma50: float,
    sma200: float,
    dd52_pct: float,
    ret63_pct: float,
) -> str:
    """Classify Nifty 500 daily tape into one of four transparent regimes.

    - Downtrend: price meaningfully below 200-DMA alongside weak slope / 50-DMA < 200-DMA / negative 3M trend.
    - Distribution Phase: post-rally topping / rollover off highs with flattening 200-DMA or falling 50-DMA.
    - Trending Market: price cleanly above rising 200-DMA & 50-DMA near 52W highs with positive 3M momentum.
    - Sideways Market: range-bound consolidation / basing near 200-DMA.
    """
    if dist200_pct < -2.0 and (slope200_pct < 0.0 or ret63_pct < -4.0 or sma50 < sma200):
        return "Downtrend"
    if (
        -2.0 <= dist200_pct <= 5.0 and dd52_pct <= -4.0 and (slope50_pct < 0.0 or dist50_pct < -1.5)
    ) or (dist200_pct > 0.0 and slope200_pct < 0.35 and ret63_pct < -2.0 and dd52_pct < -4.0):
        return "Distribution Phase"
    if dist200_pct > 2.5 and sma50 >= sma200 * 0.99 and ret63_pct > 2.0 and dd52_pct > -5.0 and (slope200_pct > 0.15 or slope50_pct > 1.0):
        return "Trending Market"
    return "Sideways Market"


def compute_nifty500_phase_series(close: pd.Series, max_days: int = 2520) -> dict | None:
    """Compute daily Nifty 500 200-DMA, 50-DMA, and 4-phase regime classification."""
    s = pd.to_numeric(close, errors="coerce").dropna().sort_index()
    s = s[~s.index.duplicated(keep="last")]
    if len(s) < 252:
        return None

    sma200 = s.rolling(200, min_periods=200).mean()
    sma50 = s.rolling(50, min_periods=50).mean()
    slope200 = (sma200 / sma200.shift(20) - 1.0) * 100.0
    slope50 = (sma50 / sma50.shift(20) - 1.0) * 100.0
    dist200 = (s / sma200 - 1.0) * 100.0
    dist50 = (s / sma50 - 1.0) * 100.0
    hi52 = s.rolling(252, min_periods=200).max()
    dd52 = (s / hi52 - 1.0) * 100.0
    ret63 = (s / s.shift(63) - 1.0) * 100.0

    df = pd.DataFrame({
        "close": s,
        "sma200": sma200,
        "sma50": sma50,
        "slope200": slope200,
        "slope50": slope50,
        "dist200": dist200,
        "dist50": dist50,
        "dd52": dd52,
        "ret63": ret63,
    }).dropna()
    if df.empty:
        return None

    df = df.iloc[-max_days:]
    rows: list[dict] = []
    for dt, r in df.iterrows():
        phase = classify_market_phase(
            float(r.dist200),
            float(r.slope200),
            float(r.slope50),
            float(r.dist50),
            float(r.sma50),
            float(r.sma200),
            float(r.dd52),
            float(r.ret63),
        )
        rows.append({
            "date": str(pd.Timestamp(dt).date()),
            "close": round(float(r.close), 2),
            "sma200": round(float(r.sma200), 2),
            "sma50": round(float(r.sma50), 2),
            "dist200Pct": round(float(r.dist200), 2),
            "slope200Pct": round(float(r.slope200), 2),
            "dd52Pct": round(float(r.dd52), 2),
            "ret63Pct": round(float(r.ret63), 2),
            "phase": phase,
        })

    cur = rows[-1]
    streak = 0
    for item in reversed(rows):
        if item["phase"] == cur["phase"]:
            streak += 1
        else:
            break

    return {
        "index": "NIFTY 500",
        "source": "niftyindices.com + Yahoo Finance (^CRSLDX)",
        "currentPhase": cur["phase"],
        "phaseStreakDays": streak,
        "latestDate": cur["date"],
        "latestClose": cur["close"],
        "latestSma200": cur["sma200"],
        "latestSma50": cur["sma50"],
        "latestDist200Pct": cur["dist200Pct"],
        "latestSlope200Pct": cur["slope200Pct"],
        "latestDd52Pct": cur["dd52Pct"],
        "latestRet63Pct": cur["ret63Pct"],
        "series": rows,
    }


DEFAULT_ROTATION_RULES: dict = {
    "ne_max_deg": 90.0,
    "se_sw_min_deg": 135.0,
    "sw_max_deg": 270.0,
    "persistent_ne_min_weeks": 2,
    "hook_lookback": 4,
    "failed_lookback": 5,
    "tail_weeks": 6,
}


def compute_rotation_heading(dx: float, dy: float) -> float:
    """Return clockwise heading angle in degrees where North (+RS-Momentum) = 0 deg."""
    if abs(dx) < 1e-12 and abs(dy) < 1e-12:
        return 0.0
    import math

    return round((math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0, 1)


def _heading_compass(deg: float, speed: float) -> str:
    if speed < 1e-4:
        return "Flat"
    if deg < 90.0:
        return "NE"
    if deg < 180.0:
        return "SE"
    if deg < 270.0:
        return "SW"
    return "NW"


def compute_rotation_analytics(
    weekly_points: list[dict],
    rules: dict | None = None,
    unit: str = "w",
) -> dict | None:
    """Compute completed-bar rotation vector analytics and pattern detections.

    Strictly filters out partial/intra-week points (`isPartial=True`).
    Convention: North (+RS-Momentum) = 0 deg, increasing clockwise.
    """
    import math

    cfg = {**DEFAULT_ROTATION_RULES, **(rules or {})}
    pts = [p for p in weekly_points if not p.get("isPartial")]
    if len(pts) < 3:
        return None

    steps: list[dict] = []
    for i in range(1, len(pts)):
        prev_p = pts[i - 1]
        cur_p = pts[i]
        dx = float(cur_p["rsRatio"]) - float(prev_p["rsRatio"])
        dy = float(cur_p["rsMomentum"]) - float(prev_p["rsMomentum"])
        hd = compute_rotation_heading(dx, dy)
        spd = math.hypot(dx, dy)
        steps.append({
            "date": cur_p["date"],
            "quadrant": classify_quadrant(float(cur_p["rsRatio"]), float(cur_p["rsMomentum"])),
            "prevQuadrant": classify_quadrant(float(prev_p["rsRatio"]), float(prev_p["rsMomentum"])),
            "dx": dx,
            "dy": dy,
            "headingDeg": hd,
            "speed": spd,
            "rsRatio": float(cur_p["rsRatio"]),
            "rsMomentum": float(cur_p["rsMomentum"]),
        })

    cur = steps[-1]
    prev_step = steps[-2] if len(steps) >= 2 else None
    speed_accel = round(cur["speed"] - (prev_step["speed"] if prev_step else cur["speed"]), 3)

    tail_n = int(cfg["tail_weeks"])
    recent_steps = steps[-tail_n:]
    tail_dist = round(sum(s["speed"] for s in recent_steps), 3)

    ne_streak = 0
    for s in reversed(steps):
        if 0.0 <= s["headingDeg"] <= float(cfg["ne_max_deg"]) and s["speed"] > 1e-4:
            ne_streak += 1
        else:
            break

    mom_streak = 0
    for s in reversed(steps):
        if s["dy"] > 0:
            mom_streak += 1
        else:
            break

    quad_streak = 0
    for s in reversed(steps):
        if s["quadrant"] == cur["quadrant"]:
            quad_streak += 1
        else:
            break

    ne_share = round(
        (sum(1 for s in recent_steps if 0.0 <= s["headingDeg"] <= 105.0 and s["speed"] > 1e-4) / max(1, len(recent_steps)))
        * 100.0,
        1,
    )

    # Pattern detection on completed weekly observations
    patterns: list[str] = []
    cur_q = cur["quadrant"]
    prev_q = cur["prevQuadrant"]
    prior_qs = [s["quadrant"] for s in steps[-int(cfg["hook_lookback"]) - 1 : -1]]

    if cur_q == "Leading" and prev_q == "Improving":
        patterns.append("Improving → Leading")
    elif cur_q == "Improving" and prev_q == "Lagging":
        patterns.append("Lagging → Improving Turn")

    if cur_q == "Leading" and prev_q == "Weakening":
        patterns.append("Weakening → Leading Hook")
    elif cur_q in ("Leading", "Weakening") and "Weakening" in prior_qs and 0.0 <= cur["headingDeg"] <= float(cfg["ne_max_deg"]) and cur["dy"] > 0:
        patterns.append("Weakening → Leading Hook")

    if ne_streak >= int(cfg["persistent_ne_min_weeks"]):
        patterns.append("Persistent NE Heading")

    # Failed rotation: previously rose into Improving or had NE momentum within lookback, now rolling back SE/SW or Lagging
    fail_window = steps[-int(cfg["failed_lookback"]) - 1 : -1]
    had_prior_turn = any(s["quadrant"] == "Improving" or (0.0 <= s["headingDeg"] <= 90.0 and s["dy"] > 0.05) for s in fail_window)
    is_rolling_back = cur["headingDeg"] >= float(cfg["se_sw_min_deg"]) and cur["dy"] < 0
    if had_prior_turn and cur_q == "Lagging" and is_rolling_back:
        patterns.append("Failed Rotation")

    # Deteriorating leadership: right side (RS-Ratio >= 100) heading SE/SW for >=2 weeks or dropping out of Leading
    sw_streak = 0
    for s in reversed(steps):
        if float(cfg["se_sw_min_deg"]) <= s["headingDeg"] <= float(cfg["sw_max_deg"]) and s["speed"] > 1e-4:
            sw_streak += 1
        else:
            break
    if (cur["rsRatio"] >= 100.0 and sw_streak >= 2) or (prev_q == "Leading" and cur_q in ("Weakening", "Lagging")):
        patterns.append("Deteriorating Leadership")

    return {
        "asOfCompletedDate": cur["date"],
        "quadrant": cur_q,
        "prevQuadrant": prev_q,
        "transition": f"{prev_q} → {cur_q}" if prev_q != cur_q else f"{cur_q} ({quad_streak}{unit})",
        "quadrantStreakWeeks": quad_streak,
        "rsRatio": round(cur["rsRatio"], 2),
        "rsMomentum": round(cur["rsMomentum"], 2),
        "headingDeg": cur["headingDeg"],
        "compass": _heading_compass(cur["headingDeg"], cur["speed"]),
        "speed": round(cur["speed"], 3),
        "speedAccel": speed_accel,
        "tailDistance6w": tail_dist,
        "neStreakWeeks": ne_streak,
        "neShare6wPct": ne_share,
        "momentumStreakWeeks": mom_streak,
        "patterns": patterns,
    }



