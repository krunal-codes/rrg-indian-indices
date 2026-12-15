#!/usr/bin/env python3
"""Top-down RRG-style screener across official NSE indices, 20 Nifty 500 industries, and all 501 stocks.

Supports strictly Weekly ('W-FRI') and Monthly ('ME') timeframes (no daily timeframe)
for both the web UI and AI / MCP tool integrations.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generate_rrg_data import PALETTE, compute_timeframe_series, slug_ticker  # noqa: E402
from rrg_math import classify_quadrant, compute_rrg_style_series, distinct_pct_1d
from basket_history import build_group_baskets  # noqa: E402
from sector_stocks_drilldown import (  # noqa: E402
    CONSTITUENTS_CSV,
    INDIA_INDICES_CACHE,
    SECTOR_TO_INDUSTRIES,
    STOCKS_500_CACHE,
    _load_caches,
)

BOOTSTRAP_INDIA_PATH = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
TERMINAL_INTEL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
RISK_REGIME_PATH = ROOT / "src" / "data" / "riskRegimeData.json"

_SCREENER_CACHE: dict[str, dict[str, Any]] = {}


def _build_group_equal_weight_series(
    df_stocks: pd.DataFrame,
    dfc: pd.DataFrame,
    group_col: str = "Industry",
) -> dict[str, pd.Series]:
    """Build synthetic base-100 daily equal-weight series for any grouping column (Industry or SubIndustry)."""
    baskets=build_group_baskets(df_stocks,dfc,group_col=group_col,
                                min_members=2 if group_col=='SubIndustry' else 1,min_coverage=.8)
    return {name:item['series'] for name,item in baskets.items() if not item['series'].empty}



def _score_synthetic_baskets(
    series_map: dict[str, pd.Series],
    df_stocks: pd.DataFrame,
    df_indices: pd.DataFrame,
    dfc: pd.DataFrame,
    group_col: str,
    group_label: str,
    id_prefix: str,
    timeframe: str,
    benchmark: str,
    target_quads: set[str],
    min_stocks: int = 1,
) -> list[dict[str, Any]]:
    """Score synthetic equal-weight baskets on Weekly or Monthly RRG vs benchmark."""
    if benchmark not in df_indices.columns:
        return []
    freq = "W-FRI" if timeframe == "weekly" else "ME"
    latest_daily = pd.Timestamp(max(df_stocks.index[-1], df_indices.index[-1]))
    bench_p = df_indices[benchmark].ffill(limit=3).resample(freq).last().dropna()
    rows: list[dict[str, Any]] = []
    for name, daily_s in sorted(series_map.items()):
        sub_df = dfc[dfc[group_col] == name]
        cnt = int(len(sub_df))
        if cnt < max(min_stocks,2 if group_col=='SubIndustry' else 1):
            continue
        ind_p = daily_s.resample(freq).last().dropna()
        ratio_s, mom_s, _ = compute_rrg_style_series(ind_p, bench_p)
        valid = pd.DataFrame({"rsRatio": ratio_s, "rsMomentum": mom_s}).dropna()
        completed = valid.loc[valid.index.normalize() <= latest_daily.normalize()]
        if completed.empty:
            continue
        cur_idx = completed.index[-1]
        r_val = round(float(completed["rsRatio"].iloc[-1]), 2)
        m_val = round(float(completed["rsMomentum"].iloc[-1]), 2)
        q = classify_quadrant(r_val, m_val)
        if q not in target_quads:
            continue
        prev_q = (
            classify_quadrant(
                round(float(completed["rsRatio"].iloc[-2]), 2),
                round(float(completed["rsMomentum"].iloc[-2]), 2),
            )
            if len(completed) >= 2
            else q
        )
        parent_ind = str(sub_df["Industry"].mode().iloc[0]).strip() if group_col == "SubIndustry" and not sub_df.empty else name
        row: dict[str, Any] = {
            "id": f"{id_prefix}{slug_ticker(name)}",
            "name": name,
            "group": group_label,
            "sourceType": "Synthetic Eq-Wt Basket",
            "constituentCount": cnt,
            "date": str(pd.Timestamp(cur_idx).date()),
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": r_val,
            "rsMomentum": m_val,
        }
        if group_col == "SubIndustry":
            row["parentIndustry"] = parent_ind
        rows.append(row)
    return rows


_ALLOWED_INDEX_GROUPS = {
    "sectoral": "Sectoral",
    "thematic": "Thematic",
    "broad market": "Broad Market",
    "broad_market": "Broad Market",
    "strategy": "Strategy",
}


def _normalize_groups(groups: list[str] | None) -> set[str]:
    if not groups:
        return {"Sectoral", "Thematic", "Broad Market", "Strategy"}
    normalized: set[str] = set()
    for raw in groups:
        key = (raw or "").strip().lower()
        if key not in _ALLOWED_INDEX_GROUPS:
            raise ValueError(
                f"Unsupported group '{raw}'. Allowed groups: Sectoral, Thematic, Broad Market, Strategy."
            )
        normalized.add(_ALLOWED_INDEX_GROUPS[key])
    return normalized


def _group_rows(rows: list[dict[str, Any]], field: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        bucket = str(row.get(field) or "Unknown")
        grouped.setdefault(bucket, []).append(row)
    return grouped


def _latest_completed_point(pts: list[dict]) -> dict | None:
    completed = [p for p in pts if not p.get("isPartial")]
    return completed[-1] if completed else (pts[-1] if pts else None)


def _prev_completed_point(pts: list[dict]) -> dict | None:
    completed = [p for p in pts if not p.get("isPartial")]
    return completed[-2] if len(completed) >= 2 else None


def screen_sectors_and_industries(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    groups: list[str] | None = None,
    include_synthetic_industries: bool = True,
) -> dict[str, Any]:
    """Screen official NSE indices (Sectoral, Thematic, Broad Market, Strategy) and synthetic 20 Nifty 500 industries."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])
    target_groups = _normalize_groups(groups)

    boot = json.loads(BOOTSTRAP_INDIA_PATH.read_text(encoding="utf-8"))
    official_rows: list[dict[str, Any]] = []
    for inst in boot.get("instruments", []):
        if inst.get("assetType") != "Index":
            continue
        if inst.get("id") == benchmark:
            continue
        wl = inst.get("watchlist", "")
        if wl not in target_groups:
            continue
        pts = inst.get("seriesByBenchmark", {}).get(benchmark, {}).get(timeframe) or inst.get("series", {}).get(timeframe, [])
        cur = _latest_completed_point(pts)
        if not cur:
            continue
        prev = _prev_completed_point(pts)
        q = classify_quadrant(float(cur["rsRatio"]), float(cur["rsMomentum"]))
        if q not in target_quads:
            continue
        prev_q = classify_quadrant(float(prev["rsRatio"]), float(prev["rsMomentum"])) if prev else q
        official_rows.append({
            "id": inst["id"],
            "name": inst["name"],
            "group": wl,
            "sourceType": "Official NSE Index",
            "date": cur["date"],
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": round(float(cur["rsRatio"]), 2),
            "rsMomentum": round(float(cur["rsMomentum"]), 2),
        })

    synthetic_rows: list[dict[str, Any]] = []
    if include_synthetic_industries:
        df_stocks, df_indices, dfc = _load_caches()
        ind_series = _build_group_equal_weight_series(df_stocks, dfc, group_col="Industry")
        synthetic_rows = _score_synthetic_baskets(
            ind_series,
            df_stocks,
            df_indices,
            dfc,
            group_col="Industry",
            group_label="Nifty 500 Industry (Eq-Wt)",
            id_prefix="IND_",
            timeframe=timeframe,
            benchmark=benchmark,
            target_quads=target_quads,
        )

    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    official_rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    synthetic_rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "quadrantsFilter": sorted(target_quads),
        "groupsFilter": sorted(target_groups),
        "officialIndicesCount": len(official_rows),
        "officialIndices": official_rows,
        "byGroup": _group_rows(official_rows, "group"),
        "byQuadrant": _group_rows(official_rows, "quadrant"),
        "nifty500IndustriesCount": len(synthetic_rows),
        "nifty500Industries": synthetic_rows,
    }


