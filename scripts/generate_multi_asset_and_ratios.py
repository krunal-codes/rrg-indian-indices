#!/usr/bin/env python3
"""Generate Phase 3 Multi-Asset RRG (Global USD & Indian INR) and Phase 4 Cross-Asset Ratios."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
CACHE_DIR = ROOT / "rrg-indian-indices" / "data" / "processed"
INDIA_INDICES_CACHE = CACHE_DIR / "official_daily_prices.csv.gz"
WORLD_CACHE = ROOT / "world-rrg" / "data" / "processed" / "world_daily_prices.csv.gz"
INDIA_MA_CACHE = CACHE_DIR / "india_multi_asset_daily.csv.gz"

OUT_MULTI_ASSET = ROOT / "src" / "data" / "multiAssetBootstrap.json"
OUT_RATIOS = ROOT / "src" / "data" / "crossAssetRatios.json"

sys.path.insert(0, str(SCRIPTS))
from generate_rrg_data import PALETTE, format_sharpely_date, resample_for_timeframe  # noqa: E402
from registry import WORLD_SPECS, fetch_yfinance_incremental  # noqa: E402
from rrg_math import compute_rrg_style_series, convert_to_usd, distinct_pct_1d  # noqa: E402

AMFI_SCHEMES = {
    "AMFI_LIQUID_143269": (143269, "Parag Parikh Liquid Fund (Direct Growth)", "LIQUID MF", "Cash & Liquid"),
    "AMFI_CORP_118987": (118987, "HDFC Corporate Bond Fund (Direct Growth)", "CORP BOND", "Indian Bonds"),
}

INDIA_MA_YF_TICKERS = ["SILVERBEES.NS", "LTGILTBEES.NS", "MOGSEC.NS", "EBBETF0430.NS"]
EXTRA_RATIO_YF_TICKERS = ["XLY", "XLP"]


def _fetch_amfi_nav(scheme_code: int, col_name: str) -> pd.Series:
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    rows = resp.json().get("data", [])
    records = {}
    for row in rows:
        dt = pd.to_datetime(row["date"], format="%d-%m-%Y", errors="coerce")
        if pd.notna(dt):
            records[dt.normalize()] = float(row["nav"])
    s = pd.Series(records, name=col_name, dtype=float).sort_index()
    return s.loc[s.index >= pd.Timestamp("2019-01-01")]


def refresh_india_multi_asset() -> pd.DataFrame:
    yf_df, _ = fetch_yfinance_incremental(
        INDIA_MA_YF_TICKERS,
        INDIA_MA_CACHE,
        start_date="2019-01-01",
        cache_dir=ROOT / "rrg-indian-indices" / ".yf-cache",
    )
    amfi_cols: dict[str, pd.Series] = {}
    for col, (code, _, _, _) in AMFI_SCHEMES.items():
        try:
            amfi_cols[col] = _fetch_amfi_nav(code, col)
        except Exception:
            if INDIA_MA_CACHE.exists():
                prev = pd.read_csv(INDIA_MA_CACHE, parse_dates=["date"], index_col="date")
                if col in prev.columns:
                    amfi_cols[col] = prev[col].dropna()
    combined = yf_df.join(pd.DataFrame(amfi_cols), how="outer").sort_index()
    combined = combined.loc[combined.index.dayofweek < 5].ffill(limit=5)
    combined.columns = [c.replace(".", "_") for c in combined.columns]
    combined.index.name = "date"
    tmp = INDIA_MA_CACHE.with_suffix(".tmp.gz")
    combined.to_csv(tmp, compression="gzip")
    tmp.replace(INDIA_MA_CACHE)
    return combined


def _synthetic_60_40(eq: pd.Series, bond: pd.Series, name: str) -> pd.Series:
    """Monthly-rebalanced 60% equity / 40% bond total-return index rebased to 100."""
    df = pd.concat([eq, bond], axis=1).dropna()
    if df.empty:
        return pd.Series(dtype=float, name=name)
    m_ret = df.resample("ME").last().pct_change().fillna(0.0)
    port_m = 0.60 * m_ret.iloc[:, 0] + 0.40 * m_ret.iloc[:, 1]
    idx_m = 100.0 * (1.0 + port_m).cumprod()
    # Map monthly rebalanced level back onto daily index via ffill + daily drift
    daily_ret = df.pct_change().fillna(0.0)
    port_d = 0.60 * daily_ret.iloc[:, 0] + 0.40 * daily_ret.iloc[:, 1]
    # Rebalance at each month-end: simulate exact daily weights reset monthly
    w_eq, w_bd = 0.60, 0.40
    level = 100.0
    levels = []
    prev_month = None
    for dt, row in daily_ret.iterrows():
        if prev_month is not None and dt.month != prev_month:
            w_eq, w_bd = 0.60, 0.40
        r_eq = float(row.iloc[0])
        r_bd = float(row.iloc[1])
        port_r = w_eq * r_eq + w_bd * r_bd
        level *= 1.0 + port_r
        if 1.0 + port_r > 0:
            w_eq = w_eq * (1.0 + r_eq) / (1.0 + port_r)
            w_bd = w_bd * (1.0 + r_bd) / (1.0 + port_r)
        levels.append(level)
        prev_month = dt.month
    _ = idx_m  # unused, kept for reference clarity
    return pd.Series(levels, index=daily_ret.index, name=name)


def _build_rrg_universe(
    daily: pd.DataFrame,
    specs: list[dict],
    bench_defs: list[tuple[str, str, str, str, str]],
    default_bench_id: str,
) -> dict:
    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)
    resampled = {tf: resample_for_timeframe(daily, tf) for tf in ("weekly", "monthly")}

    def pct_1d(col: str) -> float:
        return distinct_pct_1d(daily[col])

    def bench_series(col: str) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for tf in ("weekly", "monthly"):
            s = resampled[tf][col].dropna()
            if len(s) > 100:
                s = s.iloc[-100:]
            pts = []
            for idx, val in s.items():
                ts = pd.Timestamp(idx)
                pt: dict = {"date": format_sharpely_date(ts), "price": round(float(val), 2)}
                if ts.normalize() > latest_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            out[tf] = pts
        return out

    benchmarks = [
        {
            "id": b_id,
            "name": b_name,
            "yfTicker": col,
            "flag": flag,
            "currency": cur,
            "returnBasis": basis,
            "provider": "Composite / Multi-Provider",
            "price": round(float(daily[col].dropna().iloc[-1]), 2),
            "changePct": pct_1d(col),
            "series": bench_series(col),
        }
        for (b_id, b_name, col, flag, cur, basis) in bench_defs
        if col in daily.columns and not daily[col].dropna().empty
    ]

    instruments = []
    for idx, sp in enumerate(specs):
        col = sp["col"]
        if col not in daily.columns or daily[col].dropna().empty:
            continue
        per_bench: dict[str, dict[str, list[dict]]] = {}
        is_short_any = False
        for b_id, _, b_col, _, _, _ in bench_defs:
            if b_col not in daily.columns:
                continue
            per_bench[b_id] = {}
            for tf in ("weekly", "monthly"):
                df_tf = resampled[tf]
                if col == b_col:
                    s = df_tf[col].dropna()
                    if len(s) > 38:
                        s = s.iloc[38:]
                    if len(s) > 100:
                        s = s.iloc[-100:]
                    pts = []
                    for dt_idx, val in s.items():
                        ts = pd.Timestamp(dt_idx)
                        pt = {"date": format_sharpely_date(ts), "rsRatio": 100.0, "rsMomentum": 100.0, "price": round(float(val), 2)}
                        if ts.normalize() > latest_date.normalize():
                            pt["isPartial"] = True
                        pts.append(pt)
                    per_bench[b_id][tf] = pts
                    continue

                r_s, m_s, is_short = compute_rrg_style_series(df_tf[col], df_tf[b_col])
                is_short_any = is_short_any or is_short
                df_pts = pd.DataFrame({"rsRatio": r_s, "rsMomentum": m_s, "price": df_tf[col]}).dropna()
                if len(df_pts) > 100:
                    df_pts = df_pts.iloc[-100:]
                pts = []
                for dt_idx, row in df_pts.iterrows():
                    ts = pd.Timestamp(dt_idx)
                    pt = {
                        "date": format_sharpely_date(ts),
                        "rsRatio": round(float(row.rsRatio), 2),
                        "rsMomentum": round(float(row.rsMomentum), 2),
                        "price": round(float(row.price), 2),
                    }
                    if ts.normalize() > latest_date.normalize():
                        pt["isPartial"] = True
                    pts.append(pt)
                per_bench[b_id][tf] = pts

        default_s = per_bench.get(default_bench_id)
        if not default_s or not default_s["weekly"] or not default_s["monthly"]:
            continue

        instruments.append({
            "id": sp["id"],
            "shortCode": sp["shortCode"],
            "name": sp["name"],
            "yfTicker": col,
            "assetType": sp["assetType"],
            "watchlist": sp["category"],
            "categories": [sp["category"]],
            "flag": sp["flag"],
            "currency": sp["currency"],
            "returnBasis": sp["returnBasis"],
            "provider": sp["provider"],
            "dataStatus": "short_window" if is_short_any else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": pct_1d(col),
            "series": default_s,
            "seriesByBenchmark": per_bench,
        })

    return {
        "source": "yfinance",
        "asOfDate": as_of_date,
        "benchmarks": benchmarks,
        "instruments": instruments,
    }


def _compute_ratio_entry(
    ratio_id: str,
    title: str,
    purpose: str,
    interpretation: str,
    currency: str,
    source_label: str,
    num_series: pd.Series,
    den_series: pd.Series,
) -> dict | None:
    df = pd.concat([num_series, den_series], axis=1).dropna()
    if len(df) < 30:
        return None
    ratio = (df.iloc[:, 0] / df.iloc[:, 1]).replace([np.inf, -np.inf], np.nan).dropna()
    if len(ratio) < 30:
        return None

    weekly = ratio.resample("W-FRI").last().dropna()
    sma10 = weekly.rolling(10).mean()
    sma40 = weekly.rolling(40).mean()

    curr = float(ratio.iloc[-1])
    last_dt = pd.Timestamp(ratio.index[-1])

    def horizon_chg(days: int) -> float | None:
        target = last_dt - pd.DateOffset(days=days)
        prior = ratio.loc[ratio.index <= target]
        if prior.empty or float(prior.iloc[-1]) == 0:
            return None
        return round((curr / float(prior.iloc[-1]) - 1.0) * 100.0, 2)

    pct_rank = round(float((ratio <= curr).mean() * 100.0), 1)
    s10_val = float(sma10.iloc[-1]) if pd.notna(sma10.iloc[-1]) else curr
    s40_val = float(sma40.iloc[-1]) if pd.notna(sma40.iloc[-1]) else curr
    if curr > s10_val and s10_val > s40_val:
        trend = "Uptrend"
    elif curr < s10_val and s10_val < s40_val:
        trend = "Downtrend"
    else:
        trend = "Neutral / Inflecting"

    tail_w = weekly.iloc[-156:]
    series_pts = [
        {
            "date": format_sharpely_date(pd.Timestamp(dt)),
            "value": round(float(val), 4),
            "sma10": round(float(sma10.loc[dt]), 4) if pd.notna(sma10.loc[dt]) else None,
            "sma40": round(float(sma40.loc[dt]), 4) if pd.notna(sma40.loc[dt]) else None,
        }
        for dt, val in tail_w.items()
    ]

    return {
        "id": ratio_id,
        "title": title,
        "purpose": purpose,
        "interpretation": interpretation,
        "currency": currency,
        "source": source_label,
        "lastUpdated": format_sharpely_date(last_dt),
        "currentValue": round(curr, 4),
        "change1M": horizon_chg(30),
        "change3M": horizon_chg(90),
        "change6M": horizon_chg(180),
        "change12M": horizon_chg(365),
        "percentile": pct_rank,
        "sma10": round(s10_val, 4),
        "sma40": round(s40_val, 4),
        "trend": trend,
        "series": series_pts,
    }


def main() -> None:
    india_daily = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
    world_daily = pd.read_csv(WORLD_CACHE, parse_dates=["date"], index_col="date").sort_index()
    world_daily = world_daily.loc[world_daily.index.dayofweek < 5]
    india_ma_daily = refresh_india_multi_asset()
    extra_df, _ = fetch_yfinance_incremental(
        EXTRA_RATIO_YF_TICKERS,
        ROOT / "world-rrg" / "data" / "processed" / "extra_ratios_daily.csv.gz",
        start_date="2020-01-01",
        cache_dir=ROOT / "world-rrg" / ".yf-cache",
    )

    # Build USD-normalized world frame
    spec_map = {s.ticker: s for s in WORLD_SPECS}
    usd_world_cols = {}
    for t in world_daily.columns:
        sp = spec_map.get(t)
        if not sp:
            continue
        fx_s = world_daily[sp.fx_ticker] if sp.fx_ticker and sp.fx_ticker in world_daily.columns else None
        usd_world_cols[t] = convert_to_usd(world_daily[t], fx_s, sp.fx_quote)
    usd_world = pd.DataFrame(usd_world_cols).sort_index()
    usd_world["SYNTH_60_40"] = _synthetic_60_40(usd_world["ACWI"], usd_world["IEF"], "SYNTH_60_40")

    # Build Indian multi-asset combined frame
    india_combined = india_daily.join(india_ma_daily, how="left").sort_index().ffill(limit=5).copy()
    if "NIFTY_50" in india_combined and "AMFI_CORP_118987" in india_combined:
        india_combined["INDIA_SYNTH_60_40"] = _synthetic_60_40(
            india_combined["NIFTY_50"], india_combined["AMFI_CORP_118987"], "INDIA_SYNTH_60_40"
        )

    global_specs = [
        {"id": "ACWI", "col": "ACWI", "shortCode": "ACWI", "name": "Global Equities (MSCI ACWI)", "assetType": "ETF", "category": "Equities", "flag": "🌐", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "SPY", "col": "^GSPC", "shortCode": "S&P 500", "name": "US Equities (S&P 500)", "assetType": "Index", "category": "Equities", "flag": "🇺🇸", "currency": "USD", "returnBasis": "PR", "provider": "Yahoo Finance"},
        {"id": "EEM", "col": "EEM", "shortCode": "EM EQUITIES", "name": "Emerging Market Equities (EEM)", "assetType": "ETF", "category": "Equities", "flag": "🌏", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "INDIA_USD", "col": "^NSEI", "shortCode": "INDIA USD", "name": "Indian Equities (Nifty 50 USD)", "assetType": "Index", "category": "Equities", "flag": "🇮🇳", "currency": "USD", "returnBasis": "PR", "provider": "Yahoo Finance"},
        {"id": "GLD", "col": "GLD", "shortCode": "GOLD", "name": "Gold (GLD)", "assetType": "ETF", "category": "Precious Metals", "flag": "🥇", "currency": "USD", "returnBasis": "ETF", "provider": "Yahoo Finance"},
        {"id": "SLV", "col": "SLV", "shortCode": "SILVER", "name": "Silver (SLV)", "assetType": "ETF", "category": "Precious Metals", "flag": "🥈", "currency": "USD", "returnBasis": "ETF", "provider": "Yahoo Finance"},
        {"id": "HG_F", "col": "HG=F", "shortCode": "COPPER", "name": "Copper Futures (HG=F)", "assetType": "ETF", "category": "Commodities", "flag": "🟠", "currency": "USD", "returnBasis": "FUT", "provider": "Yahoo Finance"},
        {"id": "BZ_F", "col": "BZ=F", "shortCode": "BRENT", "name": "Brent Crude Oil (BZ=F)", "assetType": "ETF", "category": "Commodities", "flag": "🛢️", "currency": "USD", "returnBasis": "FUT", "provider": "Yahoo Finance"},
        {"id": "IEF", "col": "IEF", "shortCode": "US 10Y UST", "name": "US 7-10Y Treasuries (IEF)", "assetType": "ETF", "category": "Fixed Income", "flag": "🏛️", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "TLT", "col": "TLT", "shortCode": "US 20Y UST", "name": "US 20+Y Treasuries (TLT)", "assetType": "ETF", "category": "Fixed Income", "flag": "📜", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "HYG", "col": "HYG", "shortCode": "HY BONDS", "name": "High-Yield Credit (HYG)", "assetType": "ETF", "category": "Fixed Income", "flag": "📈", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "DX_Y_NYB", "col": "DX-Y.NYB", "shortCode": "DXY", "name": "US Dollar Index (DXY)", "assetType": "Index", "category": "Cash & FX", "flag": "💲", "currency": "USD", "returnBasis": "FX", "provider": "Yahoo Finance"},
        {"id": "SGOV", "col": "SGOV", "shortCode": "US T-BILLS", "name": "US 0-3M Treasury Bills (SGOV)", "assetType": "ETF", "category": "Cash & FX", "flag": "💵", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "VNQI", "col": "VNQI", "shortCode": "GLOBAL REIT", "name": "Global Ex-US Real Estate (VNQI)", "assetType": "ETF", "category": "Alternatives", "flag": "🏙️", "currency": "USD", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "BTC_USD", "col": "BTC-USD", "shortCode": "BITCOIN", "name": "Bitcoin (BTC-USD)", "assetType": "ETF", "category": "Alternatives", "flag": "₿", "currency": "USD", "returnBasis": "PR", "provider": "Yahoo Finance"},
    ]
    global_benches = [
        ("ACWI", "MSCI ACWI (TR)", "ACWI", "🌐", "USD", "TR"),
        ("GSPC", "S&P 500 (PR)", "^GSPC", "🇺🇸", "USD", "PR"),
        ("SYNTH_60_40", "Global 60:40 (60% ACWI / 40% IEF)", "SYNTH_60_40", "⚖️", "USD", "TR"),
        ("SGOV", "US Treasury Bills (SGOV)", "SGOV", "💵", "USD", "TR"),
        ("GLD", "Gold (GLD)", "GLD", "🥇", "USD", "ETF"),
    ]

    india_specs = [
        {"id": "NIFTY_50", "col": "NIFTY_50", "shortCode": "NIFTY 50", "name": "Nifty 50 (Large Cap)", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "NIFTY_NEXT_50", "col": "NIFTY_NEXT_50", "shortCode": "NEXT 50", "name": "Nifty Next 50", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "NIFTY_MIDCAP_150", "col": "NIFTY_MIDCAP_150", "shortCode": "MIDCAP 150", "name": "Nifty Midcap 150", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "NIFTY_SMALLCAP_250", "col": "NIFTY_SMALLCAP_250", "shortCode": "SMALLCAP 250", "name": "Nifty Smallcap 250", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "NIFTY_MICROCAP_250", "col": "NIFTY_MICROCAP_250", "shortCode": "MICROCAP 250", "name": "Nifty Microcap 250", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "NIFTY_500", "col": "NIFTY_500", "shortCode": "NIFTY 500", "name": "Nifty 500 (Broad Market)", "assetType": "Index", "category": "Indian Equities", "flag": "🇮🇳", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
        {"id": "GOLD_BEES", "col": "GOLD_BEES", "shortCode": "GOLD INR", "name": "Indian Gold (Gold BeES)", "assetType": "ETF", "category": "Precious Metals", "flag": "🥇", "currency": "INR", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "SILVERBEES_NS", "col": "SILVERBEES_NS", "shortCode": "SILVER INR", "name": "Indian Silver (Silver BeES)", "assetType": "ETF", "category": "Precious Metals", "flag": "🥈", "currency": "INR", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "LTGILTBEES_NS", "col": "LTGILTBEES_NS", "shortCode": "GILT ETF", "name": "Indian 8-13Y G-Sec (LTGILTBEES)", "assetType": "ETF", "category": "Indian Bonds", "flag": "🏛️", "currency": "INR", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "MOGSEC_NS", "col": "MOGSEC_NS", "shortCode": "5Y G-SEC", "name": "Indian 5Y G-Sec (MOGSEC)", "assetType": "ETF", "category": "Indian Bonds", "flag": "🏛️", "currency": "INR", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "AMFI_CORP_118987", "col": "AMFI_CORP_118987", "shortCode": "CORP BOND", "name": "Indian Corporate Bond (HDFC Direct Growth)", "assetType": "ETF", "category": "Indian Bonds", "flag": "🏦", "currency": "INR", "returnBasis": "TR", "provider": "AMFI"},
        {"id": "EBBETF0430_NS", "col": "EBBETF0430_NS", "shortCode": "BHARAT BOND", "name": "Bharat Bond 2030 PSU/Corp (EBBETF0430)", "assetType": "ETF", "category": "Indian Bonds", "flag": "🏦", "currency": "INR", "returnBasis": "TR", "provider": "Yahoo Finance"},
        {"id": "AMFI_LIQUID_143269", "col": "AMFI_LIQUID_143269", "shortCode": "LIQUID CASH", "name": "Indian Liquid Cash (PPFAS Liquid Direct)", "assetType": "ETF", "category": "Cash & Liquid", "flag": "💵", "currency": "INR", "returnBasis": "TR", "provider": "AMFI"},
        {"id": "NIFTY_REITS_REALTY", "col": "NIFTY_REITS_REALTY", "shortCode": "REITS & REALTY", "name": "Nifty REITs & Realty (Listed)", "assetType": "Index", "category": "Real Estate & Infra", "flag": "🏢", "currency": "INR", "returnBasis": "PR", "provider": "NSE Indices"},
    ]
    india_benches = [
        ("NIFTY_50", "Nifty 50 (PR)", "NIFTY_50", "🇮🇳", "INR", "PR"),
        ("NIFTY_500", "Nifty 500 (PR)", "NIFTY_500", "🇮🇳", "INR", "PR"),
        ("INDIA_SYNTH_60_40", "India 60:40 (Nifty 50 / HDFC Corp Bond)", "INDIA_SYNTH_60_40", "⚖️", "INR", "TR"),
        ("AMFI_LIQUID_143269", "Indian Liquid Cash (PPFAS Liquid)", "AMFI_LIQUID_143269", "💵", "INR", "TR"),
        ("GOLD_BEES", "Indian Gold (Gold BeES)", "GOLD_BEES", "🥇", "INR", "TR"),
    ]

    ma_payload = {
        "global": _build_rrg_universe(usd_world, global_specs, global_benches, "ACWI"),
        "india": _build_rrg_universe(india_combined, india_specs, india_benches, "NIFTY_50"),
    }
    OUT_MULTI_ASSET.write_text(json.dumps(ma_payload, separators=(",", ":")), encoding="utf-8")

    # Build Phase 4 Cross-Asset Ratios
    ratio_specs = [
        ("gold_silver", "Gold / Silver", "Defensive vs. industrial precious-metal sentiment", "Rising favors monetary/defensive gold; falling reflects stronger industrial silver demand.", "USD", "Yahoo Finance (GLD / SLV)", usd_world["GLD"], usd_world["SLV"]),
        ("copper_gold", "Copper / Gold", "Industrial growth expectations vs. safe-haven demand", "Rising suggests global reflation/cyclical growth; falling signals defensive risk aversion.", "USD", "Yahoo Finance (HG=F / GLD)", usd_world["HG=F"], usd_world["GLD"]),
        ("gold_sp500", "Gold / S&P 500", "Defensive store-of-value vs. US large-cap equities", "Rising indicates equity fragility or monetary hedging outperforming US stocks.", "USD", "Yahoo Finance (GLD / ^GSPC)", usd_world["GLD"], usd_world["^GSPC"]),
        ("gold_nifty50", "Gold / Nifty 50 (INR)", "Indian gold vs. domestic large-cap equities", "Rising favors INR gold allocation as a hedge over Nifty 50; falling favors Indian equities.", "INR", "Yahoo Finance & NSE (GOLDBEES / NIFTY 50)", india_combined["GOLD_BEES"], india_combined["NIFTY_50"]),
        ("silver_nifty50", "Silver / Nifty 50 (INR)", "Indian silver vs. domestic large-cap equities", "Tracks Indian silver's combined precious + industrial outperformance vs. Nifty 50.", "INR", "Yahoo Finance & NSE (SILVERBEES / NIFTY 50)", india_combined["SILVERBEES_NS"], india_combined["NIFTY_50"]),
        ("nifty_acwi", "Nifty 50 (USD) / MSCI ACWI", "India's relative global equity performance", "Rising shows Indian equities outperforming global equities in USD terms.", "USD", "Yahoo Finance FX-adjusted (^NSEI_USD / ACWI)", usd_world["^NSEI"], usd_world["ACWI"]),
        ("nifty_eem", "Nifty 50 (USD) / Emerging Markets", "India's relative emerging-market leadership", "Rising indicates India capturing leadership within the EM equity basket.", "USD", "Yahoo Finance FX-adjusted (^NSEI_USD / EEM)", usd_world["^NSEI"], usd_world["EEM"]),
        ("eem_spy", "Emerging Markets / S&P 500", "EM vs. US developed-market rotation", "Rising supports non-US / EM capital rotation; falling reflects US exceptionalism or strong USD.", "USD", "Yahoo Finance (EEM / ^GSPC)", usd_world["EEM"], usd_world["^GSPC"]),
        ("small_large_india", "Small Cap / Large Cap (India)", "Indian domestic risk appetite", "Rising signals strong domestic risk-on breadth in Smallcap 250 vs. Nifty 50.", "INR", "NSE Indices (SMALLCAP 250 / NIFTY 50)", india_combined["NIFTY_SMALLCAP_250"], india_combined["NIFTY_50"]),
        ("mid_large_india", "Mid Cap / Large Cap (India)", "Indian market breadth & mid-cap leadership", "Rising signals broadening participation in Midcap 150 over Nifty 50.", "INR", "NSE Indices (MIDCAP 150 / NIFTY 50)", india_combined["NIFTY_MIDCAP_150"], india_combined["NIFTY_50"]),
        ("hy_treasury", "High-Yield Bonds / US Treasuries", "Credit risk appetite vs. sovereign safety", "Rising indicates tightening credit spreads and risk-on appetite; falling warns of credit stress.", "USD", "Yahoo Finance (HYG / IEF)", usd_world["HYG"], usd_world["IEF"]),
        ("disc_staples_us", "Consumer Discretionary / Staples (US)", "Global consumer & cyclical sentiment", "Rising signals confident discretionary spending (XLY > XLP); falling reflects defensive positioning.", "USD", "Yahoo Finance (XLY / XLP)", extra_df["XLY"], extra_df["XLP"]),
        ("auto_fmcg_india", "Nifty Auto / Nifty FMCG (India)", "Indian discretionary vs. defensive consumption", "Rising indicates domestic cyclical consumer strength over defensive staples.", "INR", "NSE Indices (NIFTY AUTO / NIFTY FMCG)", india_combined["NIFTY_AUTO"], india_combined["NIFTY_FMCG"]),
        ("bank_nifty", "Indian Bank / Nifty 50", "Financial-sector leadership in India", "Rising shows domestic credit/banking leadership; falling warns of rate/asset-quality headwinds.", "INR", "NSE Indices (NIFTY BANK / NIFTY 50)", india_combined["NIFTY_BANK"], india_combined["NIFTY_50"]),
    ]

    ratios = [
        entry
        for args in ratio_specs
        if (entry := _compute_ratio_entry(*args)) is not None
    ]
    OUT_RATIOS.write_text(json.dumps({"ratios": ratios}, separators=(",", ":")), encoding="utf-8")

    print(
        f"Multi-Asset RRG: global={len(ma_payload['global']['instruments'])} ({ma_payload['global']['asOfDate']}), "
        f"india={len(ma_payload['india']['instruments'])} ({ma_payload['india']['asOfDate']}); "
        f"Ratios={len(ratios)}"
    )


if __name__ == "__main__":
    main()
