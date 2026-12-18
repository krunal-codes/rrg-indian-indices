#!/usr/bin/env python3
"""Generate Stage 1-4 + Weekly RRG classification for all Nifty 500 constituents."""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
import requests
from stock_trend import build_stock_trend
from sma_screen import above_sma200_status
from stage_transitions import stage2_entry_status
from volume_spikes import enrich_volume_signals, volume_signal
from market_cap import enrich_market_caps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from rrg_math import classify_quadrant, compute_rrg_style_series  # noqa: E402

EXPANDED_ADJ_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nse_expanded_adj_daily.csv.gz"
EXPANDED_CONSTITUENTS_CSV = ROOT / "data" / "nse_expanded_constituents.csv"
STOCKS_500_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
INDIA_INDICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
CONSTITUENTS_CSV = ROOT / "data" / "nifty500_constituents.csv"
OUT_JSON = ROOT / "src" / "data" / "stage2Stocks.json"


def _classify_stage(
    close: float,
    sma50: float,
    sma150: float,
    sma200: float,
    slope200: float,
    hi52: float,
    lo52: float,
    prev_stage: str | None = None,
) -> str:
    """Four-MA Stage 2 entry without 52-week range gates; retain pullback hysteresis."""
    if (
        close > sma200
        and close > sma150
        and sma50 > sma150
        and slope200 > 0.0
    ):
        return "Stage 2"
    # Stay in Stage 2 during normal pullbacks as long as primary 200-DMA uptrend structure holds
    if prev_stage == "Stage 2" and close > sma200 and sma50 > sma200 and slope200 > 0.0:
        return "Stage 2"
    if close < sma200 and slope200 < 0.0 and (close < sma50 or sma50 < sma200):
        return "Stage 4"
    if (close < sma50 and close >= sma200 * 0.96) or (close >= sma200 and slope200 <= 0.15 and close < hi52 * 0.92):
        return "Stage 3"
    return "Stage 1"


