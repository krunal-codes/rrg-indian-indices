#!/usr/bin/env python3
"""MCP server exposing the entire India & Global RRG Terminal (stdio, sse, and streamable-http).

Covers all 6 terminal modules strictly on Weekly and Monthly timeframes (no daily RRG):
1. Market Risk Regime (4-instrument RRG score -8..+8)
2. Nifty 500 Phase (200-DMA structure & phase)
3. Stress & Breadth (VIX, HY spread, 200-DMA breadth across cap tiers, valuations)
4. Macro & FPI Flows (NSE FII/DII cash, NSDL 24-sector FPI radar, global macro tide)
5. India RRG (Asset Class Eq vs Gold, Mid/Smallcap, Weekly/Monthly Sector Rotation, 94 Sub-Industries, 501 Stocks)
6. World RRG (51 global macro/equity/commodity/FX/bond instruments in USD or Local currency)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # pragma: no cover - fallback for mcp < 2.0
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_stage2_stocks import analyze_custom_symbols  # noqa: E402
from nifty500_screener import (  # noqa: E402
    build_sub_industries_index_rrg_payload,
    find_top_down_leaders as _find_top_down_leaders,
    screen_nifty500_stocks as _screen_nifty500_stocks,
    screen_sectors_and_industries as _screen_sectors_and_industries,
    screen_sub_industries as _screen_sub_industries,
)
from rrg_math import classify_quadrant  # noqa: E402

TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"
STAGE2_PATH = ROOT / "src" / "data" / "stage2Stocks.json"
ATH_BREAKOUT_PATH = ROOT / "src" / "data" / "athBreakouts.json"
INDIA_BOOTSTRAP_PATH = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
WORLD_BOOTSTRAP_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"

SERVER_INSTRUCTIONS = """
India & Global RRG Terminal MCP Server (Weekly & Monthly RRG-style 10/30 SMA + 9 SMA).
Recommended Top-Down Workflow:
1. Check macro risk & breadth: call get_market_risk_regime(), get_nifty500_market_phase(), and get_market_stress_and_breadth().
2. Check institutional flows: call get_macro_and_fpi_flows() for NSE FII/DII cash and NSDL 24-sector FPI radar.
3. Check Asset Class (Nifty 500 vs Gold) & Market Cap (Midcap 150 vs Smallcap 250): call get_india_asset_and_cap_rrg().
4. Check Sectors & 94 Sub-Industries: call get_sector_rotation_summary(timeframe='weekly'|'monthly') and screen_sub_industries(quadrants=['Leading','Improving']).
5. Drill into Nifty 500 stocks: call screen_nifty500_stocks(sub_industry=..., timeframe='weekly'|'monthly') or find_top_down_leaders().
6. For global macro context: call screen_world_rrg(timeframe='monthly', benchmark='ACWI').
Note: Only 'weekly' and 'monthly' timeframes are supported for RRG; daily RRG is intentionally disabled.
Signal Indicators (included on RRG rows and Market Risk Regime):
- convictionRadius: Euclidean distance from (100, 100), i.e. hypot(rsRatio - 100, rsMomentum - 100). <=2 is Low/Neutral, 2-5 Moderate, 5-8 Strong, >8 High Conviction.
- isCurlUp: True when transitioning directly from Lagging -> Improving (early-stage inflection).
- isEarlyInflection: True when in Improving with rsMomentum > 100 and rsRatio < 100.
""".strip()

mcp = MCPServer("India-RRG-Terminal", instructions=SERVER_INSTRUCTIONS)


def _validate_timeframe(timeframe: str) -> str:
    tf = (timeframe or "weekly").strip().lower()
    if tf not in ("weekly", "monthly"):
        raise ValueError("Only 'weekly' and 'monthly' timeframes are supported (daily is disabled).")
    return tf


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing data file at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _completed_points(pts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    completed = [p for p in pts if not p.get("isPartial")]
    return completed if completed else pts


def _extract_series(
    inst: dict[str, Any],
    timeframe: str,
    benchmark: str,
    use_local: bool = False,
) -> list[dict[str, Any]]:
    if use_local:
        by_b = inst.get("localSeriesByBenchmark") or {}
        if benchmark in by_b and timeframe in by_b[benchmark]:
            return by_b[benchmark][timeframe]
        return (inst.get("localSeries") or {}).get(timeframe, [])
    by_b = inst.get("seriesByBenchmark") or {}
    if benchmark in by_b and timeframe in by_b[benchmark]:
        return by_b[benchmark][timeframe]
    return (inst.get("series") or {}).get(timeframe, [])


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


def _score_bootstrap_instruments(
    boot: dict[str, Any],
    timeframe: str,
    benchmark: str,
    quadrants: list[str] | None = None,
    watchlist: str | None = None,
    ids: list[str] | None = None,
    use_local: bool = False,
) -> list[dict[str, Any]]:
    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])
    id_set = set(ids) if ids else None
    wl_filter = watchlist.strip().lower() if watchlist else None
    rows: list[dict[str, Any]] = []
    for inst in boot.get("instruments", []):
        iid = inst.get("id", "")
        if id_set is not None and iid not in id_set:
            continue
        if iid == benchmark:
            continue
        if wl_filter and str(inst.get("watchlist", "")).lower() != wl_filter:
            continue
        pts = _completed_points(_extract_series(inst, timeframe, benchmark, use_local=use_local))
        if not pts:
            continue
        last = pts[-1]
        prev = pts[-2] if len(pts) >= 2 else None
        r_val = round(float(last["rsRatio"]), 2)
        m_val = round(float(last["rsMomentum"]), 2)
        q = classify_quadrant(r_val, m_val)
        if q not in target_quads:
            continue
        prev_q = classify_quadrant(round(float(prev["rsRatio"]), 2), round(float(prev["rsMomentum"]), 2)) if prev else q
        rows.append({
            "id": iid,
            "shortCode": inst.get("shortCode", iid),
            "name": inst.get("name", iid),
            "assetType": inst.get("assetType"),
            "watchlist": inst.get("watchlist"),
            "date": last.get("date"),
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": r_val,
            "rsMomentum": m_val,
            "price": last.get("price"),
            **_rrg_signal_metrics(r_val, m_val, prev_q, q),
        })
    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return rows


@mcp.resource("rrg://terminal/guide")
def get_terminal_guide() -> str:
    """Guide to using the India & Global RRG Terminal MCP tools."""
    return SERVER_INSTRUCTIONS


@mcp.tool()
def get_market_risk_regime(timeframe: str = "monthly") -> dict[str, Any]:
    """Get the current India Market Risk Regime (Risk-On / Mild Risk-On / Neutral / Risk-Off, -8..+8) with convictionRadius & early-inflection curl-up flags."""
    tf = _validate_timeframe(timeframe)
    data = _load_json(RISK_REGIME_PATH)
    tf_block = data.get(tf) or {}
    summary = dict(tf_block.get("summary") or {})
    timeline = [r for r in (tf_block.get("timeline") or []) if not r.get("isPartial")]
    latest = timeline[-1] if timeline else (tf_block.get("timeline") or [{}])[-1]
    inst_map = latest.get("instruments") or {}
    conviction_by_basket = {}
    pro_risk_improving = []
    pro_risk_curl_up = []
    for bid, bval in inst_map.items():
        sig = _rrg_signal_metrics(
            float(bval.get("rsRatio", 100.0)),
            float(bval.get("rsMomentum", 100.0)),
            str(bval.get("prevQuadrant") or bval.get("quadrant") or ""),
            str(bval.get("quadrant") or ""),
        )
        conviction_by_basket[bid] = {
            "quadrant": bval.get("quadrant"),
            "prevQuadrant": bval.get("prevQuadrant"),
            **sig,
        }
        if bid in ("RISK_APPETITE", "CYCLICALS") and bval.get("quadrant") == "Improving":
            pro_risk_improving.append(bid)
            if sig["isCurlUp"]:
                pro_risk_curl_up.append(bid)
    return {
        "timeframe": tf,
        "summary": summary,
        "inflectionSignal": {
            "proRiskImproving": pro_risk_improving,
            "proRiskCurlUp": pro_risk_curl_up,
            "bothProRiskImproving": len(pro_risk_improving) == 2,
            "hasEarlyInflection": len(pro_risk_improving) > 0,
            "convictionByBasket": conviction_by_basket,
        },
        "asOf": data.get("asOfDate") or data.get("asOf"),
    }


@mcp.tool()
def get_nifty500_market_phase() -> dict[str, Any]:
    """Get the current Nifty 500 Market Phase (Sideways / Trending / Distribution / Downtrend, 200-DMA & 50-DMA structure, 52W drawdown)."""
    data = _load_json(TERMINAL_PATH)
    phase = dict(data.get("nifty500Phase") or {})
    phase.pop("series", None)  # Keep response compact for LLM context
    return {
        "nifty500Phase": phase,
        "asOfDate": data.get("asOfDate"),
    }


@mcp.tool()
def get_market_stress_and_breadth() -> dict[str, Any]:
    """Get Stress & Breadth metrics: global/Indian VIX & HY spread triggers, caution flags, 200-DMA breadth across Nifty 500/50/Midcap 150/Smallcap 250, and NSE index valuations."""
    data = _load_json(TERMINAL_PATH)
    mr = data.get("marketRisk") or {}
    breadth = dict(mr.get("breadth") or {})
    # Strip multi-year daily arrays from byIndex while preserving latest snapshot
    by_index_summary: dict[str, Any] = {}
    for k, v in (breadth.get("byIndex") or {}).items():
        if isinstance(v, dict):
            entry = {bk: bv for bk, bv in v.items() if bk != "series"}
            if isinstance(v.get("series"), list) and v["series"]:
                entry["latest"] = v["series"][-1]
            by_index_summary[k] = entry
    breadth["byIndex"] = by_index_summary
    return {
        "asOfDate": data.get("asOfDate"),
        "regimeLabel": mr.get("regimeLabel"),
        "globalStress": mr.get("globalStress"),
        "indianStress": mr.get("indianStress"),
        "breadth": breadth,
        "valuations": mr.get("valuations"),
        "pillarAssessments": mr.get("pillarAssessments"),
        "contradictions": mr.get("contradictions"),
    }


@mcp.tool()
def get_macro_and_fpi_flows(
    sector_filter: str | None = None,
    top_sectors: int = 24,
) -> dict[str, Any]:
    """Get Macro & FPI Flows: NSE FII/DII daily cash, cumulative horizons, NSDL 24-sector FPI radar, 2026 monthly FPI, and global macro tide indicators."""
    data = _load_json(TERMINAL_PATH)
    flows = data.get("institutionalFlows") or {}
    nsdl = flows.get("nsdlSectorFpi") or {}
    sectors = nsdl.get("sectors") or []
    if sector_filter:
        q = sector_filter.strip().lower()
        sectors = [s for s in sectors if q in str(s.get("sector", "")).lower()]
    if top_sectors > 0:
        sectors = sectors[:top_sectors]
    compact_sectors = [
        {k: v for k, v in s.items() if k != "history"}
        for s in sectors
    ]
    return {
        "asOfDate": data.get("asOfDate"),
        "fiiDiiLatest": (flows.get("fiiDiiDaily") or [])[-6:],
        "cumulativeHorizons": flows.get("cumulativeHorizons"),
        "nsdlLatestPeriod": nsdl.get("latestPeriod"),
        "nsdlSectorsCount": len(compact_sectors),
        "nsdlSectors": compact_sectors,
        "nsdlMonthly2026": flows.get("nsdlMonthly2026"),
        "macroIndicators": [
            {k: v for k, v in ind.items() if k != "series"}
            for ind in (data.get("indicators") or [])
        ],
    }


@mcp.tool()
def get_india_asset_and_cap_rrg(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
) -> dict[str, Any]:
    """Get Top-Down Step 1 (Asset Class: Nifty 500 vs Gold BeES) & Step 2 (Market Cap: Midcap 150 vs Smallcap 250 + Microcap 250) on Weekly or Monthly RRG."""
    tf = _validate_timeframe(timeframe)
    boot = _load_json(INDIA_BOOTSTRAP_PATH)
    target_ids = ["NIFTY_500", "GOLD_BEES", "NIFTY_50", "NIFTY_NEXT_50", "NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250", "NIFTY_MICROCAP_250"]
    rows = _score_bootstrap_instruments(boot, tf, benchmark, ids=target_ids)
    return {
        "timeframe": tf,
        "benchmark": benchmark,
        "asOfDate": boot.get("asOfDate"),
        "instruments": rows,
    }


@mcp.tool()
def get_sector_rotation_summary(
    timeframe: str = "weekly",
    quadrant: str | None = None,
) -> dict[str, Any]:
    """Get the 38-row Sector Rotation summary (Weekly or Monthly) with completed quadrant, streak/transition, >200D breadth (4W or 4M), returns, and NSDL FPI."""
    tf = _validate_timeframe(timeframe)
    data = _load_json(TERMINAL_PATH)
    rot = data.get("rotationIntelligence") or {}
    sectors = rot.get("sectors") or []
    q_filter = quadrant.strip() if quadrant else None

    if tf == "weekly":
        rows = [
            s for s in sectors
            if q_filter is None or s.get("quadrant") == q_filter
        ]
        return {
            "timeframe": "weekly",
            "benchmark": rot.get("benchmark", "NIFTY_50"),
            "asOfCompletedDate": rot.get("asOfCompletedDate"),
            "count": len(rows),
            "sectors": rows,
        }

    # Monthly: compute from completed monthly candles in indianIndicesBootstrap.json
    boot = _load_json(INDIA_BOOTSTRAP_PATH)
    inst_map = {i["id"]: i for i in boot.get("instruments", [])}
    monthly_rows: list[dict[str, Any]] = []
    latest_m_date = ""
    for row in sectors:
        inst = inst_map.get(row["id"])
        pts = _completed_points(_extract_series(inst, "monthly", "NIFTY_50")) if inst else []
        if not pts:
            continue
        last = pts[-1]
        prev = pts[-2] if len(pts) >= 2 else None
        prev3m = pts[-4] if len(pts) >= 4 else None
        latest_m_date = latest_m_date or str(last.get("date", ""))
        q = classify_quadrant(float(last["rsRatio"]), float(last["rsMomentum"]))
        if q_filter and q != q_filter:
            continue
        prev_q = classify_quadrant(float(prev["rsRatio"]), float(prev["rsMomentum"])) if prev else q
        m1_pct = round(((float(last["price"]) / float(prev["price"])) - 1.0) * 100.0, 1) if prev and prev.get("price") and last.get("price") else None
        m3_pct = round(((float(last["price"]) / float(prev3m["price"])) - 1.0) * 100.0, 1) if prev3m and prev3m.get("price") and last.get("price") else None
        monthly_rows.append({
            "id": row["id"],
            "name": row["name"],
            "category": row.get("category"),
            "constituentCount": row.get("constituentCount"),
            "quadrant": q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": round(float(last["rsRatio"]), 2),
            "rsMomentum": round(float(last["rsMomentum"]), 2),
            "pctAbove200DmaMonthly": row.get("pctAbove200DmaMonthly"),
            "pctAbove200DmaDelta4m": row.get("pctAbove200DmaDelta4m"),
            "ret1mPct": m1_pct,
            "ret3mPct": m3_pct,
            "nsdlSector": row.get("nsdlSector"),
            "nsdlLatest1FCr": row.get("nsdlLatest1FCr"),
            "nsdlM3Cr": row.get("nsdlM3Cr"),
        })
    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    monthly_rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return {
        "timeframe": "monthly",
        "benchmark": "NIFTY_50",
        "asOfCompletedDate": latest_m_date,
        "count": len(monthly_rows),
        "sectors": monthly_rows,
    }


@mcp.tool()
def screen_sectors_and_industries(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    include_synthetic_industries: bool = True,
) -> dict[str, Any]:
    """Screen 102 official NSE sectoral/thematic/strategy indices and all 20 synthetic Equal-Weight Nifty 500 industries on Weekly or Monthly RRG."""
    tf = _validate_timeframe(timeframe)
    return _screen_sectors_and_industries(
        timeframe=tf,
        benchmark=benchmark,
        quadrants=quadrants,
        include_synthetic_industries=include_synthetic_industries,
    )


@mcp.tool()
def screen_sub_industries(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    min_stocks: int = 1,
) -> dict[str, Any]:
    """Screen all 94 granular Nifty 500 Sub-Industries (e.g. Aerospace & Defense, Capital Markets, Asset Management) on Weekly or Monthly RRG."""
    tf = _validate_timeframe(timeframe)
    return _screen_sub_industries(
        timeframe=tf,
        benchmark=benchmark,
        quadrants=quadrants,
        min_stocks=min_stocks,
    )


@mcp.tool()
def screen_nifty500_stocks(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    industry: str | None = None,
    sub_industry: str | None = None,
    sector_id: str | None = None,
    above_200dma_only: bool = False,
    limit: int = 100,
) -> dict[str, Any]:
    """Screen all 501 Nifty 500 stocks by RRG quadrant, official NSE sector, broad industry, or 94 granular sub-industries on Weekly or Monthly timeframe."""
    tf = _validate_timeframe(timeframe)
    return _screen_nifty500_stocks(
        timeframe=tf,
        benchmark=benchmark,
        quadrants=quadrants,
        industry=industry,
        sub_industry=sub_industry,
        sector_id=sector_id,
        above_200dma_only=above_200dma_only,
        limit=limit,
    )


@mcp.tool()
def find_top_down_leaders(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
) -> dict[str, Any]:
    """One-shot top-down AI screener: finds Leading/Improving sectors, 20 industries, and 94 sub-industries AND their Leading/Improving constituent stocks."""
    tf = _validate_timeframe(timeframe)
    return _find_top_down_leaders(
        timeframe=tf,
        benchmark=benchmark,
        quadrants=quadrants,
    )


@mcp.tool()
def screen_world_rrg(
    timeframe: str = "monthly",
    benchmark: str = "ACWI",
    currency: str = "usd",
    quadrants: list[str] | None = None,
    watchlist: str | None = None,
) -> dict[str, Any]:
    """Screen all 51 World RRG instruments (global equities, commodities, currencies, bonds) on Weekly or Monthly RRG in USD or Local currency."""
    tf = _validate_timeframe(timeframe)
    use_local = (currency or "usd").strip().lower() == "local"
    boot = _load_json(WORLD_BOOTSTRAP_PATH)
    rows = _score_bootstrap_instruments(
        boot,
        tf,
        benchmark,
        quadrants=quadrants,
        watchlist=watchlist,
        use_local=use_local,
    )
    return {
        "timeframe": tf,
        "benchmark": benchmark,
        "currency": "local" if use_local else "usd",
        "asOfDate": boot.get("asOfDate"),
        "count": len(rows),
        "instruments": rows,
    }


@mcp.tool()
def screen_stage2_stocks(
    stage: str = "Stage 2",
    clean_only: bool = True,
    rrg_quadrants: list[str] | None = None,
    sector: str | None = None,
    max_days_in_stage2: int | None = None,
    curl_up_only: bool = False,
    limit: int = 50,
) -> dict[str, Any]:
    """Screen Nifty 500 stocks by Weinstein Stage (Stage 1..4) intersected with 200-DMA Respect smoothness & Weekly RRG."""
    data = _load_json(STAGE2_PATH)
    rows = data.get("stocks", [])
    if stage:
        rows = [r for r in rows if r.get("stage") == stage]
    if clean_only and stage == "Stage 2":
        rows = [r for r in rows if r.get("isCleanStage2")]
    if rrg_quadrants:
        qset = set(rrg_quadrants)
        rows = [r for r in rows if r.get("rrgQuadrant") in qset]
    if sector:
        sec_low = sector.strip().lower()
        rows = [r for r in rows if sec_low in str(r.get("sector", "")).lower()]
    if max_days_in_stage2 is not None:
        rows = [r for r in rows if int(r.get("daysInStage2", 9999)) <= max_days_in_stage2]
    if curl_up_only:
        rows = [r for r in rows if r.get("isCurlUp")]
    capped = rows[:max(1, min(limit, 200))]
    return {
        "asOfDate": data.get("asOfDate"),
        "stageFilter": stage,
        "stageCounts": data.get("stageCounts", {}),
        "matchedCount": len(rows),
        "stocks": capped,
    }


@mcp.tool()
def check_stocks_stage2_and_rrg(
    symbols: list[str] | None = None,
    screener_url: str | None = None,
) -> dict[str, Any]:
    """Check any list of NSE symbols (e.g. from Screener.in) or a public Screener.in URL for Stage 1-4, 200-DMA Respect & Weekly RRG."""
    return analyze_custom_symbols(symbols=symbols or [], screener_url=screener_url)


@mcp.tool()
def screen_monthly_ath_breakouts(
    bucket: str = "latest_breakout",
    min_consolidation_months: int = 6,
    min_volume_ratio: float = 1.2,
    rrg_timeframe: str | None = None,
    rrg_quadrants: list[str] | None = None,
    sector: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Screen Nifty 500 Monthly All-Time High (ATH) Breakouts after >=6M consolidation & high monthly volume."""
    data = _load_json(ATH_BREAKOUT_PATH)
    rows = data.get("stocks", [])
    if bucket == "all_3m":
        rows = [r for r in rows if r.get("bucket") in ("latest_breakout", "recent_breakout")]
    elif bucket:
        rows = [r for r in rows if r.get("bucket") == bucket]
    rows = [
        r for r in rows
        if int(r.get("consolidationMonths", 0)) >= min_consolidation_months
        and float(r.get("volumeRatio12m", 1.0)) >= min_volume_ratio
    ]
    if rrg_quadrants:
        qset = set(rrg_quadrants)
        q_key = "monthlyRrgQuadrant" if rrg_timeframe == "monthly" else "weeklyRrgQuadrant"
        rows = [r for r in rows if r.get(q_key) in qset]
    if sector:
        sec_low = sector.strip().lower()
        rows = [r for r in rows if sec_low in str(r.get("sector", "")).lower()]
    capped = rows[:max(1, min(limit, 200))]
    return {
        "asOfDate": data.get("asOfDate"),
        "latestCompletedMonth": data.get("latestCompletedMonth"),
        "bucket": bucket,
        "minConsolidationMonths": min_consolidation_months,
        "counts": data.get("counts", {}),
        "matchedCount": len(rows),
        "stocks": capped,
    }


