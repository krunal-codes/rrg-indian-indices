#!/usr/bin/env python3
"""Fetch World RRG prices + FX rates and generate USD-normalized & local-currency RRG JSON."""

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
    format_sharpely_date,
    resample_for_timeframe,
)
from rrg_math import compute_rrg_style_series, convert_to_usd  # noqa: E402

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
}
WORLD_HISTORY_START = pd.Timestamp("2020-01-01")

# (currency, fx_ticker, fx_quote, return_basis)
WORLD_INSTRUMENT_META: dict[str, tuple[str, str | None, str, str]] = {
    "ACWI": ("USD", None, "USD", "TR"),
    "^GSPC": ("USD", None, "USD", "PR"),
    "^GSPTSE": ("CAD", "CAD=X", "LOCAL_PER_USD", "PR"),
    "^BVSP": ("BRL", "BRL=X", "LOCAL_PER_USD", "PR"),
    "^MXX": ("MXN", "MXN=X", "LOCAL_PER_USD", "PR"),
    "^GDAXI": ("EUR", "EURUSD=X", "USD_PER_LOCAL", "TR"),
    "^FTSE": ("GBP", "GBPUSD=X", "USD_PER_LOCAL", "PR"),
    "^FCHI": ("EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    "^SSMI": ("CHF", "CHF=X", "LOCAL_PER_USD", "PR"),
    "^AEX": ("EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    "FTSEMIB.MI": ("EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    "^IBEX": ("EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    "^NSEI": ("INR", "INR=X", "LOCAL_PER_USD", "PR"),
    "^N225": ("JPY", "JPY=X", "LOCAL_PER_USD", "PR"),
    "^HSI": ("HKD", "HKD=X", "LOCAL_PER_USD", "PR"),
    "000001.SS": ("CNY", "CNY=X", "LOCAL_PER_USD", "PR"),
    "^KS11": ("KRW", "KRW=X", "LOCAL_PER_USD", "PR"),
    "^TWII": ("TWD", "TWD=X", "LOCAL_PER_USD", "PR"),
    "^AXJO": ("AUD", "AUDUSD=X", "USD_PER_LOCAL", "PR"),
    "^STI": ("SGD", "SGD=X", "LOCAL_PER_USD", "PR"),
    "GLD": ("USD", None, "USD", "ETF"),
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
            adj = result["indicators"].get("adjclose", [{}])[0].get("adjclose")
            closes = adj if adj is not None else result["indicators"]["quote"][0]["close"]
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
    asset_tickers = [bench_ticker] + [m["ticker"] for m in cfg["markets"]]
    fx_tickers = sorted(
        {
            meta[1]
            for t in asset_tickers
            for meta in [WORLD_INSTRUMENT_META.get(t, ("USD", None, "USD", "PR"))]
            if meta[1] is not None
        }
    )
    tickers = asset_tickers + fx_tickers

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
                    auto_adjust=True,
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
    # Forward-fill across minor regional holidays so multi-exchange alignments stay continuous
    frame = frame.ffill(limit=5)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".tmp.gz")
    frame.to_csv(tmp, compression="gzip")
    tmp.replace(CACHE_PATH)
    return frame, warnings


def _slug_id(ticker: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", ticker.upper()).strip("_")


def _build_usd_frame(daily: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    usd_cols: dict[str, pd.Series] = {}
    for t in tickers:
        if t not in daily.columns:
            continue
        _, fx_ticker, fx_quote, _ = WORLD_INSTRUMENT_META.get(t, ("USD", None, "USD", "PR"))
        fx_series = daily[fx_ticker] if fx_ticker and fx_ticker in daily.columns else None
        usd_cols[t] = convert_to_usd(daily[t], fx_series, fx_quote)
    return pd.DataFrame(usd_cols).sort_index()


def build_world_bootstrap_payload(daily: pd.DataFrame | None = None) -> dict:
    cfg = parse_world_markets_yaml(WORLD_ROOT / "config" / "markets.yaml")
    if daily is None:
        if CACHE_PATH.exists():
            daily = pd.read_csv(CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
            required_fx = {
                meta[1]
                for meta in WORLD_INSTRUMENT_META.values()
                if meta[1] is not None
            }
            if not required_fx.issubset(set(daily.columns)):
                daily, _ = refresh_world_prices()
        else:
            daily, _ = refresh_world_prices()

    bench_meta = cfg["benchmark"]
    bench_ticker = bench_meta["ticker"]
    markets = [m for m in cfg["markets"] if m["ticker"] in daily.columns]
    asset_tickers = [bench_ticker] + [m["ticker"] for m in markets]

    usd_daily = _build_usd_frame(daily, asset_tickers)
    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)

    benchmark_defs = [
        (bench_meta["name"], bench_ticker, "🌐"),
        ("S&P 500 (US)", "^GSPC", "🇺🇸"),
        ("Nifty 50 (India)", "^NSEI", "🇮🇳"),
    ]
    active_benchmarks = [(n, t, f) for (n, t, f) in benchmark_defs if t in daily.columns]

    local_resampled = {tf: resample_for_timeframe(daily, tf) for tf in ("weekly", "monthly")}
    usd_resampled = {tf: resample_for_timeframe(usd_daily, tf) for tf in ("weekly", "monthly")}

    def pct_change_1d(frame: pd.DataFrame, col: str) -> float:
        s = frame[col].dropna()
        if len(s) < 2:
            return 0.0
        return round(float((s.iloc[-1] / s.iloc[-2] - 1.0) * 100.0), 2)

    def build_bench_series(resampled: dict[str, pd.DataFrame], col: str) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for tf in ("weekly", "monthly"):
            s = resampled[tf][col].dropna()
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

    def make_benchmarks(frame: pd.DataFrame, resampled: dict[str, pd.DataFrame], usd_mode: bool) -> list[dict]:
        rows = []
        for b_name, b_ticker, b_flag in active_benchmarks:
            cur, _, _, basis = WORLD_INSTRUMENT_META.get(b_ticker, ("USD", None, "USD", "PR"))
            rows.append({
                "id": _slug_id(b_ticker),
                "name": b_name,
                "yfTicker": b_ticker,
                "flag": b_flag,
                "currency": "USD" if usd_mode else cur,
                "returnBasis": basis,
                "provider": "Yahoo Finance",
                "price": round(float(frame[b_ticker].dropna().iloc[-1]), 2),
                "changePct": pct_change_1d(frame, b_ticker),
                "series": build_bench_series(resampled, b_ticker),
            })
        return rows

    benchmarks = make_benchmarks(usd_daily, usd_resampled, usd_mode=True)
    benchmarks_local = make_benchmarks(daily, local_resampled, usd_mode=False)

    def build_inst_series(
        resampled: dict[str, pd.DataFrame],
        m_ticker: str,
        b_ticker: str,
        tf: str,
    ) -> tuple[list[dict], bool]:
        prices_df = resampled[tf]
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
            return pts, False

        ratio_s, momentum_s, is_short = compute_rrg_style_series(prices_df[m_ticker], prices_df[b_ticker])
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
        return pts, is_short

    default_bench_id = _slug_id(bench_ticker)
    instruments = []
    for idx, m in enumerate(markets):
        t = m["ticker"]
        cur, _, _, basis = WORLD_INSTRUMENT_META.get(t, ("USD", None, "USD", "PR"))
        per_bench_usd: dict[str, dict[str, list[dict]]] = {}
        per_bench_local: dict[str, dict[str, list[dict]]] = {}
        is_short_any = False

        for _, b_ticker, _ in active_benchmarks:
            bid = _slug_id(b_ticker)
            per_bench_usd[bid] = {}
            per_bench_local[bid] = {}
            for tf in ("weekly", "monthly"):
                u_pts, u_short = build_inst_series(usd_resampled, t, b_ticker, tf)
                l_pts, l_short = build_inst_series(local_resampled, t, b_ticker, tf)
                per_bench_usd[bid][tf] = u_pts
                per_bench_local[bid][tf] = l_pts
                is_short_any = is_short_any or u_short or l_short

        default_series = per_bench_usd[default_bench_id]
        default_local = per_bench_local[default_bench_id]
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
            "currency": cur,
            "returnBasis": basis,
            "provider": "Yahoo Finance",
            "dataStatus": "short_window" if is_short_any else "ok",
            "color": PALETTE[idx % len(PALETTE)],
            "changePct": pct_change_1d(usd_daily, t),
            "localChangePct": pct_change_1d(daily, t),
            "series": default_series,
            "seriesByBenchmark": per_bench_usd,
            "localSeries": default_local,
            "localSeriesByBenchmark": per_bench_local,
        })

    payload = {
        "source": "yfinance",
        "asOfDate": as_of_date,
        "benchmarks": benchmarks,
        "benchmarksLocal": benchmarks_local,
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