def build_stage2_payload(refresh_enrichment: bool = True) -> dict:
    stocks_cache = EXPANDED_ADJ_CACHE if EXPANDED_ADJ_CACHE.exists() else STOCKS_500_CACHE
    meta_csv = EXPANDED_CONSTITUENTS_CSV if EXPANDED_CONSTITUENTS_CSV.exists() else CONSTITUENTS_CSV
    if not stocks_cache.exists():
        raise FileNotFoundError(f"Missing {stocks_cache}")
    if not INDIA_INDICES_CACHE.exists():
        raise FileNotFoundError(f"Missing {INDIA_INDICES_CACHE}")
    if not meta_csv.exists():
        raise FileNotFoundError(f"Missing {meta_csv}")

    df_observed = pd.read_csv(stocks_cache, parse_dates=["Date"], index_col="Date").sort_index()
    # Classify only actual observations; missing quotes must not advance source dates.
    df_stocks = df_observed
    market_dates=df_observed.dropna(how="all").index
    df_idx = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
    bench_daily = pd.to_numeric(df_idx["NIFTY_50"], errors="coerce").dropna()
    bench_weekly = bench_daily.resample("W-FRI").last().dropna()

    from stock_hub import load_nse_classification_map
    nse_map = load_nse_classification_map()
    meta_df = pd.read_csv(meta_csv)
    meta_map: dict[str, dict[str, str]] = {}
    for _, r in meta_df.iterrows():
        sym = str(r.get("Symbol", "")).strip()
        if not sym:
            continue
        nse = nse_map.get(sym)
        meta_map[sym] = {
            "name": (nse["name"] if nse else str(r.get("Company Name", sym)).strip()),
            "sector": (nse["sector"] if nse else str(r.get("Industry", "Other")).strip()),
            "industry": (nse["industry"] if nse else str(r.get("Industry", "Other")).strip()),
            "subIndustry": (nse["subIndustry"] if nse else str(r.get("SubIndustry", "") or r.get("BasicIndustry", "") or r.get("Industry", "Other")).strip()),
        }

    stocks_out: list[dict] = []
    stage_counts = {"Stage 1": 0, "Stage 2": 0, "Stage 3": 0, "Stage 4": 0}
    latest_date = ""

    for sym in df_stocks.columns:
        s = pd.to_numeric(df_stocks[sym], errors="coerce").dropna()
        if len(s) < 252:
            continue
        sma50 = s.rolling(50).mean()
        sma150 = s.rolling(150).mean()
        sma200 = s.rolling(200).mean()
        slope200 = (sma200 / sma200.shift(20) - 1.0) * 100.0
        hi52 = s.rolling(252, min_periods=200).max()
        lo52 = s.rolling(252, min_periods=200).min()

        valid_idx = s.index[sma200.notna() & slope200.notna() & hi52.notna() & lo52.notna()]
        if len(valid_idx) == 0:
            continue

        # Classify trailing window up to 252 days to compute consecutive days in Stage 2
        tail_idx = valid_idx[-252:]
        stages_tail: list[str] = []
        prev_st: str | None = None
        for dt in tail_idx:
            st = _classify_stage(
                float(s.loc[dt]),
                float(sma50.loc[dt]),
                float(sma150.loc[dt]),
                float(sma200.loc[dt]),
                float(slope200.loc[dt]),
                float(hi52.loc[dt]),
                float(lo52.loc[dt]),
                prev_stage=prev_st,
            )
            stages_tail.append(st)
            prev_st = st

        cur_stage = stages_tail[-1]
        stage_counts[cur_stage] = stage_counts.get(cur_stage, 0) + 1
        days_in_s2 = 0
        if cur_stage == "Stage 2":
            for st in reversed(stages_tail):
                if st == "Stage 2":
                    days_in_s2 += 1
                else:
                    break

        last_dt = tail_idx[-1]
        dt_str = str(pd.Timestamp(last_dt).date())
        if dt_str > latest_date:
            latest_date = dt_str

        c_now = float(s.iloc[-1])
        c_prev = float(s.iloc[-2]) if len(s) >= 2 else c_now
        c_1m = float(s.iloc[-22]) if len(s) >= 22 else c_now
        s200_now = float(sma200.iloc[-1])
        hi_now = float(hi52.iloc[-1])
        dist200_now = round((c_now / s200_now - 1.0) * 100.0, 2) if s200_now > 0 else 0.0
        ret1m_now = round((c_now / c_1m - 1.0) * 100.0, 2) if c_1m > 0 else 0.0
        dd52_now = round((c_now / hi_now - 1.0) * 100.0, 2) if hi_now > 0 else 0.0
        slope200_20_now = round(float(slope200.iloc[-1]), 2)

        # 200-DMA Respect & Trend Smoothness over last 120 trading days (~6M)
        win_120 = min(120, len(valid_idx))
        idx_120 = valid_idx[-win_120:]
        above_flag = (s.loc[idx_120] > sma200.loc[idx_120]).astype(int).values
        crosses_200 = int((above_flag[1:] != above_flag[:-1]).sum()) if len(above_flag) >= 2 else 0
        s200_60_val = float(sma200.iloc[-61]) if len(sma200) >= 61 and pd.notna(sma200.iloc[-61]) else s200_now
        slope200_60 = round((s200_now / s200_60_val - 1.0) * 100.0, 2) if s200_60_val > 0 else 0.0

        y_log = np.log(s.loc[idx_120].values.astype(float))
        x_seq = np.arange(len(y_log), dtype=float)
        if len(y_log) >= 20 and np.std(y_log) > 1e-9:
            corr = float(np.corrcoef(x_seq, y_log)[0, 1])
            smooth_r2 = round(max(0.0, corr * corr), 2) if corr > 0 else 0.0
        else:
            smooth_r2 = 0.0

        is_smooth_trend = (
            cur_stage == "Stage 2"
            and crosses_200 <= 2
            and dist200_now >= 5.0
            and slope200_60 >= 1.5
            and smooth_r2 >= 0.45
        )
        is_base_breakout = (
            cur_stage == "Stage 2"
            and dist200_now >= 10.0
            and slope200_20_now >= 0.8
            and dd52_now >= -8.0
            and ret1m_now >= 12.0
        )
        is_clean_s2 = is_smooth_trend or is_base_breakout
        clean_s2_type = (
            "Smooth Trend"
            if is_smooth_trend
            else "Base Breakout"
            if is_base_breakout
            else None
        )

        # Weekly RRG vs Nifty 50
        s_weekly = s.resample("W-FRI").last().dropna()
        rs_r_s, rs_m_s, _ = compute_rrg_style_series(s_weekly, bench_weekly)
        quad = "Lagging"
        prev_quad = "Lagging"
        rs_ratio = 100.0
        rs_mom = 100.0
        conv_r = 0.0
        if not rs_r_s.empty and not rs_m_s.empty:
            rs_ratio = round(float(rs_r_s.iloc[-1]), 2)
            rs_mom = round(float(rs_m_s.iloc[-1]), 2)
            quad = classify_quadrant(rs_ratio, rs_mom)
            if len(rs_r_s) >= 2 and len(rs_m_s) >= 2:
                prev_quad = classify_quadrant(
                    float(rs_r_s.iloc[-2]),
                    float(rs_m_s.iloc[-2]),
                )
            else:
                prev_quad = quad
            conv_r = round(math.hypot(rs_ratio - 100.0, rs_mom - 100.0), 2)

        clean_sym = str(sym).replace(".NS", "").strip()
        info = meta_map.get(clean_sym, {"name": clean_sym, "sector": "Other", "industry": "Other", "subIndustry": "Other"})
        stocks_out.append({
            "symbol": clean_sym,
            "name": info["name"],
            "sector": info["sector"],
            "industry": info.get("industry", info["sector"]),
            "subIndustry": info["subIndustry"],
            "stage": cur_stage,
            "daysInStage2": days_in_s2,
            **stage2_entry_status(stages_tail, tail_idx, market_dates),
            **above_sma200_status(df_observed[sym]),
            "price": round(c_now, 2),
            "trend1y": build_stock_trend(s, years=5),
            "change1dPct": round((c_now / c_prev - 1.0) * 100.0, 2) if c_prev > 0 else 0.0,
            "ret1mPct": round((c_now / c_1m - 1.0) * 100.0, 2) if c_1m > 0 else 0.0,
            "dist200Pct": dist200_now,
            "slope200Pct": round(float(slope200.iloc[-1]), 2),
            "slope200_60dPct": slope200_60,
            "crosses200_120d": crosses_200,
            "smoothnessR2": smooth_r2,
            "isCleanStage2": is_clean_s2,
            "cleanStage2Type": clean_s2_type,
            "dd52Pct": dd52_now,
            "rrgQuadrant": quad,
            "prevRrgQuadrant": prev_quad,
            "isCurlUp": prev_quad == "Lagging" and quad == "Improving",
            "rsRatio": rs_ratio,
            "rsMomentum": rs_mom,
            "convictionRadius": conv_r,
        })

    enrich_volume_signals(stocks_out, df_observed, df_observed.index, latest_date, refresh=refresh_enrichment)
    enrich_market_caps(stocks_out, refresh=refresh_enrichment)
    stocks_out.sort(key=lambda x: (0 if x["stage"] == "Stage 2" else 1, x["daysInStage2"] if x["stage"] == "Stage 2" else 9999, -x["rsMomentum"]))
    return {
        "asOfDate": latest_date,
        "universe": "Nifty 500",
        "benchmark": "NIFTY_50",
        "totalStocks": len(stocks_out),
        "stageCounts": stage_counts,
        "stocks": stocks_out,
    }


