"""Completed-session volume / preceding 20 sessions, without filling missing data."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

VOLUME_CACHE = Path(__file__).resolve().parents[1] / 'rrg-indian-indices/data/processed/nse_expanded_vol_daily.csv.gz'


def completed_cutoff(as_of: str, now: datetime | None = None) -> pd.Timestamp:
    local = (now or datetime.now(ZoneInfo('Asia/Kolkata'))).astimezone(ZoneInfo('Asia/Kolkata'))
    # Allow closing prints to settle; never compare an incomplete day with full days.
    last = local.date() if (local.hour, local.minute) >= (16, 0) else local.date() - timedelta(days=1)
    return min(pd.Timestamp(as_of).normalize(), pd.Timestamp(last))


def volume_signal(volumes: pd.Series, closes: pd.Series, sessions: pd.DatetimeIndex,
                  as_of: str, now: datetime | None = None) -> dict:
    cutoff = completed_cutoff(as_of, now)
    dates = pd.DatetimeIndex(sessions).drop_duplicates().sort_values()
    dates = dates[dates <= cutoff]
    v = pd.to_numeric(volumes, errors='coerce').sort_index()
    v = v[~v.index.duplicated(keep='last')]
    v = v.where(np.isfinite(v) & (v >= 0)).reindex(dates)
    c = pd.to_numeric(closes, errors='coerce').sort_index()
    c = c[~c.index.duplicated(keep='last')].reindex(dates)
    baseline = v.shift(1).rolling(20, min_periods=20).mean()
    ratios = (v / baseline.where(baseline > 0)).replace([np.inf, -np.inf], np.nan)
    as_of_date = str(dates[-1].date()) if len(dates) else str(cutoff.date())
    observed = v.dropna()
    result = {
        'asOfDate': as_of_date,
        'source': 'Yahoo Finance daily-volume cache',
        'sourceAsOf': str(observed.index[-1].date()) if len(observed) else None,
        'latestRatio': round(float(ratios.iloc[-1]), 2) if len(ratios) and pd.notna(ratios.iloc[-1]) else None,
        'windowComplete': len(ratios) >= 5 and bool(ratios.tail(5).notna().all()),
        'recentSpike': None,
        'spikes1y': [],
    }
    if not len(dates):
        return result
    start = dates[-1] - pd.DateOffset(years=1)
    for position in np.flatnonzero((ratios >= 2) & (dates >= start)):
        i = int(position)
        date, ratio = dates[i], ratios.iloc[i]
        change = None
        if i > 0 and pd.notna(c.iloc[i]) and pd.notna(c.iloc[i - 1]) and c.iloc[i - 1] > 0:
            change = (float(c.iloc[i]) / float(c.iloc[i - 1]) - 1) * 100
        event = {
            'date': str(date.date()), 'ratio': round(float(ratio), 2),
            'volume': float(v.iloc[i]), 'sessionsAgo': len(dates) - 1 - i,
            'direction': 'Unavailable' if change is None else 'Up' if change > 0 else 'Down' if change < 0 else 'Flat',
            'priceChangePct': round(change, 2) if change is not None else None,
        }
        result['spikes1y'].append(event)
        if event['sessionsAgo'] < 5:
            result['recentSpike'] = event
    return result


def load_volume_cache() -> pd.DataFrame:
    if VOLUME_CACHE.exists():
        frame = pd.read_csv(VOLUME_CACHE, parse_dates=['Date'], index_col='Date').sort_index()
        frame.columns = [str(c).removesuffix('.NS').removesuffix('.BO') for c in frame.columns]
        return frame.loc[:, ~frame.columns.duplicated()]
    return pd.DataFrame()


def enrich_volume_signals(rows: list[dict], closes: pd.DataFrame,
                          sessions: pd.DatetimeIndex, as_of: str, refresh: bool = False) -> None:
    volumes = load_volume_cache()
    cutoff = completed_cutoff(as_of)
    expected = pd.DatetimeIndex(sessions)
    expected = expected[expected <= cutoff]
    target = expected.max() if len(expected) else cutoff
    if refresh:
        missing = []
        for row in rows:
            col = next((c for c in (row['symbol'], row['symbol'] + '.NS') if c in volumes), None)
            latest = volumes[col].dropna().index.max() if col else pd.NaT
            complete = col is not None and bool(volumes[col].reindex(expected[-25:]).notna().all())
            if pd.isna(latest) or latest < target or not complete:
                missing.append(row['symbol'])
        if missing:
            import yfinance as yf
            for offset in range(0, len(missing), 100):
                symbols = missing[offset:offset + 100]
                tickers = [s + ('.BO' if s.isdigit() else '.NS') for s in symbols]
                try:
                    raw = yf.download(tickers, start=str((target - pd.DateOffset(years=1, days=45)).date()),
                                      end=str((target + pd.Timedelta(days=1)).date()),
                                      auto_adjust=False, progress=False, threads=True)
                    if raw.empty:
                        continue
                    fresh = raw['Volume'] if isinstance(raw.columns, pd.MultiIndex) else raw[['Volume']].rename(columns={'Volume': tickers[0]})
                    if fresh.index.tz is not None:
                        fresh.index = fresh.index.tz_localize(None)
                    fresh.columns = [str(c).removesuffix('.NS').removesuffix('.BO') for c in fresh.columns]
                    volumes = fresh.combine_first(volumes)
                except Exception as exc:
                    print(f'Volume spikes: retaining dated cache after source failure ({exc})')
            if not volumes.empty:
                VOLUME_CACHE.parent.mkdir(parents=True, exist_ok=True)
                volumes.index.name = 'Date'
                temp = VOLUME_CACHE.with_name(VOLUME_CACHE.name + '.tmp')
                volumes.to_csv(temp, compression='gzip')
                temp.replace(VOLUME_CACHE)
    for row in rows:
        symbol = row['symbol']
        vcol = next((c for c in (symbol, symbol + '.NS') if c in volumes), None)
        ccol = next((c for c in (symbol, symbol + '.NS') if c in closes), None)
        row['volumeSignal'] = volume_signal(
            volumes[vcol] if vcol else pd.Series(dtype=float),
            closes[ccol] if ccol else pd.Series(dtype=float),
            sessions, as_of,
        )
