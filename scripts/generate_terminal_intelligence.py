#!/usr/bin/env python3
"""Generate Ride-the-Whale Terminal Intelligence with automated 1-year NSDL Sector & FPI flows."""

from __future__ import annotations

import calendar
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup
from curl_cffi import requests as creq
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FII_DII_CACHE = ROOT / "data" / "nse_fii_dii_history.csv"
NSDL_SECTOR_CACHE = ROOT / "data" / "nsdl_sector_fpi_history.csv"
INDIA_INDICES_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "official_daily_prices.csv.gz"
OUT_TERMINAL = ROOT / "src" / "data" / "terminalIntelligence.json"
OUT_CRISIS = ROOT / "src" / "data" / "crisisReplay.json"

sys.path.insert(0, str(SCRIPTS))
from generate_rrg_data import format_sharpely_date  # noqa: E402
from rrg_math import (  # noqa: E402
    classify_quadrant,
    compute_nifty500_phase_series,
    compute_rotation_analytics,
    compute_rrg_style_series,
    compute_stocks_above_dma_series,
    convert_to_usd,
)

STOCKS_500_CACHE = ROOT / "rrg-indian-indices" / "data" / "processed" / "nifty500_stocks_daily.csv.gz"
CONSTITUENTS_DIR = ROOT / "data"
INDIA_BOOTSTRAP_JSON = ROOT / "src" / "data" / "indianIndicesBootstrap.json"

INDEX_TO_INDUSTRIES: dict[str, list[str]] = {
    "NIFTY_FMCG": ["Fast Moving Consumer Goods"],
    "NIFTY_FINANCIAL_SERVICES": ["Financial Services"],
    "NIFTY_FINANCIAL_SERVICES_25_50": ["Financial Services"],
    "NIFTY_IT": ["Information Technology"],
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
    "NIFTY_REITS_REALTY": ["Realty"],
    "NIFTY_CONSUMER_DURABLES": ["Consumer Durables"],
    "NIFTY_CONSUMER_SERVICES": ["Consumer Services"],
    "NIFTY_INDIA_CONSUMPTION": ["Fast Moving Consumer Goods", "Consumer Services", "Consumer Durables"],
    "NIFTY_TELECOMMUNICATIONS": ["Telecommunication"],
    "NIFTY_CEMENT": ["Construction Materials"],
    "NIFTY_CONSTRUCTION": ["Construction"],
    "NIFTY_INFRASTRUCTURE": ["Construction", "Capital Goods", "Power"],
    "NIFTY_MEDIA": ["Media Entertainment & Publication"],
    "NIFTY_SERVICES_SECTOR": ["Services", "Financial Services", "Information Technology"],
    "NIFTY_COMMERCIAL_TRANSPORT_SERVICES": ["Services"],
}

PSU_BANK_SYMBOLS = {
    "BANKBARODA.NS", "BANKINDIA.NS", "MAHABANK.NS", "CANBK.NS", "CENTRALBK.NS",
    "IDBI.NS", "INDIANB.NS", "IOB.NS", "J&KBANK.NS", "PNB.NS", "SBIN.NS",
    "UCOBANK.NS", "UNIONBANK.NS",
}

INDEX_TO_SUB_INDUSTRIES: dict[str, list[str]] = {
    "NIFTY_BANK": ["Banks - Regional"],
    "NIFTY_INSURANCE": ["Insurance - Life", "Insurance - Diversified", "Insurance - Property & Casualty", "Insurance Brokers"],
    "NIFTY_HOUSING_FINANCE": ["Mortgage Finance"],
    "NIFTY_NBFC": ["Credit Services", "Mortgage Finance", "Asset Management", "Capital Markets", "Financial Data & Stock Exchanges"],
    "NIFTY_FINANCIAL_SERVICES_EX_BANK": ["Credit Services", "Mortgage Finance", "Asset Management", "Capital Markets", "Financial Data & Stock Exchanges", "Insurance - Life", "Insurance - Diversified", "Insurance - Property & Casualty", "Insurance Brokers"],
    "NIFTY_PHARMA": ["Drug Manufacturers - Specialty & Generic", "Drug Manufacturers - General", "Biotechnology"],
    "NIFTY_HOSPITALS": ["Medical Care Facilities", "Diagnostics & Research"],
    "NIFTY_RETAIL": ["Discount Stores", "Department Stores", "Specialty Retail", "Apparel Retail", "Internet Retail"],
}

MARKET_CAP_TO_LIST: dict[str, Path] = {
    "NIFTY_500": CONSTITUENTS_DIR / "nifty500_constituents.csv",
    "NIFTY_MIDCAP_150": CONSTITUENTS_DIR / "ind_niftymidcap150list.csv",
    "NIFTY_SMALLCAP_250": CONSTITUENTS_DIR / "ind_niftysmallcap250list.csv",
}

NSE_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"

