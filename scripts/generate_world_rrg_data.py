#!/usr/bin/env python3
"""Fetch/load World RRG Yahoo Finance prices and generate JdK-style Sharpely bootstrap JSON."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
WORLD_ROOT = ROOT / "world-rrg"
CACHE_PATH = WORLD_ROOT / "data" / "processed" / "world_daily_prices.csv.gz"
OUT_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"

sys.path.insert(0, str(ROOT / "scripts"))
from generate_rrg_data import (  # noqa: E402
    PALETTE,
    compute_jdk_series,
    format_sharpely_date,
    resample_for_timeframe,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
}


def parse_world_markets_yaml(path: Path) -> dict:
    """Parse world-rrg/config/markets.yaml without requiring PyYAML."""
    try:
        import yaml  # type: ignore

        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ImportError:
        pass

    text = path.read_text(encoding="utf-8")
    benchmark: dict[str, str] = {}
    markets: list[dict[str, str]] = []
    section = None

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if line == "benchmark:":
            section = "benchmark"
            continue
        if line == "markets:":
            section = "markets"
            continue

        if section == "benchmark" and line.startswith("  "):
            k, v = line.strip().split(":", 1)
            benchmark[k.strip()] = v.strip().strip('"').strip("'")
        elif section == "markets" and line.strip().startswith("- {"):
            inner = line.strip()[3:-1]
            item: dict[str, str] = {}
            for pair in re.findall(r'(\w+)\s*:\s*("[^"]*"|[^,]+)', inner):
                item[pair[0].strip()] = pair[1].strip().strip('"').strip("'")
            markets.append(item)

    return {"benchmark": benchmark, "markets": markets}


WORLD_HISTORY_START = pd.Timestamp("2020-01-01")


def _fetch_yahoo_daily(
    session: requests.Session,
    ticker: str,
    range_str: str = "10y",
) -> pd.Series:
    quoted = requests.utils.quote(ticker, safe="")
    hosts = ("query2.finance.yahoo.com", "query1.finance.yahoo.com")
    last_err: Exception | None = None
    for attempt in range(4):
        host = hosts[attempt % len(hosts)]
        url = f"https://{host}/v8/finance/chart/{quoted}"
        try:
            resp = session.get(
                url,
                params={"range": range_str, "interval": "1d"},
                headers=HEADERS,
                timeout=25,
            )
            if resp.status_code == 429:
                raise RuntimeError(f"429 Too Many Requests ({host})")
            resp.raise_for_status()
            data = resp.json()
            result = data["chart"]["result"][0]
            timestamps = result["timestamp"]
            quote = result["indicators"]["quote"][0]
            closes = quote["close"]
            dates = pd.to_datetime(timestamps, unit="s").tz_localize(None).normalize()
            s = pd.Series(closes, index=dates, dtype=float, name=ticker).dropna()
            s = s[~s.index.duplicated(keep="last")].sort_index()
            return s.loc[s.index >= WORLD_HISTORY_START]
        except Exception as exc:
            last_err = exc
            time.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"{ticker}: {last_err}")


def refresh_world_prices() -> tuple[pd.DataFrame, list[str]]:
    cfg = parse_world_markets_yaml(WORLD_ROOT / "config" / "markets.yaml")
    bench_ticker = cfg["benchmark"]["ticker"]
    tickers = [bench_ticker] + [m["ticker"] for m in cfg["markets"]]

    series: dict[str, pd.Series] = {}
    warnings: list[str] = []

    try:
        import yfinance as yf  # type: ignore

        yf.set_tz_cache_location(str(WORLD_ROOT / ".yf-cache"))
        for t in tickers:
            try:
                raw = yf.download(
                    t,
                    period="10y",
                    interval="1d",
                    auto_adjust=False,
                    progress=False,
                    threads=False,
                    timeout=25,
                )
                if raw.empty:
                    warnings.append(f"{t}: empty yfinance response")
                    continue
                close = raw["Close"]
                if isinstance(close, pd.DataFrame):
                    close = close[t] if t in close else close.iloc[:, 0]
                close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
                close = close[~close.index.duplicated(keep="last")].dropna().sort_index().astype(float)
                close = close.loc[close.index >= WORLD_HISTORY_START]
                series[t] = close.rename(t)
            except Exception as exc:
                warnings.append(f"{t}: {exc}")
    except ImportError:
        session = requests.Session()
        session.headers.update(HEADERS)
        for idx, t in enumerate(tickers):
            if idx > 0:
                time.sleep(0.35)
            try:
                s = _fetch_yahoo_daily(session, t)
                if s.empty:
                    warnings.append(f"{t}: empty response")
                else:
                    series[t] = s
            except Exception as exc:
                warnings.append(f"{t}: {exc}")

    if bench_ticker not in series or series[bench_ticker].empty:
        raise RuntimeError(f"Benchmark {bench_ticker} download failed: {'; '.join(warnings[:5])}")

    frame = pd.DataFrame(series).sort_index()
    frame.index.name = "date"
    # Forward-fill across minor regional market holidays so weekly/monthly alignments stay dense
    frame = frame.ffill(limit=5)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".tmp.gz")
    frame.to_csv(tmp, compression="gzip")
    tmp.replace(CACHE_PATH)
    return frame, warnings


def _slug_id(ticker: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", ticker.upper()).strip("_")


def build_world_bootstrap_payload(daily: pd.DataFrame | None = None) -> dict:
    cfg = parse_world_markets_yaml(WORLD_ROOT / "config" / "markets.yaml")
    if daily is None:
        if CACHE_PATH.exists():
            daily = pd.read_csv(CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
        else:
            daily, _ = refresh_world_prices()

    bench_meta = cfg["benchmark"]
    bench_ticker = bench_meta["ticker"]
    markets = [m for m in cfg["markets"] if m["ticker"] in daily.columns]

    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)

    benchmark_defs = [
        (bench_meta["name"], bench_ticker, "🌐"),
        ("S&P 500 (US)", "^GSPC", "🇺🇸"),
        ("Nifty 50 (India)", "^NSEI", "🇮🇳"),
    ]
    active_benchmarks = [(n, t, f) for (n, t, f) in benchmark_defs if t in daily.columns]

    resampled_by_tf = {
        tf: resample_for_timeframe(daily, tf)
        for tf in ("weekly", "monthly")
    }

    def pct_change_1d(col: str) -> float:
        s = daily[col].dropna()
        if len(s) < 2:
            return 0.0
        return round(float((s.iloc[-1] / s.iloc[-2] - 1.0) * 100.0), 2)

    def build_bench_series(col: str) -> dict[str, list[dict]]:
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
            "id": _slug_id(b_ticker),
            "name": b_name,
            "yfTicker": b_ticker,
            "flag": b_flag,
            "price": round(float(daily[b_ticker].dropna().iloc[-1]), 2),
            "changePct": pct_change_1d(b_ticker),
            "series": build_bench_series(b_ticker),
        }
        for (b_name, b_ticker, b_flag) in active_benchmarks
    ]

    def build_inst_series(m_ticker: str, b_ticker: str, tf: str) -> list[dict]:
        prices_df = resampled_by_tf[tf]
        if m_ticker == b_ticker:
            s = prices_df[m_ticker].dropna()
            if len(s) > 38:
                s = s.iloc[38:]
            if len(s) > 100:
                s = s.iloc[-100:]
            pts = []
            for idx, val in s.items():
                ts = pd.Timestamp(idx)
                pt: dict = {
                    "date": format_sharpely_date(ts),
                    "rsRatio": 100.0,
                    "rsMomentum": 100.0,
                    "price": round(float(val), 2),
                }
                if tf in ("weekly", "monthly") and ts.normalize() > latest_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            return pts

        ratio_s, momentum_s = compute_jdk_series(prices_df[m_ticker], prices_df[b_ticker])
        df = pd.DataFrame({
            "rsRatio": ratio_s,
            "rsMomentum": momentum_s,
            "price": prices_df[m_ticker],
        }).dropna()
        if len(df) > 100:
            df = df.iloc[-100:]
        pts = []
        for idx, row in df.iterrows():
            ts = pd.Timestamp(idx)
            pt = {
                "date": format_sharpely_date(ts),
                "rsRatio": round(float(row.rsRatio), 2),
                "rsMomentum": round(float(row.rsMomentum), 2),
                "price": round(float(row.price), 2),
            }
            if tf in ("weekly", "monthly") and ts.normalize() > latest_date.normalize():
                pt["isPartial"] = True
            pts.append(pt)
        return pts

    default_bench_id = _slug_id(bench_ticker)
    instruments = []
    for idx, m in enumerate(markets):
        t = m["ticker"]
        per_bench = {
            _slug_id(b_ticker): {
                tf: build_inst_series(t, b_ticker, tf)
                for tf in ("weekly", "monthly")
            }
            for (_, b_ticker, _) in active_benchmarks
        }
        default_series = per_bench[default_bench_id]
        if not default_series["weekly"] or not default_series["monthly"]:
            continue
        asset_type = "ETF" if m["region"] == "Commodities" else "Index"
        short_label = f"{m['country']} ({m['index']})" if m["country"] != "Gold" else "GLD (Gold)"
        instruments.append({
            "id": _slug_id(t),
            "shortCode": m["index"].upper(),
            "name": short_label,
            "yfTicker": t,
            "assetType": asset_type,
            "watchlist": m["region"],
            "flag": m.get("flag", "🌐"),
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": pct_change_1d(t),
            "series": default_series,
            "seriesByBenchmark": per_bench,
        })

    payload = {
        "source": "yfinance",
        "asOfDate": as_of_date,
        "benchmarks": benchmarks,
        "instruments": instruments,
    }
    OUT_PATH.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload


def main() -> None:
    daily, warnings = refresh_world_prices()
    payload = build_world_bootstrap_payload(daily)
    insts = payload["instruments"]
    print(
        f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB): "
        f"{len(insts)} instruments, asOfDate={payload['asOfDate']}, "
        f"len(weekly)={len(insts[0]['series']['weekly'])}, "
        f"len(monthly)={len(insts[0]['series']['monthly'])}, "
        f"warnings={warnings}"
    )


if __name__ == "__main__":
    main()