def extract_symbols_from_screener_url(url: str, max_pages: int = 20) -> list[str]:
    """Fetch all pages of a public Screener.in screen URL and extract NSE/BSE company symbols."""
    from bs4 import BeautifulSoup

    clean_url = (url or "").strip()
    if clean_url.startswith("https://screener.in/"):
        clean_url = "https://www.screener.in/" + clean_url[len("https://screener.in/"):]
    if not clean_url.startswith("https://www.screener.in/"):
        raise ValueError("URL must start with https://www.screener.in/ or https://screener.in/")
    base_url = clean_url.split("?")[0]
    hdrs = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    syms: list[str] = []
    seen: set[str] = set()
    for page in range(1, max_pages + 1):
        page_url = f"{base_url}?page={page}"
        r = requests.get(page_url, headers=hdrs, timeout=15)
        if r.status_code != 200:
            if page == 1:
                raise RuntimeError(f"Screener.in returned HTTP {r.status_code} (make sure the screen is public)")
            break
        soup = BeautifulSoup(r.text, "html.parser")
        new_on_page = 0
        for a in soup.select("table.data-table a[href*='/company/']"):
            href = str(a.get("href") or "")
            m = re.search(r"/company/([^/]+)/", href)
            if m:
                sym = m.group(1).strip().upper()
                if sym and sym not in seen:
                    seen.add(sym)
                    syms.append(sym)
                    new_on_page += 1
        if new_on_page == 0:
            break
        has_next = any("next" in (a.get_text(strip=True).lower()) for a in soup.select(".pagination a, a[href*='page=']"))
        if not has_next:
            break
    return syms


