"""Date-limited mini charts from local observed stock prices and volume caches."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re

import pandas as pd

from stock_trend import build_stock_trend
from volume_spikes import VOLUME_CACHE, volume_signal

ROOT = Path(__file__).resolve().parents[1]
PRICE_PATHS = (
    ROOT / 'rrg-indian-indices/data/processed/nifty500_stocks_daily.csv.gz',
    ROOT / 'rrg-indian-indices/data/processed/nse_expanded_adj_daily.csv.gz',
)


@lru_cache(maxsize=4)
def _read_frame(path: str, mtime_ns: int) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=['Date'], index_col='Date').sort_index()


def _frame(path: Path) -> pd.DataFrame:
    return _read_frame(str(path), path.stat().st_mtime_ns) if path.exists() else pd.DataFrame()


def _column(frame: pd.DataFrame, symbol: str) -> str | None:
    short = re.sub(r'\.(NS|BO)$', '', symbol)
    return next((key for key in (symbol, short, short + '.NS') if key in frame.columns), None)


def build_stock_mini_charts(requests: list[dict]) -> dict:
    if not isinstance(requests, list) or len(requests) > 1000:
        raise ValueError('Provide at most 1000 stock chart requests')
    validated = []
    for item in requests:
        if not isinstance(item, dict):
            raise ValueError('Each chart request needs id, symbol and asOf')
        identity, symbol, date = str(item.get('id', '')), str(item.get('symbol', '')).upper(), str(item.get('asOf', ''))
        if not identity or len(identity) > 100 or not re.fullmatch(r'[A-Z0-9&_.-]{1,30}', symbol):
            raise ValueError('Invalid stock chart identity or symbol')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
            raise ValueError('asOf must be an ISO date')
        cutoff = pd.Timestamp(date)  # Also rejects invalid calendar dates.
        validated.append((identity, symbol, date, cutoff))
    prices = [_frame(path) for path in PRICE_PATHS]
    volumes = _frame(VOLUME_CACHE)
    charts = {}
    for identity, symbol, date, cutoff in validated:
        source = next(((frame, _column(frame, symbol)) for frame in prices if _column(frame, symbol)), None)
        if source is None:
            charts[identity] = {'trend1y': None, 'volumeSignal': None, 'asOfDate': None, 'requestedAsOf': date}
            continue
        frame, col = source
        closes = pd.to_numeric(frame[col], errors='coerce').dropna().loc[:cutoff]
        vcol = _column(volumes, symbol)
        charts[identity] = {
            'requestedAsOf': date,
            'asOfDate': str(closes.index[-1].date()) if len(closes) else None,
            'trend1y': build_stock_trend(closes, date, basis='adjusted'),
            'volumeSignal': volume_signal(volumes[vcol] if vcol else pd.Series(dtype=float),
                                          closes, frame.index, date),
        }
    return {'charts': charts}
