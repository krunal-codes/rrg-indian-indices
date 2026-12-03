#!/usr/bin/env python3
"""Application-wide RRG query helpers for MCP (India, World, Multi-Asset, Terminal Intelligence, Trails, Crisis Replay)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from nifty500_screener import (
    BOOTSTRAP_INDIA_PATH,
    _group_rows,
    _latest_completed_point,
    _prev_completed_point,
    build_industry_stocks_rrg_payload,
    build_sub_industries_index_rrg_payload,
    build_sub_industry_stocks_rrg_payload,
)
from rrg_math import classify_quadrant

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP_WORLD_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"
TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"
CRISIS_REPLAY_PATH = ROOT / "src" / "data" / "crisisReplay.json"


def _rrg_signal_metrics(rs_ratio: float, rs_momentum: float, prev_q: str, cur_q: str) -> dict[str, Any]:
    radius = round(math.hypot(rs_ratio - 100.0, rs_momentum - 100.0), 2)
    tier = (
        "Low / Neutral"
        if radius <= 2.0
        else "Moderate"
        if radius <= 5.0
        else "Strong"
        if radius <= 8.0
        else "High Conviction"
    )
    return {
        "convictionRadius": radius,
        "convictionTier": tier,
        "isCurlUp": prev_q == "Lagging" and cur_q == "Improving",
        "isEarlyInflection": cur_q == "Improving" and rs_momentum > 100.0 and rs_ratio < 100.0,
    }


def _load_json(path: Path, label: str) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing {label} data at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_market_risk_regime(timeframe: str = "monthly") -> dict[str, Any]:
    """Return India Market Risk Regime summary for weekly or monthly timeframe."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    data = _load_json(RISK_REGIME_PATH, "risk regime")
    tf_block = data.get(timeframe) or {}
    return {
        "timeframe": timeframe,
        "summary": tf_block.get("summary", {}),
        "asOf": data.get("asOf"),
    }


def get_nifty500_market_phase() -> dict[str, Any]:
    """Return current Nifty 500 Market Phase (breadth, % above 200DMA/50DMA, net new highs/lows)."""
    data = _load_json(TERMINAL_PATH, "terminal intelligence")
    return {
        "nifty500Phase": data.get("nifty500Phase", {}),
        "asOfDate": data.get("asOfDate"),
    }


def get_terminal_intelligence(section: str | None = None) -> dict[str, Any]:
    """Return macro indicators, institutional FII/DII flows, market risk, Nifty 500 phase, or rotation intelligence."""
    data = _load_json(TERMINAL_PATH, "terminal intelligence")
    available = [
        "indicators",
        "institutionalFlows",
        "marketRisk",
        "nifty500Phase",
        "rotationIntelligence",
        "unavailableEconomicCycle",
    ]
    if section:
        key = section.strip()
        if key not in available:
            raise ValueError(f"Unknown section '{section}'. Allowed: {', '.join(available)}")
        return {
            "asOfDate": data.get("asOfDate"),
            "section": key,
            key: data.get(key),
        }
    return {
        "asOfDate": data.get("asOfDate"),
        "availableSections": available,
        "nifty500Phase": data.get("nifty500Phase"),
        "marketRisk": data.get("marketRisk"),
        "institutionalFlows": data.get("institutionalFlows"),
        "rotationIntelligence": data.get("rotationIntelligence"),
        "indicatorsCount": len(data.get("indicators") or []),
    }