def _compute_all_501_stocks_table(timeframe: str, benchmark: str) -> list[dict[str, Any]]:
    cache_key = f"{timeframe}::{benchmark}"
    if cache_key in _SCREENER_CACHE:
        return _SCREENER_CACHE[cache_key]["rows"]

    df_stocks, df_indices, dfc = _load_caches()
    if benchmark not in df_indices.columns:
        raise ValueError(f"Unknown benchmark {benchmark}")

    freq = "W-FRI" if timeframe == "weekly" else "ME"
    latest_daily = pd.Timestamp(max(df_stocks.index[-1], df_indices.index[-1]))
    sma200 = df_stocks.rolling(200, min_periods=200).mean()
    last_stock_dt = df_stocks.index[-1]

    bench_p = df_indices[benchmark].ffill(limit=3).resample(freq).last().dropna()
    stocks_p = df_stocks.ffill(limit=3).resample(freq).last()

    rows: list[dict[str, Any]] = []
    for _, rec in dfc.iterrows():
        sym = f"{str(rec['Symbol']).strip()}.NS"
        if sym not in stocks_p.columns:
            continue
        s_p = stocks_p[sym].dropna()
        if len(s_p) < 12:
            continue
        ratio_s, mom_s, is_short = compute_rrg_style_series(s_p, bench_p)
        valid = pd.DataFrame({"rsRatio": ratio_s, "rsMomentum": mom_s, "price": s_p}).dropna()
        completed = valid.loc[valid.index.normalize() <= latest_daily.normalize()]
        if completed.empty:
            continue
        r_val = round(float(completed["rsRatio"].iloc[-1]), 2)
        m_val = round(float(completed["rsMomentum"].iloc[-1]), 2)
        px = round(float(completed["price"].iloc[-1]), 2)
        q = classify_quadrant(r_val, m_val)
        prev_q = (
            classify_quadrant(
                round(float(completed["rsRatio"].iloc[-2]), 2),
                round(float(completed["rsMomentum"].iloc[-2]), 2),
            )
            if len(completed) >= 2
            else q
        )
        # 4-period / 1-period return
        ret_1p = (
            round(((float(completed["price"].iloc[-1]) / float(completed["price"].iloc[-2])) - 1.0) * 100.0, 2)
            if len(completed) >= 2 and float(completed["price"].iloc[-2]) > 0
            else None
        )
        lb_4 = 4 if timeframe == "weekly" else 3
        ret_lookback = (
            round(((float(completed["price"].iloc[-1]) / float(completed["price"].iloc[-1 - lb_4])) - 1.0) * 100.0, 2)
            if len(completed) > lb_4 and float(completed["price"].iloc[-1 - lb_4]) > 0
            else None
        )
        above_200 = None
        if sym in sma200.columns and not pd.isna(sma200.loc[last_stock_dt, sym]):
            above_200 = bool(df_stocks.loc[last_stock_dt, sym] > sma200.loc[last_stock_dt, sym])

        rows.append({
            "id": slug_ticker(sym),
            "symbol": str(rec["Symbol"]).strip(),
            "yfTicker": sym,
            "name": str(rec["Company Name"]).strip(),
            "industry": str(rec["Industry"]).strip(),
            "subIndustry": str(rec.get("SubIndustry") or rec["Industry"]).strip(),
            "yahooSector": str(rec.get("YahooSector") or rec["Industry"]).strip(),
            "date": str(pd.Timestamp(completed.index[-1]).date()),
            "quadrant": q,
            "prevQuadrant": prev_q,
            "transition": f"{prev_q} → {q}" if prev_q != q else q,
            "rsRatio": r_val,
            "rsMomentum": m_val,
            "price": px,
            "ret1pPct": ret_1p,
            "ret4wOr3mPct": ret_lookback,
            "above200Dma": above_200,
            "isShortWindow": is_short,
        })

    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    _SCREENER_CACHE[cache_key] = {"rows": rows}
    return rows


