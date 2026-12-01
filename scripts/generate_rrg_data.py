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
import requests

ROOT = Path(__file__).resolve().parents[1]
ENGINE_ROOT = ROOT / "rrg-indian-indices"
CACHE_PATH = ENGINE_ROOT / "data" / "processed" / "official_daily_prices.csv.gz"
NSE_BASE = "https://www.niftyindices.com"
NSE_HISTORY_URL = f"{NSE_BASE}/BackPage/getHistoricaldatatabletoString"
NSE_CATALOG_URL = f"{NSE_BASE}/BackPage/gethistoricaltypeindexdata"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36",
    "Referer": f"{NSE_BASE}/reports/historical-data",
}
sys.path.insert(0, str(ENGINE_ROOT))

from src.rrg.relative_strength import relative_strength  # noqa: E402
from src.rrg.rs_momentum import rs_momentum  # noqa: E402
from src.rrg.rs_ratio import rs_ratio  # noqa: E402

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
    """Compute JdK-style RS-Ratio = SMA(10)/SMA(30)*100 and RS-Momentum = Ratio/SMA(9)*100."""
    valid = pd.concat([market_series, benchmark_series], axis=1).dropna()
    if valid.empty:
        empty = pd.Series(dtype=float)
        return empty, empty

    rs = 100.0 * (valid.iloc[:, 0] / valid.iloc[:, 1])
    n = len(rs)
    if n >= 39:
        fast, slow, mom_win = 10, 30, 9
        ratio = (rs.rolling(fast).mean() / rs.rolling(slow).mean()) * 100.0
        momentum = (ratio / ratio.rolling(mom_win).mean()) * 100.0
    else:
        # Short-history fallback (e.g., newer thematic indices < 39 months)
        slow = max(6, n // 2)
        fast = max(3, slow // 3)
        mom_win = max(3, min(9, n - slow))
        ratio = (rs.rolling(fast, min_periods=fast).mean() / rs.rolling(slow, min_periods=slow).mean()) * 100.0
        momentum = (ratio / ratio.rolling(mom_win, min_periods=mom_win).mean()) * 100.0
    return ratio, momentum


def compute_timeframe_series(
    prices: pd.DataFrame,
    benchmark_col: str,
    tickers: list[str],
    timeframe: str,
    latest_daily_date: pd.Timestamp,
    max_points: int = 100,
) -> dict[str, list[dict]]:
    valid_tickers = [t for t in tickers if t in prices.columns]
    market_prices = prices[valid_tickers]
    benchmark = prices[benchmark_col]

    result: dict[str, list[dict]] = {}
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

        ratio_s, momentum_s = compute_jdk_series(market_prices[t], benchmark)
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
    return result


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


def _fetch_gold(start: pd.Timestamp = HISTORY_START) -> pd.Series:
    try:
        import yfinance as yf  # type: ignore

        yf.set_tz_cache_location(str(ENGINE_ROOT / ".yf-cache"))
        raw = yf.download(
            "GOLDBEES.NS",
            period="10y",
            interval="1d",
            auto_adjust=True,
            progress=False,
            threads=False,
            timeout=30,
        )
        if not raw.empty:
            close = raw["Close"]
            if isinstance(close, pd.DataFrame):
                close = close.iloc[:, 0]
            close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
            close = close[~close.index.duplicated(keep="last")].sort_index()
            if pd.isna(close.iloc[-1]):
                last_px = yf.Ticker("GOLDBEES.NS").fast_info.get("lastPrice")
                if last_px and float(last_px) > 0:
                    close.iloc[-1] = float(last_px)
            close = close.dropna()
            return close.loc[close.index >= start].astype(float).rename("GOLD_BEES")
    except Exception:
        pass

    url = "https://query1.finance.yahoo.com/v8/finance/chart/GOLDBEES.NS"
    resp = requests.get(
        url,
        params={"range": "10y", "interval": "1d"},
        headers={"User-Agent": HEADERS["User-Agent"]},
        timeout=30,
    )
    resp.raise_for_status()
    result = resp.json()["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["adjclose"][0]["adjclose"] if "adjclose" in result["indicators"] else result["indicators"]["quote"][0]["close"]
    dates = pd.to_datetime(timestamps, unit="s").tz_localize(None).normalize()
    series = pd.Series(closes, index=dates, dtype=float, name="GOLD_BEES").dropna()
    series = series[~series.index.duplicated(keep="last")].sort_index()
    return series.loc[series.index >= start]


def refresh_official_prices() -> tuple[pd.DataFrame, list[str]]:
    """Download 5 years of official NSE index closes and Yahoo Gold BeES, saving atomically."""
    cfg = parse_markets_yaml(ENGINE_ROOT / "config" / "markets.yaml")
    catalog = _official_catalog()
    bench_ticker = cfg["benchmark"]["ticker"]
    bench_name = cfg["benchmark"]["name"]
    requested: list[tuple[str, str]] = [(bench_ticker, bench_name)]
    for group_name, names in cfg["groups"].items():
        if group_name == "Alternative Assets":
            continue
        for name in names:
            requested.append((slug_ticker(name), name))

    missing_catalog = [name for _, name in requested if _normal_name(name) not in catalog]
    if missing_catalog:
        raise RuntimeError("Official catalogue did not recognize: " + ", ".join(missing_catalog))

    series: dict[str, pd.Series] = {}
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {
            pool.submit(_fetch_official_index, catalog[_normal_name(name)]): (ticker, name)
            for ticker, name in requested
        }
        for future in as_completed(futures):
            ticker, name = futures[future]
            try:
                values = future.result()
                if values.empty:
                    errors.append(f"{name}: empty response")
                else:
                    series[ticker] = values.rename(ticker)
            except Exception as exc:
                errors.append(f"{name}: {exc}")

    try:
        gold = _fetch_gold()
        if not gold.empty:
            series["GOLD_BEES"] = gold
        else:
            errors.append("Gold BeES: empty response")
    except Exception as exc:
        errors.append(f"Gold BeES: {exc}")

    if bench_ticker not in series or series[bench_ticker].empty:
        raise RuntimeError("Official NSE benchmark download failed: " + "; ".join(errors[:5]))
    if len(series) < max(2, int(len(requested) * 0.9)):
        raise RuntimeError(f"Only {len(series)} of {len(requested)} indices downloaded. Errors: " + "; ".join(errors[:5]))

    frame = pd.DataFrame(series).sort_index()
    frame.index.name = "date"
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = CACHE_PATH.with_suffix(".tmp.gz")
    frame.to_csv(tmp_path, compression="gzip")
    tmp_path.replace(CACHE_PATH)
    return frame, errors


def build_bootstrap_payload(daily: pd.DataFrame | None = None) -> dict:
    cfg = parse_markets_yaml(ENGINE_ROOT / "config" / "markets.yaml")
    if daily is None:
        daily = pd.read_csv(CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()

    benchmark_meta = cfg["benchmark"]
    benchmark_col = benchmark_meta["ticker"]
    yahoo_symbols = cfg.get("yahoo_symbols", {})

    markets: list[dict] = []
    for group_name, names in cfg["groups"].items():
        for name in names:
            ticker = slug_ticker(name)
            if ticker in daily.columns:
                markets.append({
                    "name": name,
                    "ticker": ticker,
                    "group": group_name,
                    "yahoo": yahoo_symbols.get(name, f"{ticker}.NS"),
                })

    tickers = [m["ticker"] for m in markets]
    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)

    benchmark_defs = [
        (benchmark_meta["name"], benchmark_col, yahoo_symbols.get(benchmark_meta["name"], "^CNX500")),
        ("Nifty 50", "NIFTY_50", yahoo_symbols.get("Nifty 50", "^NSEI")),
        ("Nifty 500", "NIFTY_500", yahoo_symbols.get("Nifty 500", "NIFTY_500.NS")),
    ]
    active_benchmarks = [(n, c, y) for (n, c, y) in benchmark_defs if c in daily.columns]

    resampled_by_tf = {
        tf: resample_for_timeframe(daily, tf)
        for tf in ("weekly", "monthly")
    }

    series_by_bench: dict[str, dict[str, dict[str, list[dict]]]] = {}
    for _, b_col, _ in active_benchmarks:
        series_by_bench[b_col] = {
            tf: compute_timeframe_series(
                resampled_by_tf[tf], b_col, tickers, tf, latest_date, max_points=100
            )
            for tf in ("weekly", "monthly")
        }

    def pct_change_1d(col: str) -> float:
        s = daily[col].dropna()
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
            "price": round(float(daily[b_col].dropna().iloc[-1]), 2),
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
        asset_type = "ETF" if m["group"] == "Alternative Assets" else "Index"
        per_bench = {
            b_col: {
                tf: series_by_bench[b_col][tf].get(t, [])
                for tf in ("weekly", "monthly")
            }
            for (_, b_col, _) in active_benchmarks
        }
        instruments.append({
            "id": t,
            "shortCode": short_code(m["name"]),
            "name": m["name"],
            "yfTicker": m["yahoo"],
            "assetType": asset_type,
            "watchlist": m["group"],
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