FRED_SPECS: list[dict] = [
    {"id": "WALCL", "name": "Federal Reserve Balance Sheet", "section": "liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level", "delay": "2d lag"},
    {"id": "WTREGEN", "name": "US Treasury General Account (TGA)", "section": "liquidity", "freq": "Weekly", "units": "Mn USD", "transform": "level", "delay": "Weekly"},
    {"id": "RRPONTSYD", "name": "Fed Overnight Reverse Repo (RRP)", "section": "liquidity", "freq": "Daily", "units": "Bn USD", "transform": "level", "delay": "1d lag"},
    {"id": "M2SL", "name": "US M2 Money Supply", "section": "liquidity", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~3w lag"},
    {"id": "DGS10", "name": "US 10-Year Treasury Yield", "section": "liquidity", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "DFII10", "name": "US 10-Year TIPS Real Yield", "section": "liquidity", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "IRSTCI01INM156N", "name": "India Call Money / Policy Proxy Rate", "section": "liquidity", "freq": "Monthly", "units": "%", "transform": "level", "delay": "~1m lag (OECD/FRED)"},
    {"id": "CRDQINAPABIS", "name": "India Private Non-Financial Credit Growth", "section": "liquidity", "freq": "Quarterly", "units": "% YoY", "transform": "yoy_q", "delay": "Quarterly (BIS)"},
    {"id": "INDCPIALLMINMEI", "name": "India CPI All Items (OECD/FRED)", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "Lagged OECD series"},
    {"id": "CPIAUCSL", "name": "US Headline CPI Inflation", "section": "cycle", "freq": "Monthly", "units": "% YoY", "transform": "yoy", "delay": "~2w lag"},
    {"id": "T10Y2Y", "name": "US 10Y - 2Y Yield Curve Spread", "section": "stress", "freq": "Daily", "units": "%", "transform": "level", "delay": "1d lag"},
    {"id": "BAMLH0A0HYM2", "name": "US High-Yield Credit Spread (OAS)", "section": "stress", "freq": "Daily", "units": "%", "transform": "level", "delay": "1–2d lag"},
    {"id": "NFCI", "name": "Chicago Fed Financial Conditions (NFCI)", "section": "stress", "freq": "Weekly", "units": "Index", "transform": "level", "delay": "Weekly (Fri)"},
]

NSDL_SECTOR_TO_RRG: list[tuple[re.Pattern[str], list[str]]] = [
    (re.compile(r"financial|bank", re.I), ["NIFTY_FINANCIAL_SERVICES", "NIFTY_BANK", "NIFTY_PSU_BANK", "NIFTY_PRIVATE_BANK"]),
    (re.compile(r"information technology", re.I), ["NIFTY_IT"]),
    (re.compile(r"automobile", re.I), ["NIFTY_AUTO"]),
    (re.compile(r"oil.*gas", re.I), ["NIFTY_OIL_GAS", "NIFTY_ENERGY"]),
    (re.compile(r"healthcare", re.I), ["NIFTY_PHARMA", "NIFTY_HEALTHCARE"]),
    (re.compile(r"fast moving consumer", re.I), ["NIFTY_FMCG"]),
    (re.compile(r"consumer durables", re.I), ["NIFTY_CONSUMER_DURABLES"]),
    (re.compile(r"consumer services", re.I), ["NIFTY_INDIA_CONSUMPTION", "NIFTY_SERVICES_SECTOR"]),
    (re.compile(r"metals", re.I), ["NIFTY_METAL"]),
    (re.compile(r"realty", re.I), ["NIFTY_REALTY"]),
    (re.compile(r"capital goods", re.I), ["NIFTY_CAPITAL_GOODS", "NIFTY_INDIA_MANUFACTURING"]),
    (re.compile(r"construction|infrastructure", re.I), ["NIFTY_CONSTRUCTION", "NIFTY_INFRASTRUCTURE"]),
    (re.compile(r"chemicals", re.I), ["NIFTY_CHEMICALS"]),
    (re.compile(r"media", re.I), ["NIFTY_MEDIA"]),
    (re.compile(r"power|utilities", re.I), ["NIFTY_POWER"]),
    (re.compile(r"telecommunication", re.I), ["NIFTY_TELECOMMUNICATIONS"]),
    (re.compile(r"services$", re.I), ["NIFTY_SERVICES_SECTOR"]),
]


def _map_sector_rrg(sector_name: str) -> list[str]:
    matched: set[str] = set()
    for rx, ids in NSDL_SECTOR_TO_RRG:
        if rx.search(sector_name):
            matched.update(ids)
    return sorted(matched)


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


def _nse_session() -> requests.Session | None:
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": NSE_UA, "Accept": "application/json"})
        s.get("https://www.nseindia.com", timeout=12)
        return s
    except Exception:
        return None


def _parse_num(raw: str) -> int:
    s = raw.replace(",", "").strip()
    if not s or s == "-":
        return 0
    return int(round(float(s)))


def _fetch_nsdl_sector_fpi_1y(today_ts: pd.Timestamp) -> dict:
    """Incrementally fetch official NSDL Fortnightly Sector-wise FPI Equity flows across the past 1 year."""
    cached_df = pd.DataFrame()
    if NSDL_SECTOR_CACHE.exists():
        try:
            cached_df = pd.read_csv(NSDL_SECTOR_CACHE)
        except Exception:
            cached_df = pd.DataFrame()

    cached_dates = set(cached_df["fortnightEnd"].astype(str)) if not cached_df.empty else set()

    # Build candidate fortnight end dates covering the last 13 months (~26 fortnights)
    candidates: list[tuple[pd.Timestamp, str]] = []
    cur_m_start = today_ts.replace(day=1)
    months_abbrev = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for back in range(0, 14):
        dt_m = cur_m_start - pd.DateOffset(months=back)
        yr = dt_m.year
        mo = dt_m.month
        mname = months_abbrev[mo - 1]
        last_d = calendar.monthrange(yr, mo)[1]
        for day in (last_d, 15):
            cand_dt = pd.Timestamp(yr, mo, day)
            if cand_dt <= today_ts:
                slug = f"FIIInvestSector_{mname}{day:02d}{yr}.html"
                candidates.append((cand_dt, slug))

    new_rows: list[dict] = []
    for cand_dt, slug in candidates:
        iso_end = cand_dt.strftime("%Y-%m-%d")
        # Fetch if missing or if within last 35 days (allows capturing late publication)
        if iso_end in cached_dates and (today_ts - cand_dt).days > 35:
            continue
        url = f"https://www.fpi.nsdl.co.in/web/StaticReports/Fortnightly_Sector_wise_FII_Investment_Data/{slug}"
        try:
            r = creq.get(url, impersonate="chrome", timeout=12)
            if r.status_code != 200 or "Net Investment" not in r.text:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            trs = soup.find_all("tr")
            if len(trs) < 28:
                continue
            hdr0 = [td.get_text(" ", strip=True) for td in trs[0].find_all(["th", "td"])]
            cur_label = hdr0[4].replace("Net Investment ", "").strip() if len(hdr0) > 4 else iso_end
            for tr in trs[4:]:
                vals = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                if len(vals) == 98 and vals[0].isdigit():
                    new_rows.append({
                        "fortnightEnd": iso_end,
                        "periodLabel": cur_label,
                        "sector": vals[1].strip(),
                        "netEquityCr": _parse_num(vals[50]),
                        "prevNetEquityCr": _parse_num(vals[26]),
                        "aucEquityCr": _parse_num(vals[74]),
                    })
        except Exception:
            continue

    if new_rows:
        fresh_df = pd.DataFrame(new_rows)
        combined = pd.concat([cached_df, fresh_df], ignore_index=True) if not cached_df.empty else fresh_df
        combined = combined.drop_duplicates(subset=["fortnightEnd", "sector"], keep="last")
        NSDL_SECTOR_CACHE.parent.mkdir(parents=True, exist_ok=True)
        combined.to_csv(NSDL_SECTOR_CACHE, index=False)
    else:
        combined = cached_df

    if combined.empty:
        return {"fortnightsCount": 0, "periods": [], "sectors": []}

    combined = combined.sort_values(["fortnightEnd", "sector"])
    unique_dates = sorted(combined["fortnightEnd"].unique())[-24:]
    sub = combined[combined["fortnightEnd"].isin(unique_dates)].copy()

    period_labels = (
        sub[["fortnightEnd", "periodLabel"]]
        .drop_duplicates()
        .sort_values("fortnightEnd")
        .to_dict(orient="records")
    )

    sectors_out = []
    for sec_name, grp in sub.groupby("sector"):
        grp_s = grp.sort_values("fortnightEnd")
        vals = grp_s["netEquityCr"].tolist()
        aucs = grp_s["aucEquityCr"].tolist()
        latest_val = int(vals[-1])
        prev_val = int(vals[-2]) if len(vals) >= 2 else 0
        latest_auc = int(aucs[-1])
        m1 = int(sum(vals[-2:]))
        m3 = int(sum(vals[-6:]))
        m6 = int(sum(vals[-12:]))
        y1 = int(sum(vals[-24:]))
        pct_auc_1m = round((m1 / latest_auc) * 100.0, 2) if latest_auc > 0 else None
        pct_auc_3m = round((m3 / latest_auc) * 100.0, 2) if latest_auc > 0 else None
        sectors_out.append({
            "sector": str(sec_name),
            "matchedRrgIds": _map_sector_rrg(str(sec_name)),
            "latestPeriod": str(grp_s["periodLabel"].iloc[-1]),
            "latestFortnightEnd": str(grp_s["fortnightEnd"].iloc[-1]),
            "latestFortnightCr": latest_val,
            "prevFortnightCr": prev_val,
            "m1Cr": m1,
            "m3Cr": m3,
            "m6Cr": m6,
            "y1Cr": y1,
            "latestAucCr": latest_auc,
            "flowPctAuc1M": pct_auc_1m,
            "flowPctAuc3M": pct_auc_3m,
            "series": [
                {
                    "date": str(r["fortnightEnd"]),
                    "label": str(r["periodLabel"]),
                    "netCr": int(r["netEquityCr"]),
                    "aucCr": int(r["aucEquityCr"]),
                }
                for _, r in grp_s.iterrows()
            ],
        })

    sectors_out.sort(key=lambda x: x["latestFortnightCr"], reverse=True)
    return {
        "source": "NSDL Fortnightly Sector-wise FPI Reports",
        "fortnightsCount": len(unique_dates),
        "latestPeriod": period_labels[-1]["periodLabel"] if period_labels else "",
        "periods": period_labels,
        "sectors": sectors_out,
    }


def _fetch_nsdl_monthly_fpi_summary() -> tuple[list[dict], list[dict]]:
    """Fetch confirmed monthly calendar-year Equity FPI net flows & current-month daily Equity FPI flows from NSDL."""
    monthly_2026: list[dict] = []
    daily_mtd: list[dict] = []

    try:
        r_yr = creq.get("https://www.fpi.nsdl.co.in/web/Reports/Yearwise.aspx?RptType=6", impersonate="chrome", timeout=15)
        if r_yr.status_code == 200:
            soup = BeautifulSoup(r_yr.text, "html.parser")
            tables = soup.find_all("table")
            if len(tables) >= 2:
                for tr in tables[1].find_all("tr"):
                    vals = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                    if vals and vals[0] in (
                        "January", "February", "March", "April", "May", "June",
                        "July", "August", "September", "October", "November", "December"
                    ):
                        monthly_2026.append({
                            "month": f"{vals[0]} 2026",
                            "netEquityCr": _parse_num(vals[1]),
                        })
    except Exception:
        pass

    try:
        # Table 0 = Cash Investments (Debt/Equity/Hybrid); Table 1 = Derivatives (F&O) — strictly skipped.
        r_m = creq.get("https://www.fpi.nsdl.co.in/web/Reports/Monthly.aspx", impersonate="chrome", timeout=15)
        if r_m.status_code == 200:
            soup = BeautifulSoup(r_m.text, "html.parser")
            tables = soup.find_all("table")
            if tables:
                cur_date = None
                is_equity_row = False
                for tr in tables[0].find_all("tr"):
                    vals = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                    if len(vals) >= 6 and re.match(r"\d{2}-[A-Za-z]{3}-\d{4}", vals[0]):
                        cur_date = vals[0]
                        is_equity_row = vals[1].strip().lower() == "equity"
                    if cur_date and is_equity_row and vals and vals[0] == "Sub-total":
                        # Equity Cash Sub-total cols: ['Sub-total', gross_p, gross_s, net_inr_cr, ...]
                        if len(vals) >= 4:
                            try:
                                daily_mtd.append({
                                    "date": cur_date,
                                    "buyCr": round(float(vals[1].replace(",", "")), 2),
                                    "sellCr": round(float(vals[2].replace(",", "")), 2),
                                    "netEquityCr": round(float(vals[3].replace(",", "")), 2),
                                })
                                cur_date = None
                                is_equity_row = False
                            except ValueError:
                                cur_date = None
                                is_equity_row = False
    except Exception:
        pass

    NSDL_DAILY_CACHE = ROOT / "data" / "nsdl_daily_fpi_history.csv"
    existing_daily = pd.DataFrame()
    if NSDL_DAILY_CACHE.exists():
        try:
            existing_daily = pd.read_csv(NSDL_DAILY_CACHE)
        except Exception:
            existing_daily = pd.DataFrame()

    if daily_mtd:
        new_daily = pd.DataFrame(daily_mtd)
        merged_d = pd.concat([existing_daily, new_daily], ignore_index=True) if not existing_daily.empty else new_daily
        merged_d = merged_d.drop_duplicates(subset=["date"], keep="last")
        merged_d["_dt"] = pd.to_datetime(merged_d["date"], format="%d-%b-%Y", errors="coerce")
        merged_d = merged_d.sort_values("_dt").drop(columns=["_dt"]).tail(30)
        NSDL_DAILY_CACHE.parent.mkdir(parents=True, exist_ok=True)
        merged_d.to_csv(NSDL_DAILY_CACHE, index=False)
        daily_mtd = merged_d.to_dict(orient="records")
    elif not existing_daily.empty:
        daily_mtd = existing_daily.tail(30).to_dict(orient="records")

    return monthly_2026, daily_mtd


def _fetch_monthly_cash_fii_dii() -> list[dict]:
    """Fetch 24-month Cash Market (Equity-only, excludes F&O & Debt) FII Net & DII Net flows."""
    url = "https://fiianddiidata.com/fii-dii-monthly-data/"
    try:
        r = requests.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
            },
            timeout=12,
        )
        if r.status_code != 200:
            return []
        soup = BeautifulSoup(r.text, "html.parser")
        parsed: list[dict] = []
        month_order = {
            "January": 1, "February": 2, "March": 3, "April": 4,
            "May": 5, "June": 6, "July": 7, "August": 8,
            "September": 9, "October": 10, "November": 11, "December": 12,
        }
        for tbl in soup.find_all("table"):
            for tr in tbl.find_all("tr")[1:]:
                cells = [td.get_text(strip=True) for td in tr.find_all(["th", "td"])]
                if len(cells) < 3:
                    continue
                raw_label = cells[0]
                if "total" in raw_label.lower():
                    continue
                is_partial = "(" in raw_label
                clean_label = raw_label.split("(")[0].strip()
                parts = clean_label.split()
                if len(parts) != 2 or parts[0] not in month_order or not parts[1].isdigit():
                    continue
                m_num = month_order[parts[0]]
                y_num = int(parts[1])
                try:
                    fii_net = float(cells[1].replace(",", "").replace("+", "").strip())
                    dii_net = float(cells[2].replace(",", "").replace("+", "").strip())
                except Exception:
                    continue
                parsed.append({
                    "_sort": (y_num, m_num),
                    "month": clean_label,
                    "shortLabel": f"{parts[0][:3]} {parts[1][2:]}",
                    "fiiNetCr": round(fii_net, 2),
                    "diiNetCr": round(dii_net, 2),
                    "combinedNetCr": round(fii_net + dii_net, 2),
                    "isPartial": is_partial,
                })
        parsed.sort(key=lambda x: x["_sort"])
        for row in parsed:
            row.pop("_sort", None)
        return parsed
    except Exception:
        return []