def screen_world_rrg(
    timeframe: str = "weekly",
    benchmark: str = "ACWI",
    quadrants: list[str] | None = None,
    groups: list[str] | None = None,
    currency_mode: str = "USD",
) -> dict[str, Any]:
    """Screen all 51 World RRG instruments (global equities, commodities, bonds, currencies) on Weekly or Monthly RRG."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    mode = (currency_mode or "USD").strip().upper()
    if mode not in ("USD", "LOCAL"):
        raise ValueError("currency_mode must be 'USD' or 'LOCAL'")

    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])
    target_groups = {g.strip().lower() for g in groups if g.strip()} if groups else None

    boot = _load_json(BOOTSTRAP_WORLD_PATH, "world RRG bootstrap")
    series_key = "seriesByBenchmark" if mode == "USD" else "localSeriesByBenchmark"
    fallback_key = "series" if mode == "USD" else "localSeries"

    rows: list[dict[str, Any]] = []
    for inst in boot.get("instruments", []):
        if inst.get("id") == benchmark:
            continue
        wl = inst.get("watchlist", "")
        if target_groups and wl.lower() not in target_groups:
            continue
        pts = (
            inst.get(series_key, {}).get(benchmark, {}).get(timeframe)
            or inst.get(fallback_key, {}).get(timeframe, [])
        )
        cur = _latest_completed_point(pts)
        if not cur:
            continue
        prev = _prev_completed_point(pts)
        q = classify_quadrant(float(cur["rsRatio"]), float(cur["rsMomentum"]))
        if q not in target_quads:
            continue
        prev_q = classify_quadrant(float(prev["rsRatio"]), float(prev["rsMomentum"])) if prev else q
        rs_r = round(float(cur["rsRatio"]), 2)
        rs_m = round(float(cur["rsMomentum"]), 2)
        rows.append({
            "id": inst["id"],
            "shortCode": inst.get("shortCode"),
            "name": inst["name"],
            "group": wl,
            "assetType": inst.get("assetType"),
            "currency": inst.get("currency"),
            "date": cur["date"],
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": rs_r,
            "rsMomentum": rs_m,
            "price": cur.get("price"),
            **_rrg_signal_metrics(rs_r, rs_m, prev_q, q),
        })

    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "currencyMode": mode,
        "asOfDate": boot.get("asOfDate"),
        "quadrantsFilter": sorted(target_quads),
        "groupsFilter": sorted(target_groups) if target_groups else "ALL",
        "matchedCount": len(rows),
        "instruments": rows,
        "byGroup": _group_rows(rows, "group"),
        "byQuadrant": _group_rows(rows, "quadrant"),
    }


def screen_india_multi_asset(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
) -> dict[str, Any]:
    """Screen India Alternative Assets & ETFs (Gold, Silver, Debt, etc.) on Weekly or Monthly RRG."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])
    boot = _load_json(BOOTSTRAP_INDIA_PATH, "India RRG bootstrap")

    rows: list[dict[str, Any]] = []
    for inst in boot.get("instruments", []):
        wl = inst.get("watchlist", "")
        if wl != "Alternative Assets" and inst.get("assetType") != "ETF":
            continue
        pts = (
            inst.get("seriesByBenchmark", {}).get(benchmark, {}).get(timeframe)
            or inst.get("series", {}).get(timeframe, [])
        )
        cur = _latest_completed_point(pts)
        if not cur:
            continue
        prev = _prev_completed_point(pts)
        q = classify_quadrant(float(cur["rsRatio"]), float(cur["rsMomentum"]))
        if q not in target_quads:
            continue
        prev_q = classify_quadrant(float(prev["rsRatio"]), float(prev["rsMomentum"])) if prev else q
        rs_r = round(float(cur["rsRatio"]), 2)
        rs_m = round(float(cur["rsMomentum"]), 2)
        rows.append({
            "id": inst["id"],
            "name": inst["name"],
            "group": wl,
            "assetType": inst.get("assetType"),
            "date": cur["date"],
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": rs_r,
            "rsMomentum": rs_m,
            "price": cur.get("price"),
            **_rrg_signal_metrics(rs_r, rs_m, prev_q, q),
        })

    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "quadrantsFilter": sorted(target_quads),
        "matchedCount": len(rows),
        "assets": rows,
        "byQuadrant": _group_rows(rows, "quadrant"),
    }


