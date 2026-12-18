"""Data loader for Emerging Stock Leaders (ERS), reusing existing repository caches."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from market_cap import load_market_caps
from stock_hub import load_nse_classification_map

UNIVERSE_JSON = ROOT / "data" / "india-rrg" / "universe-2026-12-14.json"
EXPANDED_ADJ_CSV = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_adj_daily.csv.gz"
EXPANDED_VOL_CSV = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_vol_daily.csv.gz"
INDIA_RRG_ADJ_CSV = ROOT / "data" / "india-rrg" / "adjusted-daily.csv.gz"
OFFICIAL_INDICES_CSV = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
TRI_INDICES_CSV = ROOT / "rrg-indian-indices" / "data" / "processed" / "risk_regime_tri_daily.csv.gz"
TOPDOWN_JSON = ROOT / "src" / "data" / "topDown.json"
STAGE2_JSON = ROOT / "src" / "data" / "stage2Stocks.json"
ERS_BENCHMARKS_CACHE = ROOT / "data" / "ers" / "benchmarks_daily.csv.gz"

SUPPORTED_BENCHMARKS = {
    "NIFTY_500_TRI": {"label": "Nifty 500 TRI", "official_name": "NIFTY 500", "is_tri": True},
    "NIFTY_50_TRI": {"label": "Nifty 50 TRI", "official_name": "NIFTY 50", "is_tri": True},
    "NIFTY_500": {"label": "Nifty 500 (Price)", "official_name": "NIFTY 500", "is_tri": False},
}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def load_benchmark_series(benchmark: str = "NIFTY_500_TRI", refresh: bool = False) -> pd.Series:
    """Load daily benchmark series, reusing cached TRI/official data and fetching Nifty 500 TRI if needed."""
    if benchmark == "NIFTY_50_TRI" and TRI_INDICES_CSV.exists():
        df = pd.read_csv(TRI_INDICES_CSV, parse_dates=["date"], index_col="date").sort_index()
        if "NIFTY_50_TRI" in df.columns:
            return pd.to_numeric(df["NIFTY_50_TRI"], errors="coerce").dropna()

    if benchmark == "NIFTY_500" and OFFICIAL_INDICES_CSV.exists():
        df = pd.read_csv(OFFICIAL_INDICES_CSV, parse_dates=["date"], index_col="date").sort_index()
        if "NIFTY_500" in df.columns:
            return pd.to_numeric(df["NIFTY_500"], errors="coerce").dropna()

    # Default: NIFTY_500_TRI (cached in data/ers/benchmarks_daily.csv.gz)
    cached_df = pd.DataFrame()
    if ERS_BENCHMARKS_CACHE.exists():
        try:
            cached_df = pd.read_csv(ERS_BENCHMARKS_CACHE, parse_dates=["date"], index_col="date").sort_index()
        except Exception:
            cached_df = pd.DataFrame()

    if not refresh and benchmark in cached_df.columns:
        s = pd.to_numeric(cached_df[benchmark], errors="coerce").dropna()
        if not s.empty:
            return s

    # Fetch from niftyindices.com via existing risk_regime_engine helper
    try:
        from risk_regime_engine import fetch_official_tri_series

        official_name = SUPPORTED_BENCHMARKS.get(benchmark, {}).get("official_name", "NIFTY 500")
        fetched = fetch_official_tri_series(official_name, start=pd.Timestamp("2015-01-01"))
        if not fetched.empty:
            fetched.index.name = "date"
            ERS_BENCHMARKS_CACHE.parent.mkdir(parents=True, exist_ok=True)
            if cached_df.empty:
                out_df = pd.DataFrame({benchmark: fetched})
            else:
                out_df = cached_df.copy()
                out_df[benchmark] = fetched
            out_df.index.name = "date"
            tmp = ERS_BENCHMARKS_CACHE.with_suffix(".csv.gz.tmp")
            out_df.to_csv(tmp, compression="gzip")
            tmp.replace(ERS_BENCHMARKS_CACHE)
            return fetched
    except Exception:
        if benchmark in cached_df.columns:
            return pd.to_numeric(cached_df[benchmark], errors="coerce").dropna()

    if benchmark in cached_df.columns:
        return pd.to_numeric(cached_df[benchmark], errors="coerce").dropna()
    raise RuntimeError(f"Unable to load benchmark series for {benchmark}")


def load_daily_prices() -> pd.DataFrame:
    """Load combined corporate-action-adjusted daily stock prices (bare NSE symbols as columns)."""
    frames: list[pd.DataFrame] = []
    for path in (EXPANDED_ADJ_CSV, INDIA_RRG_ADJ_CSV):
        if not path.exists():
            continue
        df = pd.read_csv(path, parse_dates=["Date"], index_col="Date").sort_index()
        df.columns = [c[:-3] if c.endswith(".NS") else c for c in df.columns]
        # Drop duplicate columns if any across files, keeping first
        df = df.loc[:, ~df.columns.duplicated()]
        frames.append(df)

    if not frames:
        raise FileNotFoundError("No adjusted daily stock price caches found.")
    if len(frames) == 1:
        return frames[0]

    # Combine non-overlapping columns along union of dates
    extra_cols = [c for c in frames[1].columns if c not in frames[0].columns]
    combined = pd.concat([frames[0], frames[1][extra_cols]], axis=1).sort_index()
    return combined


def load_daily_volumes() -> pd.DataFrame:
    """Load daily share volume matrix where available."""
    if not EXPANDED_VOL_CSV.exists():
        return pd.DataFrame()
    df = pd.read_csv(EXPANDED_VOL_CSV, parse_dates=["Date"], index_col="Date").sort_index()
    df.columns = [c[:-3] if c.endswith(".NS") else c for c in df.columns]
    return df.loc[:, ~df.columns.duplicated()]


def load_canonical_stage_map() -> dict[str, str]:
    """Reuse canonical Stage 2 classifications from topDown.json and stage2Stocks.json.

    Maps symbols consistently into:
    Stage 1, Pre-Stage 2, Early Stage 2, Established Stage 2, Stage 3, Stage 4, or Unavailable.
    """
    td = _read_json(TOPDOWN_JSON)
    s2 = _read_json(STAGE2_JSON)

    td_map = {row.get("symbol"): row.get("stage") for row in td.get("stocks", []) if row.get("symbol")}
    s2_map = {row.get("symbol"): row.get("stage") for row in s2.get("stocks", []) if row.get("symbol")}

    all_syms = set(td_map) | set(s2_map)
    out: dict[str, str] = {}
    for sym in all_syms:
        td_stage = td_map.get(sym)
        s2_stage = s2_map.get(sym)
        if td_stage in ("Pre-Stage 2", "Early Stage 2", "Established Stage 2"):
            out[sym] = td_stage
        elif s2_stage in ("Stage 1", "Stage 3", "Stage 4"):
            out[sym] = s2_stage
        elif s2_stage == "Stage 2":
            out[sym] = "Established Stage 2"
        elif td_stage == "Failed breakout":
            out[sym] = "Stage 3"
        elif td_stage == "Insufficient data":
            out[sym] = "Unavailable"
        else:
            out[sym] = "Unavailable"
    return out


def load_stock_master() -> dict[str, dict[str, Any]]:
    """Build unified stock metadata dictionary keyed by bare NSE symbol."""
    universe_data = _read_json(UNIVERSE_JSON)
    nse_map = load_nse_classification_map()
    yahoo_caps = load_market_caps()
    td = _read_json(TOPDOWN_JSON)
    td_by_sym = {row.get("symbol"): row for row in td.get("stocks", []) if row.get("symbol")}
    stage_map = load_canonical_stage_map()

    master: dict[str, dict[str, Any]] = {}
    for item in universe_data.get("stocks", []):
        sym = str(item.get("Symbol", "")).strip()
        if not sym:
            continue
        segment = str(item.get("series") and item.get("segment") or "Main board")
        series = str(item.get("series") or "EQ")
        is_equity = segment in ("Main board", "SME") and series not in ("IV", "RR")
        nse = nse_map.get(sym)
        td_row = td_by_sym.get(sym, {})
        cap_row = yahoo_caps.get(sym, {})

        sector = (nse or {}).get("sector") or td_row.get("sector") or ""
        industry = (nse or {}).get("industry") or td_row.get("industry") or ""
        sub_industry = (nse or {}).get("subIndustry") or td_row.get("subIndustry") or ""
        cls_available = bool(sector and sector not in ("Other", "Unclassified", "Unavailable"))

        mcap_cr = cap_row.get("marketCapCr")
        if mcap_cr is None:
            mcap_cr = td_row.get("marketCapCr")

        master[sym] = {
            "symbol": sym,
            "name": (nse or {}).get("name") or item.get("Company Name") or td_row.get("name") or sym,
            "isin": item.get("ISIN Code") or "",
            "series": series,
            "segment": segment,
            "is_equity": is_equity,
            "sector": sector if cls_available else "Unclassified",
            "industry": industry if (cls_available and industry and industry != "Other") else "Unclassified",
            "sub_industry": sub_industry if (cls_available and sub_industry and sub_industry != "Other") else "Unclassified",
            "classification_available": cls_available,
            "market_cap_cr": float(mcap_cr) if mcap_cr is not None else None,
            "market_cap_as_of": cap_row.get("marketCapAsOf") or td_row.get("marketCapAsOf"),
            "stage_label": stage_map.get(sym, "Unavailable"),
        }

    # Include any symbol present in nse_map or td_by_sym but missing from universe JSON
    for sym, td_row in td_by_sym.items():
        if sym in master:
            continue
        nse = nse_map.get(sym)
        cap_row = yahoo_caps.get(sym, {})
        sector = (nse or {}).get("sector") or td_row.get("sector") or ""
        industry = (nse or {}).get("industry") or td_row.get("industry") or ""
        sub_industry = (nse or {}).get("subIndustry") or td_row.get("subIndustry") or ""
        cls_available = bool(sector and sector not in ("Other", "Unclassified", "Unavailable"))
        mcap_cr = cap_row.get("marketCapCr") if cap_row.get("marketCapCr") is not None else td_row.get("marketCapCr")
        master[sym] = {
            "symbol": sym,
            "name": (nse or {}).get("name") or td_row.get("name") or sym,
            "isin": "",
            "series": "EQ",
            "segment": "Main board",
            "is_equity": True,
            "sector": sector if cls_available else "Unclassified",
            "industry": industry if (cls_available and industry and industry != "Other") else "Unclassified",
            "sub_industry": sub_industry if (cls_available and sub_industry and sub_industry != "Other") else "Unclassified",
            "classification_available": cls_available,
            "market_cap_cr": float(mcap_cr) if mcap_cr is not None else None,
            "market_cap_as_of": cap_row.get("marketCapAsOf") or td_row.get("marketCapAsOf"),
            "stage_label": stage_map.get(sym, "Unavailable"),
        }

    return master
