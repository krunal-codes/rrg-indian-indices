"""Dated weekly closes with 40-week SMA over a 10-year window."""
from __future__ import annotations
import pandas as pd


def build_ath_trend(series: pd.Series, prior_month: str, as_of: str | None = None) -> dict | None:
    closes = pd.to_numeric(series, errors='coerce').dropna().sort_index()
    if as_of:
        closes = closes.loc[closes.index <= pd.Timestamp(as_of)]
    if closes.empty:
        return None
    closes = closes[~closes.index.duplicated(keep='last')]
    # Actual session dates avoid placing a current-week quote at a future Friday.
    weekly = closes.groupby(closes.index.to_period('W-FRI')).tail(1)
    sma40 = weekly.rolling(40, min_periods=40).mean()
    start = weekly.index[-1] - pd.DateOffset(years=10)
    mask = weekly.index >= start
    weekly = weekly.loc[mask]
    sma40 = sma40.loc[mask]
    return {
        'source': 'Yahoo Finance unadjusted daily-price cache (weekly closes + 40W SMA)',
        'points': [
            {
                'date': str(dt.date()),
                'close': round(float(value), 2),
                'sma40': round(float(sma40.loc[dt]), 2) if pd.notna(sma40.loc[dt]) else None,
            }
            for dt, value in weekly.items()
        ],
    }