def _analyze_stock_series(
    clean_sym: str,
    s_adj: pd.Series,
    bench_weekly: pd.Series,
    info: dict[str, str],
    s_unadj: pd.Series | None = None,
    s_volume: pd.Series | None = None,
    market_dates=None,
) -> dict | None:
    """Compute Weinstein Stage 1-4, 200-DMA Respect, and Weekly RRG for one stock."""
    s = pd.to_numeric(s_adj, errors="coerce").dropna()
    if len(s) < 252:
        return None
    sma50 = s.rolling(50).mean()
    sma150 = s.rolling(150).mean()
    sma200 = s.rolling(200).mean()
    slope200 = (sma200 / sma200.shift(20) - 1.0) * 100.0
    hi52 = s.rolling(252, min_periods=200).max()
    lo52 = s.rolling(252, min_periods=200).min()

    valid_idx = s.index[sma200.notna() & slope200.notna() & hi52.notna() & lo52.notna()]
    if len(valid_idx) == 0:
        return None

    tail_idx = valid_idx[-252:]
    stages_tail: list[str] = []
    prev_st: str | None = None
    for dt in tail_idx:
        st = _classify_stage(
            float(s.loc[dt]),
            float(sma50.loc[dt]),
            float(sma150.loc[dt]),
            float(sma200.loc[dt]),
            float(slope200.loc[dt]),
            float(hi52.loc[dt]),
            float(lo52.loc[dt]),
            prev_stage=prev_st,
        )
        stages_tail.append(st)
        prev_st = st

    cur_stage = stages_tail[-1]
    days_in_s2 = 0
    if cur_stage == "Stage 2":
        for st in reversed(stages_tail):
            if st == "Stage 2":
                days_in_s2 += 1
            else:
                break

    c_now = float(s.iloc[-1])
    c_prev = float(s.iloc[-2]) if len(s) >= 2 else c_now
    c_1m = float(s.iloc[-22]) if len(s) >= 22 else c_now
    s200_now = float(sma200.iloc[-1])
    hi_now = float(hi52.iloc[-1])
    dist200_now = round((c_now / s200_now - 1.0) * 100.0, 2) if s200_now > 0 else 0.0
    ret1m_now = round((c_now / c_1m - 1.0) * 100.0, 2) if c_1m > 0 else 0.0
    dd52_now = round((c_now / hi_now - 1.0) * 100.0, 2) if hi_now > 0 else 0.0
    slope200_20_now = round(float(slope200.iloc[-1]), 2)

    win_120 = min(120, len(valid_idx))
    idx_120 = valid_idx[-win_120:]
    above_flag = (s.loc[idx_120] > sma200.loc[idx_120]).astype(int).values
    crosses_200 = int((above_flag[1:] != above_flag[:-1]).sum()) if len(above_flag) >= 2 else 0
    s200_60_val = float(sma200.iloc[-61]) if len(sma200) >= 61 and pd.notna(sma200.iloc[-61]) else s200_now
    slope200_60 = round((s200_now / s200_60_val - 1.0) * 100.0, 2) if s200_60_val > 0 else 0.0

    y_log = np.log(s.loc[idx_120].values.astype(float))
    x_seq = np.arange(len(y_log), dtype=float)
    if len(y_log) >= 20 and np.std(y_log) > 1e-9:
        corr = float(np.corrcoef(x_seq, y_log)[0, 1])
        smooth_r2 = round(max(0.0, corr * corr), 2) if corr > 0 else 0.0
    else:
        smooth_r2 = 0.0

    is_smooth_trend = (
        cur_stage == "Stage 2"
        and crosses_200 <= 2
        and dist200_now >= 5.0
        and slope200_60 >= 1.5
        and smooth_r2 >= 0.45
    )
    is_base_breakout = (
        cur_stage == "Stage 2"
        and dist200_now >= 10.0
        and slope200_20_now >= 0.8
        and dd52_now >= -8.0
        and ret1m_now >= 12.0
    )
    is_clean_s2 = is_smooth_trend or is_base_breakout
    clean_s2_type = (
        "Smooth Trend"
        if is_smooth_trend
        else "Base Breakout"
        if is_base_breakout
        else None
    )

    s_weekly = s.resample("W-FRI").last().dropna()
    rs_r_s, rs_m_s, _ = compute_rrg_style_series(s_weekly, bench_weekly)
    quad = "Lagging"
    prev_quad = "Lagging"
    rs_ratio = 100.0
    rs_mom = 100.0
    conv_r = 0.0
    if not rs_r_s.empty and not rs_m_s.empty:
        rs_ratio = round(float(rs_r_s.iloc[-1]), 2)
        rs_mom = round(float(rs_m_s.iloc[-1]), 2)
        quad = classify_quadrant(rs_ratio, rs_mom)
        if len(rs_r_s) >= 2 and len(rs_m_s) >= 2:
            prev_quad = classify_quadrant(float(rs_r_s.iloc[-2]), float(rs_m_s.iloc[-2]))
        else:
            prev_quad = quad
        conv_r = round(math.hypot(rs_ratio - 100.0, rs_mom - 100.0), 2)

    display_price = round(float(s_unadj.dropna().iloc[-1]), 2) if s_unadj is not None and not s_unadj.dropna().empty else round(c_now, 2)

    return {
        "symbol": clean_sym,
        "name": info["name"],
        "sector": info["sector"],
        "subIndustry": info["subIndustry"],
        "stage": cur_stage,
        "daysInStage2": days_in_s2,
        **stage2_entry_status(stages_tail, tail_idx, market_dates),
        **above_sma200_status(s),
        "price": display_price,
        "trend1y": build_stock_trend(s_unadj if s_unadj is not None and not s_unadj.dropna().empty else s, basis="unadjusted" if s_unadj is not None and not s_unadj.dropna().empty else "adjusted", years=5),
        "change1dPct": round((c_now / c_prev - 1.0) * 100.0, 2) if c_prev > 0 else 0.0,
        "ret1mPct": ret1m_now,
        "dist200Pct": dist200_now,
        "slope200Pct": slope200_20_now,
        "slope200_60dPct": slope200_60,
        "crosses200_120d": crosses_200,
        "smoothnessR2": smooth_r2,
        "isCleanStage2": is_clean_s2,
        "cleanStage2Type": clean_s2_type,
        "dd52Pct": dd52_now,
        "rrgQuadrant": quad,
        "prevRrgQuadrant": prev_quad,
        "isCurlUp": prev_quad == "Lagging" and quad == "Improving",
        "rsRatio": rs_ratio,
        "rsMomentum": rs_mom,
        "convictionRadius": conv_r,
        "asOfDate": str(pd.Timestamp(tail_idx[-1]).date()),
        "volumeSignal": volume_signal(s_volume if s_volume is not None else pd.Series(dtype=float), s, s_volume.index if s_volume is not None else s.index, str(s.index[-1].date())),
    }