def _fetch_moneycontrol_cash_fii_dii() -> list[dict]:
    """Fetch up to 30 trading days of Cash Market (Equity-only, excludes F&O & Debt) FII & DII flows."""
    url = "https://www.moneycontrol.com/markets/fii-dii-data/cash/"
    try:
        r = requests.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
            },
            timeout=12,
        )
        if r.status_code != 200:
            return []
        soup = BeautifulSoup(r.text, "html.parser")
        nd = soup.find("script", id="__NEXT_DATA__")
        if not nd or not nd.string:
            return []
        pp = json.loads(nd.string).get("props", {}).get("pageProps", {})
        rows = pp.get("FiiDiiData", {}).get("fiiDiiData", [])
        out: list[dict] = []
        for item in rows:
            iso = str(item.get("date", "")).strip()
            if not iso:
                continue
            try:
                dt_str = pd.to_datetime(iso).strftime("%d-%b-%Y")
            except Exception:
                continue
            def _num(val: object) -> float:
                return float(str(val or "0").replace(",", "").strip())
            out.append({
                "date": dt_str,
                "category": "FII/FPI",
                "buyValueCr": _num(item.get("fiiPurchase")),
                "sellValueCr": _num(item.get("fiiSales")),
                "netValueCr": _num(item.get("fiiNet")),
            })
            out.append({
                "date": dt_str,
                "category": "DII",
                "buyValueCr": _num(item.get("diiPurchase")),
                "sellValueCr": _num(item.get("diiSale")),
                "netValueCr": _num(item.get("diiNet")),
            })
        return out
    except Exception:
        return []


def _fetch_nse_fii_dii(sess: requests.Session | None) -> tuple[list[dict], list[dict]]:
    records: list[dict] = _fetch_moneycontrol_cash_fii_dii()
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


