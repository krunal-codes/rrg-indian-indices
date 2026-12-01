#!/usr/bin/env python3
"""Generate expanded World RRG JSON using central registry and incremental caching."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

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
from registry import (  # noqa: E402
    FX_TICKERS,
    WORLD_SPECS,
    InstrumentSpec,
    fetch_yfinance_incremental,
)
from rrg_math import compute_rrg_style_series, convert_to_usd  # noqa: E402


def refresh_world_prices() -> tuple[pd.DataFrame, list[str]]:
    tickers = [s.ticker for s in WORLD_SPECS] + list(FX_TICKERS)
    # Deduplicate preserving order
    unique_tickers = list(dict.fromkeys(tickers))
    return fetch_yfinance_incremental(
        unique_tickers,
        CACHE_PATH,
        start_date="2020-01-01",
        cache_dir=WORLD_ROOT / ".yf-cache",
    )


def _build_usd_frame(daily: pd.DataFrame, specs: tuple[InstrumentSpec, ...]) -> pd.DataFrame:
    usd_cols: dict[str, pd.Series] = {}
    for spec in specs:
        if spec.ticker not in daily.columns:
            continue
        fx_series = (
            daily[spec.fx_ticker]
            if spec.fx_ticker and spec.fx_ticker in daily.columns
            else None
        )
        usd_cols[spec.ticker] = convert_to_usd(daily[spec.ticker], fx_series, spec.fx_quote)
    return pd.DataFrame(usd_cols).sort_index()


def build_world_bootstrap_payload(daily: pd.DataFrame | None = None) -> dict:
    required_tickers = [s.ticker for s in WORLD_SPECS] + list(FX_TICKERS)
    if daily is None:
        if CACHE_PATH.exists():
            daily = pd.read_csv(CACHE_PATH, parse_dates=["date"], index_col="date").sort_index()
            if not set(required_tickers).issubset(set(daily.columns)):
                daily, _ = refresh_world_prices()
        else:
            daily, _ = refresh_world_prices()

    available_specs = tuple(s for s in WORLD_SPECS if s.ticker in daily.columns)
    usd_daily = _build_usd_frame(daily, available_specs)
    latest_date = pd.Timestamp(daily.index[-1])
    as_of_date = format_sharpely_date(latest_date)

    bench_candidates = [
        ("MSCI ACWI (ACWI)", "ACWI", "ACWI", "🌐"),
        ("S&P 500 (US)", "^GSPC", "GSPC", "🇺🇸"),
        ("Nifty 50 (India)", "^NSEI", "NSEI", "🇮🇳"),
        ("MSCI World (URTH)", "URTH", "URTH", "🌍"),
    ]
    spec_by_ticker = {s.ticker: s for s in available_specs}
    active_benchmarks = [
        (name, t, bid, flag)
        for (name, t, bid, flag) in bench_candidates
        if t in daily.columns
    ]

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
                if ts.normalize() > latest_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            out[tf] = pts
        return out

    def make_benchmarks(frame: pd.DataFrame, resampled: dict[str, pd.DataFrame], usd_mode: bool) -> list[dict]:
        rows = []
        for b_name, b_ticker, b_id, b_flag in active_benchmarks:
            spec = spec_by_ticker[b_ticker]
            rows.append({
                "id": b_id,
                "name": b_name,
                "yfTicker": b_ticker,
                "flag": b_flag,
                "currency": "USD" if usd_mode else spec.currency,
                "returnBasis": spec.return_basis,
                "provider": spec.provider,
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
                if ts.normalize() > latest_date.normalize():
                    pt["isPartial"] = True
                pts.append(pt)
            return pts, False

        ratio_s, momentum_s, is_short = compute_rrg_style_series(
            prices_df[m_ticker], prices_df[b_ticker]
        )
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
            if ts.normalize() > latest_date.normalize():
                pt["isPartial"] = True
            pts.append(pt)
        return pts, is_short

    instruments = []
    for idx, spec in enumerate(available_specs):
        t = spec.ticker
        per_bench_usd: dict[str, dict[str, list[dict]]] = {}
        per_bench_local: dict[str, dict[str, list[dict]]] = {}
        is_short_any = False

        for _, b_ticker, b_id, _ in active_benchmarks:
            per_bench_usd[b_id] = {}
            per_bench_local[b_id] = {}
            for tf in ("weekly", "monthly"):
                u_pts, u_short = build_inst_series(usd_resampled, t, b_ticker, tf)
                l_pts, l_short = build_inst_series(local_resampled, t, b_ticker, tf)
                per_bench_usd[b_id][tf] = u_pts
                per_bench_local[b_id][tf] = l_pts
                is_short_any = is_short_any or u_short or l_short

        default_series = per_bench_usd["ACWI"]
        default_local = per_bench_local["ACWI"]
        if not default_series["weekly"] or not default_series["monthly"]:
            continue

        instruments.append({
            "id": spec.id,
            "shortCode": spec.short_code,
            "name": spec.name,
            "yfTicker": t,
            "assetType": spec.asset_type,
            "watchlist": spec.region,
            "categories": list(spec.categories),
            "flag": spec.flag,
            "currency": spec.currency,
            "returnBasis": spec.return_basis,
            "provider": spec.provider,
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