@mcp.tool()
def get_instrument_rrg_trail(
    instrument_id: str,
    universe: str = "india",
    timeframe: str = "weekly",
    benchmark: str | None = None,
    tail_length: int = 8,
    currency: str = "usd",
) -> dict[str, Any]:
    """Get the completed RS-Ratio & RS-Momentum trajectory trail for any India index/ETF/sub-industry (SUB_*) or World instrument."""
    tf = _validate_timeframe(timeframe)
    uni = (universe or "india").strip().lower()
    if uni not in ("india", "world"):
        raise ValueError("universe must be 'india' or 'world'")
    bench = benchmark or ("NIFTY_50" if uni == "india" else "ACWI")
    use_local = uni == "world" and (currency or "usd").strip().lower() == "local"

    inst: dict[str, Any] | None = None
    if uni == "india" and instrument_id.startswith("SUB_"):
        sub_payload = build_sub_industries_index_rrg_payload(benchmark=bench, min_stocks=1)
        inst = next((i for i in sub_payload["instruments"] if i["id"] == instrument_id), None)
    else:
        boot = _load_json(INDIA_BOOTSTRAP_PATH if uni == "india" else WORLD_BOOTSTRAP_PATH)
        inst = next((i for i in boot.get("instruments", []) if i.get("id") == instrument_id), None)

    if not inst:
        raise ValueError(f"Instrument '{instrument_id}' not found in '{uni}' universe")

    pts = _completed_points(_extract_series(inst, tf, bench, use_local=use_local))
    tail = pts[-max(1, min(tail_length, 30)):]
    enriched = [
        {**p, "quadrant": classify_quadrant(float(p["rsRatio"]), float(p["rsMomentum"]))}
        for p in tail
    ]
    return {
        "id": inst.get("id"),
        "name": inst.get("name"),
        "universe": uni,
        "timeframe": tf,
        "benchmark": bench,
        "trailCount": len(enriched),
        "trail": enriched,
    }