def analyze_custom_symbols(symbols: list[str] | None = None, screener_url: str | None = None) -> dict:
    """Live Stage 1-4 + 200-DMA Respect + Weekly RRG check for any list of NSE symbols or Screener.in URL."""
    raw_syms: list[str] = list(symbols or [])
    if screener_url and screener_url.strip():
        raw_syms.extend(extract_symbols_from_screener_url(screener_url))

    clean_syms: list[str] = []
    seen: set[str] = set()
    for s in raw_syms:
        sym = re.sub(r"[^A-Z0-9&_-]", "", str(s).strip().upper().replace(".NS", ""))
        if sym and sym not in seen:
            seen.add(sym)
            clean_syms.append(sym)
    clean_syms = clean_syms[:500]
    if not clean_syms:
        raise ValueError("Provide at least one NSE symbol or a valid public Screener.in screen URL.")

    # Fast path: serve any symbols already in local stage2Stocks.json without hitting yfinance
    cached_by_sym: dict[str, dict] = {}
    if OUT_JSON.exists():
        try:
            cached_payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
            for row in cached_payload.get("stocks", []):
                cached_by_sym[str(row.get("symbol", "")).upper()] = row
        except Exception:
            pass

    results: list[dict] = []
    to_fetch: list[str] = []
    for sym in clean_syms:
        if sym in cached_by_sym:
            results.append(cached_by_sym[sym])
        else:
            to_fetch.append(sym)

    missing: list[str] = []
    stage_counts = {"Stage 1": 0, "Stage 2": 0, "Stage 3": 0, "Stage 4": 0}
    latest_date = str(cached_payload.get("asOfDate", "")) if OUT_JSON.exists() else ""

    if to_fetch:
        import yfinance as yf

        df_idx = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
        bench_daily = pd.to_numeric(df_idx["NIFTY_50"], errors="coerce").dropna()
        bench_weekly = bench_daily.resample("W-FRI").last().dropna()

        meta_map: dict[str, dict[str, str]] = {}
        if CONSTITUENTS_CSV.exists():
            meta_df = pd.read_csv(CONSTITUENTS_CSV)
            for _, r in meta_df.iterrows():
                sym = str(r.get("Symbol", "")).strip().upper()
                if sym:
                    meta_map[sym] = {
                        "name": str(r.get("Company Name", sym)).strip(),
                        "sector": str(r.get("Industry", "Custom")).strip(),
                        "subIndustry": str(r.get("SubIndustry", "") or r.get("BasicIndustry", "") or "Custom").strip(),
                    }

        for i in range(0, len(to_fetch), 100):
            batch_syms = to_fetch[i : i + 100]
            ticker_map = {sym: (f"{sym}.BO" if sym.isdigit() else f"{sym}.NS") for sym in batch_syms}
            tickers = list(ticker_map.values())
            from custom_prices import load_custom_prices
            observed=load_custom_prices(tickers)
            adj_df=observed['Adj Close']
            close_df=observed['Close']
            volume_df=observed['Volume']

            for sym in batch_syms:
                t = ticker_map[sym]
                if t not in adj_df.columns:
                    missing.append(sym)
                    continue
                info = meta_map.get(sym, {"name": sym, "sector": "Custom / Screener.in", "subIndustry": "Custom"})
                row = _analyze_stock_series(sym, adj_df[t], bench_weekly, info, s_unadj=close_df[t] if t in close_df.columns else None, s_volume=volume_df[t] if t in volume_df.columns else None, market_dates=bench_daily.index)
                if not row:
                    missing.append(sym)
                    continue
                if row["asOfDate"] > latest_date:
                    latest_date = row["asOfDate"]
                results.append(row)

    enrich_market_caps(results)
    for r in results:
        stage_counts[r["stage"]] = stage_counts.get(r["stage"], 0) + 1

    results.sort(key=lambda x: (0 if x["isCleanStage2"] else 1 if x["stage"] == "Stage 2" else 2, x["daysInStage2"] if x["stage"] == "Stage 2" else 9999, -x["rsMomentum"]))
    return {
        "asOfDate": latest_date,
        "requested": len(clean_syms),
        "totalStocks": len(results),
        "missingSymbols": missing,
        "stageCounts": stage_counts,
        "stocks": results,
    }


def main(cached_only=False) -> None:
    payload = build_stage2_payload(refresh_enrichment=not cached_only)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    temporary=OUT_JSON.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    temporary.replace(OUT_JSON)
    print(f"Wrote {OUT_JSON} ({payload['totalStocks']} stocks, counts={payload['stageCounts']}, asOf={payload['asOfDate']})")


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--cached-only",action="store_true")
    main(cached_only=parser.parse_args().cached_only)
