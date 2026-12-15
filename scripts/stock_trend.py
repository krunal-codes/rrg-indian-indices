"""Compact dated charts from observed daily closes; SMA uses 200 daily observations."""
from __future__ import annotations
import pandas as pd


def build_stock_trend(series: pd.Series, as_of: str | None = None, basis: str = 'adjusted', years: int = 1) -> dict | None:
    closes = pd.to_numeric(series, errors='coerce').dropna().sort_index()
    if as_of:
        closes = closes.loc[closes.index <= pd.Timestamp(as_of)]
    if closes.empty:
        return None
    closes = closes[~closes.index.duplicated(keep='last')]
    frame = pd.DataFrame({'close': closes, 'sma200': closes.rolling(200, min_periods=200).mean()})
    frame = frame.loc[frame.index >= frame.index[-1] - pd.DateOffset(years=years)]
    # Weekly endpoints retain the actual session date, including a partial final week.
    frame = frame.groupby(frame.index.to_period('W-FRI')).tail(1)
    return {
        'priceBasis': basis,
        'years': years,
        'source': 'Yahoo Finance daily-price cache',
        'points': [{'date': str(dt.date()), 'close': round(float(row['close']), 2),
                    'sma200': round(float(row['sma200']), 2) if pd.notna(row['sma200']) else None}
                   for dt, row in frame.iterrows()],
    }