def screen_sub_industries(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    min_stocks: int = 1,
    parent_industry: str | None = None,
) -> dict[str, Any]:
    """Screen all 94 granular Nifty 500 Sub-Industries (Equal-Weight) on Weekly or Monthly RRG, grouped by parentIndustry and quadrant."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")
    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])
    df_stocks, df_indices, dfc = _load_caches()
    sub_series = _build_group_equal_weight_series(df_stocks, dfc, group_col="SubIndustry")
    rows = _score_synthetic_baskets(
        sub_series,
        df_stocks,
        df_indices,
        dfc,
        group_col="SubIndustry",
        group_label="Nifty 500 Sub-Industry (Eq-Wt)",
        id_prefix="SUB_",
        timeframe=timeframe,
        benchmark=benchmark,
        target_quads=target_quads,
        min_stocks=min_stocks,
    )
    if parent_industry:
        target_parent = parent_industry.strip().lower()
        rows = [r for r in rows if (r.get("parentIndustry") or "").strip().lower() == target_parent]
    q_order = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(key=lambda r: (q_order.get(r["quadrant"], 9), -r["rsMomentum"], -r["rsRatio"]))
    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "quadrantsFilter": sorted(target_quads),
        "parentIndustryFilter": parent_industry,
        "minStocks": min_stocks,
        "subIndustriesCount": len(rows),
        "subIndustries": rows,
        "byParentIndustry": _group_rows(rows, "parentIndustry"),
        "byQuadrant": _group_rows(rows, "quadrant"),
    }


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
    """Screen all 501 Nifty 500 stocks on Weekly or Monthly RRG vs any benchmark."""
    if timeframe not in ("weekly", "monthly"):
        raise ValueError("timeframe must be 'weekly' or 'monthly'")

    all_rows = _compute_all_501_stocks_table(timeframe, benchmark)
    target_quads = set(quadrants or ["Leading", "Improving", "Weakening", "Lagging"])

    allowed_industries: set[str] | None = None
    if industry:
        allowed_industries = {industry.strip()}
    elif sector_id and sector_id in SECTOR_TO_INDUSTRIES:
        allowed_industries = set(SECTOR_TO_INDUSTRIES[sector_id])

    sub_filter = sub_industry.strip() if sub_industry else None

    filtered = [
        r for r in all_rows
        if r["quadrant"] in target_quads
        and (allowed_industries is None or r["industry"] in allowed_industries)
        and (sub_filter is None or r["subIndustry"] == sub_filter)
        and (not above_200dma_only or r["above200Dma"] is True)
    ]

    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "quadrantsFilter": sorted(target_quads),
        "industryFilter": sorted(allowed_industries) if allowed_industries else None,
        "subIndustryFilter": sub_filter,
        "totalEvaluated": len(all_rows),
        "matchedCount": len(filtered),
        "stocks": filtered[:limit] if limit > 0 else filtered,
    }


def _build_group_stocks_rrg_payload(
    sub: pd.DataFrame,
    group_name: str,
    field_key: str,
    benchmark: str = "NIFTY_50",
    caches=None,
) -> dict[str, Any]:
    """Build full RrgInstrument[] payload (Weekly & Monthly only) for a filtered DataFrame of Nifty 500 stocks."""
    df_stocks, df_indices, _ = caches if caches is not None else _load_caches()

    sym_pairs = [
        (f"{str(r['Symbol']).strip()}.NS", str(r["Company Name"]).strip())
        for _, r in sub.iterrows()
        if f"{str(r['Symbol']).strip()}.NS" in df_stocks.columns
    ]
    syms = [s for s, _ in sym_pairs]
    stock_df = df_stocks[syms].copy()
    latest_daily = pd.Timestamp(max(stock_df.index[-1], df_indices.index[-1]))

    bench_ids = [b for b in ("NIFTY_50", "NIFTY_500") if b in df_indices.columns]
    if benchmark in df_indices.columns and benchmark not in bench_ids:
        bench_ids.insert(0, benchmark)

    combined = pd.concat([stock_df, df_indices[bench_ids]], axis=1).sort_index()
    weekly_px = combined.resample("W-FRI").last()
    monthly_px = combined.resample("ME").last()

    weekly_by_bench: dict[str, dict[str, list[dict]]] = {}
    monthly_by_bench: dict[str, dict[str, list[dict]]] = {}
    short_set: set[str] = set()
    for bid in bench_ids:
        from basket_history import aligned_basket_periods
        weekly_aligned=weekly_px.copy();monthly_aligned=monthly_px.copy()
        for symbol in syms:
            weekly_aligned[symbol]=aligned_basket_periods(stock_df[symbol],df_indices[bid],'W-FRI')[0]
            monthly_aligned[symbol]=aligned_basket_periods(stock_df[symbol],df_indices[bid],'ME')[0]
        wm, ws = compute_timeframe_series(weekly_aligned, bid, syms, "weekly", latest_daily, max_points=100)
        mm, ms = compute_timeframe_series(monthly_aligned, bid, syms, "monthly", latest_daily, max_points=60)
        weekly_by_bench[bid] = wm
        monthly_by_bench[bid] = mm
        short_set.update(ws | ms)

    default_bench = benchmark if benchmark in bench_ids else bench_ids[0]
    instruments: list[dict[str, Any]] = []
    for idx, (sym, comp_name) in enumerate(sym_pairs):
        s_daily = stock_df[sym].dropna()
        s_by_b = {
            bid: {
                "weekly": weekly_by_bench[bid].get(sym, []),
                "monthly": monthly_by_bench[bid].get(sym, []),
            }
            for bid in bench_ids
        }
        instruments.append({
            "id": slug_ticker(sym),
            "shortCode": sym.replace(".NS", ""),
            "name": comp_name,
            "yfTicker": sym,
            "assetType": "Stock",
            "watchlist": group_name,
            "currency": "INR",
            "returnBasis": "PR",
            "provider": "Yahoo Finance",
            "dataStatus": "short_window" if sym in short_set else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": distinct_pct_1d(s_daily) if not s_daily.empty else 0.0,
            "series": s_by_b[default_bench],
            "seriesByBenchmark": s_by_b,
        })

    return {
        field_key: group_name,
        "defaultBenchmarkId": default_bench,
        "benchmarks": [],
        "stockCount": len(instruments),
        "timeframes": ["weekly", "monthly"],
        "instruments": instruments,
    }


def build_industry_stocks_rrg_payload(industry_name: str, benchmark: str = "NIFTY_50") -> dict[str, Any]:
    """Build full RrgInstrument[] payload (Weekly & Monthly only) for any of the 20 Nifty 500 industries."""
    _, _, dfc = _load_caches()
    sub = dfc[dfc["Industry"] == industry_name]
    if sub.empty:
        raise ValueError(f"Unknown Nifty 500 industry: {industry_name}")
    return _build_group_stocks_rrg_payload(sub, industry_name, "industry", benchmark=benchmark)


def build_sub_industries_index_rrg_payload(
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    min_stocks: int = 2,
) -> dict[str, Any]:
    """Build full RrgInstrument[] (assetType='Index', Weekly & Monthly) for granular Nifty 500 Sub-Industries."""
    df_stocks, df_indices, dfc = _load_caches()
    if benchmark not in df_indices.columns:
        raise ValueError(f"Unknown benchmark {benchmark}")

    sub_series = _build_group_equal_weight_series(df_stocks, dfc, group_col="SubIndustry")
    target_quads = set(quadrants) if quadrants else None
    latest_daily = pd.Timestamp(max(df_stocks.index[-1], df_indices.index[-1]))
    bench_ids = [b for b in ("NIFTY_50", "NIFTY_500") if b in df_indices.columns]
    if benchmark not in bench_ids:
        bench_ids.insert(0, benchmark)

    # Filter sub-industries with >= min_stocks
    eligible_names = [
        name for name in sorted(sub_series.keys())
        if int((dfc["SubIndustry"] == name).sum()) >= max(2,min_stocks)
    ]
    sub_df = pd.DataFrame({name: sub_series[name] for name in eligible_names})
    combined = pd.concat([sub_df, df_indices[bench_ids]], axis=1).sort_index()
    weekly_px = combined.resample("W-FRI").last()
    monthly_px = combined.resample("ME").last()

    weekly_by_bench: dict[str, dict[str, list[dict]]] = {}
    monthly_by_bench: dict[str, dict[str, list[dict]]] = {}
    for bid in bench_ids:
        wm, _ = compute_timeframe_series(weekly_px, bid, eligible_names, "weekly", latest_daily, max_points=100)
        mm, _ = compute_timeframe_series(monthly_px, bid, eligible_names, "monthly", latest_daily, max_points=60)
        weekly_by_bench[bid] = wm
        monthly_by_bench[bid] = mm

    default_bench = benchmark if benchmark in bench_ids else bench_ids[0]
    instruments: list[dict[str, Any]] = []
    for idx, name in enumerate(eligible_names):
        w_pts = weekly_by_bench[default_bench].get(name, [])
        cur_w = _latest_completed_point(w_pts)
        if not cur_w:
            continue
        q = classify_quadrant(float(cur_w["rsRatio"]), float(cur_w["rsMomentum"]))
        if target_quads is not None and q not in target_quads:
            continue
        cnt = int((dfc["SubIndustry"] == name).sum())
        s_by_b = {
            bid: {
                "weekly": weekly_by_bench[bid].get(name, []),
                "monthly": monthly_by_bench[bid].get(name, []),
            }
            for bid in bench_ids
        }
        instruments.append({
            "id": f"SUB_{slug_ticker(name)}",
            "shortCode": f"{name} ({cnt})",
            "name": name,
            "yfTicker": f"SUB_{slug_ticker(name)}",
            "assetType": "Index",
            "watchlist": "Sub-Industry",
            "currency": "INR",
            "returnBasis": "ADJ",
            "provider": "Nifty 500 observed equal-weight basket",
            "dataStatus": "short_window" if min(len(weekly_px[name].dropna()),len(monthly_px[name].dropna()))<39 else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": distinct_pct_1d(sub_series[name].dropna()),
            "series": s_by_b[default_bench],
            "seriesByBenchmark": s_by_b,
        })

    return {
        "benchmark": default_bench,
        "quadrantsFilter": sorted(target_quads) if target_quads else None,
        "minStocks": min_stocks,
        "subIndustriesCount": len(instruments),
        "timeframes": ["weekly", "monthly"],
        "instruments": instruments,
    }


def build_sub_industry_stocks_rrg_payload(sub_industry_name: str, benchmark: str = "NIFTY_50") -> dict[str, Any]:
    """Build full RrgInstrument[] payload (Weekly & Monthly only) for any of the 94 granular Nifty 500 sub-industries."""
    _, _, dfc = _load_caches()
    if "SubIndustry" not in dfc.columns:
        raise ValueError("SubIndustry column not present in nifty500_constituents.csv")
    sub = dfc[dfc["SubIndustry"] == sub_industry_name]
    if sub.empty:
        raise ValueError(f"Unknown Nifty 500 sub-industry: {sub_industry_name}")
    return _build_group_stocks_rrg_payload(sub, sub_industry_name, "subIndustry", benchmark=benchmark)


def find_top_down_leaders(
    timeframe: str = "weekly",
    benchmark: str = "NIFTY_50",
    quadrants: list[str] | None = None,
    groups: list[str] | None = None,
) -> dict[str, Any]:
    """One-shot AI/MCP workflow: find Leading/Improving official sectors + synthetic industries, then Leading/Improving stocks inside them."""
    target_q = quadrants or ["Leading", "Improving"]
    sec_res = screen_sectors_and_industries(
        timeframe=timeframe,
        benchmark=benchmark,
        quadrants=target_q,
        groups=groups,
        include_synthetic_industries=True,
    )
    stocks_res = screen_nifty500_stocks(
        timeframe=timeframe,
        benchmark=benchmark,
        quadrants=target_q,
        limit=501,
    )

    stocks_by_ind: dict[str, list[dict[str, Any]]] = {}
    stocks_by_sub: dict[str, list[dict[str, Any]]] = {}
    for st in stocks_res["stocks"]:
        stocks_by_ind.setdefault(st["industry"], []).append(st)
        stocks_by_sub.setdefault(st["subIndustry"], []).append(st)

    sub_res = screen_sub_industries(
        timeframe=timeframe,
        benchmark=benchmark,
        quadrants=target_q,
        min_stocks=1,
    )

    # Collect Leading/Improving stock buckets for every Leading/Improving official sector & synthetic industry
    official_leaders_with_stocks: list[dict[str, Any]] = []
    covered_industries: set[str] = set()
    for sec in sec_res["officialIndices"]:
        inds = SECTOR_TO_INDUSTRIES.get(sec["id"], [])
        matched_stocks: list[dict[str, Any]] = []
        for ind in inds:
            covered_industries.add(ind)
            matched_stocks.extend(stocks_by_ind.get(ind, []))
        # Deduplicate stocks by symbol
        seen_sym: set[str] = set()
        dedup_stocks = []
        for st in matched_stocks:
            if st["symbol"] not in seen_sym:
                seen_sym.add(st["symbol"])
                dedup_stocks.append(st)
        official_leaders_with_stocks.append({
            **sec,
            "mappedIndustries": inds,
            "leadingImprovingStocksCount": len(dedup_stocks),
            "stocks": dedup_stocks,
        })

    synthetic_leaders = [
        {
            **ind_row,
            "leadingImprovingStocksCount": len(stocks_by_ind.get(ind_row["name"], [])),
            "stocks": stocks_by_ind.get(ind_row["name"], []),
        }
        for ind_row in sec_res["nifty500Industries"]
    ]

    sub_leaders = [
        {
            **sub_row,
            "leadingImprovingStocksCount": len(stocks_by_sub.get(sub_row["name"], [])),
            "stocks": stocks_by_sub.get(sub_row["name"], []),
        }
        for sub_row in sub_res["subIndustries"]
    ]

    return {
        "timeframe": timeframe,
        "benchmark": benchmark,
        "quadrants": target_q,
        "officialLeadersCount": len(official_leaders_with_stocks),
        "officialLeaders": official_leaders_with_stocks,
        "syntheticIndustryLeadersCount": len(synthetic_leaders),
        "syntheticIndustryLeaders": synthetic_leaders,
        "subIndustryLeadersCount": len(sub_leaders),
        "subIndustryLeaders": sub_leaders,
        "allMatchingNifty500StocksCount": stocks_res["matchedCount"],
    }


if __name__ == "__main__":
    for tf in ("weekly", "monthly"):
        td = find_top_down_leaders(timeframe=tf, benchmark="NIFTY_50")
        print(f"=== {tf.upper()} TOP-DOWN LEADERS (total L/I stocks across Nifty 500 = {td['allMatchingNifty500StocksCount']}) ===")
        for sec in td["officialLeaders"]:
            top_s = [f"{s['symbol']}({s['quadrant'][0]})" for s in sec["stocks"][:6]]
            print(f"  [Official] {sec['name']:30s} ({sec['quadrant']:9s} {sec['rsRatio']}/{sec['rsMomentum']}) -> {sec['leadingImprovingStocksCount']} L/I stocks: {top_s}")
        for ind in td["syntheticIndustryLeaders"]:
            top_s = [f"{s['symbol']}({s['quadrant'][0]})" for s in ind["stocks"][:6]]
            print(f"  [SynthInd] {ind['name']:30s} ({ind['quadrant']:9s} {ind['rsRatio']}/{ind['rsMomentum']}) -> {ind['leadingImprovingStocksCount']} L/I stocks: {top_s}")
