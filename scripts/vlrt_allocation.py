"""Current VLRT allocation policy using published dashboard observations."""
from __future__ import annotations

import math
import re
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any

from rrg_math import classify_quadrant
from strategy_common import (
    REGIME_MILD_RISK_ON,
    REGIME_NEUTRAL,
    REGIME_RISK_OFF,
    REGIME_RISK_ON,
    VlrtConfig,
    normalize_market_regime,
)

SUPPORTIVE_QUADRANTS = {"Improving", "Leading"}
QUADRANTS = SUPPORTIVE_QUADRANTS | {"Lagging", "Weakening"}
ROTATION_BENCHMARK = "NIFTY_50_TRI"
SECTOR_BREADTH_MIN_COUNT = 10
MARKET_RISK_MAX_AGE_DAYS = 7


def _source_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        try:
            return datetime.strptime(re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", value), "%d %b %Y").date()
        except ValueError:
            return None


def _month_end(day: date) -> date:
    return day.replace(day=monthrange(day.year, day.month)[1])


def _smallcap_rotation(as_of: date, india_rrg: dict[str, Any]) -> dict[str, Any]:
    index = next((i for i in india_rrg.get("instruments", []) if i.get("id") == "NIFTY_SMALLCAP_250"), {})
    points = index.get("seriesByBenchmark", {}).get(ROTATION_BENCHMARK, {}).get("monthly", [])
    quadrants: dict[date, str] = {}
    for point in points:
        day = _source_date(point.get("date"))
        if day is None or day != _month_end(day) or day > as_of or point.get("isPartial"):
            continue
        ratio, momentum = point.get("rsRatio"), point.get("rsMomentum")
        if all(isinstance(value, (float, int)) and math.isfinite(value) and value > 0 for value in (ratio, momentum)):
            quadrants[day] = classify_quadrant(ratio, momentum)

    month = as_of if as_of in quadrants else as_of.replace(day=1) - timedelta(days=1)
    previous = month.replace(day=1) - timedelta(days=1)
    current = quadrants.get(month)
    turn = None
    cursor = month
    while quadrants.get(cursor) in SUPPORTIVE_QUADRANTS:
        prior = cursor.replace(day=1) - timedelta(days=1)
        if quadrants.get(cursor) == "Improving" and quadrants.get(prior) == "Lagging":
            turn = cursor
            break
        cursor = prior

    return {
        "asOfDate": month.isoformat(),
        "quadrant": current,
        "previousQuadrant": quadrants.get(previous),
        "laggingToImprovingDate": turn.isoformat() if turn else None,
    }


def _sector_breadth(month: str, top_down: dict[str, Any]) -> dict[str, Any]:
    sectors: dict[str, str] = {}
    for row in top_down.get("sectors", []):
        monthly = row.get("monthly") or {}
        quadrant = monthly.get("quadrant")
        if row.get("name") and monthly.get("asOf") == month and monthly.get("isStale") is False and quadrant in QUADRANTS:
            sectors[row["name"]] = quadrant
    count = len(sectors)
    positive = sum(q in SUPPORTIVE_QUADRANTS for q in sectors.values())
    return {"supportiveCount": positive, "coveredCount": count, "minimumCount": SECTOR_BREADTH_MIN_COUNT}


def build_vlrt_allocation(
    as_of_date: str,
    terminal: dict[str, Any],
    top_down: dict[str, Any],
    india_rrg: dict[str, Any],
    cfg: VlrtConfig,
) -> dict[str, Any]:
    as_of = date.fromisoformat(as_of_date)
    rotation = _smallcap_rotation(as_of, india_rrg)
    breadth = _sector_breadth(rotation["asOfDate"], top_down)
    covered = breadth["coveredCount"] >= breadth["minimumCount"]
    broad = breadth["supportiveCount"] * 2 >= breadth["coveredCount"]
    raw_market = (terminal.get("marketRisk") or {}).get("regimeLabel")
    observed = _source_date(terminal.get("asOfDate"))
    market = normalize_market_regime(raw_market) if raw_market and observed and 0 <= (as_of - observed).days <= MARKET_RISK_MAX_AGE_DAYS else None
    quadrant = rotation["quadrant"]

    if market == REGIME_RISK_OFF:
        regime, reason = REGIME_RISK_OFF, "Broad market Risk-Off overrides small-cap rotation."
    elif quadrant is None or market is None or not covered:
        regime, reason = REGIME_NEUTRAL, "A confirmed small-cap month, current market risk, or sufficient sector coverage is unavailable."
    elif quadrant in {"Lagging", "Weakening"} and not broad:
        regime, reason = REGIME_RISK_OFF, "Small-cap rotation is weak and fewer than half of covered sectors are Improving or Leading."
    elif quadrant in SUPPORTIVE_QUADRANTS and broad and market in {REGIME_RISK_ON, REGIME_MILD_RISK_ON}:
        if rotation["laggingToImprovingDate"]:
            regime, reason = REGIME_RISK_ON, "The monthly Lagging → Improving turn is intact, with supportive market risk and sector participation."
        else:
            regime, reason = REGIME_MILD_RISK_ON, "Small caps and sectors are supportive without a confirmed Lagging → Improving turn in this rotation."
    else:
        regime, reason = REGIME_NEUTRAL, "Monthly small-cap rotation, market risk and sector participation do not confirm a risk-on allocation."

    return {
        "regime": regime,
        "reason": reason,
        "targetEquityPct": cfg.equity_targets_pct[regime],
        "targetCashPct": 100 - cfg.equity_targets_pct[regime],
        "equityTargetsPct": cfg.equity_targets_pct,
        "marketRegime": market,
        "marketAsOfDate": observed.isoformat() if observed else None,
        "smallcapRotation": rotation,
        "sectorBreadth": breadth,
    }