def _find_instrument_in_bootstrap(
    boot: dict[str, Any],
    instrument_id: str,
    timeframe: str,
    benchmark: str,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    target = instrument_id.strip().upper()
    for inst in boot.get("instruments", []):
        candidates = {
            str(inst.get("id") or "").upper(),
            str(inst.get("shortCode") or "").upper(),
            str(inst.get("name") or "").upper(),
        }
        if target in candidates:
            pts = (
                inst.get("seriesByBenchmark", {}).get(benchmark, {}).get(timeframe)
                or inst.get("series", {}).get(timeframe, [])
            )
            return inst, pts
    return None, []


def get_rrg_trail(
    instrument_id: str,
    universe: str = "india",
    timeframe: str = "weekly",
    benchmark: str | None = None,
    tail_length: int = 8,
) -> dict[str, Any]:
    """Return the recent N-period RRG rotation trail for an India index/stock, World asset, or Nifty 500 Sub-Industry."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    univ = (universe or "india").strip().lower()
    tail = max(1, min(int(tail_length), 52))

    if univ == "world":
        bench = benchmark or "ACWI"
        boot = _load_json(BOOTSTRAP_WORLD_PATH, "world RRG bootstrap")
        inst, pts = _find_instrument_in_bootstrap(boot, instrument_id, timeframe, bench)
    elif univ == "sub_industry":
        bench = benchmark or "NIFTY_50"
        payload = build_sub_industries_index_rrg_payload(benchmark=bench)
        inst, pts = _find_instrument_in_bootstrap(payload, instrument_id, timeframe, bench)
    elif univ == "india":
        bench = benchmark or "NIFTY_50"
        boot = _load_json(BOOTSTRAP_INDIA_PATH, "India RRG bootstrap")
        inst, pts = _find_instrument_in_bootstrap(boot, instrument_id, timeframe, bench)
    else:
        raise ValueError("universe must be 'india', 'world', or 'sub_industry'")

    if not inst:
        raise ValueError(f"Instrument '{instrument_id}' not found in universe '{univ}'.")

    completed = [p for p in pts if not p.get("isPartial")]
    sliced = completed[-tail:]
    trail = []
    for i, p in enumerate(sliced):
        rs_r = round(float(p["rsRatio"]), 2)
        rs_m = round(float(p["rsMomentum"]), 2)
        q = classify_quadrant(rs_r, rs_m)
        prev_p = sliced[i - 1] if i > 0 else None
        prev_q = classify_quadrant(round(float(prev_p["rsRatio"]), 2), round(float(prev_p["rsMomentum"]), 2)) if prev_p else q
        trail.append({
            "date": p.get("date"),
            "rsRatio": rs_r,
            "rsMomentum": rs_m,
            "quadrant": q,
            "price": p.get("price"),
            **_rrg_signal_metrics(rs_r, rs_m, prev_q, q),
        })
    return {
        "universe": univ,
        "instrumentId": inst.get("id"),
        "name": inst.get("name"),
        "group": inst.get("watchlist"),
        "timeframe": timeframe,
        "benchmark": bench,
        "tailLength": len(trail),
        "trail": trail,
    }


def get_crisis_replay(crisis_id: str | None = None) -> dict[str, Any]:
    """Return historical macro crisis replay scenarios (2008 GFC, 2020 COVID, etc.) and their RRG snapshots."""
    data = _load_json(CRISIS_REPLAY_PATH, "crisis replay")
    crises = data.get("crises") or []
    if crisis_id:
        target = crisis_id.strip().lower()
        match = next((c for c in crises if str(c.get("id", "")).lower() == target), None)
        if not match:
            ids = [c.get("id") for c in crises]
            raise ValueError(f"Crisis '{crisis_id}' not found. Available: {ids}")
        return {"crisis": match}
    return {
        "crisesCount": len(crises),
        "crises": [
            {
                "id": c.get("id"),
                "title": c.get("title"),
                "date": c.get("date"),
                "summary": c.get("summary"),
            }
            for c in crises
        ],
    }


__all__ = [
    "build_industry_stocks_rrg_payload",
    "build_sub_industry_stocks_rrg_payload",
    "get_crisis_replay",
    "get_market_risk_regime",
    "get_nifty500_market_phase",
    "get_rrg_trail",
    "get_terminal_intelligence",
    "screen_india_multi_asset",
    "screen_world_rrg",
]
