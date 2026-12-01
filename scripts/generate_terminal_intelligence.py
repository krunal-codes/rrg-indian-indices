#!/usr/bin/env python3
"""Generate Phase 5 Macro, Phase 6 Capital Flows, Phase 7 Regime, Phase 8 Stress, and Phase 9 Crisis Replay."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
MACRO_CACHE = ROOT / "data" / "macro_cache.json"
FII_DII_CACHE = ROOT / "data" / "nse_fii_dii_history.csv"
OUT_TERMINAL = ROOT / "src" / "data" / "terminalIntelligence.json"
OUT_CRISIS = ROOT / "src" / "data" / "crisisReplay.json"

sys.path.insert(0, str(SCRIPTS))
from generate_rrg_data import format_sharpely_date  # noqa: E402
from rrg_math import classify_quadrant, compute_rrg_style_series, convert_to_usd  # noqa: E402

FRED_SERIES: list[dict] = [
    # Global Liquidity
    {"id": "WALCL", "name": "Federal Reserve Balance Sheet", "group": "Global Liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level"},
    {"id": "ECBASSETSW", "name": "ECB Total Assets", "group": "Global Liquidity", "freq": "Weekly", "units": "Mn EUR", "transform": "level"},
    {"id": "JPNASSETS", "name": "Bank of Japan Total Assets", "group": "Global Liquidity", "freq": "Monthly", "units": "100 Mn JPY", "transform": "level"},
    {"id": "M2SL", "name": "US M2 Money Supply", "group": "Global Liquidity", "freq": "Monthly", "units": "Bn USD", "transform": "yoy"},
    {"id": "RRPONTSYD", "name": "Fed Overnight Reverse Repo (RRP)", "group": "Global Liquidity", "freq": "Daily", "units": "Bn USD", "transform": "level"},
    {"id": "WTREGEN", "name": "US Treasury General Account (TGA)", "group": "Global Liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level"},
    # Interest Rates & Yield Curves
    {"id": "FEDFUNDS", "name": "US Federal Funds Effective Rate", "group": "Interest Rates", "freq": "Monthly", "units": "%", "transform": "level"},
    {"id": "DGS2", "name": "US 2-Year Treasury Yield", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "DGS10", "name": "US 10-Year Treasury Yield", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "DGS30", "name": "US 30-Year Treasury Yield", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "DFII10", "name": "US 10-Year TIPS Real Yield", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "T10Y2Y", "name": "US 10Y - 2Y Treasury Spread", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "T10Y3M", "name": "US 10Y - 3M Treasury Spread", "group": "Interest Rates", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "INDIRLTLT01STM", "name": "India 10-Year G-Sec Yield (OECD/FRED)", "group": "Interest Rates", "freq": "Monthly", "units": "%", "transform": "level"},
    # Inflation
    {"id": "CPIAUCSL", "name": "US Headline CPI (YoY %)", "group": "Inflation", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    {"id": "CPILFESL", "name": "US Core CPI (YoY %)", "group": "Inflation", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    {"id": "PCEPI", "name": "US PCE Price Index (YoY %)", "group": "Inflation", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    {"id": "T10YIE", "name": "US 10-Year Breakeven Inflation", "group": "Inflation", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "INDCPIALLMINMEI", "name": "India CPI All Items (OECD/FRED, Lagged)", "group": "Inflation", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    # Economic Growth
    {"id": "GDPC1", "name": "US Real GDP (QoQ Annualized / YoY %)", "group": "Economic Growth", "freq": "Quarterly", "units": "% YoY", "transform": "yoy_q"},
    {"id": "INDPRO", "name": "US Industrial Production (YoY %)", "group": "Economic Growth", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    {"id": "UNRATE", "name": "US Unemployment Rate", "group": "Economic Growth", "freq": "Monthly", "units": "%", "transform": "level"},
    {"id": "RSAFS", "name": "US Advance Retail Sales (YoY %)", "group": "Economic Growth", "freq": "Monthly", "units": "% YoY", "transform": "yoy"},
    # Credit & Financial Conditions
    {"id": "BAMLH0A0HYM2", "name": "US High-Yield OAS Credit Spread", "group": "Credit & Conditions", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "BAMLC0A0CM", "name": "US Investment-Grade OAS Spread", "group": "Credit & Conditions", "freq": "Daily", "units": "%", "transform": "level"},
    {"id": "NFCI", "name": "Chicago Fed National Financial Conditions", "group": "Credit & Conditions", "freq": "Weekly", "units": "Index", "transform": "level"},
]

UNAVAILABLE_MACRO = [
    {"name": "PBOC Balance Sheet", "group": "Global Liquidity", "status": "Unavailable", "note": "No clean automated free CSV/API feed; track via PBOC monthly release."},
    {"name": "RBI Repo Rate & Daily LAF / FX Reserves", "group": "Interest Rates", "status": "Unavailable", "note": "RBI DBIE requires interactive portal export (no free REST CSV endpoint)."},
    {"name": "India CPI / Core / WPI (Current Month)", "group": "Inflation", "status": "Delayed / Unavailable", "note": "FRED OECD India CPI lags; live MOSPI/RBI release requires manual/HTML ingestion."},
    {"name": "Manufacturing & Services PMI (India/Global)", "group": "Economic Growth", "status": "Unavailable", "note": "S&P Global / HSBC PMI series are proprietary/licensed."},
    {"name": "India GST Collections, Power Demand, Auto Sales, Credit Growth", "group": "Economic Growth", "status": "Unavailable", "note": "Monthly PIB/CEA/FADA/RBI tables have no unified free historical API yet."},
    {"name": "India Current Account Balance & Trade Deficit", "group": "Currency & External", "status": "Unavailable", "note": "Quarterly RBI BoP / Ministry of Commerce data pending Phase 5+ parser."},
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
            dt = pd.to_datetime(parts[0])
            records[dt] = float(parts[1])
        except ValueError:
            continue
    return pd.Series(records, name=series_id, dtype=float).sort_index()


def _transform_fred(raw: pd.Series, transform: str) -> pd.Series:
    if raw.empty:
        return raw
    if transform == "yoy":
        return raw.pct_change(12).dropna() * 100.0
    if transform == "yoy_q":
        return raw.pct_change(4).dropna() * 100.0
    return raw


def _fetch_nse_fii_dii() -> list[dict]:
    records: list[dict] = []
    try:
        s = requests.Session()
        s.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json",
        })
        s.get("https://www.nseindia.com", timeout=10)
        r = s.get("https://www.nseindia.com/api/fiidiiTradeReact", timeout=10)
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
        return combined.to_dict(orient="records")
    if not existing.empty:
        return existing.to_dict(orient="records")
    return []


def _build_etf_turnover(tickers: list[str]) -> list[dict]:
    import yfinance as yf  # type: ignore

    yf.set_tz_cache_location(str(ROOT / "world-rrg" / ".yf-cache"))
    out = []
    for sym, label, market in [
        ("SPY", "US Equity ETF (SPY)", "Global"),
        ("EEM", "Emerging Markets ETF (EEM)", "Global"),
        ("GLD", "Global Gold ETF (GLD)", "Global"),
        ("SLV", "Global Silver ETF (SLV)", "Global"),
        ("HYG", "High-Yield Bond ETF (HYG)", "Global"),
        ("TLT", "20+Y Treasury ETF (TLT)", "Global"),
        ("GOLDBEES.NS", "India Gold ETF (GOLDBEES.NS)", "India"),
    ]:
        try:
            h = yf.Ticker(sym).history(period="6mo", auto_adjust=True)
            if len(h) < 25:
                continue
            dollar_vol = h["Close"] * h["Volume"]
            avg20 = float(dollar_vol.iloc[-20:].mean())
            avg60 = float(dollar_vol.iloc[-60:].mean()) if len(dollar_vol) >= 60 else float(dollar_vol.mean())
            ratio = round(avg20 / avg60, 2) if avg60 > 0 else 1.0
            ret20 = round(float((h["Close"].iloc[-1] / h["Close"].iloc[-21] - 1.0) * 100.0), 2)
            out.append({
                "symbol": sym,
                "label": label,
                "market": market,
                "currency": "INR" if sym.endswith(".NS") else "USD",
                "avg20dTurnover": round(avg20 / 1e6, 2),
                "turnoverRatio20v60": ratio,
                "priceReturn20d": ret20,
                "asOfDate": str(pd.Timestamp(h.index[-1]).date()),
                "note": "Trading turnover (Price × Volume), not net fund inflows.",
            })
        except Exception:
            continue
    return out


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

    # 1. Fetch FRED macro series
    raw_fred: dict[str, pd.Series] = {}
    for spec in FRED_SERIES:
        try:
            raw_fred[spec["id"]] = _fetch_fred_series(spec["id"])
        except Exception:
            raw_fred[spec["id"]] = pd.Series(dtype=float, name=spec["id"])

    macro_indicators = []
    fred_latest: dict[str, dict] = {}
    today_ts = pd.Timestamp.today().normalize()

    for spec in FRED_SERIES:
        sid = spec["id"]
        raw = raw_fred.get(sid, pd.Series(dtype=float))
        trans = _transform_fred(raw, spec["transform"])
        if trans.empty:
            macro_indicators.append({
                **spec,
                "source": "FRED",
                "status": "Unavailable",
                "latestValue": None,
                "priorValue": None,
                "observationDate": None,
                "series": [],
            })
            continue
        obs_dt = pd.Timestamp(trans.index[-1])
        age_days = int((today_ts - obs_dt.normalize()).days)
        is_stale = age_days > (120 if spec["freq"] in ("Monthly", "Quarterly") else 21)
        val = round(float(trans.iloc[-1]), 3)
        prev = round(float(trans.iloc[-2]), 3) if len(trans) > 1 else val
        tail = trans.iloc[-60:]
        entry = {
            **spec,
            "source": "FRED",
            "status": "Delayed" if is_stale else "Live",
            "latestValue": val,
            "priorValue": prev,
            "delta": round(val - prev, 3),
            "observationDate": obs_dt.strftime("%Y-%m-%d"),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 3)} for d, v in tail.items()],
        }
        macro_indicators.append(entry)
        fred_latest[sid] = entry

    # Derived US Net Liquidity = WALCL/1000 - WTREGEN/1000 - RRPONTSYD (Bn USD)
    net_liq_series = pd.Series(dtype=float)
    if not raw_fred["WALCL"].empty and not raw_fred["WTREGEN"].empty and not raw_fred["RRPONTSYD"].empty:
        df_liq = pd.concat([
            raw_fred["WALCL"] / 1000.0,
            raw_fred["WTREGEN"] / 1000.0,
            raw_fred["RRPONTSYD"],
        ], axis=1).ffill().dropna()
        net_liq_series = (df_liq.iloc[:, 0] - df_liq.iloc[:, 1] - df_liq.iloc[:, 2]).rename("NET_LIQ")
        val_liq = round(float(net_liq_series.iloc[-1]), 1)
        prev_liq = round(float(net_liq_series.iloc[-14]), 1) if len(net_liq_series) > 14 else val_liq
        macro_indicators.insert(0, {
            "id": "US_NET_LIQUIDITY",
            "name": "US Net Liquidity (Derived: Fed Assets - TGA - RRP)",
            "group": "Global Liquidity",
            "freq": "Weekly (Derived)",
            "units": "Bn USD",
            "transform": "level",
            "source": "Derived from FRED (WALCL, WTREGEN, RRPONTSYD)",
            "status": "Live (Derived)",
            "latestValue": val_liq,
            "priorValue": prev_liq,
            "delta": round(val_liq - prev_liq, 1),
            "observationDate": pd.Timestamp(net_liq_series.index[-1]).strftime("%Y-%m-%d"),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 1)} for d, v in net_liq_series.iloc[-60:].items()],
        })

    # Market prices for Macro + Stress (VIX, India VIX, Brent, DXY, USD/INR, Nifty 50, Smallcap 250, TLT)
    mkt_tickers = ["^VIX", "^INDIAVIX", "BZ=F", "DX-Y.NYB", "INR=X", "^NSEI", "TLT"]
    mkt_hist: dict[str, pd.Series] = {}
    for sym in mkt_tickers:
        try:
            h = yf.Ticker(sym).history(period="2y", auto_adjust=True)
            if not h.empty:
                s = h["Close"].copy()
                s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
                mkt_hist[sym] = s.dropna()
        except Exception:
            pass

    for sym, name, grp, unit in [
        ("BZ=F", "Brent Crude Oil", "Inflation", "USD/bbl"),
        ("DX-Y.NYB", "US Dollar Index (DXY)", "Currency & External", "Index"),
        ("INR=X", "USD / INR Exchange Rate", "Currency & External", "INR per USD"),
    ]:
        s = mkt_hist.get(sym, pd.Series(dtype=float))
        if not s.empty:
            val = round(float(s.iloc[-1]), 2)
            prev = round(float(s.iloc[-22]), 2) if len(s) > 22 else val
            macro_indicators.append({
                "id": sym,
                "name": name,
                "group": grp,
                "freq": "Daily",
                "units": unit,
                "transform": "level",
                "source": "Yahoo Finance",
                "status": "Live",
                "latestValue": val,
                "priorValue": prev,
                "delta": round(val - prev, 2),
                "observationDate": pd.Timestamp(s.index[-1]).strftime("%Y-%m-%d"),
                "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in s.iloc[-60:].items()],
            })

    # 2. Capital Flows (Phase 6)
    fii_dii = _fetch_nse_fii_dii()
    etf_turnover = _build_etf_turnover(["SPY", "EEM", "GLD", "SLV", "HYG", "TLT", "GOLDBEES.NS"])

    # 3. Financial Stress Monitor (Phase 8)
    stress_items = []
    if "^VIX" in mkt_hist:
        v = round(float(mkt_hist["^VIX"].iloc[-1]), 2)
        stress_items.append({
            "id": "VIX", "name": "CBOE VIX (US Equity Vol)", "value": v, "units": "pts",
            "status": _stress_level(v, 18, 25, 35),
            "observationDate": str(mkt_hist["^VIX"].index[-1].date()),
            "thresholds": "Normal <18 | Monitor 18-25 | Elevated 25-35 | Severe >35",
            "why": "Elevated equity implied volatility signals global de-risking and tighter risk budgets for EM/India FPIs.",
            "indiaImpact": "High VIX typically triggers foreign outflows from Indian mid/small caps and supports INR gold.",
        })
    if "^INDIAVIX" in mkt_hist:
        iv = round(float(mkt_hist["^INDIAVIX"].iloc[-1]), 2)
        stress_items.append({
            "id": "INDIAVIX", "name": "India VIX", "value": iv, "units": "pts",
            "status": _stress_level(iv, 16, 22, 30),
            "observationDate": str(mkt_hist["^INDIAVIX"].index[-1].date()),
            "thresholds": "Normal <16 | Monitor 16-22 | Elevated 22-30 | Severe >30",
            "why": "Measures 30-day expected volatility in Nifty 50 options.",
            "indiaImpact": "Spikes indicate domestic hedging demand and higher equity drawdown risk.",
        })
    if "TLT" in mkt_hist and len(mkt_hist["TLT"]) > 22:
        tlt_ret = mkt_hist["TLT"].pct_change().dropna()
        tlt_vol = round(float(tlt_ret.iloc[-20:].std() * np.sqrt(252) * 100.0), 2)
        stress_items.append({
            "id": "BOND_VOL", "name": "US Long-Bond Realized Vol (TLT 20D Ann.)", "value": tlt_vol, "units": "%",
            "status": _stress_level(tlt_vol, 15, 20, 28),
            "observationDate": str(mkt_hist["TLT"].index[-1].date()),
            "thresholds": "Normal <15% | Monitor 15-20% | Elevated 20-28% | Severe >28%",
            "why": "Proxy for MOVE index; bond volatility destabilizes global collateral and equity valuations.",
            "indiaImpact": "High US rate volatility pressures Indian G-Sec yields and USD/INR stability.",
        })
    if "BAMLH0A0HYM2" in fred_latest:
        hy = fred_latest["BAMLH0A0HYM2"]["latestValue"]
        stress_items.append({
            "id": "HY_OAS", "name": "US High-Yield Credit Spread (OAS)", "value": hy, "units": "%",
            "status": _stress_level(hy, 4.0, 5.5, 7.5),
            "observationDate": fred_latest["BAMLH0A0HYM2"]["observationDate"],
            "thresholds": "Normal <4.0% | Monitor 4.0-5.5% | Elevated 5.5-7.5% | Severe >7.5%",
            "why": "Widening corporate high-yield spreads signal tightening credit availability and default stress.",
            "indiaImpact": "Widening global credit spreads raise external borrowing costs for Indian corporates and NBFCs.",
        })
    if "T10Y2Y" in fred_latest:
        yc = fred_latest["T10Y2Y"]["latestValue"]
        stress_items.append({
            "id": "YIELD_CURVE", "name": "US 10Y - 2Y Yield Curve", "value": yc, "units": "%",
            "status": _stress_level(yc, 0.15, 0.0, -0.5, inverted=True),
            "observationDate": fred_latest["T10Y2Y"]["observationDate"],
            "thresholds": "Normal >0.15% | Monitor 0-0.15% | Elevated <0% | Severe <-0.5%",
            "why": "Flat or inverted curves compress bank net interest margins and historically precede slowdowns.",
            "indiaImpact": "US curve re-steepening after inversion often coincides with global recessionary risk-off.",
        })
    if "NFCI" in fred_latest:
        nf = fred_latest["NFCI"]["latestValue"]
        stress_items.append({
            "id": "NFCI", "name": "Chicago Fed Financial Conditions (NFCI)", "value": nf, "units": "Index",
            "status": _stress_level(nf, -0.2, 0.0, 0.5),
            "observationDate": fred_latest["NFCI"]["observationDate"],
            "thresholds": "Normal <-0.2 | Monitor -0.2-0.0 | Elevated 0.0-0.5 | Severe >0.5",
            "why": "Positive NFCI values mean tighter-than-average US money, debt, and equity conditions.",
            "indiaImpact": "Tighter US financial conditions reduce global dollar liquidity flowing to EM.",
        })
    if "^NSEI" in mkt_hist:
        nsei = mkt_hist["^NSEI"]
        peak = float(nsei.iloc[-252:].max())
        dd = round((float(nsei.iloc[-1]) / peak - 1.0) * 100.0, 2)
        stress_items.append({
            "id": "NIFTY_DD", "name": "Nifty 50 Drawdown from 52W High", "value": dd, "units": "%",
            "status": _stress_level(dd, -7.0, -12.0, -20.0, inverted=True),
            "observationDate": str(nsei.index[-1].date()),
            "thresholds": "Normal >-7% | Monitor -7 to -12% | Elevated -12 to -20% | Severe <-20%",
            "why": "Measures active equity stress and technical drawdown depth in Indian large caps.",
            "indiaImpact": "Deeper drawdowns hurt retail sentiment and margin capacity in mid/small caps.",
        })
    if "INR=X" in mkt_hist and len(mkt_hist["INR=X"]) > 65:
        inr = mkt_hist["INR=X"]
        inr_3m = round((float(inr.iloc[-1]) / float(inr.iloc[-64]) - 1.0) * 100.0, 2)
        stress_items.append({
            "id": "INR_STRESS", "name": "USD/INR 3-Month Depreciation", "value": inr_3m, "units": "%",
            "status": _stress_level(inr_3m, 2.0, 4.0, 6.5),
            "observationDate": str(inr.index[-1].date()),
            "thresholds": "Normal <2% | Monitor 2-4% | Elevated 4-6.5% | Severe >6.5%",
            "why": "Rapid INR depreciation signals external balance or capital-outflow pressure.",
            "indiaImpact": "Weak INR boosts IT/Pharma export translation and INR Gold, while pressuring import-heavy sectors.",
        })

    # 4. Market Regime Classification (Phase 7)
    supporting, contradictory = [], []
    hy_val = fred_latest.get("BAMLH0A0HYM2", {}).get("latestValue", 3.5)
    cpi_val = fred_latest.get("CPILFESL", {}).get("latestValue", 3.0)
    indpro_val = fred_latest.get("INDPRO", {}).get("latestValue", 1.0)
    vix_val = float(mkt_hist["^VIX"].iloc[-1]) if "^VIX" in mkt_hist else 18.0
    liq_delta = round(float(net_liq_series.iloc[-1] - net_liq_series.iloc[-14]), 1) if len(net_liq_series) > 14 else 0.0

    severe_count = sum(1 for x in stress_items if x["status"] in ("Elevated Stress", "Severe Stress"))
    if severe_count >= 3 or vix_val >= 28 or (hy_val is not None and hy_val >= 5.5):
        regime = "Financial Stress / Risk-Off"
    elif cpi_val is not None and cpi_val > 3.2 and indpro_val is not None and indpro_val < 0.5:
        regime = "Stagflation Pressure"
    elif liq_delta > 75 and (hy_val is not None and hy_val < 4.5):
        regime = "Liquidity Expansion / Risk-On"
    elif liq_delta < -75 and (cpi_val is not None and cpi_val > 2.8):
        regime = "Liquidity Contraction / Late-Cycle"
    elif indpro_val is not None and indpro_val > 0 and (cpi_val is not None and cpi_val <= 3.2):
        regime = "Economic Expansion"
    else:
        regime = "Late-Cycle Expansion / Mixed Rotation"

    if hy_val is not None:
        (supporting if hy_val < 4.5 else contradictory).append(f"US HY OAS spread at {hy_val:.2f}% ({'benign credit' if hy_val < 4.5 else 'widening stress'})")
    if cpi_val is not None:
        (supporting if cpi_val <= 3.3 else contradictory).append(f"US Core CPI at {cpi_val:.2f}% YoY ({fred_latest['CPILFESL']['observationDate']})")
    if indpro_val is not None:
        (supporting if indpro_val >= 0 else contradictory).append(f"US Industrial Production at {indpro_val:.2f}% YoY")
    if len(net_liq_series) > 14:
        (supporting if liq_delta >= 0 else contradictory).append(f"US Net Liquidity 13W change: {liq_delta:+.1f} Bn USD")
    (supporting if vix_val < 20 else contradictory).append(f"CBOE VIX at {vix_val:.2f}")

    # Check India Nifty drawdown & FII flow
    if fii_dii:
        latest_fii = next((x for x in reversed(fii_dii) if "FII" in x["category"]), None)
        if latest_fii:
            (supporting if latest_fii["netValueCr"] >= 0 else contradictory).append(
                f"Latest NSE FII/FPI cash flow ({latest_fii['date']}): ₹{latest_fii['netValueCr']:+,.2f} Cr"
            )

    regime_summary = {
        "currentRegime": regime,
        "previousRegime": "Late-Cycle Tightening (Baseline)",
        "asOfDate": format_sharpely_date(today_ts),
        "supportingEvidence": supporting,
        "contradictoryEvidence": contradictory if contradictory else ["No major contradicting macro stress triggers at current thresholds."],
        "dataLimitations": [
            "India CPI on FRED is lagged; RBI DBIE, S&P Global PMI, and EPFR global flow feeds are unavailable without paid/manual pipelines.",
            "Rule-based classification uses transparent thresholds; no uncalibrated confidence percentages are generated.",
        ],
        "indiaImplications": (
            "Benign global credit spreads and steady liquidity support Indian equities and selective mid/small-cap breadth; "
            "monitor US 10Y yields, Brent crude, and INR trajectory for FPI flow reversals and keep INR Gold as a macro hedge."
        ),
    }

    terminal_payload = {
        "asOfDate": format_sharpely_date(today_ts),
        "macro": macro_indicators,
        "unavailableMacro": UNAVAILABLE_MACRO,
        "capitalFlows": {
            "indiaFiiDii": fii_dii,
            "etfTurnover": etf_turnover,
            "unavailable": [
                {"name": "Global Equity & Bond Mutual Fund Net Flows (EPFR)", "status": "Unavailable", "note": "Requires commercial EPFR/Morningstar subscription."},
                {"name": "AMFI Monthly SIP & Equity Inflow Breakdown", "status": "Unavailable", "note": "Published as monthly PDF/table releases; not yet parsed automatically."},
                {"name": "NSDL Fortnightly Sectoral FPI Holdings", "status": "Unavailable", "note": "Published bi-weekly on NSDL portal without stable CSV API."},
                {"name": "Central Bank Gold Purchases (WGC)", "status": "Unavailable", "note": "Quarterly World Gold Council report; not available via free live API."},
            ],
        },
        "regime": regime_summary,
        "stressMonitor": stress_items,
    }
    OUT_TERMINAL.write_text(json.dumps(terminal_payload, separators=(",", ":")), encoding="utf-8")

    # 5. Historical Crisis Replay (Phase 9) — Long History 1997-2023 (No Look-Ahead)
    crises_def = [
        ("1997_asian_crisis", "1997 Asian Financial Crisis", "1997-10-27", "EM currency devaluations and Asian credit contagion."),
        ("2000_dotcom", "2000 Dot-Com Crash", "2000-09-29", "Unwinding of tech equity bubble and slowing US capex."),
        ("2008_gfc", "2008 Global Financial Crisis", "2008-09-30", "Lehman collapse, interbank freeze, and global deleveraging."),
        ("2011_euro_debt", "2011 European Sovereign Debt Crisis", "2011-08-31", "Eurozone peripheral bond stress and US downgrade."),
        ("2013_taper", "2013 Taper Tantrum", "2013-08-30", "Fed taper signal triggered EM/INR selloff and Fragile Five stress."),
        ("2015_china", "2015–2016 China Slowdown", "2016-01-29", "CNY devaluation, commodity deflation, and global industrial slowdown."),
        ("2018_nbfc", "2018 Indian NBFC Liquidity Crisis", "2018-09-28", "IL&FS default sparked domestic Indian credit squeeze alongside Fed tightening."),
        ("2020_covid", "2020 COVID Market Crash", "2020-03-31", "Sudden global lockdowns, dollar funding dash, and rapid policy easing."),
        ("2022_tightening", "2022 Global Monetary Tightening", "2022-06-30", "Multi-decade high inflation and aggressive global central bank hikes."),
        ("2023_banking", "2023 Global Banking Stress", "2023-03-31", "SVB/Signature failures and Credit Suisse takeover."),
    ]
    replay_tickers = ["^GSPC", "^BSESN", "^NSEI", "EEM", "GLD", "TLT", "HYG", "^VIX", "INR=X"]
    long_px: dict[str, pd.Series] = {}
    for sym in replay_tickers:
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
    if "^BSESN" in long_df.columns and "INR=X" in long_df.columns:
        long_df["BSESN_USD"] = convert_to_usd(long_df["^BSESN"], long_df["INR=X"], "LOCAL_PER_USD")
    if "^NSEI" in long_df.columns and "INR=X" in long_df.columns:
        long_df["NSEI_USD"] = convert_to_usd(long_df["^NSEI"], long_df["INR=X"], "LOCAL_PER_USD")
    long_monthly = long_df.resample("ME").last().dropna(how="all")

    def pct_ret_at(s: pd.Series, dt: pd.Timestamp, months_fwd: int) -> float | None:
        base_s = s.loc[s.index <= dt].dropna()
        fwd_dt = dt + pd.DateOffset(months=months_fwd)
        fwd_s = s.loc[s.index <= fwd_dt].dropna()
        if base_s.empty or fwd_s.empty or fwd_s.index[-1] <= dt:
            return None
        return round((float(fwd_s.iloc[-1]) / float(base_s.iloc[-1]) - 1.0) * 100.0, 2)

    crises_out = []
    for cid, title, dt_str, summary in crises_def:
        dt = pd.Timestamp(dt_str)
        # Strict point-in-time slice <= dt (NO look-ahead)
        m_pit = long_monthly.loc[long_monthly.index <= dt]
        rrg_points = []
        bench_col = "^GSPC" if "^GSPC" in m_pit.columns else None
        if bench_col:
            for col, label in [("BSESN_USD", "India Sensex (USD)"), ("NSEI_USD", "India Nifty 50 (USD)"), ("EEM", "Emerging Markets"), ("GLD", "Gold (GLD)"), ("TLT", "US 20Y UST (TLT)"), ("HYG", "HY Credit (HYG)")]:
                if col not in m_pit.columns or m_pit[col].dropna().shape[0] < 12:
                    continue
                r_s, mom_s, is_short = compute_rrg_style_series(m_pit[col], m_pit[bench_col])
                df_r = pd.DataFrame({"r": r_s, "m": mom_s, "px": m_pit[col]}).dropna()
                if df_r.empty:
                    continue
                tail = df_r.iloc[-7:]
                last_r, last_m = round(float(tail["r"].iloc[-1]), 2), round(float(tail["m"].iloc[-1]), 2)
                rrg_points.append({
                    "id": col, "label": label, "rsRatio": last_r, "rsMomentum": last_m,
                    "quadrant": classify_quadrant(last_r, last_m), "shortWindow": is_short,
                    "tail": [{"date": str(pd.Timestamp(d).date()), "rsRatio": round(float(rw.r), 2), "rsMomentum": round(float(rw.m), 2)} for d, rw in tail.iterrows()],
                })

        # Point-in-time macro values <= dt
        pit_macro = {}
        for sid, label in [("FEDFUNDS", "US Fed Funds %"), ("DGS10", "US 10Y Yield %"), ("T10Y2Y", "US 10Y-2Y %"), ("BAMLH0A0HYM2", "HY Credit Spread %"), ("CPIAUCSL", "US CPI YoY %")]:
            raw = raw_fred.get(sid, pd.Series(dtype=float))
            trans = _transform_fred(raw, "yoy" if sid == "CPIAUCSL" else "level")
            sub = trans.loc[trans.index <= dt].dropna()
            pit_macro[label] = round(float(sub.iloc[-1]), 2) if not sub.empty else None
        if "^VIX" in long_df.columns:
            vsub = long_df["^VIX"].loc[long_df.index <= dt].dropna()
            pit_macro["CBOE VIX"] = round(float(vsub.iloc[-1]), 2) if not vsub.empty else None
        if "INR=X" in long_df.columns:
            isub = long_df["INR=X"].loc[long_df.index <= dt].dropna()
            pit_macro["USD/INR"] = round(float(isub.iloc[-1]), 2) if not isub.empty else None

        # Subsequent outcomes (explicitly isolated for separate reveal in UI)
        outcomes = {}
        for col, label in [("^GSPC", "S&P 500"), ("BSESN_USD", "Sensex (USD)"), ("^BSESN", "Sensex (INR)"), ("GLD", "Gold (GLD)"), ("TLT", "US 20Y UST (TLT)"), ("HYG", "HY Bonds (HYG)")]:
            if col in long_df.columns:
                outcomes[label] = {
                    "m3": pct_ret_at(long_df[col], dt, 3),
                    "m6": pct_ret_at(long_df[col], dt, 6),
                    "m12": pct_ret_at(long_df[col], dt, 12),
                }

        crises_out.append({
            "id": cid, "title": title, "date": dt_str, "summary": summary,
            "pitMacro": pit_macro, "rrgSnapshot": rrg_points, "subsequentOutcomes": outcomes,
        })

    OUT_CRISIS.write_text(json.dumps({"crises": crises_out}, separators=(",", ":")), encoding="utf-8")
    print(f"Generated terminalIntelligence ({len(macro_indicators)} macro, {len(stress_items)} stress, regime={regime}) & crisisReplay ({len(crises_out)} crises)")


if __name__ == "__main__":
    main()
