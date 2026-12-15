#!/usr/bin/env python3
"""Generate Sharpely UI bootstrap JSON from rrg-indian-indices official data."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from incremental_cache import serialize_cache
import requests

ROOT = Path(__file__).resolve().parents[1]
ENGINE_ROOT = ROOT / "rrg-indian-indices"
CACHE_PATH = ENGINE_ROOT / "data" / "processed" / "official_daily_prices.csv.gz"
STOCKS_CACHE_PATH = ENGINE_ROOT / "data" / "processed" / "india_stocks_daily.csv.gz"
NSE_BASE = "https://www.niftyindices.com"
NSE_HISTORY_URL = f"{NSE_BASE}/BackPage/getHistoricaldatatabletoString"
NSE_CATALOG_URL = f"{NSE_BASE}/BackPage/gethistoricaltypeindexdata"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36",
    "Referer": f"{NSE_BASE}/reports/historical-data",
}
sys.path.insert(0, str(ROOT / "scripts"))

from rrg_math import compute_rrg_style_series  # noqa: E402

STARTER_STOCKS = [
    # FMCG Leaders
    ("ITC.NS", "ITC Ltd.", "FMCG Leaders"),
    ("HINDUNILVR.NS", "Hindustan Unilever Ltd.", "FMCG Leaders"),
    ("NESTLEIND.NS", "Nestle India Ltd.", "FMCG Leaders"),
    ("BRITANNIA.NS", "Britannia Industries Ltd.", "FMCG Leaders"),
    ("TATACONSUM.NS", "Tata Consumer Products Ltd.", "FMCG Leaders"),
    ("VBL.NS", "Varun Beverages Ltd.", "FMCG Leaders"),
    # Banking & Finance
    ("HDFCBANK.NS", "HDFC Bank Ltd.", "Banking & Finance"),
    ("ICICIBANK.NS", "ICICI Bank Ltd.", "Banking & Finance"),
    ("SBIN.NS", "State Bank of India", "Banking & Finance"),
    ("AXISBANK.NS", "Axis Bank Ltd.", "Banking & Finance"),
    ("KOTAKBANK.NS", "Kotak Mahindra Bank Ltd.", "Banking & Finance"),
    ("BAJFINANCE.NS", "Bajaj Finance Ltd.", "Banking & Finance"),
    # IT Leaders
    ("TCS.NS", "Tata Consultancy Services Ltd.", "IT Leaders"),
    ("INFY.NS", "Infosys Ltd.", "IT Leaders"),
    ("HCLTECH.NS", "HCL Technologies Ltd.", "IT Leaders"),
    ("WIPRO.NS", "Wipro Ltd.", "IT Leaders"),
    ("TECHM.NS", "Tech Mahindra Ltd.", "IT Leaders"),
    # Pharma & Healthcare
    ("SUNPHARMA.NS", "Sun Pharmaceutical Industries Ltd.", "Pharma & Healthcare"),
    ("CIPLA.NS", "Cipla Ltd.", "Pharma & Healthcare"),
    ("DRREDDY.NS", "Dr. Reddy's Laboratories Ltd.", "Pharma & Healthcare"),
    ("DIVISLAB.NS", "Divi's Laboratories Ltd.", "Pharma & Healthcare"),
    ("APOLLOHOSP.NS", "Apollo Hospitals Enterprise Ltd.", "Pharma & Healthcare"),
    # Manufacturing & Auto
    ("LT.NS", "Larsen & Toubro Ltd.", "Manufacturing & Auto"),
    ("SIEMENS.NS", "Siemens Ltd.", "Manufacturing & Auto"),
    ("HAL.NS", "Hindustan Aeronautics Ltd.", "Manufacturing & Auto"),
    ("BEL.NS", "Bharat Electronics Ltd.", "Manufacturing & Auto"),
    ("M&M.NS", "Mahindra & Mahindra Ltd.", "Manufacturing & Auto"),
    ("MARUTI.NS", "Maruti Suzuki India Ltd.", "Manufacturing & Auto"),
    # Energy, Telecom & Metals
    ("RELIANCE.NS", "Reliance Industries Ltd.", "Energy, Telecom & Metals"),
    ("BHARTIARTL.NS", "Bharti Airtel Ltd.", "Energy, Telecom & Metals"),
    ("ONGC.NS", "Oil & Natural Gas Corporation Ltd.", "Energy, Telecom & Metals"),
    ("TATASTEEL.NS", "Tata Steel Ltd.", "Energy, Telecom & Metals"),
    ("HINDALCO.NS", "Hindalco Industries Ltd.", "Energy, Telecom & Metals"),
]

NIFTY500_STOCKS_CACHE = ENGINE_ROOT / "data" / "processed" / "nifty500_stocks_daily.csv.gz"

PALETTE = [
    "#1677ff", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6",
    "#06b6d4", "#ec4899", "#f97316", "#6366f1", "#14b8a6",
    "#84cc16", "#a855f7", "#0ea5e9", "#d946ef", "#22c55e",
]

MONTHS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def format_sharpely_date(ts: pd.Timestamp) -> str:
    return f"{ordinal(ts.day)} {MONTHS[ts.month - 1]} {ts.year}"


def slug_ticker(name: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")


def short_code(name: str) -> str:
    clean = name.replace("Nifty ", "NIFTY ").replace("Nifty", "NIFTY ")
    clean = re.sub(r"\s+", " ", clean).strip().upper()
    return clean


def parse_markets_yaml(path: Path) -> dict:
    """Parse config/markets.yaml without requiring PyYAML."""
    try:
        import yaml  # type: ignore

        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ImportError:
        pass

    text = path.read_text(encoding="utf-8")
    benchmark: dict[str, str] = {}
    groups: dict[str, list[str]] = {}
    yahoo_symbols: dict[str, str] = {}
    section = None
    current_group = None

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if line == "benchmark:":
            section = "benchmark"
            continue
        if line == "groups:":
            section = "groups"
            continue
        if line == "yahoo_symbols:":
            section = "yahoo_symbols"
            continue

        if section == "benchmark" and line.startswith("  "):
            k, v = line.strip().split(":", 1)
            benchmark[k.strip()] = v.strip().strip('"').strip("'")
        elif section == "groups":
            if line.startswith("  ") and not line.startswith("    ") and line.endswith(":"):
                current_group = line.strip()[:-1]
                groups[current_group] = []
            elif line.startswith("    - ") and current_group is not None:
                groups[current_group].append(line.strip()[2:].strip())
        elif section == "yahoo_symbols" and line.startswith("  "):
            k, v = line.strip().split(":", 1)
            yahoo_symbols[k.strip()] = v.strip().strip('"').strip("'")

    return {"benchmark": benchmark, "groups": groups, "yahoo_symbols": yahoo_symbols}


def resample_for_timeframe(daily: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    if timeframe == "daily":
        return daily.dropna(how="all")
    if timeframe == "weekly":
        return daily.resample("W-FRI").last().dropna(how="all")
    return daily.resample("ME").last().dropna(how="all")


def compute_jdk_series(
    market_series: pd.Series,
    benchmark_series: pd.Series,
) -> tuple[pd.Series, pd.Series]:
    """Backwards-compatible wrapper around compute_rrg_style_series."""
    ratio, momentum, _ = compute_rrg_style_series(market_series, benchmark_series)
    return ratio, momentum


def compute_timeframe_series(
    prices: pd.DataFrame,
    benchmark_col: str,
    tickers: list[str],
    timeframe: str,
    latest_daily_date: pd.Timestamp,
    max_points: int = 100,
) -> tuple[dict[str, list[dict]], set[str]]:
    valid_tickers = [t for t in tickers if t in prices.columns]
    market_prices = prices[valid_tickers]
    benchmark = prices[benchmark_col]

    result: dict[str, list[dict]] = {}
    short_window_tickers: set[str] = set()
    for t in valid_tickers:
        if t == benchmark_col:
            s = market_prices[t].dropna()
            if len(s) > 38:
                s = s.iloc[38:]
            if len(s) > max_points:
                s = s.iloc[-max_points:]
            pts = []
            for idx, val in s.items():
                ts = pd.Timestamp(idx)
                pt: dict = {
                    "date": format_sharpely_date(ts),
                    "rsRatio": 100.0,
                    "rsMomentum": 100.0,
                    "price": round(float(val), 2),
                }
                if timeframe in ("weekly", "monthly") and ts.normalize() > latest_daily_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            result[t] = pts
            continue

        ratio_s, momentum_s, is_short = compute_rrg_style_series(market_prices[t], benchmark)
        if is_short:
            short_window_tickers.add(t)
        df = pd.DataFrame({
            "rsRatio": ratio_s,
            "rsMomentum": momentum_s,
            "price": market_prices[t],
        }).dropna()
        if len(df) > max_points:
            df = df.iloc[-max_points:]
        pts = []
        for idx, row in df.iterrows():
            ts = pd.Timestamp(idx)
            pt = {
                "date": format_sharpely_date(ts),
                "rsRatio": round(float(row.rsRatio), 2),
                "rsMomentum": round(float(row.rsMomentum), 2),
                "price": round(float(row.price), 2),
            }
            if timeframe in ("weekly", "monthly") and ts.normalize() > latest_daily_date.normalize():
                pt["isPartial"] = True
            pts.append(pt)
        result[t] = pts
    return result, short_window_tickers


def _normal_name(name: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", name.upper().replace("INDEX", ""))


def _official_catalog() -> dict[str, str]:
    groups = ("Broad Market Indices", "Sectoral Indices", "Thematic Indices", "Strategy Indices")
    names: list[str] = []
    for group in groups:
        response = requests.post(
            NSE_CATALOG_URL,
            headers=HEADERS,
            data={"cinfo[indextype]": group, "cinfo[indexgroup]": "Historical Index Data"},
            timeout=30,
        )
        response.raise_for_status()
        names.extend(item["indextype"] for item in response.json())
    return {_normal_name(name): name for name in names}


def _history_request(index_name: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    request = {
        "name": index_name.upper(),
        "startDate": start.strftime("%m/%d/%Y"),
        "endDate": end.strftime("%m/%d/%Y"),
        "indexName": index_name,
    }
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            response = requests.post(
                NSE_HISTORY_URL,
                headers={**HEADERS, "Content-Type": "application/json; charset=utf-8"},
                json={"cinfo": json.dumps(request, separators=(",", ":"))},
                timeout=30,
            )
            response.raise_for_status()
            records = response.json()
            if isinstance(records, dict) and "d" in records:
                records = json.loads(records["d"])
            if not records:
                return pd.Series(dtype=float, name=index_name)
            values = pd.Series(
                {pd.to_datetime(row["HistoricalDate"], dayfirst=True): float(str(row["CLOSE"]).replace(",", "")) for row in records},
                name=index_name,
                dtype=float,
            )
            return values[~values.index.duplicated(keep="last")].sort_index()
        except Exception as exc:
            last_error = exc
            time.sleep(0.75 * (attempt + 1))
    raise RuntimeError(f"{index_name}: {last_error}")


HISTORY_START = pd.Timestamp("2019-01-01")


def _fetch_official_index(index_name: str, start: pd.Timestamp = HISTORY_START) -> pd.Series:
    end = pd.Timestamp(date.today()).normalize()
    parts: list[pd.Series] = []
    cursor = start
    while cursor <= end:
        chunk_end = min(cursor + pd.DateOffset(years=1) - pd.Timedelta(days=1), end)
        part = _history_request(index_name, cursor, chunk_end)
        if not part.empty:
            parts.append(part)
        cursor = chunk_end + pd.Timedelta(days=1)
    if not parts:
        return pd.Series(dtype=float, name=index_name)
    combined = pd.concat(parts)
    return combined[~combined.index.duplicated(keep="last")].sort_index().rename(index_name)


def _fetch_yahoo_etf(symbol: str, col_name: str, start: pd.Timestamp = HISTORY_START) -> pd.Series:
    from incremental_cache import read_frame, save_frame
    from registry import fetch_yfinance_incremental
    path=CACHE_PATH.with_name(f'etf-{col_name.lower()}.csv.gz')
    if not path.exists() and CACHE_PATH.exists():
        seed=read_frame(CACHE_PATH)
        if col_name in seed:save_frame(path,seed[[col_name]].rename(columns={col_name:symbol}))
    frame,warnings=fetch_yfinance_incremental([symbol],path,str(HISTORY_START.date()),ENGINE_ROOT/'.yf-cache',india=True)
    if symbol not in frame or frame[symbol].dropna().empty:
        raise RuntimeError('; '.join(warnings) or f'{symbol}: observed ETF history unavailable')
    return frame[symbol].dropna().rename(col_name)


def _fetch_gold(start: pd.Timestamp = HISTORY_START) -> pd.Series:
    return _fetch_yahoo_etf("GOLDBEES.NS", "GOLD_BEES", start=start)


def _fetch_india_stocks(start: pd.Timestamp = HISTORY_START) -> pd.DataFrame:
    """Reuse saved starter-stock history; update each ticker only after a new session."""
    from incremental_cache import read_frame, save_frame
    from registry import fetch_yfinance_incremental
    provider_cache=STOCKS_CACHE_PATH.with_name('starter-provider-close.csv.gz')
    to_column={symbol:slug_ticker(symbol) for symbol,_,_ in STARTER_STOCKS}
    if not provider_cache.exists() and STOCKS_CACHE_PATH.exists():
        seed=read_frame(STOCKS_CACHE_PATH).rename(columns={v:k for k,v in to_column.items()})
        save_frame(provider_cache,seed)
    frame,warnings=fetch_yfinance_incremental(list(to_column),provider_cache,str(start.date()),ENGINE_ROOT/'.yf-cache',india=True)
    frame=frame.rename(columns=to_column)
    if frame.empty:raise RuntimeError('Starter-stock history unavailable; saved cache preserved')
    save_frame(STOCKS_CACHE_PATH,frame)
    frame.attrs['refreshWarnings']=warnings
    return frame


def _load_or_fetch_stocks() -> pd.DataFrame:
    expected_cols = {slug_ticker(sym) for sym, _, _ in STARTER_STOCKS}
    if STOCKS_CACHE_PATH.exists():
        try:
            df = pd.read_csv(STOCKS_CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
            if expected_cols.issubset(set(df.columns)):
                return df
        except Exception:
            pass
    if NIFTY500_STOCKS_CACHE.exists():
        try:
            raw500 = pd.read_csv(NIFTY500_STOCKS_CACHE, parse_dates=["Date"], index_col="Date").sort_index()
            raw500.index.name = "date"
            series = {}
            for sym, _, _ in STARTER_STOCKS:
                if sym in raw500.columns:
                    col = slug_ticker(sym)
                    s = raw500[sym].dropna()
                    series[col] = s.loc[s.index >= HISTORY_START].astype(float)
            if expected_cols.issubset(set(series.keys())):
                frame = pd.DataFrame(series).sort_index()
                frame.index.name = "date"
                STOCKS_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
                tmp = STOCKS_CACHE_PATH.with_suffix(".tmp.gz")
                frame.to_csv(tmp, compression="gzip")
                tmp.replace(STOCKS_CACHE_PATH)
                return frame
        except Exception:
            pass
    try:
        return _fetch_india_stocks()
    except Exception:
        return pd.DataFrame()


@serialize_cache(lambda:CACHE_PATH)
def refresh_official_prices() -> tuple[pd.DataFrame, list[str]]:
    """Append new NSE observations with a short revision overlap; retain saved histories."""
    cfg = parse_markets_yaml(ENGINE_ROOT / "config" / "markets.yaml")
    bench_ticker = cfg["benchmark"]["ticker"]
    bench_name = cfg["benchmark"]["name"]
    requested: list[tuple[str, str]] = [(bench_ticker, bench_name)]
    for group_name, names in cfg["groups"].items():
        if group_name == "Alternative Assets":
            continue
        for name in names:
            requested.append((slug_ticker(name), name))

    from incremental_cache import read_frame, save_frame, update_start, settled_session
    cached=read_frame(CACHE_PATH)
    target=settled_session(india=True)
    needing=[(ticker,name) for ticker,name in requested if update_start(cached[ticker] if ticker in cached else pd.Series(dtype=float),HISTORY_START,target) is not None]
    catalog=_official_catalog() if needing else {}
    missing_catalog=[name for _,name in needing if _normal_name(name) not in catalog]
    if missing_catalog:raise RuntimeError('Official catalogue did not recognize: '+', '.join(missing_catalog))
    series={}
    errors=[]
    updates={ticker:(name,update_start(cached[ticker] if ticker in cached else pd.Series(dtype=float),HISTORY_START,target)) for ticker,name in requested}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures={pool.submit(_fetch_official_index,catalog[_normal_name(name)],start):(ticker,name) for ticker,(name,start) in updates.items() if start is not None}
        for future in as_completed(futures):
            ticker,name=futures[future]
            try:
                values=future.result().loc[:target]
                if values.empty:errors.append(f'{name}: no new observations; saved history retained')
                else:series[ticker]=values.rename(ticker)
            except Exception as exc:errors.append(f'{name}: {exc}; saved history retained')
    yahoo_symbols=cfg.get('yahoo_symbols',{})
    for alt_name in cfg['groups'].get('Alternative Assets',[]):
        column=slug_ticker(alt_name);symbol=yahoo_symbols.get(alt_name)
        start=update_start(cached[column] if column in cached else pd.Series(dtype=float),HISTORY_START,target)
        if not symbol or start is None:continue
        try:
            values=_fetch_yahoo_etf(symbol,column,start).loc[:target]
            if not values.empty:series[column]=values
            else:errors.append(f'{alt_name}: no new observations; saved history retained')
        except Exception as exc:errors.append(f'{alt_name}: {exc}; saved history retained')
    fresh=pd.DataFrame(series)
    frame=cached if fresh.empty else fresh.combine_first(cached).sort_index()
    if bench_ticker not in frame or frame[bench_ticker].dropna().empty:
        raise RuntimeError('Official NSE benchmark unavailable; saved histories preserved')
    frame.index.name='date'
    save_frame(CACHE_PATH,frame)
    try:
        starter=_fetch_india_stocks()
        errors.extend(starter.attrs.get('refreshWarnings',[]))
    except Exception as exc:errors.append(f'Starter stocks refresh warning: {exc}')
    return frame,errors


def build_bootstrap_payload(daily: pd.DataFrame | None = None) -> dict:
    cfg = parse_markets_yaml(ENGINE_ROOT / "config" / "markets.yaml")
    if daily is None:
        daily = pd.read_csv(CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
    yahoo_symbols = cfg.get("yahoo_symbols", {})
    alt_updated = False
    for alt_name in cfg["groups"].get("Alternative Assets", []):
        col_name = slug_ticker(alt_name)
        sym = yahoo_symbols.get(alt_name)
        if sym and (col_name not in daily.columns or daily[col_name].dropna().empty):
            try:
                etf_s = _fetch_yahoo_etf(sym, col_name)
                if not etf_s.empty:
                    daily[col_name] = etf_s.reindex(daily.index)
                    alt_updated = True
            except Exception:
                pass
    if alt_updated and CACHE_PATH.exists():
        tmp_path = CACHE_PATH.with_suffix(".tmp.gz")
        daily.to_csv(tmp_path, compression="gzip")
        tmp_path.replace(CACHE_PATH)
    stocks_daily = _load_or_fetch_stocks()
    combined_daily = daily.join(stocks_daily, how="left") if not stocks_daily.empty else daily
    tri_path = ROOT / 'rrg-indian-indices/data/processed/risk_regime_tri_daily.csv.gz'
    if 'NIFTY_50_TRI' not in combined_daily and tri_path.exists():
        tri = pd.read_csv(tri_path,parse_dates=['date'],index_col='date')['NIFTY_50_TRI']
        combined_daily = combined_daily.join(tri)

    benchmark_meta = cfg["benchmark"]
    benchmark_col = benchmark_meta["ticker"]

    markets: list[dict] = []
    alt_tickers = {slug_ticker(n) for n in cfg["groups"].get("Alternative Assets", [])}
    for group_name, names in cfg["groups"].items():
        for name in names:
            ticker = slug_ticker(name)
            if ticker in combined_daily.columns:
                asset_type = "ETF" if group_name == "Alternative Assets" else "Index"
                is_yahoo = ticker in alt_tickers
                markets.append({
                    "name": name,
                    "ticker": ticker,
                    "group": group_name,
                    "assetType": asset_type,
                    "yahoo": yahoo_symbols.get(name, f"{ticker}.NS"),
                    "currency": "INR",
                    "returnBasis": "TR" if is_yahoo else "PR",
                    "provider": "Yahoo Finance" if is_yahoo else "NSE Indices",
                })
    for sym, full_name, group_label in STARTER_STOCKS:
        ticker = slug_ticker(sym)
        if ticker in combined_daily.columns:
            markets.append({
                "name": full_name,
                "shortCode": sym.replace(".NS", ""),
                "ticker": ticker,
                "group": group_label,
                "assetType": "Stock",
                "yahoo": sym,
                "currency": "INR",
                "returnBasis": "TR",
                "provider": "Yahoo Finance",
            })

    tickers = [m["ticker"] for m in markets]
    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)

    benchmark_defs = [
        (benchmark_meta["name"], benchmark_col, yahoo_symbols.get(benchmark_meta["name"], "^CNX500")),
        ("Nifty 50 TRI", "NIFTY_50_TRI", "NIFTY_50_TRI"),
        ("Nifty 50", "NIFTY_50", yahoo_symbols.get("Nifty 50", "^NSEI")),
        ("Nifty 500", "NIFTY_500", yahoo_symbols.get("Nifty 500", "NIFTY_500.NS")),
        ("Nifty FMCG", "NIFTY_FMCG", "NIFTY_FMCG.NS"),
        ("Nifty Bank", "NIFTY_BANK", "NIFTY_BANK.NS"),
        ("Nifty IT", "NIFTY_IT", "NIFTY_IT.NS"),
        ("Nifty Pharma", "NIFTY_PHARMA", "NIFTY_PHARMA.NS"),
        ("Nifty India Manufacturing", "NIFTY_INDIA_MANUFACTURING", "NIFTY_INDIA_MANUFACTURING.NS"),
    ]
    core_bench_cols = {benchmark_col, "NIFTY_50", "NIFTY_500", "NIFTY_50_TRI"}
    active_benchmarks = [(n, c, y) for (n, c, y) in benchmark_defs if c in combined_daily.columns]
    stock_tickers = [m["ticker"] for m in markets if m["assetType"] == "Stock"]

    resampled_by_tf = {
        tf: resample_for_timeframe(combined_daily, tf)
        for tf in ("weekly", "monthly")
    }

    series_by_bench: dict[str, dict[str, dict[str, list[dict]]]] = {}
    short_window_all: set[str] = set()
    for _, b_col, _ in active_benchmarks:
        series_by_bench[b_col] = {}
        bench_tickers = tickers if b_col in core_bench_cols else stock_tickers
        for tf in ("weekly", "monthly"):
            tf_series, short_set = compute_timeframe_series(
                resampled_by_tf[tf], b_col, bench_tickers, tf, latest_date, max_points=100
            )
            series_by_bench[b_col][tf] = tf_series
            short_window_all.update(short_set)

    def pct_change_1d(col: str) -> float:
        s = combined_daily[col].dropna()
        if len(s) < 2:
            return 0.0
        return round(float((s.iloc[-1] / s.iloc[-2] - 1.0) * 100.0), 2)

    def benchmark_price_series(col: str) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for tf in ("weekly", "monthly"):
            s = resampled_by_tf[tf][col].dropna()
            if len(s) > 100:
                s = s.iloc[-100:]
            pts = []
            for idx, val in s.items():
                ts = pd.Timestamp(idx)
                pt: dict = {
                    "date": format_sharpely_date(ts),
                    "price": round(float(val), 2),
                }
                if tf in ("weekly", "monthly") and ts.normalize() > latest_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            out[tf] = pts
        return out

    benchmarks = [
        {
            "id": b_col,
            "name": b_name,
            "yfTicker": b_yf,
            "currency": "INR",
            "returnBasis": "TR" if b_col.endswith("_TRI") else "PR",
            "provider": "NSE Indices",
            "price": round(float(combined_daily[b_col].dropna().iloc[-1]), 2),
            "changePct": pct_change_1d(b_col),
            "series": benchmark_price_series(b_col),
        }
        for (b_name, b_col, b_yf) in active_benchmarks
    ]

    instruments = []
    for idx, m in enumerate(markets):
        t = m["ticker"]
        default_bench = series_by_bench[benchmark_col]
        weekly_pts = default_bench["weekly"].get(t, [])
        monthly_pts = default_bench["monthly"].get(t, [])
        if not weekly_pts or not monthly_pts:
            continue
        per_bench = {
            b_col: {
                tf: series_by_bench[b_col][tf].get(t, [])
                for tf in ("weekly", "monthly")
            }
            for (_, b_col, _) in active_benchmarks
            if b_col in core_bench_cols or m["assetType"] == "Stock"
        }
        instruments.append({
            "id": t,
            "shortCode": m.get("shortCode") or short_code(m["name"]),
            "name": m["name"],
            "yfTicker": m["yahoo"],
            "assetType": m["assetType"],
            "watchlist": m["group"],
            "currency": m["currency"],
            "returnBasis": m["returnBasis"],
            "provider": m["provider"],
            "dataStatus": "short_window" if t in short_window_all else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": pct_change_1d(t),
            "series": {
                "weekly": weekly_pts,
                "monthly": monthly_pts,
            },
            "seriesByBenchmark": per_bench,
        })

    payload = {
        "source": "snapshot",
        "asOfDate": as_of_date,
        "benchmarks": benchmarks,
        "instruments": instruments,
    }

    out_path = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
    out_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload


def main() -> None:
    payload = build_bootstrap_payload()
    out_path = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
    instruments = payload["instruments"]
    print(
        f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB): "
        f"{len(instruments)} instruments, asOfDate={payload['asOfDate']}, "
        f"len(weekly)={len(instruments[0]['series']['weekly'])}, "
        f"len(monthly)={len(instruments[0]['series']['monthly'])}"
    )


if __name__ == "__main__":
    main()
