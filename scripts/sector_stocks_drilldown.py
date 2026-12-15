#!/usr/bin/env python3
"""On-demand Weekly & Monthly RRG-style constituent stock loader for any India sector or market-cap index.

Uses the cached 501-stock Nifty 500 daily price matrix and official NSE daily index closes,
returning strictly Weekly ('W-FRI') and Monthly ('ME') RRG series (no daily timeframe).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generate_rrg_data import PALETTE, compute_timeframe_series, slug_ticker  # noqa: E402
from rrg_math import distinct_pct_1d  # noqa: E402

STOCKS_500_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
INDIA_INDICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
CONSTITUENTS_CSV = ROOT / "data" / "nifty500_constituents.csv"

SECTOR_TO_INDUSTRIES: dict[str, list[str]] = {
    "NIFTY_FMCG": ["Fast Moving Consumer Goods"],
    "NIFTY_BANK": ["Financial Services"],
    "NIFTY_FINANCIAL_SERVICES": ["Financial Services"],
    "NIFTY_PRIVATE_BANK": ["Financial Services"],
    "NIFTY_PSU_BANK": ["Financial Services"],
    "NIFTY_NBFC": ["Financial Services"],
    "NIFTY_INSURANCE": ["Financial Services"],
    "NIFTY_IT": ["Information Technology"],
    "NIFTY_PHARMA": ["Healthcare"],
    "NIFTY_HEALTHCARE": ["Healthcare"],
    "NIFTY500_HEALTHCARE": ["Healthcare"],
    "NIFTY_AUTO": ["Automobile and Auto Components"],
    "NIFTY_CAPITAL_GOODS": ["Capital Goods"],
    "NIFTY_INDIA_MANUFACTURING": ["Capital Goods", "Automobile and Auto Components"],
    "NIFTY_CHEMICALS": ["Chemicals"],
    "NIFTY_METAL": ["Metals & Mining"],
    "NIFTY_OIL_GAS": ["Oil Gas & Consumable Fuels"],
    "NIFTY_ENERGY": ["Oil Gas & Consumable Fuels", "Power"],
    "NIFTY_POWER": ["Power"],
    "NIFTY_REALTY": ["Realty"],
    "NIFTY_CONSUMER_DURABLES": ["Consumer Durables"],
    "NIFTY_CONSUMER_SERVICES": ["Consumer Services"],
    "NIFTY_INDIA_CONSUMPTION": ["Fast Moving Consumer Goods", "Consumer Services", "Consumer Durables"],
    "NIFTY_TELECOMMUNICATIONS": ["Telecommunication"],
    "NIFTY_CEMENT": ["Construction Materials"],
    "NIFTY_CONSTRUCTION": ["Construction"],
    "NIFTY_INFRASTRUCTURE": ["Construction", "Capital Goods", "Power"],
    "NIFTY_MEDIA": ["Media Entertainment & Publication"],
    "NIFTY_SERVICES_SECTOR": ["Services", "Financial Services", "Information Technology"],
}

INDEX_LIST_FILES: dict[str, Path] = {
    "NIFTY_50": ROOT / "data" / "ind_nifty50list.csv",
    "NIFTY_MIDCAP_150": ROOT / "data" / "ind_niftymidcap150list.csv",
    "NIFTY_SMALLCAP_250": ROOT / "data" / "ind_niftysmallcap250list.csv",
    "NIFTY_500": CONSTITUENTS_CSV,
}

_CACHE_DF_STOCKS: pd.DataFrame | None = None
_CACHE_DF_INDICES: pd.DataFrame | None = None
_CACHE_CONSTITUENTS: pd.DataFrame | None = None


def _load_caches() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    global _CACHE_DF_STOCKS, _CACHE_DF_INDICES, _CACHE_CONSTITUENTS
    if _CACHE_DF_STOCKS is None:
        _CACHE_DF_STOCKS = (
            pd.read_csv(STOCKS_500_CACHE, parse_dates=["Date"], index_col="Date")
            .sort_index()
        )
    if _CACHE_DF_INDICES is None:
        _CACHE_DF_INDICES = (
            pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date")
            .sort_index()
        )
    tri_path = ROOT / 'rrg-indian-indices/data/processed/risk_regime_tri_daily.csv.gz'
    if 'NIFTY_50_TRI' not in _CACHE_DF_INDICES and tri_path.exists():
        tri = pd.read_csv(tri_path, parse_dates=['date'], index_col='date')['NIFTY_50_TRI']
        _CACHE_DF_INDICES = _CACHE_DF_INDICES.join(tri)
    if _CACHE_CONSTITUENTS is None:
        _CACHE_CONSTITUENTS = pd.read_csv(CONSTITUENTS_CSV)
    return _CACHE_DF_STOCKS, _CACHE_DF_INDICES, _CACHE_CONSTITUENTS


def resolve_sector_symbols(sector_id: str) -> list[tuple[str, str]]:
    """Return list of (yf_symbol, company_name) for any mapped India sector or index."""
    df_stocks, _, dfc = _load_caches()
    name_by_sym = {
        f"{str(r['Symbol']).strip()}.NS": str(r.get("Company Name", r["Symbol"])).strip()
        for _, r in dfc.iterrows()
    }

    if sector_id in INDEX_LIST_FILES and INDEX_LIST_FILES[sector_id].exists():
        dfl = pd.read_csv(INDEX_LIST_FILES[sector_id])
        out: list[tuple[str, str]] = []
        for _, r in dfl.iterrows():
            sym = f"{str(r['Symbol']).strip()}.NS"
            if sym in df_stocks.columns:
                nm = str(r.get("Company Name", name_by_sym.get(sym, sym))).strip()
                out.append((sym, nm))
        return out

    industries = SECTOR_TO_INDUSTRIES.get(sector_id, [])
    if not industries:
        return []
    sub = dfc[dfc["Industry"].isin(industries)]
    out = []
    seen: set[str] = set()
    for _, r in sub.iterrows():
        sym = f"{str(r['Symbol']).strip()}.NS"
        if sym in df_stocks.columns and sym not in seen:
            seen.add(sym)
            out.append((sym, str(r.get("Company Name", sym)).strip()))
    return out


def build_sector_stocks_payload(sector_id: str) -> dict[str, Any]:
    """Compute Weekly & Monthly RRG-style series (no daily) for all constituent stocks in sector_id."""
    df_stocks, df_indices, _ = _load_caches()
    sym_pairs = resolve_sector_symbols(sector_id)
    if not sym_pairs:
        raise ValueError(f"No Nifty 500 stock constituent mapping found for {sector_id}")

    syms = [s for s, _ in sym_pairs]
    stock_df = df_stocks[syms].copy()
    latest_daily = pd.Timestamp(max(stock_df.index[-1], df_indices.index[-1]))

    # Benchmarks: sector itself (if in official cache) + NIFTY_50 + NIFTY_500
    bench_ids: list[str] = []
    if sector_id in df_indices.columns:
        bench_ids.append(sector_id)
    for b in ("NIFTY_50", "NIFTY_500"):
        if b in df_indices.columns and b not in bench_ids:
            bench_ids.append(b)

    combined_daily = pd.concat([stock_df, df_indices[bench_ids]], axis=1).sort_index()
    weekly_px = combined_daily.ffill(limit=3).resample("W-FRI").last()
    monthly_px = combined_daily.ffill(limit=3).resample("ME").last()

    weekly_by_bench: dict[str, dict[str, list[dict]]] = {}
    monthly_by_bench: dict[str, dict[str, list[dict]]] = {}
    short_set: set[str] = set()
    for bid in bench_ids:
        w_map, w_short = compute_timeframe_series(
            weekly_px,
            benchmark_col=bid,
            tickers=syms,
            timeframe="weekly",
            latest_daily_date=latest_daily,
            max_points=100,
        )
        m_map, m_short = compute_timeframe_series(
            monthly_px,
            benchmark_col=bid,
            tickers=syms,
            timeframe="monthly",
            latest_daily_date=latest_daily,
            max_points=60,
        )
        weekly_by_bench[bid] = w_map
        monthly_by_bench[bid] = m_map
        short_set.update(w_short | m_short)

    default_bench = bench_ids[0]
    instruments: list[dict[str, Any]] = []
    for idx, (sym, comp_name) in enumerate(sym_pairs):
        col_id = slug_ticker(sym)
        short_code = sym.replace(".NS", "")
        s_daily = stock_df[sym].dropna()
        chg = distinct_pct_1d(s_daily) if not s_daily.empty else 0.0
        series_by_bench = {
            bid: {
                "weekly": weekly_by_bench[bid].get(sym, []),
                "monthly": monthly_by_bench[bid].get(sym, []),
            }
            for bid in bench_ids
        }
        instruments.append({
            "id": col_id,
            "shortCode": short_code,
            "name": comp_name,
            "yfTicker": sym,
            "assetType": "Stock",
            "watchlist": sector_id,
            "currency": "INR",
            "returnBasis": "PR",
            "provider": "Yahoo Finance",
            "dataStatus": "short_window" if sym in short_set else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": chg,
            "series": series_by_bench[default_bench],
            "seriesByBenchmark": series_by_bench,
        })

    bench_metas = []
    for bid in bench_ids:
        bs = df_indices[bid].dropna()
        bench_metas.append({
            "id": bid,
            "name": bid.replace("_", " ").title().replace("Nifty ", "Nifty ").replace("It", "IT").replace("Fmcg", "FMCG").replace("Psu", "PSU"),
            "yfTicker": bid,
            "currency": "INR",
            "returnBasis": "PR",
            "provider": "NSE Indices",
            "price": round(float(bs.iloc[-1]), 2) if not bs.empty else 0.0,
            "changePct": distinct_pct_1d(bs) if not bs.empty else 0.0,
        })

    return {
        "sectorId": sector_id,
        "defaultBenchmarkId": default_bench,
        "benchmarks": bench_metas,
        "stockCount": len(instruments),
        "timeframes": ["weekly", "monthly"],
        "instruments": instruments,
    }


if __name__ == "__main__":
    import json
    sid = sys.argv[1] if len(sys.argv) > 1 else "NIFTY_IT"
    res = build_sector_stocks_payload(sid)
    print(f"Sector {sid}: stocks={res['stockCount']}, benchmarks={[b['id'] for b in res['benchmarks']]}, timeframes={res['timeframes']}")
    for inst in res["instruments"][:5]:
        w_last = inst["series"]["weekly"][-1] if inst["series"]["weekly"] else {}
        m_last = inst["series"]["monthly"][-1] if inst["series"]["monthly"] else {}
        print(f"  {inst['shortCode']:12s} ({inst['name'][:26]:26s}) | W={w_last.get('rsRatio')}/{w_last.get('rsMomentum')} | M={m_last.get('rsRatio')}/{m_last.get('rsMomentum')}")
