#!/usr/bin/env python3
"""Official TRI, Gold BeES, and India VIX cache builder & Risk Regime engine.

Computes the Indian Market Risk Regime RRG module (4 instruments: Risk Appetite,
Cyclicals, Defensives, Gold BeES vs Nifty 50 TRI; Silver excluded).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from incremental_cache import serialize_cache
import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generate_rrg_data import format_sharpely_date  # noqa: E402
from rrg_math import classify_quadrant, compute_rrg_style_series  # noqa: E402

TRI_CACHE_PATH = ROOT / "rrg-indian-indices" / "data" / "processed" / "risk_regime_tri_daily.csv.gz"
OUT_JSON_PATH = ROOT / "src" / "data" / "riskRegimeData.json"
TERMINAL_INTEL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"
STOCKS_500_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
CONSTITUENTS_CSV = ROOT / "data" / "nifty500_constituents.csv"

NSE_BASE = "https://www.niftyindices.com"
NSE_TRI_URL = f"{NSE_BASE}/BackPage/getTotalReturnIndexString"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36",
    "Referer": f"{NSE_BASE}/reports/historical-data",
    "Content-Type": "application/json; charset=utf-8",
}

HISTORY_START = pd.Timestamp("2005-01-01")

# Official NSE index names -> internal TRI column IDs
TRI_INDEX_SPECS: dict[str, dict[str, Any]] = {
    "NIFTY_50_TRI": {"officialName": "NIFTY 50", "displayName": "Nifty 50 TRI"},
    "NIFTY_MIDCAP_150_TRI": {"officialName": "NIFTY MIDCAP 150", "displayName": "Nifty Midcap 150 TRI"},
    "NIFTY_SMALLCAP_250_TRI": {"officialName": "NIFTY SMALLCAP 250", "displayName": "Nifty Smallcap 250 TRI"},
    "NIFTY_BANK_TRI": {"officialName": "NIFTY BANK", "displayName": "Nifty Bank TRI"},
    "NIFTY_AUTO_TRI": {"officialName": "NIFTY AUTO", "displayName": "Nifty Auto TRI"},
    "NIFTY_METAL_TRI": {"officialName": "NIFTY METAL", "displayName": "Nifty Metal TRI"},
    "NIFTY_REALTY_TRI": {"officialName": "NIFTY REALTY", "displayName": "Nifty Realty TRI"},
    "NIFTY_INDIA_MANUFACTURING_TRI": {
        "officialName": "NIFTY INDIA MANUFACTURING",
        "displayName": "Nifty India Manufacturing TRI",
    },
    "NIFTY_CAPITAL_GOODS_TRI": {"officialName": "NIFTY CAPITAL GOODS", "displayName": "Nifty Capital Goods TRI"},
    "NIFTY_FMCG_TRI": {"officialName": "NIFTY FMCG", "displayName": "Nifty FMCG TRI"},
    "NIFTY_PHARMA_TRI": {"officialName": "NIFTY PHARMA", "displayName": "Nifty Pharma TRI"},
    "NIFTY100_LOW_VOLATILITY_30_TRI": {
        "officialName": "NIFTY100 LOW VOLATILITY 30",
        "displayName": "Nifty100 Low Volatility 30 TRI",
    },
}

DEFAULT_BASKETS: list[dict[str, Any]] = [
    {
        "id": "RISK_APPETITE",
        "name": "Risk Appetite Index",
        "shortCode": "RISK APPETITE",
        "color": "#10b981",
        "role": "risk_on_asset",
        "purpose": "Measures appetite for mid-cap and small-cap equity beta over Nifty 50 TRI.",
        "constituents": [
            {"id": "NIFTY_MIDCAP_150_TRI", "name": "Nifty Midcap 150 TRI", "weight": 0.50},
            {"id": "NIFTY_SMALLCAP_250_TRI", "name": "Nifty Smallcap 250 TRI", "weight": 0.50},
        ],
    },
    {
        "id": "CYCLICALS",
        "name": "Cyclical Index",
        "shortCode": "CYCLICALS",
        "color": "#2563eb",
        "role": "risk_on_asset",
        "purpose": "Tracks growth, credit, auto, metals, realty, manufacturing, and capex leadership.",
        "constituents": [
            {"id": "NIFTY_BANK_TRI", "name": "Nifty Bank TRI", "weight": 0.20},
            {"id": "NIFTY_AUTO_TRI", "name": "Nifty Auto TRI", "weight": 0.20},
            {"id": "NIFTY_METAL_TRI", "name": "Nifty Metal TRI", "weight": 0.15},
            {"id": "NIFTY_REALTY_TRI", "name": "Nifty Realty TRI", "weight": 0.15},
            {"id": "NIFTY_INDIA_MANUFACTURING_TRI", "name": "Nifty India Manufacturing TRI", "weight": 0.15},
            {"id": "NIFTY_CAPITAL_GOODS_TRI", "name": "Nifty Capital Goods TRI", "weight": 0.15},
        ],
    },
    {
        "id": "DEFENSIVES",
        "name": "Defensive Index",
        "shortCode": "DEFENSIVES",
        "color": "#7c3aed",
        "role": "defensive_asset",
        "purpose": "Measures preference for stable consumer, healthcare, and low-volatility equities.",
        "constituents": [
            {"id": "NIFTY_FMCG_TRI", "name": "Nifty FMCG TRI", "weight": 0.35},
            {"id": "NIFTY_PHARMA_TRI", "name": "Nifty Pharma TRI", "weight": 0.35},
            {"id": "NIFTY100_LOW_VOLATILITY_30_TRI", "name": "Nifty100 Low Volatility 30 TRI", "weight": 0.30},
        ],
    },
    {
        "id": "GOLD_ETF",
        "name": "Gold ETF (Gold BeES)",
        "shortCode": "GOLD ETF",
        "color": "#d97706",
        "role": "defensive_asset",
        "purpose": "Tracks INR Gold ETF demand for capital protection and inflation hedging.",
        "constituents": [
            {"id": "GOLD_BEES_TR", "name": "Gold BeES (GOLDBEES.NS Adj Close)", "weight": 1.00},
        ],
    },
]

RISK_ON_SCORE_MAP = {"Leading": 2, "Improving": 1, "Weakening": -1, "Lagging": -2}
DEFENSIVE_SCORE_MAP = {"Leading": -2, "Improving": -1, "Weakening": 1, "Lagging": 2}

DEFAULT_THRESHOLDS = {
    "riskOnMin": 5,
    "mildRiskOnMin": 2,
    "neutralMin": -1,
    "mildRiskOffMin": -4,
}


def _fetch_tri_chunk(official_name: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    req = {
        "name": official_name.upper(),
        "startDate": start.strftime("%d-%b-%Y"),
        "endDate": end.strftime("%d-%b-%Y"),
        "indexName": official_name,
    }
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.post(
                NSE_TRI_URL,
                headers=HEADERS,
                json={"cinfo": json.dumps(req, separators=(",", ":"))},
                timeout=35,
            )
            resp.raise_for_status()
            payload = resp.json()
            records = json.loads(payload["d"]) if isinstance(payload, dict) and "d" in payload else payload
            if not records:
                return pd.Series(dtype=float)
            rows: dict[pd.Timestamp, float] = {}
            for r in records:
                dt_raw = r.get("Date") or r.get("HistoricalDate")
                val_raw = r.get("TotalReturnsIndex")
                if dt_raw and val_raw not in (None, "", "-"):
                    rows[pd.to_datetime(dt_raw, dayfirst=True)] = float(str(val_raw).replace(",", ""))
            return pd.Series(rows, dtype=float).sort_index()
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"{official_name} ({start.date()}->{end.date()}): {last_err}")


def fetch_official_tri_series(official_name: str, start: pd.Timestamp = HISTORY_START) -> pd.Series:
    end = pd.Timestamp(date.today()).normalize()
    parts: list[pd.Series] = []
    cursor = start
    while cursor <= end:
        chunk_end = min(cursor + pd.DateOffset(years=5) - pd.Timedelta(days=1), end)
        part = _fetch_tri_chunk(official_name, cursor, chunk_end)
        if not part.empty:
            parts.append(part)
        cursor = chunk_end + pd.Timedelta(days=1)
    if not parts:
        return pd.Series(dtype=float, name=official_name)
    out = pd.concat(parts)
    return out[~out.index.duplicated(keep="last")].sort_index()


def fetch_yahoo_close(symbol: str, start: str = "2005-01-01") -> pd.Series:
    import yfinance as yf  # type: ignore

    yf.set_tz_cache_location(str(ROOT / "world-rrg" / ".yf-cache"))
    df = yf.download(symbol, start=start, progress=False, auto_adjust=True)
    if df.empty:
        return pd.Series(dtype=float)
    s = df["Close"].iloc[:, 0] if isinstance(df["Close"], pd.DataFrame) else df["Close"]
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    return s.dropna().astype(float)


def fetch_gold_bees_complete(start_fetch: pd.Timestamp) -> pd.Series:
    """Fetch Gold BeES INR return series: Yahoo GOLDBEES.NS + AMFI Scheme 105085 (Mar 2007-Dec 2008, /100 split-adjusted)."""
    gb_yahoo = fetch_yahoo_close("GOLDBEES.NS", str(start_fetch.date()))
    if start_fetch > pd.Timestamp("2009-01-15"):
        return gb_yahoo

    # Extend pre-2009 history using official AMFI NAV (Scheme 105085: Benchmark Gold BeES, 16 Mar 2007->)
    try:
        resp = requests.get("https://api.mfapi.in/mf/105085", timeout=25)
        if resp.ok:
            records = resp.json().get("data", [])
            amfi_s = pd.Series(
                {pd.to_datetime(r["date"], format="%d-%m-%Y"): float(r["nav"]) / 100.0 for r in records},
                dtype=float,
            ).sort_index()
            pre_yahoo_cutoff = gb_yahoo.index[0] if not gb_yahoo.empty else pd.Timestamp("2009-01-02")
            amfi_pre = amfi_s.loc[amfi_s.index < pre_yahoo_cutoff]
            if not amfi_pre.empty and not gb_yahoo.empty:
                return pd.concat([amfi_pre, gb_yahoo]).sort_index()
            if not amfi_pre.empty:
                return amfi_pre
    except Exception:
        pass
    return gb_yahoo


@serialize_cache(lambda *args,**kwargs:TRI_CACHE_PATH)
def refresh_risk_regime_tri_cache(force_full: bool = False) -> tuple[pd.DataFrame, list[str]]:
    """Fetch/incrementally update daily TRI + Gold BeES + India VIX cache."""
    warnings: list[str] = []
    from incremental_cache import update_start, settled_session, save_frame, read_frame
    cached=read_frame(TRI_CACHE_PATH)
    target=settled_session(india=True)
    expected=set(TRI_INDEX_SPECS)|{'GOLD_BEES_TR','INDIA_VIX'}
    starts={col:HISTORY_START if force_full else update_start(cached[col] if col in cached else pd.Series(dtype=float),HISTORY_START,target) for col in expected}
    fetched={}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs={pool.submit(fetch_official_tri_series,spec['officialName'],starts[col]):col for col,spec in TRI_INDEX_SPECS.items() if starts[col] is not None}
        if starts['GOLD_BEES_TR'] is not None:futs[pool.submit(fetch_gold_bees_complete,starts['GOLD_BEES_TR'])]='GOLD_BEES_TR'
        if starts['INDIA_VIX'] is not None:futs[pool.submit(fetch_yahoo_close,'^INDIAVIX',str(starts['INDIA_VIX'].date()))]='INDIA_VIX'
        for fut in as_completed(futs):
            col=futs[fut]
            try:
                values=fut.result().loc[:target]
                if not values.empty:fetched[col]=values
                else:warnings.append(f'{col}: no new observations; saved history retained')
            except Exception as exc:warnings.append(f'{col}: {exc}; saved history retained')

    new_df = pd.DataFrame(fetched)
    if not cached.empty and not new_df.empty:
        combined = new_df.combine_first(cached)
        combined.update(new_df)
    elif not new_df.empty:
        combined = new_df
    else:
        combined = cached

    combined.index.name = "date"
    combined = combined.sort_index()
    TRI_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not combined.empty:save_frame(TRI_CACHE_PATH,combined)
    return combined, warnings


def build_composite_series(
    period_prices: pd.DataFrame,
    weights: dict[str, float],
    base_value: float = 100.0,
) -> tuple[pd.Series, pd.DataFrame, list[str]]:
    """Construct a monthly- or weekly-rebalanced synthetic basket index from decimal period returns.

    - Validates weights sum to 1.0 (100%).
    - Never replaces missing constituent returns with 0.0: drops periods lacking any constituent
      and records missing-history coverage notes explicitly.
    - Returns (composite_series, constituent_return_contributions_df, notes).
    """
    total_w = sum(weights.values())
    if not math.isclose(total_w, 1.0, rel_tol=1e-4, abs_tol=1e-4):
        raise ValueError(f"Basket weights must sum to 100% (got {total_w * 100:.2f}%).")

    notes: list[str] = []
    missing_cols = [c for c in weights if c not in period_prices.columns]
    if missing_cols:
        raise ValueError(f"Missing constituent price columns: {missing_cols}")

    sub = period_prices[list(weights.keys())].copy()
    first_valid_by_col: dict[str, pd.Timestamp] = {}
    for c in sub.columns:
        fv = sub[c].first_valid_index()
        if fv is None:
            raise ValueError(f"Constituent {c} has no observations.")
        first_valid_by_col[c] = pd.Timestamp(fv)

    latest_start = max(first_valid_by_col.values())
    earliest_start = min(first_valid_by_col.values())
    if latest_start > earliest_start:
        limiting = [k for k, v in first_valid_by_col.items() if v == latest_start]
        notes.append(
            f"Common basket history begins {latest_start.strftime('%b %Y')} (limited by {', '.join(limiting)})."
        )

    aligned = sub.loc[sub.index >= latest_start].dropna(how="any")
    if len(aligned) < 2:
        return pd.Series(dtype=float), pd.DataFrame(), notes

    rets = aligned.pct_change().dropna(how="any")
    w_series = pd.Series(weights, dtype=float)
    contribs = rets.mul(w_series, axis=1)
    comp_ret = contribs.sum(axis=1)

    idx_vals = [base_value]
    idx_dates = [aligned.index[0]]
    cur = base_value
    for dt, r in comp_ret.items():
        cur = cur * (1.0 + float(r))
        idx_vals.append(cur)
        idx_dates.append(dt)

    comp_series = pd.Series(idx_vals, index=pd.DatetimeIndex(idx_dates), dtype=float)
    return comp_series, contribs, notes


def score_basket_quadrant(quadrant: str, role: str) -> int:
    """Return deterministic risk score contribution in [-2, +2]."""
    table = RISK_ON_SCORE_MAP if role == "risk_on_asset" else DEFENSIVE_SCORE_MAP
    return int(table.get(quadrant, 0))


def classify_risk_regime(
    total_score: int,
    thresholds: dict[str, int] | None = None,
) -> tuple[str, str]:
    """Classify integer score in [-8, +8] into one of the 5 Market Regimes."""
    cfg = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    if total_score >= int(cfg["riskOnMin"]):
        return "Risk-On", "Research mid-caps, small-caps and cyclical sectors"
    if total_score >= int(cfg["mildRiskOnMin"]):
        return "Mild Risk-On", "Focus on quality large-caps and mid-caps"
    if total_score >= int(cfg["neutralMin"]):
        return "Neutral / Mixed", "Focus on selective sector leaders"
    if total_score >= int(cfg["mildRiskOffMin"]):
        return "Mild Risk-Off", "Reduce aggressive equity exposure"
    return "Risk-Off", "Prioritise capital protection, gold and defensive sectors"


def build_regime_explanation(
    regime: str,
    total_score: int,
    basket_quadrants: dict[str, str],
) -> str:
    """Generate an evidence-backed plain-English explanation from live basket quadrants."""
    ra = basket_quadrants.get("RISK_APPETITE", "Neutral")
    cyc = basket_quadrants.get("CYCLICALS", "Neutral")
    defv = basket_quadrants.get("DEFENSIVES", "Neutral")
    gld = basket_quadrants.get("GOLD_ETF", "Neutral")

    risk_side = f"Risk Appetite is {ra} and Cyclicals are {cyc}"
    safe_side = f"Defensives are {defv} while Gold ETF is {gld}"

    if regime == "Risk-On":
        tail = "Broad relative equity risk appetite dominates vs Nifty 50 TRI."
    elif regime == "Mild Risk-On":
        tail = "Constructive cyclical/equity appetite, though leadership is narrower than full Risk-On."
    elif regime == "Neutral / Mixed":
        tail = "Push-pull between growth assets and hedges leaves no clear regime edge."
    elif regime == "Mild Risk-Off":
        tail = "Defensive assets or Gold are gaining relative traction while cyclical beta cools."
    else:
        tail = "Capital preservation dominates across defensives and Gold relative to Nifty 50 TRI."

    sign_str = f"+{total_score}" if total_score > 0 else str(total_score)
    return f"{regime} — Score {sign_str}/8: {risk_side}; {safe_side}. {tail}"


def _pct_return(series: pd.Series, end_idx: int, lookback: int) -> float | None:
    if end_idx - lookback < 0:
        return None
    p0 = float(series.iloc[end_idx - lookback])
    p1 = float(series.iloc[end_idx])
    if p0 == 0 or pd.isna(p0) or pd.isna(p1):
        return None
    return round(((p1 / p0) - 1.0) * 100.0, 2)


def _compute_max_drawdown(series: pd.Series) -> float | None:
    s = series.dropna()
    if len(s) < 2:
        return None
    roll_max = s.cummax()
    dd = ((s / roll_max) - 1.0) * 100.0
    return round(float(dd.min()), 2)


def _compute_confirmations(
    daily_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    latest_completed_idx: int,
    confirmed_regime: str,
) -> dict[str, Any]:
    """Compute supplementary confirmation indicators (10M SMA trend, Nifty500 breadth, India VIX)."""
    # 1. Absolute Market Trend: Nifty 50 TRI vs 10-Month SMA on latest completed month
    n50_m = monthly_df["NIFTY_50_TRI"].iloc[: latest_completed_idx + 1].dropna()
    sma10 = n50_m.rolling(10).mean()
    latest_close = float(n50_m.iloc[-1])
    latest_sma10 = float(sma10.iloc[-1]) if len(sma10) >= 10 and not pd.isna(sma10.iloc[-1]) else None
    prev_sma10 = float(sma10.iloc[-2]) if len(sma10) >= 11 and not pd.isna(sma10.iloc[-2]) else None
    dist_pct = (
        round(((latest_close / latest_sma10) - 1.0) * 100.0, 2)
        if latest_sma10 and latest_sma10 > 0
        else None
    )
    sma_dir = (
        "Rising"
        if (latest_sma10 is not None and prev_sma10 is not None and latest_sma10 >= prev_sma10)
        else "Falling"
        if (latest_sma10 is not None and prev_sma10 is not None)
        else "Unavailable"
    )
    above_sma10 = bool(latest_sma10 is not None and latest_close >= latest_sma10)

    # 2. Market Breadth: Nifty 500 > 200-DMA from terminalIntelligence.json (or stock cache)
    breadth_pct: float | None = None
    breadth_prev_4w: float | None = None
    breadth_trend = "Unavailable"
    breadth_date = ""
    if TERMINAL_INTEL_PATH.exists():
        try:
            term = json.loads(TERMINAL_INTEL_PATH.read_text(encoding="utf-8"))
            b_series = term.get("marketRisk", {}).get("breadth", {}).get("nifty500Above200Dma", {}).get("series", [])
            if b_series:
                def _b_pct(item: dict) -> float | None:
                    if item.get("pct") is not None:
                        return float(item["pct"])
                    ev = item.get("evaluatedCount")
                    ab = item.get("aboveCount")
                    return (float(ab) / float(ev) * 100.0) if (ev and ab is not None) else None

                last_b = b_series[-1]
                lp = _b_pct(last_b)
                if lp is not None:
                    breadth_pct = round(lp, 1)
                breadth_date = str(last_b["date"])
                if len(b_series) >= 21 and breadth_pct is not None:
                    p4 = _b_pct(b_series[-21])
                    if p4 is not None:
                        breadth_prev_4w = round(p4, 1)
                        diff_b = breadth_pct - breadth_prev_4w
                        breadth_trend = "Improving" if diff_b >= 2.0 else ("Deteriorating" if diff_b <= -2.0 else "Flat")
        except Exception:
            pass

    # 3. Market Volatility: India VIX latest & 20-trading-day change
    vix_s = daily_df["INDIA_VIX"].dropna() if "INDIA_VIX" in daily_df.columns else pd.Series(dtype=float)
    vix_val = round(float(vix_s.iloc[-1]), 2) if not vix_s.empty else None
    vix_prev = round(float(vix_s.iloc[-21]), 2) if len(vix_s) >= 21 else None
    vix_delta = round(vix_val - vix_prev, 2) if (vix_val is not None and vix_prev is not None) else None
    vix_state = (
        "Low (<14)" if (vix_val is not None and vix_val < 14.0)
        else "Normal (14–20)" if (vix_val is not None and vix_val <= 20.0)
        else "Elevated (>20)" if vix_val is not None
        else "Unavailable"
    )
    vix_trend = (
        "Rising" if (vix_delta is not None and vix_delta >= 1.0)
        else "Cooling" if (vix_delta is not None and vix_delta <= -1.0)
        else "Stable" if vix_delta is not None
        else "Unavailable"
    )

    divergence_reasons: list[str] = []
    if confirmed_regime in ("Risk-On", "Mild Risk-On"):
        if not above_sma10:
            divergence_reasons.append("Nifty 50 TRI is below its 10M SMA")
        elif sma_dir == "Falling":
            divergence_reasons.append("Nifty 50 TRI 10M SMA slope is falling")
        if breadth_pct is not None and breadth_pct < 45.0:
            divergence_reasons.append(f"Nifty 500 >200-DMA breadth is weak ({breadth_pct:.0f}%)")
        if vix_val is not None and vix_val > 20.0:
            divergence_reasons.append(f"India VIX is elevated ({vix_val:.2f})")

    warning = (
        "Relative risk appetite is improving, but broader market conditions do not yet confirm a strong risk-on environment."
        if divergence_reasons
        else None
    )

    return {
        "absoluteTrend": {
            "benchmark": "Nifty 50 TRI",
            "close": round(latest_close, 2),
            "sma10M": round(latest_sma10, 2) if latest_sma10 is not None else None,
            "distancePct": dist_pct,
            "aboveSma10M": above_sma10,
            "smaDirection": sma_dir,
            "asOfDate": format_sharpely_date(pd.Timestamp(n50_m.index[-1])),
        },
        "marketBreadth": {
            "universe": "Nifty 500 > 200-DMA",
            "pctAbove200Dma": breadth_pct,
            "prior4wPct": breadth_prev_4w,
            "delta4wPct": round(breadth_pct - breadth_prev_4w, 1) if (breadth_pct is not None and breadth_prev_4w is not None) else None,
            "trend": breadth_trend,
            "asOfDate": breadth_date,
        },
        "marketVolatility": {
            "indicator": "India VIX",
            "latestValue": vix_val,
            "delta20d": vix_delta,
            "state": vix_state,
            "trend": vix_trend,
            "asOfDate": format_sharpely_date(pd.Timestamp(vix_s.index[-1])) if not vix_s.empty else "",
        },
        "divergenceWarning": warning,
        "divergenceReasons": divergence_reasons,
    }


def _evaluate_backtest_window(
    confirmed_timeline: list[dict[str, Any]],
    period_df: pd.DataFrame,
    date_to_pos: dict[str, int],
) -> dict[str, Any]:
    """Compute forward returns, false signals, max drawdown, and durations on confirmed months only."""
    regimes_order = ["Risk-On", "Mild Risk-On", "Neutral / Mixed", "Mild Risk-Off", "Risk-Off"]
    asset_cols = {
        "nifty50Tri": "NIFTY_50_TRI",
        "midcap150Tri": "NIFTY_MIDCAP_150_TRI",
        "smallcap250Tri": "NIFTY_SMALLCAP_250_TRI",
        "goldBeEs": "GOLD_BEES_TR",
    }
    max_confirmed_pos = max((date_to_pos[r["isoDate"]] for r in confirmed_timeline), default=0)

    # Calculate contiguous regime spells
    spells: list[dict[str, Any]] = []
    if confirmed_timeline:
        cur_reg = confirmed_timeline[0]["regime"]
        start_i = 0
        for idx in range(1, len(confirmed_timeline) + 1):
            is_end = idx == len(confirmed_timeline)
            if is_end or confirmed_timeline[idx]["regime"] != cur_reg:
                end_i = idx - 1
                p0 = date_to_pos[confirmed_timeline[start_i]["isoDate"]]
                p1 = date_to_pos[confirmed_timeline[end_i]["isoDate"]]
                n_slice = period_df["NIFTY_50_TRI"].iloc[p0 : p1 + 1]
                g_slice = period_df["GOLD_BEES_TR"].iloc[p0 : p1 + 1]
                n_ret = round(((float(n_slice.iloc[-1]) / float(n_slice.iloc[0])) - 1.0) * 100.0, 2) if len(n_slice) >= 1 else None
                g_ret = round(((float(g_slice.iloc[-1]) / float(g_slice.iloc[0])) - 1.0) * 100.0, 2) if len(g_slice) >= 1 else None
                spells.append({
                    "regime": cur_reg,
                    "startDate": confirmed_timeline[start_i]["date"],
                    "startIso": confirmed_timeline[start_i]["isoDate"],
                    "endDate": confirmed_timeline[end_i]["date"],
                    "endIso": confirmed_timeline[end_i]["isoDate"],
                    "durationMonths": end_i - start_i + 1,
                    "startScore": confirmed_timeline[start_i]["totalScore"],
                    "endScore": confirmed_timeline[end_i]["totalScore"],
                    "nifty50ReturnPct": n_ret,
                    "goldReturnPct": g_ret,
                    "maxNiftyDrawdownPct": _compute_max_drawdown(n_slice),
                })
                if not is_end:
                    cur_reg = confirmed_timeline[idx]["regime"]
                    start_i = idx

    by_regime: list[dict[str, Any]] = []
    total_months = len(confirmed_timeline)
    for reg in regimes_order:
        rows_r = [r for r in confirmed_timeline if r["regime"] == reg]
        spells_r = [s for s in spells if s["regime"] == reg]
        fwd: dict[str, dict[str, float | None]] = {}
        for key, col in asset_cols.items():
            ser = period_df[col]
            fwd[key] = {}
            for h in (1, 3, 6, 12):
                vals: list[float] = []
                for row in rows_r:
                    pos = date_to_pos[row["isoDate"]]
                    if pos + h <= max_confirmed_pos:
                        v0 = float(ser.iloc[pos])
                        v1 = float(ser.iloc[pos + h])
                        if v0 > 0 and not pd.isna(v1):
                            vals.append(((v1 / v0) - 1.0) * 100.0)
                fwd[key][f"{h}m"] = round(float(np.mean(vals)), 2) if vals else None

        # Within-regime Nifty 50 worst drawdown across spells
        dds = [s["maxNiftyDrawdownPct"] for s in spells_r if s["maxNiftyDrawdownPct"] is not None]
        worst_dd = round(min(dds), 2) if dds else None
        avg_dur = round(float(np.mean([s["durationMonths"] for s in spells_r])), 1) if spells_r else None

        by_regime.append({
            "regime": reg,
            "months": len(rows_r),
            "sharePct": round((len(rows_r) / total_months) * 100.0, 1) if total_months else 0.0,
            "spells": len(spells_r),
            "avgDurationMonths": avg_dur,
            "worstIntraSpellDrawdownPct": worst_dd,
            "forwardReturnsPct": fwd,
        })

    # False Risk-On & False Risk-Off rate (3M Nifty 50 TRI horizon)
    ron_3m: list[float] = []
    roff_3m: list[float] = []
    for row in confirmed_timeline:
        pos = date_to_pos[row["isoDate"]]
        if pos + 3 <= max_confirmed_pos:
            v0 = float(period_df["NIFTY_50_TRI"].iloc[pos])
            v3 = float(period_df["NIFTY_50_TRI"].iloc[pos + 3])
            r3 = ((v3 / v0) - 1.0) * 100.0
            if row["regime"] == "Risk-On":
                ron_3m.append(r3)
            elif row["regime"] == "Risk-Off":
                roff_3m.append(r3)

    false_ron = round((sum(1 for x in ron_3m if x < 0.0) / len(ron_3m)) * 100.0, 1) if ron_3m else None
    false_roff = round((sum(1 for x in roff_3m if x > 3.0) / len(roff_3m)) * 100.0, 1) if roff_3m else None

    return {
        "monthsAnalyzed": total_months,
        "transitionCount": max(0, len(spells) - 1),
        "avgRegimeDurationMonths": round(float(np.mean([s["durationMonths"] for s in spells])), 1) if spells else None,
        "falseRiskOn3mNegativePct": false_ron,
        "falseRiskOnSampleCount": len(ron_3m),
        "falseRiskOff3mAbove3Pct": false_roff,
        "falseRiskOffSampleCount": len(roff_3m),
        "byRegime": by_regime,
        "spells": spells,
    }


def _evaluate_named_cycles(
    confirmed_timeline: list[dict[str, Any]],
    period_df: pd.DataFrame,
    date_to_pos: dict[str, int],
) -> list[dict[str, Any]]:
    cycles_spec = [
        ("2008 Global Financial Crisis", "2008-01-01", "2009-03-31", "Excluded: GOLDBEES.NS begins Jan 2009 and 10/30/9 Monthly RRG needs 39 prior monthly closes (confirmed series starts Mar 2012)."),
        ("2013 Taper Tantrum", "2013-05-01", "2013-09-30", "INR stress & sharp rate-hike tantrum across EMs."),
        ("2018–2019 Mid & Smallcap Correction", "2018-01-01", "2019-09-30", "Prolonged mid/smallcap drawdown despite resilient Nifty 50."),
        ("2020 COVID Crash & Recovery", "2020-02-01", "2021-03-31", "Sudden pandemic crash followed by steep V-shaped risk-on rebound."),
        ("2022 Global Monetary Tightening", "2022-01-01", "2022-12-31", "Fed rate hikes & commodity shock across global equities."),
        ("2023–2026 Broad Expansion", "2023-04-01", "2026-11-30", "Domestic growth & cyclical/SMID expansion cycle."),
    ]
    out: list[dict[str, Any]] = []
    for title, s_iso, e_iso, desc in cycles_spec:
        sub = [r for r in confirmed_timeline if s_iso <= r["isoDate"] <= e_iso]
        if not sub:
            out.append({
                "name": title,
                "window": f"{s_iso[:7]} to {e_iso[:7]}",
                "status": "Insufficient History",
                "note": desc,
            })
            continue
        p0 = date_to_pos[sub[0]["isoDate"]]
        p1 = date_to_pos[sub[-1]["isoDate"]]
        p_entry_prev = max(0, p0 - 1)
        reg_counts: dict[str, int] = {}
        for r in sub:
            reg_counts[r["regime"]] = reg_counts.get(r["regime"], 0) + 1
        dominant = max(reg_counts.items(), key=lambda kv: kv[1])[0]

        def tot_ret(col: str) -> float | None:
            v0 = float(period_df[col].iloc[p_entry_prev])
            v1 = float(period_df[col].iloc[p1])
            return round(((v1 / v0) - 1.0) * 100.0, 2) if v0 > 0 else None

        n50_slice = period_df["NIFTY_50_TRI"].iloc[p_entry_prev : p1 + 1]
        out.append({
            "name": title,
            "window": f"{sub[0]['date']} → {sub[-1]['date']}",
            "status": "Covered (Confirmed TRI)",
            "months": len(sub),
            "entryRegime": sub[0]["regime"],
            "entryScore": sub[0]["totalScore"],
            "exitRegime": sub[-1]["regime"],
            "exitScore": sub[-1]["totalScore"],
            "dominantRegime": dominant,
            "nifty50TriReturnPct": tot_ret("NIFTY_50_TRI"),
            "midcap150TriReturnPct": tot_ret("NIFTY_MIDCAP_150_TRI"),
            "smallcap250TriReturnPct": tot_ret("NIFTY_SMALLCAP_250_TRI"),
            "goldReturnPct": tot_ret("GOLD_BEES_TR"),
            "niftyMaxDrawdownPct": _compute_max_drawdown(n50_slice),
            "note": desc,
        })
    return out


def compute_timeframe_payload(
    daily_df: pd.DataFrame,
    timeframe: str = "monthly",
    thresholds: dict[str, int] | None = None,
    baskets: list[dict[str, Any]] | None = None,
    include_backtest: bool = True,
) -> dict[str, Any]:
    """Compute full 4-instrument Risk Regime RRG + scoring + constituents + history for 'monthly' or 'weekly'."""
    active_baskets = baskets or DEFAULT_BASKETS
    freq = "ME" if timeframe == "monthly" else "W-FRI"
    all_cols = list(TRI_INDEX_SPECS.keys()) + ["GOLD_BEES_TR"]
    present_cols = [c for c in all_cols if c in daily_df.columns]
    # Latest date where both benchmark & equity/gold exist
    latest_ref_date = min(
        pd.Timestamp(daily_df["NIFTY_50_TRI"].dropna().index[-1]),
        pd.Timestamp(daily_df["GOLD_BEES_TR"].dropna().index[-1]),
    )
    period_raw = daily_df[present_cols].ffill(limit=2).resample(freq).last()
    period_raw = period_raw.dropna(subset=["NIFTY_50_TRI", "GOLD_BEES_TR"])

    # Build the 3 composite indices + align all 4 assets + benchmark
    basket_series_map: dict[str, pd.Series] = {}
    basket_contribs_map: dict[str, pd.DataFrame] = {}
    coverage_notes: list[str] = []

    for b in active_baskets:
        bid = b["id"]
        w_map = {c["id"]: float(c["weight"]) for c in b["constituents"]}
        if len(w_map) == 1 and bid == "GOLD_ETF":
            col = b["constituents"][0]["id"]
            s = period_raw[col].dropna()
            basket_series_map[bid] = s
            basket_contribs_map[bid] = pd.DataFrame({col: s.pct_change().dropna()})
        else:
            comp_s, contrib_df, notes = build_composite_series(period_raw, w_map, base_value=100.0)
            basket_series_map[bid] = comp_s
            basket_contribs_map[bid] = contrib_df
            coverage_notes.extend(notes)

    # Align benchmark & all 4 instruments on common period dates
    aligned_dict = {"NIFTY_50_TRI": period_raw["NIFTY_50_TRI"], **basket_series_map}
    aligned_df = pd.DataFrame(aligned_dict).dropna(how="any").sort_index()
    common_start_ts = pd.Timestamp(aligned_df.index[0])

    # Run RRG-style math for each of the 4 instruments vs Nifty 50 TRI
    rrg_by_basket: dict[str, pd.DataFrame] = {}
    is_short_any = False
    for b in active_baskets:
        bid = b["id"]
        ratio_s, mom_s, is_short = compute_rrg_style_series(aligned_df[bid], aligned_df["NIFTY_50_TRI"])
        is_short_any = is_short_any or is_short
        df_b = pd.DataFrame({
            "price": aligned_df[bid],
            "rsRatio": ratio_s,
            "rsMomentum": mom_s,
            "benchmarkPrice": aligned_df["NIFTY_50_TRI"],
        }).dropna()
        rrg_by_basket[bid] = df_b

    common_rrg_dates = sorted(
        set.intersection(*(set(df_b.index) for df_b in rrg_by_basket.values()))
    )
    aligned_pos = {ts: i for i, ts in enumerate(aligned_df.index)}

    # Lookback steps for 1M / 3M / 6M / 12M (or 4W / 13W / 26W / 52W)
    lb = (1, 3, 6, 12) if timeframe == "monthly" else (1, 4, 13, 26)
    timeline: list[dict[str, Any]] = []
    for idx_t, ts in enumerate(common_rrg_dates):
        ts_p = pd.Timestamp(ts)
        is_partial = bool(ts_p.normalize() > latest_ref_date.normalize())
        pos_in_aligned = aligned_pos[ts]

        b_scores: dict[str, int] = {}
        b_quads: dict[str, str] = {}
        instruments_snap: dict[str, dict[str, Any]] = {}
        total_score = 0

        for b in active_baskets:
            bid = b["id"]
            dfb = rrg_by_basket[bid]
            row_b = dfb.loc[ts]
            ratio_v = round(float(row_b["rsRatio"]), 2)
            mom_v = round(float(row_b["rsMomentum"]), 2)
            quad = classify_quadrant(ratio_v, mom_v)
            prev_quad = (
                classify_quadrant(
                    round(float(dfb.loc[common_rrg_dates[idx_t - 1], "rsRatio"]), 2),
                    round(float(dfb.loc[common_rrg_dates[idx_t - 1], "rsMomentum"]), 2),
                )
                if idx_t > 0
                else quad
            )
            sc = score_basket_quadrant(quad, b["role"])
            total_score += sc
            b_scores[bid] = sc
            b_quads[bid] = quad

            asset_ser = aligned_df[bid]
            bench_ser = aligned_df["NIFTY_50_TRI"]
            r1 = _pct_return(asset_ser, pos_in_aligned, lb[0])
            r3 = _pct_return(asset_ser, pos_in_aligned, lb[1])
            r6 = _pct_return(asset_ser, pos_in_aligned, lb[2])
            r12 = _pct_return(asset_ser, pos_in_aligned, lb[3])
            b1 = _pct_return(bench_ser, pos_in_aligned, lb[0])
            b3 = _pct_return(bench_ser, pos_in_aligned, lb[1])
            b6 = _pct_return(bench_ser, pos_in_aligned, lb[2])
            b12 = _pct_return(bench_ser, pos_in_aligned, lb[3])

            instruments_snap[bid] = {
                "price": round(float(row_b["price"]), 2),
                "rsRatio": ratio_v,
                "rsMomentum": mom_v,
                "quadrant": quad,
                "prevQuadrant": prev_quad,
                "scoreContribution": sc,
                "ret1pPct": r1,
                "ret3pPct": r3,
                "ret6pPct": r6,
                "ret12pPct": r12,
                "rel1pPct": round(r1 - b1, 2) if (r1 is not None and b1 is not None) else None,
                "rel3pPct": round(r3 - b3, 2) if (r3 is not None and b3 is not None) else None,
                "rel6pPct": round(r6 - b6, 2) if (r6 is not None and b6 is not None) else None,
                "rel12pPct": round(r12 - b12, 2) if (r12 is not None and b12 is not None) else None,
            }

        regime, interpretation = classify_risk_regime(total_score, thresholds)
        timeline.append({
            "date": format_sharpely_date(ts_p),
            "isoDate": str(ts_p.date()),
            "isPartial": is_partial,
            "totalScore": total_score,
            "regime": regime,
            "interpretation": interpretation,
            "explanation": build_regime_explanation(regime, total_score, b_quads),
            "nifty50TriPrice": round(float(aligned_df["NIFTY_50_TRI"].iloc[pos_in_aligned]), 2),
            "instruments": instruments_snap,
        })

    confirmed_timeline = [r for r in timeline if not r["isPartial"]]
    provisional_point = timeline[-1] if timeline and timeline[-1]["isPartial"] else None
    cur_conf = confirmed_timeline[-1]
    prev_conf = confirmed_timeline[-2] if len(confirmed_timeline) >= 2 else cur_conf

    # Compute streak and last regime change date
    streak = 0
    for r in reversed(confirmed_timeline):
        if r["regime"] == cur_conf["regime"]:
            streak += 1
        else:
            break
    last_change_date = confirmed_timeline[max(0, len(confirmed_timeline) - streak)]["date"]

    # Build plotted instrument series (matching RrgInstrument shape cleanly!)
    plotted_instruments: list[dict[str, Any]] = []
    # Also compute constituent breakdown at the latest confirmed bar
    latest_conf_ts = pd.Timestamp(cur_conf["isoDate"])
    latest_period_aligned = period_raw.loc[period_raw.index >= common_start_ts]
    period_pos_by_iso = {str(pd.Timestamp(ts).date()): i for i, ts in enumerate(latest_period_aligned.index)}
    conf_pos_raw = period_pos_by_iso[cur_conf["isoDate"]]

    for b in active_baskets:
        bid = b["id"]
        pts: list[dict[str, Any]] = []
        for row in timeline:
            inst_r = row["instruments"][bid]
            pt: dict[str, Any] = {
                "date": row["date"],
                "isoDate": row["isoDate"],
                "rsRatio": inst_r["rsRatio"],
                "rsMomentum": inst_r["rsMomentum"],
                "price": inst_r["price"],
                "quadrant": inst_r["quadrant"],
                "prevQuadrant": inst_r["prevQuadrant"],
                "scoreContribution": inst_r["scoreContribution"],
                "ret1pPct": inst_r["ret1pPct"],
                "ret3pPct": inst_r["ret3pPct"],
                "ret6pPct": inst_r["ret6pPct"],
                "ret12pPct": inst_r["ret12pPct"],
                "rel1pPct": inst_r["rel1pPct"],
                "rel3pPct": inst_r["rel3pPct"],
                "rel6pPct": inst_r["rel6pPct"],
                "rel12pPct": inst_r["rel12pPct"],
            }
            if row["isPartial"]:
                pt["isPartial"] = True
            pts.append(pt)

        # Constituent RRG + return attribution as of latest confirmed date
        constituent_rows: list[dict[str, Any]] = []
        contrib_df = basket_contribs_map[bid]
        for c in b["constituents"]:
            cid = c["id"]
            c_ser = latest_period_aligned[cid]
            b_ser = latest_period_aligned["NIFTY_50_TRI"]
            cr, cm, _ = compute_rrg_style_series(
                c_ser.iloc[: conf_pos_raw + 1],
                b_ser.iloc[: conf_pos_raw + 1],
            )
            cr_valid = pd.DataFrame({"rsRatio": cr, "rsMomentum": cm}).dropna()
            c_ratio = round(float(cr_valid["rsRatio"].iloc[-1]), 2) if not cr_valid.empty else 100.0
            c_mom = round(float(cr_valid["rsMomentum"].iloc[-1]), 2) if not cr_valid.empty else 100.0
            c_quad = classify_quadrant(c_ratio, c_mom)
            c_prev_quad = (
                classify_quadrant(
                    round(float(cr_valid["rsRatio"].iloc[-2]), 2),
                    round(float(cr_valid["rsMomentum"].iloc[-2]), 2),
                )
                if len(cr_valid) >= 2
                else c_quad
            )
            r1 = _pct_return(c_ser, conf_pos_raw, lb[0])
            r3 = _pct_return(c_ser, conf_pos_raw, lb[1])
            r6 = _pct_return(c_ser, conf_pos_raw, lb[2])
            r12 = _pct_return(c_ser, conf_pos_raw, lb[3])
            n3 = _pct_return(b_ser, conf_pos_raw, lb[1])
            contrib_1p = (
                round(float(contrib_df.loc[latest_conf_ts, cid]) * 100.0, 2)
                if (latest_conf_ts in contrib_df.index and cid in contrib_df.columns)
                else (round(r1 * c["weight"], 2) if r1 is not None else None)
            )
            constituent_rows.append({
                "id": cid,
                "name": c["name"],
                "weightPct": round(c["weight"] * 100.0, 1),
                "rsRatio": c_ratio,
                "rsMomentum": c_mom,
                "quadrant": c_quad,
                "prevQuadrant": c_prev_quad,
                "ret1pPct": r1,
                "ret3pPct": r3,
                "ret6pPct": r6,
                "ret12pPct": r12,
                "relVsBenchmark3pPct": round(r3 - n3, 2) if (r3 is not None and n3 is not None) else None,
                "contributionToComposite1pPct": contrib_1p,
            })

        plotted_instruments.append({
            "id": bid,
            "name": b["name"],
            "shortCode": b["shortCode"],
            "color": b["color"],
            "role": b["role"],
            "purpose": b["purpose"],
            "series": pts,
            "constituents": constituent_rows,
        })

    benchmark_pts: list[dict[str, Any]] = []
    for row in timeline:
        bp: dict[str, Any] = {
            "date": row["date"],
            "isoDate": row["isoDate"],
            "rsRatio": 100.0,
            "rsMomentum": 100.0,
            "price": row["nifty50TriPrice"],
        }
        if row["isPartial"]:
            bp["isPartial"] = True
        benchmark_pts.append(bp)

    confirmations = _compute_confirmations(
        daily_df,
        period_raw,
        period_raw.index.get_loc(latest_conf_ts),
        cur_conf["regime"],
    )

    out_payload: dict[str, Any] = {
        "timeframe": timeframe,
        "lookbackLabels": ["1M", "3M", "6M", "12M"] if timeframe == "monthly" else ["1W", "4W", "13W", "26W"],
        "benchmark": {
            "id": "NIFTY_50_TRI",
            "name": "Nifty 50 TRI",
            "basis": "Total Return Index",
            "series": benchmark_pts,
        },
        "latestDailyDataDate": format_sharpely_date(latest_ref_date),
        "commonHistoryStart": format_sharpely_date(common_start_ts),
        "confirmedRrgStart": confirmed_timeline[0]["date"],
        "isShortWindow": is_short_any,
        "coverageNotes": list(dict.fromkeys(coverage_notes)),
        "summary": {
            "confirmedDate": cur_conf["date"],
            "confirmedIsoDate": cur_conf["isoDate"],
            "regime": cur_conf["regime"],
            "totalScore": cur_conf["totalScore"],
            "previousDate": prev_conf["date"],
            "previousRegime": prev_conf["regime"],
            "previousScore": prev_conf["totalScore"],
            "scoreDelta": cur_conf["totalScore"] - prev_conf["totalScore"],
            "consecutivePeriods": streak,
            "lastRegimeChangeDate": last_change_date,
            "interpretation": cur_conf["interpretation"],
            "explanation": cur_conf["explanation"],
            "provisional": provisional_point,
        },
        "instruments": plotted_instruments,
        "timeline": timeline,
        "confirmations": confirmations,
    }

    # Include full validation & backtest exclusively on monthly timeframe (strategic default)
    if timeframe == "monthly" and include_backtest:
        all_df = aligned_df
        pos_map = {str(pd.Timestamp(ts).date()): i for i, ts in enumerate(all_df.index)}
        # Ensure all equity & gold cols exist in period_backtest_df
        bt_df = pd.DataFrame({
            "NIFTY_50_TRI": period_raw["NIFTY_50_TRI"],
            "NIFTY_MIDCAP_150_TRI": period_raw["NIFTY_MIDCAP_150_TRI"],
            "NIFTY_SMALLCAP_250_TRI": period_raw["NIFTY_SMALLCAP_250_TRI"],
            "GOLD_BEES_TR": period_raw["GOLD_BEES_TR"],
        }).loc[all_df.index]
        in_sample = [r for r in confirmed_timeline if r["isoDate"] <= "2019-12-31"]
        out_sample = [r for r in confirmed_timeline if r["isoDate"] >= "2020-01-01"]

        # Manufacturing vs Capital Goods overlap sensitivity test (setting Mfg=0%, rescaling remaining 5 Cyclicals to 100%)
        dedup_baskets = []
        for b in active_baskets:
            if b["id"] == "CYCLICALS":
                kept = [c for c in b["constituents"] if c["id"] != "NIFTY_INDIA_MANUFACTURING_TRI"]
                kept_sum = sum(float(c["weight"]) for c in kept) or 1.0
                dedup_baskets.append({
                    **b,
                    "constituents": [
                        {**c, "weight": float(c["weight"]) / kept_sum}
                        for c in kept
                    ],
                })
            else:
                dedup_baskets.append(b)
        dedup_monthly = compute_timeframe_payload(
            daily_df,
            timeframe="monthly",
            thresholds=thresholds,
            baskets=dedup_baskets,
            include_backtest=False,
        )
        dedup_by_iso = {r["isoDate"]: r for r in dedup_monthly["timeline"] if not r["isPartial"]}
        common_isos = [r["isoDate"] for r in confirmed_timeline if r["isoDate"] in dedup_by_iso]
        base_by_iso = {r["isoDate"]: r for r in confirmed_timeline}
        same_reg = sum(1 for iso in common_isos if base_by_iso[iso]["regime"] == dedup_by_iso[iso]["regime"])
        same_score = sum(1 for iso in common_isos if base_by_iso[iso]["totalScore"] == dedup_by_iso[iso]["totalScore"])
        score_diffs = [abs(base_by_iso[iso]["totalScore"] - dedup_by_iso[iso]["totalScore"]) for iso in common_isos]
        within_1pt = sum(1 for d in score_diffs if d <= 1)

        overlap_sensitivity = {
            "description": "Comparison of baseline Cyclical basket (20/20/15/15/15/15) vs removing Nifty India Manufacturing (15%) and proportionally rescaling Bank (23.5%), Auto (23.5%), Metal (17.6%), Realty (17.6%), CapGoods (17.6%).",
            "monthsCompared": len(common_isos),
            "regimeAgreementPct": round((same_reg / len(common_isos)) * 100.0, 1) if common_isos else None,
            "exactScoreAgreementPct": round((same_score / len(common_isos)) * 100.0, 1) if common_isos else None,
            "within1PointPct": round((within_1pt / len(common_isos)) * 100.0, 1) if common_isos else None,
            "meanAbsScoreDiff": round(float(np.mean(score_diffs)), 3) if score_diffs else None,
            "latestBaselineRegime": cur_conf["regime"],
            "latestBaselineScore": cur_conf["totalScore"],
            "latestDedupRegime": dedup_monthly["summary"]["regime"],
            "latestDedupScore": dedup_monthly["summary"]["totalScore"],
        }

        out_payload["backtest"] = {
            "fullSample": _evaluate_backtest_window(confirmed_timeline, bt_df, pos_map),
            "inSamplePre2020": _evaluate_backtest_window(in_sample, bt_df, pos_map),
            "outOfSamplePost2020": _evaluate_backtest_window(out_sample, bt_df, pos_map),
            "namedCycles": _evaluate_named_cycles(confirmed_timeline, bt_df, pos_map),
            "overlapSensitivity": overlap_sensitivity,
            "methodologyNotes": [
                "Computed strictly on completed monthly closes using official NSE TRI series + Gold BeES adjusted INR series (AMFI 105085 Mar 2007–Dec 2008 ÷ 100 split factor + Yahoo GOLDBEES.NS Jan 2009+; Silver excluded).",
                "Zero parameter optimization: scoring (+2/+1/-1/-2) and thresholds (+5/+2/-1/-4) are fixed heuristic rules; In-Sample (pre-2020) vs Out-of-Sample (2020+) test generalizability.",
                "2008 GFC is excluded because Gold BeES launched Mar 2007, Nifty Realty began Dec 2006, and 10/30/9 monthly RRG needs 38 monthly closes (first RRG reading Apr 2010; 39th close May 2010 for full transition).",
                "NSE Indices Ltd back-calculated pre-launch history from 01 Apr 2005 for Midcap 150 (launched Apr 2016), Nifty100 Low Vol 30 (launched Jul 2016), Mfg (launched Aug 2021), and CapGoods (launched Jun 2026).",
            ],
        }

    return out_payload


def recalculate_with_custom_config(
    custom_weights: dict[str, dict[str, float]] | None = None,
    thresholds: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Recalculate Risk Regime payload for custom constituent weights / thresholds without overwriting defaults."""
    daily_df = pd.read_csv(TRI_CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
    baskets_cfg: list[dict[str, Any]] = []
    for b in DEFAULT_BASKETS:
        bid = b["id"]
        overrides = (custom_weights or {}).get(bid, {})
        new_cons = []
        for c in b["constituents"]:
            w_val = float(overrides.get(c["id"], c["weight"]))
            new_cons.append({**c, "weight": w_val})
        baskets_cfg.append({**b, "constituents": new_cons})

    monthly = compute_timeframe_payload(
        daily_df,
        timeframe="monthly",
        thresholds=thresholds,
        baskets=baskets_cfg,
        include_backtest=True,
    )
    weekly = compute_timeframe_payload(
        daily_df,
        timeframe="weekly",
        thresholds=thresholds,
        baskets=baskets_cfg,
        include_backtest=False,
    )
    return {
        "moduleName": "Indian Market Risk Regime",
        "benchmark": "Nifty 50 TRI",
        "silverExcludedNote": "Silver ETF is excluded from this module and score per user specification.",
        "methodology": "Independent RRG-style approximation (10/30 SMA RS-Ratio, 9 SMA RS-Momentum vs Nifty 50 TRI). Custom configuration applied (defaults untouched).",
        "asOfDate": monthly["latestDailyDataDate"],
        "warnings": [],
        "defaultBaskets": baskets_cfg,
        "defaultThresholds": {**DEFAULT_THRESHOLDS, **(thresholds or {})},
        "monthly": monthly,
        "weekly": weekly,
    }


def generate_risk_regime_payload(refresh_cache: bool = False) -> dict[str, Any]:
    warnings: list[str] = []
    if refresh_cache or not TRI_CACHE_PATH.exists():
        daily_df, warnings = refresh_risk_regime_tri_cache(force_full=False)
    else:
        daily_df = pd.read_csv(TRI_CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()

    monthly = compute_timeframe_payload(daily_df, timeframe="monthly")
    weekly = compute_timeframe_payload(daily_df, timeframe="weekly")

    payload = {
        "moduleName": "Indian Market Risk Regime",
        "benchmark": "Nifty 50 TRI",
        "silverExcludedNote": "Silver ETF is excluded from this module and score per user specification.",
        "methodology": "Independent RRG-style approximation (10/30 SMA RS-Ratio, 9 SMA RS-Momentum vs Nifty 50 TRI). Monthly-rebalanced composite indices seeded at 100.0 from decimal total returns.",
        "asOfDate": monthly["latestDailyDataDate"],
        "warnings": warnings,
        "defaultBaskets": DEFAULT_BASKETS,
        "defaultThresholds": DEFAULT_THRESHOLDS,
        "monthly": monthly,
        "weekly": weekly,
    }
    OUT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON_PATH.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload


if __name__ == "__main__":
    p = generate_risk_regime_payload(refresh_cache="--refresh" in sys.argv)
    m = p["monthly"]
    w = p["weekly"]
    print(
        f"Generated riskRegimeData.json: Monthly confirmed={m['summary']['confirmedDate']} "
        f"({m['summary']['regime']}, {m['summary']['totalScore']:+d}/8, streak={m['summary']['consecutivePeriods']}m, "
        f"history={len(m['timeline'])}m from {m['confirmedRrgStart']}); "
        f"Weekly confirmed={w['summary']['confirmedDate']} ({w['summary']['regime']}, {w['summary']['totalScore']:+d}/8)"
    )
