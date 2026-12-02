#!/usr/bin/env python3
"""Stdio MCP server exposing India RRG Terminal top-down sector, industry, and Nifty 500 stock tools."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # pragma: no cover - fallback for mcp < 2.0
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from nifty500_screener import (  # noqa: E402
    find_top_down_leaders as _find_top_down_leaders,
    screen_nifty500_stocks as _screen_nifty500_stocks,
    screen_sectors_and_industries as _screen_sectors_and_industries,
    screen_sub_industries as _screen_sub_industries,
)

TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"

mcp = MCPServer("India-RRG-Terminal")


def _validate_timeframe(timeframe: str) -> str:
    tf = (timeframe or "weekly").strip().lower()
    if tf not in ("weekly", "monthly"):
        raise ValueError("Only 'weekly' and 'monthly' timeframes are supported (daily is disabled).")
    return tf


@mcp.tool()
def get_market_risk_regime(timeframe: str = "monthly") -> dict[str, Any]:
    """Get the current India Market Risk Regime (Risk-On / Mild Risk-On / Neutral / Risk-Off) for weekly or monthly timeframe."""
    tf = _validate_timeframe(timeframe)
    if not RISK_REGIME_PATH.exists():
        raise FileNotFoundError(f"Missing risk regime data at {RISK_REGIME_PATH}")
    data = json.loads(RISK_REGIME_PATH.read_text(encoding="utf-8"))
    tf_block = data.get(tf) or {}
    return {
        "timeframe": tf,
        "summary": tf_block.get("summary", {}),
        "asOf": data.get("asOf"),
    }


@mcp.tool()
def get_nifty500_market_phase() -> dict[str, Any]:
    """Get the current Nifty 500 Market Phase (breadth, % above 200DMA, % above 50DMA, net new highs/lows, phase label)."""
    if not TERMINAL_PATH.exists():
        raise FileNotFoundError(f"Missing terminal intelligence data at {TERMINAL_PATH}")
    data = json.loads(TERMINAL_PATH.read_text(encoding="utf-8"))
    return {
        "nifty500Phase": data.get("nifty500Phase", {}),
        "generatedAt": data.get("generatedAt"),
    }


@mcp.tool()
def screen_sectors_and_industries(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    include_synthetic_industries: bool = True,
) -> dict[str, Any]:
    """Screen official NSE sectoral/thematic indices and all 20 synthetic Equal-Weight Nifty 500 industries on Weekly or Monthly RRG."""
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
    """One-shot top-down AI screener: finds Leading/Improving sectors & Nifty 500 industries AND their Leading/Improving constituent stocks."""
    tf = _validate_timeframe(timeframe)
    return _find_top_down_leaders(
        timeframe=tf,
        benchmark=benchmark,
        quadrants=quadrants,
    )


if __name__ == "__main__":
    mcp.run()