@mcp.tool()
def get_vlrt_signals(
    status: str = "ACTIVE",
    priority: str | None = None,
    sector: str | None = None,
    min_score: float | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Query the Quant-inspired VLRT strategy engine (Valuation, Liquidity, Risk Appetite, Time).

    status: 'ACTIVE' (ENTRY_SIGNAL, WATCH, HOLD, EXIT_PENDING), 'ALL', or an exact status.
    priority: Optional 'P1', 'P2', 'P3', 'P4', 'Unclassified', 'Other'.
    """
    from strategy_pipeline import get_vlrt_snapshot

    snap = get_vlrt_snapshot()
    rows = snap.get("stocks", [])
    st_up = (status or "ACTIVE").strip().upper()
    filtered = []
    for r in rows:
        if st_up == "ACTIVE":
            if r["status"] not in ("ENTRY_SIGNAL", "WATCH", "HOLD", "EXIT_PENDING"):
                continue
        elif st_up != "ALL" and r["status"] != st_up:
            continue
        if priority and r.get("priority") != priority:
            continue
        if sector and (r.get("sector") or "").lower() != sector.lower():
            continue
        if min_score is not None and (r.get("score") is None or r["score"] < min_score):
            continue
        filtered.append(r)

    return {
        "asOfDate": snap.get("asOfDate"),
        "regime": snap.get("regime"),
        "ruleVersion": snap.get("ruleVersion"),
        "counts": snap.get("counts"),
        "portfolio": snap.get("portfolio"),
        "returnedCount": len(filtered[: max(1, min(limit, 200))]),
        "stocks": filtered[: max(1, min(limit, 200))],
    }


@mcp.tool()
def get_bandhan_signals(
    status: str = "ROUTE_MATCH",
    route: str | None = None,
    quality_tier: str | None = None,
    sector: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Query the Bandhan-inspired GARP & Business Transformation strategy engine.

    status: 'ROUTE_MATCH' (any stock passing >=1 fundamental route, including those awaiting analyst evidence),
            'ACTIVE' (ENTRY_SIGNAL, WATCH, HOLD, EXIT_PENDING), 'ALL', or an exact status.
    route: Optional substring ('GARP Compounder', 'Earnings Acceleration', 'Business Transformation', 'Financial Re-rating').
    quality_tier: Optional 'L1', 'L2', 'L3', 'Incomplete'.
    """
    from strategy_pipeline import get_bandhan_snapshot

    snap = get_bandhan_snapshot()
    rows = snap.get("stocks", [])
    st_up = (status or "ROUTE_MATCH").strip().upper()
    filtered = []
    for r in rows:
        if st_up == "ROUTE_MATCH":
            if not r.get("routes"):
                continue
        elif st_up == "ACTIVE":
            if r["status"] not in ("ENTRY_SIGNAL", "WATCH", "HOLD", "EXIT_PENDING"):
                continue
        elif st_up != "ALL" and r["status"] != st_up:
            continue
        if route and not any(route.lower() in rt.lower() for rt in r.get("routes", [])):
            continue
        if quality_tier and r.get("qualityTier") != quality_tier:
            continue
        if sector and (r.get("sector") or "").lower() != sector.lower():
            continue
        filtered.append(r)

    return {
        "asOfDate": snap.get("asOfDate"),
        "regime": snap.get("regime"),
        "ruleVersion": snap.get("ruleVersion"),
        "counts": snap.get("counts"),
        "portfolio": snap.get("portfolio"),
        "returnedCount": len(filtered[: max(1, min(limit, 200))]),
        "stocks": filtered[: max(1, min(limit, 200))],
    }


@mcp.tool()
def get_strategy_stock_analysis(symbol: str) -> dict[str, Any]:
    """Get full VLRT & Bandhan pass/fail checklists, Screener consolidated fundamentals,
    4-year Bear/Base/Bull scenarios, RRG context, analyst evidence, and signal history for one NSE symbol.
    """
    from strategy_pipeline import get_strategy_stock_detail

    detail = get_strategy_stock_detail(symbol)
    # Trim chart series for compact MCP context
    if detail.get("chart"):
        detail["chartTail5"] = detail["chart"][-5:]
        del detail["chart"]
    return detail


@mcp.tool()
def submit_bandhan_analyst_evidence(
    symbol: str,
    execution_score: float,
    execution_evidence: str,
    governance_score: float,
    governance_evidence: str,
    catalyst_evidence: str = "",
    severe_governance_issue: bool = False,
    review_date: str | None = None,
) -> dict[str, Any]:
    """Save dated analyst qualitative Execution (0-10) & Governance (0-10) scores and evidence
    for a stock in the Bandhan GARP engine, then re-score and refresh snapshots.
    """
    from bandhan_engine import save_analyst_evidence
    from strategy_pipeline import get_strategy_stock_detail, run_strategies_refresh

    if not (0.0 <= execution_score <= 10.0) or not (0.0 <= governance_score <= 10.0):
        raise ValueError("execution_score and governance_score must be between 0 and 10.")
    if not execution_evidence.strip() or not governance_evidence.strip():
        raise ValueError("Dated qualitative evidence text is required for both execution and governance.")

    save_analyst_evidence(
        symbol,
        {
            "executionScore": execution_score,
            "executionEvidence": execution_evidence.strip(),
            "governanceScore": governance_score,
            "governanceEvidence": governance_evidence.strip(),
            "catalystEvidence": catalyst_evidence.strip(),
            "severeGovernanceIssue": severe_governance_issue,
            "reviewDate": review_date,
        },
    )
    refresh_res = run_strategies_refresh(run_backtest=False)
    detail = get_strategy_stock_detail(symbol)
    if detail.get("chart"):
        del detail["chart"]
    return {
        "ok": True,
        "refresh": refresh_res,
        "bandhan": detail.get("bandhan"),
    }


@mcp.tool()
def get_strategy_comparison_and_backtest() -> dict[str, Any]:
    """Get overlap between VLRT and Bandhan strategies, independent model portfolios,
    and point-in-time backtest metrics (including dev 2021-2023 vs eval 2024+ and recorded data gaps).
    """
    from strategy_pipeline import get_comparison_snapshot

    comp = get_comparison_snapshot()
    if comp.get("overlap"):
        comp["overlap"] = comp["overlap"][:100]
    return comp


def main() -> None:
    parser = argparse.ArgumentParser(description="India & Global RRG Terminal MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="MCP transport mode (default: stdio)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for HTTP/SSE transport")
    parser.add_argument("--port", type=int, default=8788, help="Port for HTTP/SSE transport")
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=args.transport, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
