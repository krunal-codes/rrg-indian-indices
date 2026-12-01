#!/usr/bin/env python3
"""Generate Ride-the-Whale Terminal Intelligence (Liquidity, Institutional Tracker, Economic Cycle, Market Risk, Crisis Replay)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FII_DII_CACHE = ROOT / "data" / "nse_fii_dii_history.csv"
NIFTY500_CONSTITUENTS_CACHE = ROOT / "data" / "nifty500_constituents.csv"
INDIA_INDICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
STOCKS_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "india_stocks_daily.csv.gz"
NIFTY500_PRICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
OUT_TERMINAL = ROOT / "src" / "data" / "terminalIntelligence.json"
OUT_CRISIS = ROOT / "src" / "data" / "crisisReplay.json"

sys.path.insert(0, str(SCRIPTS))
from generate_rrg_data import format_sharpely_date  # noqa: E402
from rrg_math import (  # noqa: E402
    classify_quadrant,
    compute_rrg_style_series,
    compute_stocks_above_dma_series,
    convert_to_usd,
)

NSE_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"

FRED_SPECS: list[dict] = [
    # Liquidity
    {"id": "WALCL", "name": "Federal Reserve Balance Sheet", "section": "liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level", "delay": "2d lag (Wed release)"},
    {"id": "ECBASSETSW", "name": "ECB Total Assets", "section": "liquidity", "freq": "Weekly", "units": "Mn EUR", "transform": "level", "delay": "4d lag"},
    {"id": "JPNASSETS", "name": "Bank of Japan Total Assets", "section": "liquidity", "freq": "Monthly", "units": "100 Mn JPY", "transform": "level", "delay": "Monthly"},
    {"id": "M2SL", "name": "US M2 Money Supply", "section": "liquidity", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~3w lag"},
    {"id": "WTREGEN", "name": "US Treasury General Account (TGA)", "section": "liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level", "delay": "Weekly"},
    {"id": "RRPONTSYD", "name": "Fed Overnight Reverse Repo (RRP)", "section": "liquidity", "freq": "Daily", "units": "Bn USD", "transform": "level", "delay": "1d lag"},
    {"id": "FEDFUNDS", "name": "US Fed Policy Rate (EFFR)", "section": "liquidity", "freq": "Monthly", "units": "%", "transform": "level", "delay": "Monthly avg"},
    {"id": "DGS10", "name": "US 10-Year Treasury Yield", "section": "liquidity", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "DFII10", "name": "US 10-Year TIPS Real Yield", "section": "liquidity", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "IRSTCI01INM156N", "name": "India Call Money / Policy Proxy Rate", "section": "liquidity", "freq": "Monthly", "units": "%", "transform": "level", "delay": "~1m lag (OECD/FRED)"},
    {"id": "CRDQINAPABIS", "name": "India Private Non-Financial Credit Growth", "section": "liquidity", "freq": "Quarterly", "units": "% YoY", "transform": "yoy_q", "delay": "Quarterly (BIS)"},
    # Economic Cycle & Stress
    {"id": "INDCPIALLMINMEI", "name": "India CPI All Items (OECD/FRED)", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "Lagged OECD series"},
    {"id": "CPIAUCSL", "name": "US Headline CPI Inflation", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~2w lag"},
    {"id": "CPILFESL", "name": "US Core CPI Inflation", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~2w lag"},
    {"id": "INDPRO", "name": "US Industrial Production", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~2w lag"},
    {"id": "T10Y2Y", "name": "US 10Y - 2Y Yield Curve Spread", "section": "stress", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "BAMLH0A0HYM2", "name": "US High-Yield Credit Spread (OAS)", "section": "stress", "freq": "Daily", "units": "%", "transform": "level", "delay": "1–2d lag"},
    {"id": "NFCI", "name": "Chicago Fed Financial Conditions (NFCI)", "section": "stress", "freq": "Weekly", "units": "Index", "transform": "level", "delay": "Weekly (Fri)"},
]

STARTER_NSE_SYMBOLS = [
    "RELIANCE", "HDFCBANK", "ICICIBANK", "BHARTIARTL", "TCS",
    "INFY", "SBIN", "AXISBANK", "LT", "ITC",
]


def _fetch_fred_series(series_id: str) -> pd.Series:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    resp = requests.get(url, timeout=18)
    resp.raise_for_status()
    lines = resp.text.strip().splitlines()
    if len(lines) < 2:
        return pd.Series(dtype=float, name=series_id)
    records = {}
    for line in lines[1:]:
        parts = line.split(",")
        if len(parts) != 2 or parts[1] in ("", "."):
            continue
        try:
            records[pd.to_datetime(parts[0])] = float(parts[1])
        except ValueError:
            continue
    return pd.Series(records, name=series_id, dtype=float).sort_index()


def _transform_series(raw: pd.Series, transform: str) -> pd.Series:
    if raw.empty:
        return raw
    if transform == "yoy":
        return raw.pct_change(12).dropna() * 100.0
    if transform == "yoy_q":
        return raw.pct_change(4).dropna() * 100.0
    return raw


def _fetch_ecb_euro_m2() -> pd.Series:
    """Fetch official Eurozone M2 monthly YoY % from ECB Data Portal CSV API."""
    url = "https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?format=csvdata&lastNObservations=36"
    resp = requests.get(url, timeout=18)
    resp.raise_for_status()
    lines = resp.text.strip().splitlines()
    if len(lines) < 2:
        return pd.Series(dtype=float)
    hdr = lines[0].split(",")
    idx_tp = hdr.index("TIME_PERIOD")
    idx_val = hdr.index("OBS_VALUE")
    recs = {}
    for line in lines[1:]:
        cols = line.split(",")
        if len(cols) <= max(idx_tp, idx_val):
            continue
        try:
            dt = pd.to_datetime(cols[idx_tp] + "-01")
            recs[dt] = float(cols[idx_val])
        except ValueError:
            continue
    s = pd.Series(recs, name="ECB_EUR_M2", dtype=float).sort_index()
    return (s.pct_change(12).dropna() * 100.0) if len(s) >= 13 else pd.Series(dtype=float)


def _fetch_world_bank_indicator(ind_id: str) -> list[dict]:
    url = f"https://api.worldbank.org/v2/country/IND/indicator/{ind_id}?format=json&per_page=10"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, list) or len(payload) < 2:
        return []
    out = []
    for row in payload[1]:
        if row.get("value") is not None:
            out.append({"date": f"{row['date']}-12-31", "year": str(row["date"]), "value": round(float(row["value"]), 2)})
    return sorted(out, key=lambda x: x["year"])


def _nse_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": NSE_UA,
        "Accept": "application/json",
    })
    s.get("https://www.nseindia.com", timeout=12)
    return s


def _fetch_nse_fii_dii(sess: requests.Session | None) -> tuple[list[dict], list[dict]]:
    records: list[dict] = []
    if sess is not None:
        try:
            r = sess.get("https://www.nseindia.com/api/fiidiiTradeReact", timeout=12)
            if r.status_code == 200:
                for item in r.json():
                    records.append({
                        "date": item["date"],
                        "category": item["category"],
                        "buyValueCr": float(str(item["buyValue"]).replace(",", "")),
                        "sellValueCr": float(str(item["sellValue"]).replace(",", "")),
                        "netValueCr": float(str(item["netValue"]).replace(",", "")),
                    })
        except Exception:
            pass

    FII_DII_CACHE.parent.mkdir(parents=True, exist_ok=True)
    existing = pd.DataFrame()
    if FII_DII_CACHE.exists():
        try:
            existing = pd.read_csv(FII_DII_CACHE)
        except Exception:
            existing = pd.DataFrame()

    if records:
        new_df = pd.DataFrame(records)
        combined = pd.concat([existing, new_df], ignore_index=True) if not existing.empty else new_df
        combined = combined.drop_duplicates(subset=["date", "category"], keep="last")
        combined.to_csv(FII_DII_CACHE, index=False)
    else:
        combined = existing

    if combined.empty:
        return [], []

    combined = combined.copy()
    combined["_dt"] = pd.to_datetime(combined["date"], format="%d-%b-%Y", errors="coerce")
    combined = combined.sort_values(["_dt", "category"])

    # Compute honest cumulative windows strictly over observed days
    horizons = []
    for label, target_days in [("1W", 5), ("1M", 21), ("3M", 63), ("6M", 126), ("1Y", 252)]:
        row_out: dict = {"horizon": label, "expectedDays": target_days}
        for key, cat_substr in [("fiiNetCr", "FII"), ("diiNetCr", "DII")]:
            sub = combined[combined["category"].str.contains(cat_substr, na=False)].tail(target_days)
            row_out[key] = round(float(sub["netValueCr"].sum()), 2) if not sub.empty else None
            row_out["daysCollected"] = int(len(sub))
        row_out["isPartial"] = row_out.get("daysCollected", 0) < target_days
        horizons.append(row_out)

    hist_rows = combined.drop(columns=["_dt"]).to_dict(orient="records")
    return hist_rows[-60:], horizons


def _fetch_nse_stock_disclosures(sess: requests.Session | None) -> dict:
    bulk_deals: list[dict] = []
    block_deals: list[dict] = []
    largedeal_date = None
    insider_pit: list[dict] = []
    shareholding_summary: list[dict] = []

    if sess is not None:
        try:
            r_ld = sess.get("https://www.nseindia.com/api/snapshot-capital-market-largedeal", timeout=12)
            if r_ld.status_code == 200:
                ld = r_ld.json()
                largedeal_date = ld.get("as_on_date")
                starter_set = set(STARTER_NSE_SYMBOLS)
                all_bulk = ld.get("BULK_DEALS_DATA", [])
                all_block = ld.get("BLOCK_DEALS_DATA", [])
                # Prioritize starter watchlist symbols first, then largest value deals
                for d in sorted(all_bulk, key=lambda x: (0 if x.get("symbol") in starter_set else 1, -float(str(x.get("qty", 0)).replace(",", "") or 0))):
                    bulk_deals.append({
                        "date": d.get("date", largedeal_date),
                        "symbol": d.get("symbol", ""),
                        "name": d.get("name", ""),
                        "clientName": d.get("clientName", ""),
                        "buySell": d.get("buySell", ""),
                        "qty": d.get("qty", ""),
                        "watp": d.get("watp", ""),
                        "isStarter": d.get("symbol") in starter_set,
                    })
                    if len(bulk_deals) >= 12:
                        break
                for d in all_block[:10]:
                    block_deals.append({
                        "date": d.get("date", largedeal_date),
                        "symbol": d.get("symbol", ""),
                        "name": d.get("name", ""),
                        "clientName": d.get("clientName", ""),
                        "buySell": d.get("buySell", ""),
                        "qty": d.get("qty", ""),
                        "watp": d.get("watp", ""),
                        "isStarter": d.get("symbol") in starter_set,
                    })
        except Exception:
            pass

        for sym in STARTER_NSE_SYMBOLS[:6]:
            try:
                r_sh = sess.get(f"https://www.nseindia.com/api/top-corp-info?symbol={sym}&market=equities", timeout=10)
                if r_sh.status_code == 200:
                    data = r_sh.json().get("shareholdings_patterns", {}).get("data", {})
                    q_keys = list(data.keys())
                    if q_keys:
                        def extract_pct(q_rows, substr):
                            for r in q_rows:
                                for k, v in r.items():
                                    if substr.lower() in k.lower():
                                        try:
                                            return round(float(str(v).strip()), 2)
                                        except ValueError:
                                            pass
                            return None
                        latest_q = q_keys[-1]
                        prev_q = q_keys[-2] if len(q_keys) >= 2 else None
                        prom_now = extract_pct(data[latest_q], "Promoter")
                        prom_prev = extract_pct(data[prev_q], "Promoter") if prev_q else None
                        pub_now = extract_pct(data[latest_q], "Public")
                        shareholding_summary.append({
                            "symbol": f"{sym}.NS",
                            "latestQuarter": latest_q,
                            "promoterPct": prom_now,
                            "promoterChangeQoq": round(prom_now - prom_prev, 2) if prom_now is not None and prom_prev is not None else None,
                            "publicPct": pub_now,
                            "source": "NSE top-corp-info",
                            "note": "Exchange Promoter vs Public split; sub-splits (FII/MF counts) live in Sharpely/Trendlyne.",
                        })
            except Exception:
                pass

            try:
                r_pit = sess.get(f"https://www.nseindia.com/api/corporates-pit?index=equities&symbol={sym}", timeout=10)
                if r_pit.status_code == 200:
                    for row in (r_pit.json().get("data") or [])[:2]:
                        insider_pit.append({
                            "symbol": f"{sym}.NS",
                            "acqName": row.get("acqName", ""),
                            "category": row.get("personCategory", ""),
                            "mode": row.get("tdpTransactionType", ""),
                            "qty": row.get("secAcq", ""),
                            "date": row.get("date", ""),
                        })
            except Exception:
                pass

    # Relative volume context (explicitly NOT net inflows)
    rel_volume = []
    if STOCKS_CACHE.exists():
        import yfinance as yf  # type: ignore
        yf.set_tz_cache_location(str(ROOT / "rrg-indian-indices" / ".yf-cache"))
        for sym in STARTER_NSE_SYMBOLS[:6]:
            tkr = f"{sym}.NS"
            try:
                h = yf.Ticker(tkr).history(period="4mo", auto_adjust=True)
                if len(h) >= 60:
                    v20 = float(h["Volume"].iloc[-20:].mean())
                    v60 = float(h["Volume"].iloc[-60:].mean())
                    if v60 > 0:
                        rel_volume.append({
                            "symbol": tkr,
                            "relVol20v60": round(v20 / v60, 2),
                            "asOfDate": str(pd.Timestamp(h.index[-1]).date()),
                            "note": "20D/60D Volume Ratio (Context only — NOT proof of institutional buying).",
                        })
            except Exception:
                pass

    return {
        "asOfDate": largedeal_date,
        "bulkDeals": bulk_deals,
        "blockDeals": block_deals,
        "insiderPit": insider_pit[:12],
        "shareholdingSummary": shareholding_summary,
        "relativeVolume": rel_volume,
    }


def _fetch_nse_valuations_and_breadth(sess: requests.Session | None) -> tuple[list[dict], dict]:
    valuations: list[dict] = []
    live_ad: list[dict] = []
    if sess is not None:
        try:
            r = sess.get("https://www.nseindia.com/api/allIndices", timeout=12)
            if r.status_code == 200:
                rows = r.json().get("data", [])
                targets = ("NIFTY 50", "NIFTY MIDCAP 150", "NIFTY SMALLCAP 250", "NIFTY 500")
                for row in rows:
                    nm = row.get("index")
                    if nm in targets:
                        pe = pd.to_numeric(row.get("pe"), errors="coerce")
                        pb = pd.to_numeric(row.get("pb"), errors="coerce")
                        dy = pd.to_numeric(row.get("dy"), errors="coerce")
                        last_px = pd.to_numeric(row.get("last"), errors="coerce")
                        y_hi = pd.to_numeric(row.get("yearHigh"), errors="coerce")
                        y_lo = pd.to_numeric(row.get("yearLow"), errors="coerce")
                        valuations.append({
                            "index": nm,
                            "last": round(float(last_px), 2) if pd.notna(last_px) else None,
                            "pe": round(float(pe), 2) if pd.notna(pe) else None,
                            "pb": round(float(pb), 2) if pd.notna(pb) else None,
                            "dy": round(float(dy), 2) if pd.notna(dy) else None,
                            "pctFrom52WHigh": round((float(last_px) / float(y_hi) - 1.0) * 100.0, 2) if pd.notna(last_px) and pd.notna(y_hi) and y_hi > 0 else None,
                            "source": "NSE allIndices",
                            "percentileNote": "Long-horizon historical P/E percentiles require multi-year NSE archive / Trendlyne-Sharpely reference.",
                        })
                        adv = pd.to_numeric(row.get("advances"), errors="coerce")
                        dec = pd.to_numeric(row.get("declines"), errors="coerce")
                        unch = pd.to_numeric(row.get("unchanged"), errors="coerce")
                        if pd.notna(adv) and pd.notna(dec):
                            live_ad.append({
                                "index": nm,
                                "advances": int(adv),
                                "declines": int(dec),
                                "unchanged": int(unch) if pd.notna(unch) else 0,
                                "adRatio": round(float(adv) / max(1.0, float(dec)), 2),
                            })
        except Exception:
            pass

    # Sector & Index proxy breadth from cached 103 NSE indices (avoids survivorship bias)
    index_breadth = {}
    if INDIA_INDICES_CACHE.exists():
        df = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
        idx_cols = [c for c in df.columns if c.startswith("NIFTY_")]
        above50, above200, near52hi, near52lo, valid_50, valid_200 = 0, 0, 0, 0, 0, 0
        for c in idx_cols:
            s = df[c].dropna()
            if len(s) >= 50:
                valid_50 += 1
                if s.iloc[-1] > s.rolling(50).mean().iloc[-1]:
                    above50 += 1
            if len(s) >= 252:
                valid_200 += 1
                if s.iloc[-1] > s.rolling(200).mean().iloc[-1]:
                    above200 += 1
                hi52 = float(s.iloc[-252:].max())
                lo52 = float(s.iloc[-252:].min())
                if s.iloc[-1] >= hi52 * 0.95:
                    near52hi += 1
                if s.iloc[-1] <= lo52 * 1.05:
                    near52lo += 1
        index_breadth = {
            "asOfDate": str(pd.Timestamp(df.index[-1]).date()),
            "indicesEvaluated50": valid_50,
            "pctAbove50Dma": round((above50 / valid_50) * 100.0, 1) if valid_50 else None,
            "indicesEvaluated200": valid_200,
            "pctAbove200Dma": round((above200 / valid_200) * 100.0, 1) if valid_200 else None,
            "near52WHighCount": near52hi,
            "near52WLowCount": near52lo,
            "disclosure": "Index-level breadth across 103 NSE indices.",
        }

    nifty500_breadth = _fetch_nifty500_200dma_breadth()
    return valuations, {
        "liveIndicesAd": live_ad,
        "sectorIndexBreadth": index_breadth,
        "nifty500Above200Dma": nifty500_breadth,
    }


def _fetch_nifty500_constituents() -> list[str]:
    """Fetch official Nifty 500 symbols from niftyindices.com with local CSV cache fallback."""
    url = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
    df_const: pd.DataFrame | None = None
    try:
        resp = requests.get(url, headers={"User-Agent": NSE_UA}, timeout=15)
        if resp.status_code == 200 and "Symbol" in resp.text:
            from io import StringIO
            parsed = pd.read_csv(StringIO(resp.text))
            if "Symbol" in parsed.columns and len(parsed) >= 400:
                NIFTY500_CONSTITUENTS_CACHE.parent.mkdir(parents=True, exist_ok=True)
                NIFTY500_CONSTITUENTS_CACHE.write_text(resp.text, encoding="utf-8")
                df_const = parsed
    except Exception:
        pass

    if df_const is None and NIFTY500_CONSTITUENTS_CACHE.exists():
        df_const = pd.read_csv(NIFTY500_CONSTITUENTS_CACHE)

    if df_const is None or "Symbol" not in df_const.columns:
        return []

    syms: list[str] = []
    seen: set[str] = set()
    for raw in df_const["Symbol"].dropna().astype(str):
        sym = raw.strip().upper()
        if not sym or "DUMMY" in sym or sym in seen:
            continue
        seen.add(sym)
        syms.append(f"{sym}.NS")
    return syms


def _fetch_nifty500_200dma_breadth(max_history_days: int = 540) -> dict | None:
    """Compute historical daily count of Nifty 500 constituents trading above 200 DMA."""
    tickers = _fetch_nifty500_constituents()
    cached_df: pd.DataFrame | None = None
    if NIFTY500_PRICES_CACHE.exists():
        try:
            cached_df = pd.read_csv(NIFTY500_PRICES_CACHE, index_col=0, parse_dates=True).sort_index()
        except Exception:
            cached_df = None

    if not tickers and cached_df is not None:
        tickers = list(cached_df.columns)
    if not tickers:
        return None

    need_full = (
        cached_df is None
        or cached_df.empty
        or len(cached_df) < 650
        or len(set(tickers) & set(cached_df.columns)) < 400
    )
    stale_days = (
        999
        if cached_df is None or cached_df.empty
        else int((pd.Timestamp.today().normalize() - pd.Timestamp(cached_df.index.max()).normalize()).days)
    )
    period = "3y" if need_full or stale_days > 40 else "1mo"

    try:
        import yfinance as yf  # noqa: PLC0415

        frames: list[pd.DataFrame] = []
        for i in range(0, len(tickers), 125):
            chunk = tickers[i : i + 125]
            raw = yf.download(
                chunk,
                period=period,
                interval="1d",
                auto_adjust=True,
                progress=False,
                threads=True,
            )
            if raw is None or raw.empty:
                continue
            if isinstance(raw.columns, pd.MultiIndex):
                close = raw["Close"] if "Close" in raw.columns.get_level_values(0) else pd.DataFrame()
            else:
                close = raw[["Close"]].rename(columns={"Close": chunk[0]}) if "Close" in raw.columns else pd.DataFrame()
            if not close.empty:
                frames.append(close)

        if frames:
            fresh = pd.concat(frames, axis=1)
            fresh.index = pd.to_datetime(fresh.index).tz_localize(None)
            fresh = fresh.loc[:, ~fresh.columns.duplicated()].dropna(how="all", axis=1)
            if cached_df is not None and not cached_df.empty and period == "1mo":
                cached_clean = cached_df.copy()
                cached_clean.index = pd.to_datetime(cached_clean.index).tz_localize(None)
                combined = fresh.combine_first(cached_clean).sort_index()
            else:
                combined = fresh.sort_index()
            # Keep trailing ~3.3 years (~820 trading days) to sustain 2Y+ of 200-DMA points
            combined = combined.iloc[-820:]
            NIFTY500_PRICES_CACHE.parent.mkdir(parents=True, exist_ok=True)
            combined.to_csv(NIFTY500_PRICES_CACHE, compression="gzip")
            cached_df = combined
    except Exception:
        pass

    if cached_df is None or cached_df.empty:
        return None

    eval_cols = [c for c in tickers if c in cached_df.columns]
    if not eval_cols:
        eval_cols = list(cached_df.columns)
    series = compute_stocks_above_dma_series(cached_df[eval_cols], window=200)
    if not series:
        return None
    if len(series) > max_history_days:
        series = series[-max_history_days:]

    latest = series[-1]
    return {
        "universe": "NIFTY 500",
        "dmaWindow": 200,
        "constituentCount": len(tickers),
        "latestDate": latest["date"],
        "latestAboveCount": latest["aboveCount"],
        "latestEvaluatedCount": latest["evaluatedCount"],
        "source": "niftyindices.com + Yahoo Finance",
        "disclosure": (
            "Daily count of current Nifty 500 constituents trading strictly above their 200 DMA. "
            "Historical points reflect the current constituent basket (semi-annual index rebalances "
            "are not retroactively adjusted), and stocks with fewer than 200 trading days on a "
            "given date are excluded from that day's evaluated count."
        ),
        "series": series,
    }


def _stress_level(val: float, monitor: float, elevated: float, severe: float, inverted: bool = False) -> str:
    if not inverted:
        if val >= severe:
            return "Severe Stress"
        if val >= elevated:
            return "Elevated Stress"
        if val >= monitor:
            return "Monitor"
        return "Normal"
    if val <= severe:
        return "Severe Stress"
    if val <= elevated:
        return "Elevated Stress"
    if val <= monitor:
        return "Monitor"
    return "Normal"


def main() -> None:
    import yfinance as yf  # type: ignore

    yf.set_tz_cache_location(str(ROOT / "world-rrg" / ".yf-cache"))
    today_ts = pd.Timestamp.today().normalize()
    sess = None
    try:
        sess = _nse_session()
    except Exception:
        sess = None

    # 1. Fetch FRED + ECB + World Bank + Yahoo Macro
    raw_fred: dict[str, pd.Series] = {}
    for spec in FRED_SPECS:
        try:
            raw_fred[spec["id"]] = _fetch_fred_series(spec["id"])
        except Exception:
            raw_fred[spec["id"]] = pd.Series(dtype=float, name=spec["id"])

    indicators: list[dict] = []
    latest_map: dict[str, dict] = {}
    for spec in FRED_SPECS:
        sid = spec["id"]
        trans = _transform_series(raw_fred.get(sid, pd.Series(dtype=float)), spec["transform"])
        if trans.empty:
            continue
        obs_dt = pd.Timestamp(trans.index[-1])
        age_days = int((today_ts - obs_dt.normalize()).days)
        is_delayed = age_days > (140 if spec["freq"] in ("Monthly", "Quarterly") else 21)
        val = round(float(trans.iloc[-1]), 3)
        prev = round(float(trans.iloc[-2]), 3) if len(trans) > 1 else val
        tail = trans.iloc[-60:]
        entry = {
            "id": sid,
            "name": spec["name"],
            "section": spec["section"],
            "freq": spec["freq"],
            "units": spec["units"],
            "source": "FRED",
            "reportingPeriod": obs_dt.strftime("%Y-%m") if spec["freq"] in ("Monthly", "Quarterly") else obs_dt.strftime("%Y-%m-%d"),
            "publicationDate": obs_dt.strftime("%Y-%m-%d"),
            "observationDate": obs_dt.strftime("%Y-%m-%d"),
            "delay": spec["delay"],
            "freshness": "Delayed" if is_delayed else "Live",
            "limitations": "OECD FRED India CPI lagged; quarterly BIS credit lagged ~2Q." if "IN" in sid else "Official FRED CSV archive.",
            "latestValue": val,
            "priorValue": prev,
            "delta": round(val - prev, 3),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 3)} for d, v in tail.items()],
        }
        indicators.append(entry)
        latest_map[sid] = entry

    # Derived US Net Liquidity
    net_liq_series = pd.Series(dtype=float)
    if not raw_fred["WALCL"].empty and not raw_fred["WTREGEN"].empty and not raw_fred["RRPONTSYD"].empty:
        df_liq = pd.concat([raw_fred["WALCL"] / 1000.0, raw_fred["WTREGEN"] / 1000.0, raw_fred["RRPONTSYD"]], axis=1).ffill().dropna()
        net_liq_series = (df_liq.iloc[:, 0] - df_liq.iloc[:, 1] - df_liq.iloc[:, 2]).rename("NET_LIQ")
        v_liq = round(float(net_liq_series.iloc[-1]), 1)
        p_liq = round(float(net_liq_series.iloc[-14]), 1) if len(net_liq_series) > 14 else v_liq
        obs_l = pd.Timestamp(net_liq_series.index[-1]).strftime("%Y-%m-%d")
        liq_entry = {
            "id": "US_NET_LIQUIDITY",
            "name": "US Net Liquidity (Fed Assets − TGA − RRP)",
            "section": "liquidity",
            "freq": "Weekly (Derived)",
            "units": "Bn USD",
            "source": "Derived (FRED WALCL/WTREGEN/RRPONTSYD)",
            "reportingPeriod": obs_l,
            "publicationDate": obs_l,
            "observationDate": obs_l,
            "delay": "2–5d weekly release",
            "freshness": "Live (Derived)",
            "limitations": "Measures USD reserve drainage/injection proxy; excludes non-US central banks.",
            "latestValue": v_liq,
            "priorValue": p_liq,
            "delta": round(v_liq - p_liq, 1),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 1)} for d, v in net_liq_series.iloc[-60:].items()],
        }
        indicators.insert(0, liq_entry)
        latest_map["US_NET_LIQUIDITY"] = liq_entry

    # Live ECB Eurozone M2 YoY
    try:
        ecb_m2 = _fetch_ecb_euro_m2()
        if not ecb_m2.empty:
            obs_e = pd.Timestamp(ecb_m2.index[-1])
            v_e = round(float(ecb_m2.iloc[-1]), 2)
            p_e = round(float(ecb_m2.iloc[-2]), 2) if len(ecb_m2) > 1 else v_e
            indicators.append({
                "id": "ECB_EUR_M2",
                "name": "Eurozone M2 Money Supply",
                "section": "liquidity",
                "freq": "Monthly",
                "units": "% YoY",
                "source": "ECB Data Portal (BSI.M20)",
                "reportingPeriod": obs_e.strftime("%Y-%m"),
                "publicationDate": obs_e.strftime("%Y-%m-%d"),
                "observationDate": obs_e.strftime("%Y-%m-%d"),
                "delay": "~1m lag",
                "freshness": "Live",
                "limitations": "Official ECB EUR-denominated M2; Global M2 aggregate omitted due to discontinued FRED JP/CN/IN series.",
                "latestValue": v_e,
                "priorValue": p_e,
                "delta": round(v_e - p_e, 2),
                "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in ecb_m2.items()],
            })
    except Exception:
        pass

    # World Bank Annual India GDP Growth & CPI
    for wb_id, local_id, name, unit in [
        ("NY.GDP.MKTP.KD.ZG", "WB_INDIA_GDP", "India Real GDP Growth (Annual)", "% YoY"),
        ("FP.CPI.TOTL.ZG", "WB_INDIA_CPI", "India CPI Inflation (Annual)", "% YoY"),
    ]:
        try:
            pts = _fetch_world_bank_indicator(wb_id)
            if pts:
                last_p = pts[-1]
                prev_p = pts[-2] if len(pts) > 1 else last_p
                indicators.append({
                    "id": local_id,
                    "name": name,
                    "section": "cycle",
                    "freq": "Annual",
                    "units": unit,
                    "source": "World Bank WDI",
                    "reportingPeriod": last_p["year"],
                    "publicationDate": last_p["date"],
                    "observationDate": last_p["date"],
                    "delay": "Annual release",
                    "freshness": "Delayed (Annual)",
                    "limitations": "Annual WDI benchmark; quarterly MoSPI GDP requires official press PDF parse.",
                    "latestValue": last_p["value"],
                    "priorValue": prev_p["value"],
                    "delta": round(last_p["value"] - prev_p["value"], 2),
                    "series": [{"date": p["date"], "value": p["value"]} for p in pts],
                })
        except Exception:
            pass

    # Market quotes via Yahoo Finance
    mkt_hist: dict[str, pd.Series] = {}
    for sym in ["^VIX", "^INDIAVIX", "BZ=F", "DX-Y.NYB", "INR=X", "^NSEI", "TLT"]:
        try:
            h = yf.Ticker(sym).history(period="2y", auto_adjust=True)
            if not h.empty:
                s = h["Close"].copy()
                s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
                mkt_hist[sym] = s.dropna()
        except Exception:
            pass

    for sym, name, sec, unit in [
        ("DX-Y.NYB", "US Dollar Index (DXY)", "liquidity", "Index"),
        ("BZ=F", "Brent Crude Oil Futures", "cycle", "USD/bbl"),
        ("INR=X", "USD / INR Exchange Rate", "cycle", "INR per USD"),
    ]:
        s = mkt_hist.get(sym, pd.Series(dtype=float))
        if not s.empty:
            val = round(float(s.iloc[-1]), 2)
            prev = round(float(s.iloc[-22]), 2) if len(s) > 22 else val
            obs_s = pd.Timestamp(s.index[-1]).strftime("%Y-%m-%d")
            indicators.append({
                "id": sym,
                "name": name,
                "section": sec,
                "freq": "Daily",
                "units": unit,
                "source": "Yahoo Finance",
                "reportingPeriod": obs_s,
                "publicationDate": obs_s,
                "observationDate": obs_s,
                "delay": "Real-time / EOD",
                "freshness": "Live",
                "limitations": "Price/FX level; Futures reflect front-month roll.",
                "latestValue": val,
                "priorValue": prev,
                "delta": round(val - prev, 2),
                "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in s.iloc[-60:].items()],
            })

    # 2. Institutional Capital Flows & Disclosures
    fii_hist, fii_horizons = _fetch_nse_fii_dii(sess)
    stock_disclosures = _fetch_nse_stock_disclosures(sess)

    # 3. Market Risk: Global & Indian Stress + Valuations + Breadth
    global_stress = []
    if "^VIX" in mkt_hist:
        v = round(float(mkt_hist["^VIX"].iloc[-1]), 2)
        global_stress.append({"id": "VIX", "name": "US CBOE VIX", "value": v, "units": "pts", "status": _stress_level(v, 18, 25, 35), "observationDate": str(mkt_hist["^VIX"].index[-1].date()), "thresholds": "Normal <18 | Monitor 18–25 | Elevated 25–35 | Severe >35", "source": "Yahoo Finance"})
    if "BAMLH0A0HYM2" in latest_map:
        hy = latest_map["BAMLH0A0HYM2"]
        global_stress.append({"id": "HY_OAS", "name": "US High-Yield Credit Spread", "value": hy["latestValue"], "units": "%", "status": _stress_level(hy["latestValue"], 4.0, 5.5, 7.5), "observationDate": hy["observationDate"], "thresholds": "Normal <4% | Monitor 4–5.5% | Elevated 5.5–7.5% | Severe >7.5%", "source": "FRED"})
    if "T10Y2Y" in latest_map:
        yc = latest_map["T10Y2Y"]
        global_stress.append({"id": "YIELD_CURVE", "name": "US Yield Curve (10Y-2Y)", "value": yc["latestValue"], "units": "%", "status": _stress_level(yc["latestValue"], 0.0, -0.5, -1.0, inverted=True), "observationDate": yc["observationDate"], "thresholds": "Steepening due to rate cuts may signal recession rather than bullish easing.", "source": "FRED"})
    if "NFCI" in latest_map:
        nf = latest_map["NFCI"]
        global_stress.append({"id": "NFCI", "name": "Chicago Fed NFCI", "value": nf["latestValue"], "units": "Index", "status": _stress_level(nf["latestValue"], 0.0, 0.5, 1.0), "observationDate": nf["observationDate"], "thresholds": "Normal <0 | Monitor 0–0.5 | Elevated >0.5", "source": "FRED"})

    indian_stress = []
    if "^INDIAVIX" in mkt_hist:
        iv = round(float(mkt_hist["^INDIAVIX"].iloc[-1]), 2)
        indian_stress.append({"id": "INDIAVIX", "name": "India VIX", "value": iv, "units": "pts", "status": _stress_level(iv, 16, 22, 30), "observationDate": str(mkt_hist["^INDIAVIX"].index[-1].date()), "thresholds": "Normal <16 | Monitor 16–22 | Elevated 22–30", "source": "Yahoo Finance"})
    if "^NSEI" in mkt_hist:
        ns = mkt_hist["^NSEI"].iloc[-252:]
        dd = round((float(ns.iloc[-1]) / float(ns.max()) - 1.0) * 100.0, 2)
        indian_stress.append({"id": "NIFTY_DD", "name": "Nifty 50 Drawdown (52W)", "value": dd, "units": "%", "status": _stress_level(abs(dd), 5.0, 12.0, 20.0), "observationDate": str(ns.index[-1].date()), "thresholds": "Normal <5% | Monitor 5–12% | Elevated 12–20% | Severe >20%", "source": "Yahoo Finance"})
    if "INR=X" in mkt_hist and len(mkt_hist["INR=X"]) > 63:
        inrs = mkt_hist["INR=X"]
        chg3m = round((float(inrs.iloc[-1]) / float(inrs.iloc[-63]) - 1.0) * 100.0, 2)
        indian_stress.append({"id": "INR_3M", "name": "USD/INR 3M Change (+ = INR Weak)", "value": chg3m, "units": "%", "status": _stress_level(chg3m, 2.0, 4.0, 6.0), "observationDate": str(inrs.index[-1].date()), "thresholds": "Normal <+2% | Monitor 2–4% | Elevated >4%", "source": "Yahoo Finance"})

    valuations, breadth = _fetch_nse_valuations_and_breadth(sess)

    # 4. Transparent 5-Level Market Regime Classifier
    hy_v = latest_map.get("BAMLH0A0HYM2", {}).get("latestValue", 3.5)
    vix_v = float(mkt_hist["^VIX"].iloc[-1]) if "^VIX" in mkt_hist else 18.0
    liq_d = latest_map.get("US_NET_LIQUIDITY", {}).get("delta", 0.0)
    b50 = breadth.get("sectorIndexBreadth", {}).get("pctAbove50Dma")
    n500_200 = breadth.get("nifty500Above200Dma")
    n500_detail = (
        f"Nifty 500 >200DMA: {n500_200['latestAboveCount']}/{n500_200['latestEvaluatedCount']} stocks; "
        if n500_200
        else ""
    )
    nifty_pe = next((v["pe"] for v in valuations if v["index"] == "NIFTY 50" and v["pe"] is not None), None)
    latest_fii = next((x for x in reversed(fii_hist) if "FII" in x["category"]), None)

    stress_elev = sum(1 for x in global_stress + indian_stress if x["status"] in ("Elevated Stress", "Severe Stress"))
    mon_cnt = sum(1 for x in global_stress + indian_stress if x["status"] == "Monitor")

    pillar_assessments = [
        {"pillar": "Global & US Liquidity", "status": "Expanding" if liq_d > 50 else ("Contracting" if liq_d < -50 else "Neutral / Steady"), "detail": f"US Net Liquidity 13W change: {liq_d:+.1f} Bn USD; US M2 & Euro M2 live."},
        {"pillar": "Global & Indian Stress", "status": "Elevated" if stress_elev > 0 else ("Mixed / Monitor" if mon_cnt > 0 else "Benign"), "detail": f"VIX {vix_v:.2f}, India VIX {indian_stress[0]['value'] if indian_stress else 'N/A'}, HY OAS {hy_v:.2f}%."},
        {"pillar": "Foreign & Domestic Capital Flows", "status": "FII Supportive" if (latest_fii and latest_fii["netValueCr"] > 0) else "Mixed / Outflow Caution", "detail": f"Latest NSE FII net ({latest_fii['date'] if latest_fii else 'N/A'}): {latest_fii['netValueCr'] if latest_fii else 'N/A'} Cr."},
        {"pillar": "Market Breadth", "status": "Broad" if (b50 is not None and b50 >= 60) else ("Narrow" if (b50 is not None and b50 < 40) else "Selective / Mixed"), "detail": f"{n500_detail}NSE Index Breadth >50DMA: {b50}%."},
        {"pillar": "Valuations & Earnings", "status": "Moderate-to-Elevated" if (nifty_pe and nifty_pe >= 22) else "Reasonable", "detail": f"Nifty 50 P/E: {nifty_pe or 'Unavailable'}. Consensus earnings revisions checked externally in Trendlyne/Sharpely."},
    ]

    if stress_elev >= 2 or vix_v >= 28 or hy_v >= 5.5:
        regime_label = "5. Risk-off or elevated financial stress"
    elif stress_elev == 1 or (liq_d < -75 and hy_v > 4.2):
        regime_label = "4. Increasingly defensive"
    elif liq_d > 75 and hy_v < 4.0 and vix_v < 18 and (b50 is None or b50 >= 60) and (latest_fii is None or latest_fii["netValueCr"] >= 0):
        regime_label = "1. Strong risk-on"
    elif hy_v < 4.5 and mon_cnt <= 2 and (b50 is None or b50 >= 45):
        regime_label = "2. Moderate risk-on"
    else:
        regime_label = "3. Neutral or mixed"

    contradictions = []
    if vix_v >= 18:
        contradictions.append(f"CBOE VIX sits in Monitor zone ({vix_v:.2f}) despite calm HY credit spreads ({hy_v:.2f}%).")
    if latest_fii and latest_fii["netValueCr"] > 0 and b50 is not None and b50 < 50:
        contradictions.append(f"FII cash buying on {latest_fii['date']} contrasts with narrower sector index breadth ({b50}% > 50DMA).")

    terminal_payload = {
        "asOfDate": format_sharpely_date(today_ts),
        "liquidityNote": "US M2 (FRED) + Eurozone M2 (ECB BSI) are live monthly; JP/CN/IN M2 discontinued on FRED (2017–2019), so no synthetic Global M2 sum is fabricated.",
        "indicators": indicators,
        "unavailableEconomicCycle": [
            {"name": "Indian Manufacturing & Services PMI", "status": "Unavailable Free", "note": "Proprietary S&P Global / HSBC releases."},
            {"name": "RBI Repo Rate & Daily LAF / Banking Liquidity", "status": "Unavailable Auto-API", "note": "RBI DBIE portal requires manual/table extraction; FRED call-money proxy shown instead."},
            {"name": "India Monthly GST Collections & Consensus Earnings Growth", "status": "Unavailable Free", "note": "PIB monthly GST notes / Trendlyne & Sharpely institutional earnings tools."},
        ],
        "institutionalFlows": {
            "fiiDiiDaily": fii_hist[-10:],
            "fiiDiiHistory": fii_hist,
            "cumulativeHorizons": fii_horizons,
            "stockDisclosures": stock_disclosures,
            "unavailable": [
                {"name": "Global Equity Fund Flows (DM / EM) & India Offshore ETFs", "status": "Unavailable Free", "note": "EPFR commercial database; global ETF RRG/volume does NOT equal net creations."},
                {"name": "International & Indian Gold/Silver ETF Net Flows & WGC Central Bank Purchases", "status": "Unavailable Free", "note": "SPDR CSV / WGC quarterly reports / AMFI monthly PDFs lack stable free live JSON APIs."},
                {"name": "Fortnightly Sector-wise FPI Flows (CDSL) & AMFI Monthly Category/SIP Flows", "status": "HTML Portal Only", "note": "Published periodically on CDSL/AMFI portals; sectors mark Flow Pending until parsed cleanly."},
                {"name": "NSE Delivery % / # of Mutual Fund Holders / Earnings Revisions", "status": "External / 403", "note": "NSE quote-equity returns HTTP 403; review directly in your Trendlyne / Sharpely subscriptions."},
            ],
        },
        "marketRisk": {
            "globalStress": global_stress,
            "indianStress": indian_stress,
            "breadth": breadth,
            "valuations": valuations,
            "earningsRiskNote": "Corporate EPS revisions & upgrades/downgrades are NOT duplicated free here — review inside Trendlyne / Sharpely before confirming fundamental support.",
            "regimeLabel": regime_label,
            "pillarAssessments": pillar_assessments,
            "contradictions": contradictions,
            "uncertainties": [
                "FRED India CPI lags at 2025-03; RBI daily LAF liquidity & sectoral FPI are unavailable via automated free JSON.",
                "Nifty 50/Midcap/Smallcap P/E snapshots reflect current NSE levels; multi-year percentile context should be cross-checked in Sharpely/Trendlyne.",
                "Capital allocation trade-offs include retaining cash or reinvesting in Zenith Homes — business reinvestment also carries operating, occupancy, and illiquidity risk (not risk-free).",
            ],
        },
    }
    OUT_TERMINAL.write_text(json.dumps(terminal_payload, separators=(",", ":")), encoding="utf-8")

    # 5. Historical Crisis Replay (strict <= dt, USD-normalized vs S&P 500)
    crises_def = [
        ("2008_gfc", "2008 Global Financial Crisis", "2008-09-30", "Lehman collapse, global credit freeze, and USD funding crunch."),
        ("2013_taper", "2013 Taper Tantrum", "2013-08-30", "Fed taper signal triggered Fragile Five / INR selloff and FPI outflows."),
        ("2018_nbfc", "2018 Indian NBFC Liquidity Crisis", "2018-09-28", "IL&FS default tightened domestic Indian credit alongside Fed hikes."),
        ("2020_covid", "2020 COVID Market Crash", "2020-03-31", "Global lockdowns, VIX >50 spike, followed by unprecedented Fed/RBI liquidity."),
        ("2022_tightening", "2022 Global Monetary Tightening", "2022-06-30", "40-year high inflation and rapid synchronized central bank tightening."),
    ]
    long_px: dict[str, pd.Series] = {}
    for sym in ["^GSPC", "^BSESN", "^NSEI", "EEM", "GLD", "TLT", "HYG", "^VIX", "INR=X"]:
        try:
            h = yf.Ticker(sym).history(period="max", auto_adjust=True)
            if not h.empty:
                s = h["Close"].copy()
                s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
                long_px[sym] = s.dropna()
        except Exception:
            pass
    long_df = pd.DataFrame(long_px).sort_index()
    long_df = long_df.loc[long_df.index.dayofweek < 5].ffill(limit=5)
    if "^BSESN" in long_df and "INR=X" in long_df:
        long_df["BSESN_USD"] = convert_to_usd(long_df["^BSESN"], long_df["INR=X"], "LOCAL_PER_USD")
    if "^NSEI" in long_df and "INR=X" in long_df:
        long_df["NSEI_USD"] = convert_to_usd(long_df["^NSEI"], long_df["INR=X"], "LOCAL_PER_USD")
    long_monthly = long_df.resample("ME").last().dropna(how="all")

    def pct_fwd(s: pd.Series, dt: pd.Timestamp, m: int) -> float | None:
        b = s.loc[s.index <= dt].dropna()
        f = s.loc[s.index <= dt + pd.DateOffset(months=m)].dropna()
        if b.empty or f.empty or f.index[-1] <= dt:
            return None
        return round((float(f.iloc[-1]) / float(b.iloc[-1]) - 1.0) * 100.0, 2)

    crises_out = []
    for cid, title, dt_str, summary in crises_def:
        dt = pd.Timestamp(dt_str)
        m_pit = long_monthly.loc[long_monthly.index <= dt]
        rrg_points = []
        if "^GSPC" in m_pit:
            for col, label in [("BSESN_USD", "India Sensex (USD)"), ("NSEI_USD", "India Nifty 50 (USD)"), ("EEM", "Emerging Markets"), ("GLD", "Gold (GLD)"), ("TLT", "US 20Y UST (TLT)"), ("HYG", "HY Credit (HYG)")]:
                if col not in m_pit or m_pit[col].dropna().shape[0] < 12:
                    continue
                r_s, mom_s, is_short = compute_rrg_style_series(m_pit[col], m_pit["^GSPC"])
                df_r = pd.DataFrame({"r": r_s, "m": mom_s}).dropna()
                if df_r.empty:
                    continue
                tail = df_r.iloc[-7:]
                lr, lm = round(float(tail["r"].iloc[-1]), 2), round(float(tail["m"].iloc[-1]), 2)
                rrg_points.append({
                    "id": col, "label": label, "rsRatio": lr, "rsMomentum": lm,
                    "quadrant": classify_quadrant(lr, lm), "shortWindow": is_short,
                    "tail": [{"date": str(pd.Timestamp(d).date()), "rsRatio": round(float(rw.r), 2), "rsMomentum": round(float(rw.m), 2)} for d, rw in tail.iterrows()],
                })
        pit_macro = {}
        for sid, label in [("FEDFUNDS", "US Fed Funds %"), ("DGS10", "US 10Y Yield %"), ("DFII10", "US 10Y Real Yield %"), ("T10Y2Y", "US 10Y-2Y %"), ("BAMLH0A0HYM2", "HY Credit Spread %"), ("CPIAUCSL", "US CPI YoY %")]:
            tr = _transform_series(raw_fred.get(sid, pd.Series(dtype=float)), "yoy" if sid == "CPIAUCSL" else "level")
            sub = tr.loc[tr.index <= dt].dropna()
            pit_macro[label] = round(float(sub.iloc[-1]), 2) if not sub.empty else None
        if "^VIX" in long_df:
            vs = long_df["^VIX"].loc[long_df.index <= dt].dropna()
            pit_macro["CBOE VIX"] = round(float(vs.iloc[-1]), 2) if not vs.empty else None
        if "INR=X" in long_df:
            is_ = long_df["INR=X"].loc[long_df.index <= dt].dropna()
            pit_macro["USD/INR"] = round(float(is_.iloc[-1]), 2) if not is_.empty else None

        outcomes = {}
        for col, label in [("^GSPC", "S&P 500"), ("BSESN_USD", "Sensex (USD)"), ("^BSESN", "Sensex (INR)"), ("GLD", "Gold (GLD)"), ("TLT", "US 20Y UST (TLT)"), ("HYG", "HY Bonds (HYG)")]:
            if col in long_df:
                outcomes[label] = {"m3": pct_fwd(long_df[col], dt, 3), "m6": pct_fwd(long_df[col], dt, 6), "m12": pct_fwd(long_df[col], dt, 12)}

        crises_out.append({"id": cid, "title": title, "date": dt_str, "summary": summary, "pitMacro": pit_macro, "rrgSnapshot": rrg_points, "subsequentOutcomes": outcomes})

    OUT_CRISIS.write_text(json.dumps({"crises": crises_out}, separators=(",", ":")), encoding="utf-8")
    print(f"Generated terminalIntelligence ({len(indicators)} indicators, {len(valuations)} valuations) & crisisReplay ({len(crises_out)} crises)")


if __name__ == "__main__":
    main()