def _compute_universe_breadths() -> tuple[dict | None, dict[str, dict]]:
    """Compute 200-DMA stock breadth across Nifty 500, Nifty 50, Nifty Midcap 150, and Nifty Smallcap 250."""
    if not STOCKS_500_CACHE.exists():
        return None, {}

    df = pd.read_csv(STOCKS_500_CACHE, parse_dates=["Date"], index_col="Date").sort_index()
    # Forward-fill up to 3 trading days so 1-day-delayed REIT/BE tickers stay aligned on latest date
    df = df.ffill(limit=3)

    specs = [
        ("NIFTY_500", "NIFTY 500", 500, CONSTITUENTS_DIR / "nifty500_constituents.csv", "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"),
        ("NIFTY_50", "NIFTY 50", 50, CONSTITUENTS_DIR / "ind_nifty50list.csv", "https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv"),
        ("NIFTY_MIDCAP_150", "NIFTY MIDCAP 150", 150, CONSTITUENTS_DIR / "ind_niftymidcap150list.csv", "https://www.niftyindices.com/IndexConstituent/ind_niftymidcap150list.csv"),
        ("NIFTY_SMALLCAP_250", "NIFTY SMALLCAP 250", 250, CONSTITUENTS_DIR / "ind_niftysmallcap250list.csv", "https://www.niftyindices.com/IndexConstituent/ind_niftysmallcap250list.csv"),
    ]

    by_index: dict[str, dict] = {}
    for key, label, target_cnt, cache_path, url in specs:
        try:
            if not cache_path.exists():
                r = requests.get(url, headers={"User-Agent": NSE_UA}, timeout=12)
                if r.status_code == 200 and "Symbol" in r.text:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_text(r.text, encoding="utf-8")
            if not cache_path.exists():
                continue
            dfc = pd.read_csv(cache_path)
            syms = [f"{str(s).strip()}.NS" for s in dfc["Symbol"].dropna().tolist() if str(s).strip() and "DUMMY" not in str(s).upper()]
            cols = [c for c in syms if c in df.columns]
            if not cols:
                continue
            min_cov = max(1, min(25, len(cols) // 3))
            series = compute_stocks_above_dma_series(df[cols], window=200, min_coverage=min_cov)
            if not series:
                continue
            trimmed = series[-2520:]
            last = trimmed[-1]
            uneligible = max(0, target_cnt - int(last["evaluatedCount"]))
            disclosure = (
                f"Current {label} constituents backfilled up to 10Y; delisted historical members are absent (survivorship bias) "
                f"and recent listings join once >=200 trading days exist ({int(last['evaluatedCount'])} of {target_cnt} eligible on {last['date']}"
                + (f", {uneligible} listings/REITs <200d)." if uneligible > 0 else ").")
            )
            by_index[key] = {
                "universe": label,
                "dmaWindow": 200,
                "constituentCount": target_cnt,
                "latestDate": last["date"],
                "latestAboveCount": last["aboveCount"],
                "latestEvaluatedCount": last["evaluatedCount"],
                "source": "niftyindices.com + Yahoo Finance",
                "disclosure": disclosure,
                "series": trimmed,
            }
        except Exception:
            continue

    return by_index.get("NIFTY_500"), by_index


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
                        valuations.append({
                            "index": nm,
                            "last": round(float(last_px), 2) if pd.notna(last_px) else None,
                            "pe": round(float(pe), 2) if pd.notna(pe) else None,
                            "pb": round(float(pb), 2) if pd.notna(pb) else None,
                            "dy": round(float(dy), 2) if pd.notna(dy) else None,
                            "pctFrom52WHigh": round((float(last_px) / float(y_hi) - 1.0) * 100.0, 2) if pd.notna(last_px) and pd.notna(y_hi) and y_hi > 0 else None,
                            "source": "NSE allIndices",
                            "percentileNote": "Long-horizon historical P/E percentiles live in Sharpely / Trendlyne.",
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
            "disclosure": "Index-level breadth across 103 NSE indices; stock-level historical Nifty 500 constituents omitted to prevent survivorship bias.",
        }

    nifty500_200, by_index_200 = _compute_universe_breadths()

    b_out: dict = {"liveIndicesAd": [], "sectorIndexBreadth": index_breadth}
    if nifty500_200:
        b_out["nifty500Above200Dma"] = nifty500_200
    if by_index_200:
        b_out["byIndex"] = by_index_200
    return valuations, b_out


def _compute_rotation_intelligence(
    nsdl_sector_fpi: dict,
    regime_label: str,
    nifty500_phase: dict | None,
    india_vix: float | None,
    us_vix: float | None,
    usd_inr: float | None,
    brent_crude: float | None,
    fii_net_cr: float | None,
    dii_net_cr: float | None,
) -> dict | None:
    """Compute completed-bar Nifty 50 weekly rotation analytics + bottom-up sector breadth & NSDL FPI confirmation."""
    if not INDIA_BOOTSTRAP_JSON.exists():
        return None
    try:
        boot = json.loads(INDIA_BOOTSTRAP_JSON.read_text(encoding="utf-8"))
    except Exception:
        return None

    # Load constituent stocks & official index prices for real 50/200 DMA breadth + 4W 200-DMA weekly progression
    df_stocks = pd.DataFrame()
    sma200_mat = pd.DataFrame()
    above200_mat = pd.DataFrame()
    valid200_mat = pd.DataFrame()
    snap_4w_dates: list[pd.Timestamp] = []
    snap_4m_dates: list[pd.Timestamp] = []
    industry_syms: dict[str, list[str]] = {}
    sub_industry_syms: dict[str, list[str]] = {}
    midsmall_syms: set[str] = set()
    if STOCKS_500_CACHE.exists() and (CONSTITUENTS_DIR / "nifty500_constituents.csv").exists():
        df_stocks = pd.read_csv(STOCKS_500_CACHE, parse_dates=["Date"], index_col="Date").sort_index().ffill(limit=3)
        dfc = pd.read_csv(CONSTITUENTS_DIR / "nifty500_constituents.csv")
        for ind_name, grp in dfc.groupby("Industry"):
            syms = [f"{str(s).strip()}.NS" for s in grp["Symbol"].dropna().tolist() if f"{str(s).strip()}.NS" in df_stocks.columns]
            if syms:
                industry_syms[str(ind_name)] = syms
        if "SubIndustry" in dfc.columns:
            for sub_name, grp in dfc.groupby("SubIndustry"):
                syms = [f"{str(s).strip()}.NS" for s in grp["Symbol"].dropna().tolist() if f"{str(s).strip()}.NS" in df_stocks.columns]
                if syms:
                    sub_industry_syms[str(sub_name).strip()] = syms
        for cap_id in ("NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250"):
            cap_csv = MARKET_CAP_TO_LIST.get(cap_id)
            if cap_csv and cap_csv.exists():
                dfc_cap = pd.read_csv(cap_csv)
                midsmall_syms.update(
                    f"{str(s).strip()}.NS"
                    for s in dfc_cap["Symbol"].dropna().tolist()
                    if f"{str(s).strip()}.NS" in df_stocks.columns
                )

        # Precompute 200-DMA breadth at the 4 latest completed Friday weekly bars and 4 latest completed month-end bars
        sma200_mat = df_stocks.rolling(200, min_periods=200).mean()
        above200_mat = df_stocks > sma200_mat
        valid200_mat = sma200_mat.notna()
        ref_completed_ts: pd.Timestamp | None = None
        ref_completed_m_ts: pd.Timestamp | None = None
        for inst0 in boot.get("instruments", []):
            w0 = [p for p in inst0.get("seriesByBenchmark", {}).get("NIFTY_50", {}).get("weekly", []) if not p.get("isPartial")]
            if w0 and ref_completed_ts is None:
                dt_clean = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", str(w0[-1].get("date", "")))
                try:
                    ref_completed_ts = pd.Timestamp(dt_clean)
                except Exception:
                    pass
            m0 = [p for p in inst0.get("seriesByBenchmark", {}).get("NIFTY_50", {}).get("monthly", []) if not p.get("isPartial")]
            if m0 and ref_completed_m_ts is None:
                dt_clean_m = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", str(m0[-1].get("date", "")))
                try:
                    ref_completed_m_ts = pd.Timestamp(dt_clean_m)
                except Exception:
                    pass
            if ref_completed_ts is not None and ref_completed_m_ts is not None:
                break
        if ref_completed_ts is None:
            ref_completed_ts = pd.Timestamp(df_stocks.index[-1])
        if ref_completed_m_ts is None:
            ref_completed_m_ts = pd.Timestamp(df_stocks.index[-1])
        w_fris = [d for d in df_stocks.resample("W-FRI").last().dropna(how="all").index if d <= ref_completed_ts][-4:]
        for fdt in w_fris:
            le_dates = df_stocks.index[df_stocks.index <= fdt]
            if len(le_dates):
                snap_4w_dates.append(pd.Timestamp(le_dates[-1]))
        m_ends = [d for d in df_stocks.resample("ME").last().dropna(how="all").index if d <= ref_completed_m_ts][-4:]
        for mdt in m_ends:
            le_dates = df_stocks.index[df_stocks.index <= mdt]
            if len(le_dates):
                snap_4m_dates.append(pd.Timestamp(le_dates[-1]))

    df_idx = pd.DataFrame()
    if INDIA_INDICES_CACHE.exists():
        df_idx = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()

    # Map NSDL sector flows by matched India RRG index id
    nsdl_by_rrg: dict[str, dict] = {}
    for row in nsdl_sector_fpi.get("sectors", []):
        for rrg_id in row.get("matchedRrgIds", []):
            if rrg_id not in nsdl_by_rrg:
                nsdl_by_rrg[rrg_id] = row

    def _breadth_trail(snap_dates: list[pd.Timestamp], valid_cols: list[str]) -> tuple[list[dict] | None, float | None, float | None]:
        if not snap_dates or not valid_cols:
            return None, None, None
        pts: list[dict] = []
        for dt in snap_dates:
            v_row = valid200_mat.loc[dt, valid_cols]
            a_row = above200_mat.loc[dt, valid_cols]
            cnt_d = int(v_row.sum())
            if cnt_d > 0:
                pct_d = round(float(a_row[v_row].sum()) / cnt_d * 100.0, 1)
                pts.append({"date": format_sharpely_date(dt), "pct": pct_d})
        if not pts:
            return None, None, None
        return pts, pts[-1]["pct"], round(pts[-1]["pct"] - pts[0]["pct"], 1)

    def sector_metrics(
        syms: list[str], cap_col: str
    ) -> dict[str, Any]:
        if df_stocks.empty or not syms:
            cap_4w = None
            if cap_col in df_idx.columns:
                sc = df_idx[cap_col].dropna()
                if len(sc) > 20:
                    cap_4w = round((float(sc.iloc[-1]) / float(sc.iloc[-21]) - 1.0) * 100.0, 2)
            return {
                "cnt": None, "p50": None, "p200": None,
                "hist200_4w": None, "delta_4w": None,
                "p200_m": None, "hist200_4m": None, "delta_4m": None,
                "ew4w": None, "cap4w": cap_4w, "spread4w": None,
            }

        valid_cols = [c for c in syms if c in df_stocks.columns]
        sub = df_stocks[valid_cols]
        above50, eval50, above200, eval200 = 0, 0, 0, 0
        ew_rets: list[float] = []
        for col in sub.columns:
            s = sub[col].dropna()
            if len(s) >= 50:
                eval50 += 1
                if float(s.iloc[-1]) > float(s.rolling(50).mean().iloc[-1]):
                    above50 += 1
            if len(s) >= 200:
                eval200 += 1
                if float(s.iloc[-1]) > float(s.rolling(200).mean().iloc[-1]):
                    above200 += 1
            if len(s) > 20:
                ew_rets.append((float(s.iloc[-1]) / float(s.iloc[-21]) - 1.0) * 100.0)

        p50 = round((above50 / eval50) * 100.0, 1) if eval50 else None
        p200 = round((above200 / eval200) * 100.0, 1) if eval200 else None

        hist_200_4w, p200_w, p200_delta_4w = _breadth_trail(snap_4w_dates, valid_cols)
        if p200_w is not None:
            p200 = p200_w
        hist_200_4m, p200_m, p200_delta_4m = _breadth_trail(snap_4m_dates, valid_cols)

        ew_4w = round(float(np.mean(ew_rets)), 2) if ew_rets else None
        cap_4w = None
        if cap_col in df_idx.columns:
            sc = df_idx[cap_col].dropna()
            if len(sc) > 20:
                cap_4w = round((float(sc.iloc[-1]) / float(sc.iloc[-21]) - 1.0) * 100.0, 2)
        spread = round(ew_4w - cap_4w, 2) if (ew_4w is not None and cap_4w is not None) else None
        return {
            "cnt": len(sub.columns), "p50": p50, "p200": p200,
            "hist200_4w": hist_200_4w, "delta_4w": p200_delta_4w,
            "p200_m": p200_m, "hist200_4m": hist_200_4m, "delta_4m": p200_delta_4m,
            "ew4w": ew_4w, "cap4w": cap_4w, "spread4w": spread,
        }

    featured_caps = {"NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250"}
    featured_etfs = {"GOLD_BEES", "SILVER_BEES"}
    rows: list[dict] = []
    as_of_completed = ""

    for inst in boot.get("instruments", []):
        iid = inst.get("id", "")
        wl = inst.get("watchlist", "")
        is_sector = inst.get("assetType") == "Index" and wl == "Sectoral"
        is_cap = iid in featured_caps
        is_etf = iid in featured_etfs
        if not (is_sector or is_cap or is_etf):
            continue

        w_pts = inst.get("seriesByBenchmark", {}).get("NIFTY_50", {}).get("weekly", [])
        rot = compute_rotation_analytics(w_pts)
        if not rot:
            continue
        as_of_completed = as_of_completed or rot["asOfCompletedDate"]

        syms: list[str] = []
        if iid in MARKET_CAP_TO_LIST and MARKET_CAP_TO_LIST[iid].exists():
            dfc_cap = pd.read_csv(MARKET_CAP_TO_LIST[iid])
            syms = [f"{str(s).strip()}.NS" for s in dfc_cap["Symbol"].dropna().tolist() if f"{str(s).strip()}.NS" in df_stocks.columns]
        elif iid == "NIFTY_PSU_BANK":
            syms = [s for s in sub_industry_syms.get("Banks - Regional", []) if s in PSU_BANK_SYMBOLS]
        elif iid == "NIFTY_PRIVATE_BANK":
            syms = [s for s in sub_industry_syms.get("Banks - Regional", []) if s not in PSU_BANK_SYMBOLS]
        elif iid == "NIFTY_MIDSMALL_HEALTHCARE":
            syms = [s for s in industry_syms.get("Healthcare", []) if s in midsmall_syms]
        elif iid == "NIFTY_MIDSMALL_FINANCIAL_SERVICES":
            syms = [s for s in industry_syms.get("Financial Services", []) if s in midsmall_syms]
        elif iid == "NIFTY_MIDSMALL_IT_TELECOM":
            base = industry_syms.get("Information Technology", []) + industry_syms.get("Telecommunication", [])
            syms = [s for s in dict.fromkeys(base) if s in midsmall_syms]
        elif iid in INDEX_TO_SUB_INDUSTRIES:
            for sub_nm in INDEX_TO_SUB_INDUSTRIES[iid]:
                syms.extend(sub_industry_syms.get(sub_nm, []))
            syms = list(dict.fromkeys(syms))
        elif iid in INDEX_TO_INDUSTRIES:
            for ind_nm in INDEX_TO_INDUSTRIES[iid]:
                syms.extend(industry_syms.get(ind_nm, []))
            syms = list(dict.fromkeys(syms))

        sm = sector_metrics(syms, iid)
        nsdl = nsdl_by_rrg.get(iid)
        rows.append({
            "id": iid,
            "shortCode": inst.get("shortCode", iid),
            "name": inst.get("name", iid),
            "category": "Market Cap" if is_cap else ("Asset Class ETF" if is_etf else "Sector"),
            **rot,
            "constituentCount": sm["cnt"],
            "pctAbove50Dma": sm["p50"],
            "pctAbove200Dma": sm["p200"],
            "pctAbove200Dma4w": sm["hist200_4w"],
            "pctAbove200DmaDelta4w": sm["delta_4w"],
            "pctAbove200DmaMonthly": sm["p200_m"],
            "pctAbove200Dma4m": sm["hist200_4m"],
            "pctAbove200DmaDelta4m": sm["delta_4m"],
            "equalWeight4wPct": sm["ew4w"],
            "capWeight4wPct": sm["cap4w"],
            "equalVsCap4wPct": sm["spread4w"],
            "nsdlSector": nsdl.get("sector") if nsdl else None,
            "nsdlLatest1FCr": nsdl.get("latestFortnightCr") if nsdl else None,
            "nsdlM3Cr": nsdl.get("m3Cr") if nsdl else None,
            "nsdlLatestPeriod": nsdl.get("latestPeriod") if nsdl else None,
        })

    # Rank constructively: Improving/Leading Northeast rotations & strong 50D breadth first
    q_rank = {"Leading": 0, "Improving": 1, "Weakening": 2, "Lagging": 3}
    rows.sort(
        key=lambda r: (
            0 if r["patterns"] and any("Transition" in p or "Leading" in p or "Turn" in p or "NE" in p for p in r["patterns"]) else 1,
            q_rank.get(r["quadrant"], 9),
            -(1 if 0.0 <= r["headingDeg"] <= 90.0 else 0),
            -(r["pctAbove200Dma"] or -1.0),
            -r["rsMomentum"],
        )
    )

    by_id = {r["id"]: r for r in rows}
    monthly_by_id: dict[str, dict] = {}
    monthly_as_of = ""
    for inst in boot.get("instruments", []):
        iid = inst.get("id", "")
        if iid not in by_id:
            continue
        m_pts = inst.get("seriesByBenchmark", {}).get("NIFTY_50", {}).get("monthly", [])
        m_rot = compute_rotation_analytics(m_pts, unit="m")
        if m_rot:
            monthly_as_of = monthly_as_of or m_rot["asOfCompletedDate"]
            m_rot["pctAbove200Dma"] = by_id[iid].get("pctAbove200Dma")
            monthly_by_id[iid] = m_rot

    mid = monthly_by_id.get("NIFTY_MIDCAP_150")
    sml = monthly_by_id.get("NIFTY_SMALLCAP_250")
    fmcg = monthly_by_id.get("NIFTY_FMCG")
    gold = monthly_by_id.get("GOLD_BEES")
    silver = monthly_by_id.get("SILVER_BEES")

    cyclical_ids = ["NIFTY_AUTO", "NIFTY_METAL", "NIFTY_REALTY", "NIFTY_BANK", "NIFTY_INDIA_MANUFACTURING", "NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250"]
    defensive_ids = ["NIFTY_FMCG", "NIFTY_PHARMA", "GOLD_BEES", "SILVER_BEES"]
    cyc_strong = sum(1 for cid in cyclical_ids if cid in monthly_by_id and monthly_by_id[cid]["quadrant"] in ("Leading", "Improving"))
    def_ne_or_lead = sum(
        1 for did in defensive_ids
        if did in monthly_by_id and (monthly_by_id[did]["quadrant"] in ("Leading", "Improving") and 0.0 <= monthly_by_id[did]["headingDeg"] <= 90.0)
    )
    sml_in_lag = sml is not None and sml["quadrant"] == "Lagging"
    sml_in_lead = sml is not None and sml["quadrant"] in ("Leading", "Improving")
    gold_weak = gold is None or gold["quadrant"] in ("Weakening", "Lagging")

    if cyc_strong >= 3 and sml_in_lead and gold_weak:
        rot_char_label = "Risk-On"
        rot_char_meaning = "Cyclicals + Mid/Smallcaps beat Nifty 50 while Gold trails."
    elif (def_ne_or_lead >= 2 or not gold_weak) and sml_in_lag:
        rot_char_label = "Risk-Off"
        rot_char_meaning = "Gold/Silver & Defensives lead while Smallcaps lag Nifty 50."
    elif cyc_strong >= 3 and not sml_in_lag:
        rot_char_label = "Mild Risk-On"
        rot_char_meaning = "Cyclical sectors are constructive, while Smallcaps are mixed."
    else:
        rot_char_label = "Neutral / Mixed"
        rot_char_meaning = "Balanced tape with no clear Risk-On or Risk-Off leadership."

    cyc_bits = []
    if mid:
        cyc_bits.append(f"Midcap 150 {mid['transition']} ({mid['headingDeg']:.0f}° {mid['compass']})")
    if sml:
        b200_s = f", {sml['pctAbove200Dma']:.0f}% >200D" if sml.get("pctAbove200Dma") is not None else ""
        cyc_bits.append(f"Smallcap 250 {sml['transition']} ({sml['headingDeg']:.0f}° {sml['compass']}{b200_s})")
    def_bits = []
    if fmcg:
        def_bits.append(f"FMCG {fmcg['transition']} ({fmcg['headingDeg']:.0f}° {fmcg['compass']})")
    if gold:
        def_bits.append(f"Gold BeES {gold['transition']} ({gold['headingDeg']:.0f}° {gold['compass']})")
    if silver:
        def_bits.append(f"Silver BeES {silver['transition']} ({silver['headingDeg']:.0f}° {silver['compass']})")

    return {
        "benchmark": "NIFTY 50",
        "methodology": "Independent RRG-style approximation (10/30 SMA RS-Ratio, 9 SMA RS-Momentum vs Nifty 50; completed weekly bars only; North = 0 deg clockwise). Relative strength ≠ verified institutional flow.",
        "asOfCompletedDate": as_of_completed,
        "externalChecks": [
            "Earnings Revisions (Sharpely / Trendlyne)",
            "Delivery Volume % (NSE quote / Trendlyne)",
            "Quarterly FII/DII Shareholding Changes (Sharpely / Trendlyne)",
        ],
        "macroConfirmation": {
            "regimeLabel": regime_label,
            "marketPhase": nifty500_phase.get("currentPhase", "Unavailable") if nifty500_phase else "Unavailable",
            "indiaVix": india_vix,
            "usVix": us_vix,
            "usdInr": usd_inr,
            "brentCrude": brent_crude,
            "nseFiiNetCr": fii_net_cr,
            "nseDiiNetCr": dii_net_cr,
        },
        "rotationCharacter": {
            "label": rot_char_label,
            "meaning": rot_char_meaning,
            "timeframe": "Monthly RRG",
            "asOfCompletedDate": monthly_as_of or as_of_completed,
            "cyclicalSummary": " · ".join(cyc_bits) or "Cyclicals neutral",
            "defensiveSummary": " · ".join(def_bits) or "Defensives neutral",
            "note": "Evaluated on Monthly RRG (completed month bars) to separate multi-month Risk-On vs Risk-Off structure from weekly sector moves.",
        },
        "sectors": rows,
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
    sess = _nse_session()

    raw_fred: dict[str, pd.Series] = {}
    for spec in FRED_SPECS:
        try:
            raw_fred[spec["id"]] = _fetch_fred_series(spec["id"])
        except Exception:
            raw_fred[spec["id"]] = pd.Series(dtype=float, name=spec["id"])
    # Fetch FEDFUNDS strictly for Crisis Replay historical snapshots
    try:
        raw_fred["FEDFUNDS"] = _fetch_fred_series("FEDFUNDS")
    except Exception:
        raw_fred["FEDFUNDS"] = pd.Series(dtype=float, name="FEDFUNDS")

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
            "limitations": "Official FRED archive.",
            "latestValue": val,
            "priorValue": prev,
            "delta": round(val - prev, 3),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 3)} for d, v in tail.items()],
        }
        indicators.append(entry)
        latest_map[sid] = entry

    if not raw_fred["WALCL"].empty and not raw_fred["WTREGEN"].empty and not raw_fred["RRPONTSYD"].empty:
        df_liq = pd.concat([raw_fred["WALCL"] / 1000.0, raw_fred["WTREGEN"] / 1000.0, raw_fred["RRPONTSYD"]], axis=1, sort=True).ffill().dropna()
        net_liq = (df_liq.iloc[:, 0] - df_liq.iloc[:, 1] - df_liq.iloc[:, 2]).rename("NET_LIQ")
        v_liq = round(float(net_liq.iloc[-1]), 1)
        p_liq = round(float(net_liq.iloc[-14]), 1) if len(net_liq) > 14 else v_liq
        obs_l = pd.Timestamp(net_liq.index[-1]).strftime("%Y-%m-%d")
        liq_entry = {
            "id": "US_NET_LIQUIDITY",
            "name": "US Net Liquidity (13W Δ Tide)",
            "section": "liquidity",
            "freq": "Weekly",
            "units": "Bn USD",
            "source": "Derived (Fed − TGA − RRP)",
            "reportingPeriod": obs_l,
            "publicationDate": obs_l,
            "observationDate": obs_l,
            "delay": "2–5d weekly release",
            "freshness": "Live (Derived)",
            "limitations": "USD reserve liquidity tide across Fed/TGA/RRP.",
            "latestValue": v_liq,
            "priorValue": p_liq,
            "delta": round(v_liq - p_liq, 1),
            "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 1)} for d, v in net_liq.iloc[-60:].items()],
        }
        indicators.insert(0, liq_entry)
        latest_map["US_NET_LIQUIDITY"] = liq_entry

    for wb_id, local_id, name in [
        ("NY.GDP.MKTP.KD.ZG", "WB_INDIA_GDP", "India Real GDP Growth (Annual)"),
        ("FP.CPI.TOTL.ZG", "WB_INDIA_CPI", "India CPI Inflation (Annual)"),
    ]:
        try:
            pts = _fetch_world_bank_indicator(wb_id)
            if pts:
                last_p, prev_p = pts[-1], pts[-2] if len(pts) > 1 else pts[-1]
                indicators.append({
                    "id": local_id, "name": name, "section": "cycle", "freq": "Annual", "units": "% YoY",
                    "source": "World Bank WDI", "reportingPeriod": last_p["year"], "publicationDate": last_p["date"],
                    "observationDate": last_p["date"], "delay": "Annual release", "freshness": "Delayed (Annual)",
                    "limitations": "Annual WDI benchmark.", "latestValue": last_p["value"], "priorValue": prev_p["value"],
                    "delta": round(last_p["value"] - prev_p["value"], 2),
                    "series": [{"date": p["date"], "value": p["value"]} for p in pts],
                })
        except Exception:
            pass

    mkt_hist: dict[str, pd.Series] = {}
    for sym in ["^VIX", "^INDIAVIX", "BZ=F", "DX-Y.NYB", "INR=X", "^NSEI", "^CRSLDX"]:
        try:
            h = yf.Ticker(sym).history(period="11y" if sym == "^CRSLDX" else "2y", auto_adjust=True)
            if not h.empty:
                s = h["Close"].copy()
                s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
                mkt_hist[sym] = s.dropna()
        except Exception:
            pass

    n500_daily = mkt_hist.get("^CRSLDX", pd.Series(dtype=float)).copy()
    if INDIA_INDICES_CACHE.exists():
        try:
            df_ind = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=["date"], index_col="date").sort_index()
            if "NIFTY_500" in df_ind.columns:
                off_n500 = df_ind["NIFTY_500"].dropna()
                if not off_n500.empty:
                    n500_daily = n500_daily.combine_first(off_n500)
                    n500_daily.loc[off_n500.index] = off_n500
                    n500_daily = n500_daily.sort_index().dropna()
        except Exception:
            pass
    nifty500_phase = compute_nifty500_phase_series(n500_daily) if not n500_daily.empty else None

    for sym, name, sec, unit in [
        ("DX-Y.NYB", "US Dollar Index (DXY)", "liquidity", "Index"),
        ("INR=X", "USD / INR Exchange Rate", "liquidity", "INR per USD"),
        ("BZ=F", "Brent Crude Oil Futures", "liquidity", "USD/bbl"),
    ]:
        s = mkt_hist.get(sym, pd.Series(dtype=float))
        if not s.empty:
            val = round(float(s.iloc[-1]), 2)
            prev = round(float(s.iloc[-22]), 2) if len(s) > 22 else val
            obs_s = pd.Timestamp(s.index[-1]).strftime("%Y-%m-%d")
            indicators.append({
                "id": sym, "name": name, "section": sec, "freq": "Daily", "units": unit,
                "source": "Yahoo Finance", "reportingPeriod": obs_s, "publicationDate": obs_s,
                "observationDate": obs_s, "delay": "Real-time / EOD", "freshness": "Live",
                "limitations": "Futures reflect front-month roll." if "=" in sym else "Spot market FX quote.",
                "latestValue": val, "priorValue": prev, "delta": round(val - prev, 2),
                "series": [{"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in s.iloc[-60:].items()],
            })

    # Automated NSDL 1-Year Sector-Wise FPI + Monthly/Daily FPI + NSE Daily FII/DII
    nsdl_sector_fpi = _fetch_nsdl_sector_fpi_1y(today_ts)
    nsdl_monthly_2026, nsdl_daily_mtd = _fetch_nsdl_monthly_fpi_summary()
    fii_hist, fii_horizons = _fetch_nse_fii_dii(sess)

    # Global & Indian Risk-Off Triggers + Valuations + Breadth
    global_stress = []
    if "^VIX" in mkt_hist:
        v = round(float(mkt_hist["^VIX"].iloc[-1]), 2)
        global_stress.append({"id": "VIX", "name": "US CBOE VIX", "value": v, "units": "pts", "status": _stress_level(v, 18, 25, 35), "observationDate": str(mkt_hist["^VIX"].index[-1].date()), "thresholds": "Normal <18 | Monitor 18–25 | Elevated 25–35 | Severe >35", "source": "Yahoo Finance"})
    if "BAMLH0A0HYM2" in latest_map:
        hy = latest_map["BAMLH0A0HYM2"]
        global_stress.append({"id": "HY_OAS", "name": "US High-Yield Credit Spread", "value": hy["latestValue"], "units": "%", "status": _stress_level(hy["latestValue"], 4.0, 5.5, 7.5), "observationDate": hy["observationDate"], "thresholds": "Normal <4% | Monitor 4–5.5% | Elevated 5.5–7.5% | Severe >7.5%", "source": "FRED"})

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

    hy_v = latest_map.get("BAMLH0A0HYM2", {}).get("latestValue", 3.5)
    vix_v = float(mkt_hist["^VIX"].iloc[-1]) if "^VIX" in mkt_hist else 18.0
    liq_d = latest_map.get("US_NET_LIQUIDITY", {}).get("delta", 0.0)
    b50 = breadth.get("sectorIndexBreadth", {}).get("pctAbove50Dma")
    nifty_pe = next((v["pe"] for v in valuations if v["index"] == "NIFTY 50" and v["pe"] is not None), None)
    latest_fii = next((x for x in reversed(fii_hist) if "FII" in x["category"]), None)

    stress_elev = sum(1 for x in global_stress + indian_stress if x["status"] in ("Elevated Stress", "Severe Stress"))
    mon_cnt = sum(1 for x in global_stress + indian_stress if x["status"] == "Monitor")

    n500_b = breadth.get("nifty500Above200Dma")
    b_pct = round((n500_b["latestAboveCount"] / n500_b["latestEvaluatedCount"]) * 100.0, 1) if n500_b else b50
    top_nsdl_in = [f"{s['sector']} ({s['latestFortnightCr']:+,} Cr)" for s in nsdl_sector_fpi.get("sectors", [])[:2]]
    pillar_assessments = [
        {"pillar": "Global & US Liquidity", "status": "Expanding" if liq_d > 50 else ("Contracting" if liq_d < -50 else "Neutral / Steady"), "detail": f"US Net Liquidity 13W Δ: {liq_d:+.1f} Bn USD."},
        {"pillar": "Global & Indian Stress", "status": "Elevated" if stress_elev > 0 else ("Mixed / Monitor" if mon_cnt > 0 else "Benign"), "detail": f"VIX {vix_v:.2f}, India VIX {indian_stress[0]['value'] if indian_stress else 'N/A'}, HY OAS {hy_v:.2f}%."},
        {"pillar": "Foreign & Sector Capital Flows", "status": "FII Supportive" if (latest_fii and latest_fii["netValueCr"] > 0) else "Mixed / Outflow Caution", "detail": f"NSE FII ({latest_fii['date'] if latest_fii else 'N/A'}): {latest_fii['netValueCr'] if latest_fii else 'N/A'} Cr · Top NSDL Sector FPI ({nsdl_sector_fpi.get('latestPeriod','')}): {', '.join(top_nsdl_in) or 'N/A'}."},
        {"pillar": "Market Breadth (Nifty 500 > 200 DMA)", "status": "Broad" if (b_pct is not None and b_pct >= 55) else ("Narrow" if (b_pct is not None and b_pct < 35) else "Selective / Mixed"), "detail": f"{n500_b['latestAboveCount']}/{n500_b['constituentCount']} stocks ({b_pct}%) above 200 DMA." if n500_b else f"NSE Index Breadth >50DMA: {b50}%."},
        {"pillar": "Valuations", "status": "Moderate-to-Elevated" if (nifty_pe and nifty_pe >= 22) else "Reasonable", "detail": f"Nifty 50 P/E: {nifty_pe or 'Unavailable'}."},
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

    latest_dii = next((x for x in reversed(fii_hist) if "DII" in x["category"]), None)
    rotation_intel = _compute_rotation_intelligence(
        nsdl_sector_fpi=nsdl_sector_fpi,
        regime_label=regime_label,
        nifty500_phase=nifty500_phase,
        india_vix=indian_stress[0]["value"] if indian_stress and indian_stress[0]["id"] == "INDIAVIX" else None,
        us_vix=round(vix_v, 2) if "^VIX" in mkt_hist else None,
        usd_inr=round(float(mkt_hist["INR=X"].iloc[-1]), 2) if "INR=X" in mkt_hist else None,
        brent_crude=round(float(mkt_hist["BZ=F"].iloc[-1]), 2) if "BZ=F" in mkt_hist else None,
        fii_net_cr=latest_fii["netValueCr"] if latest_fii else None,
        dii_net_cr=latest_dii["netValueCr"] if latest_dii else None,
    )

    terminal_payload = {
        "asOfDate": format_sharpely_date(today_ts),
        "indicators": indicators,
        "unavailableEconomicCycle": [
            {"name": "Indian Manufacturing & Services PMI", "status": "Unavailable Free", "note": "Proprietary S&P Global / HSBC releases."},
            {"name": "RBI Repo Rate & Daily LAF / Banking Liquidity", "status": "Unavailable Auto-API", "note": "RBI DBIE portal requires manual export; FRED call-money proxy shown."},
            {"name": "India Monthly GST Collections & Consensus Earnings Growth", "status": "Unavailable Free", "note": "PIB monthly GST notes / Trendlyne & Sharpely tools."},
        ],
        "institutionalFlows": {
            "fiiDiiDaily": fii_hist[-60:],
            "cumulativeHorizons": fii_horizons,
            "monthlyCashComparison": _fetch_monthly_cash_fii_dii(),
            "nsdlSectorFpi": nsdl_sector_fpi,
            "nsdlMonthly2026": nsdl_monthly_2026,
            "nsdlDailyMtd": nsdl_daily_mtd,
            "unavailable": [
                {"name": "Global Equity Fund Flows (DM / EM) & India Offshore ETFs", "status": "Unavailable Free", "note": "EPFR commercial database; World RRG reflects relative return rotation, not fund creations."},
                {"name": "AMFI Monthly Category/SIP Flows & Gold/Silver ETF Net Flows", "status": "PDF Only", "note": "AMFI publishes monthly category summaries without a structured JSON API."},
                {"name": "WGC Central Bank Gold Purchases & Earnings Revisions", "status": "External / Paid", "note": "Track earnings upgrades/downgrades directly inside Sharpely & Trendlyne."},
            ],
        },
        "marketRisk": {
            "globalStress": global_stress,
            "indianStress": indian_stress,
            "breadth": breadth,
            "valuations": valuations,
            "earningsRiskNote": "Corporate EPS revisions & upgrades/downgrades live externally inside Trendlyne / Sharpely.",
            "regimeLabel": regime_label,
            "pillarAssessments": pillar_assessments,
            "contradictions": contradictions,
            "uncertainties": [
                "NSDL Fortnightly Sectoral FPI captures custodian-reported equity flows twice a month (~3–5d publication lag).",
                "Capital allocation trade-offs include retaining cash or reinvesting in Zenith Homes — business reinvestment carries operating, occupancy, and illiquidity risk (not risk-free).",
            ],
        },
        "nifty500Phase": nifty500_phase,
        "rotationIntelligence": rotation_intel,
    }
    OUT_TERMINAL.write_text(json.dumps(terminal_payload, separators=(",", ":")), encoding="utf-8")

    # 5 Historical Crises (strict <= dt, USD-normalized vs S&P 500)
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
    long_df = long_df.loc[long_df.index.day_of_week < 5].ffill(limit=5)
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
            sub = tr.loc[tr.index <= dt].dropna() if not tr.empty else pd.Series(dtype=float)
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
    print(f"Generated terminalIntelligence: NSDL sectors={len(nsdl_sector_fpi.get('sectors', []))}, fortnights={nsdl_sector_fpi.get('fortnightsCount', 0)}, monthly2026={len(nsdl_monthly_2026)}, dailyMtd={len(nsdl_daily_mtd)}")


if __name__ == "__main__":
    main()
