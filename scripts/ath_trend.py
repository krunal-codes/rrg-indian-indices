"""Dated monthly closes including the prior peak and the latest observed daily close."""
from __future__ import annotations
import pandas as pd


def build_ath_trend(series: pd.Series, prior_month: str, as_of: str | None = None) -> dict | None:
    closes = pd.to_numeric(series, errors='coerce').dropna().sort_index()
    if as_of:
        closes = closes.loc[closes.index <= pd.Timestamp(as_of)]
    if closes.empty:
        return None
    closes = closes[~closes.index.duplicated(keep='last')]
    start = min(pd.Timestamp(prior_month + '-01'), closes.index[-1] - pd.DateOffset(years=2))
    closes = closes.loc[closes.index >= start]
    # Actual session dates avoid placing a current-month quote at a future month end.
    points = closes.groupby(closes.index.to_period('M')).tail(1)
    return {'source': 'Yahoo Finance unadjusted daily-price cache',
            'points': [{'date': str(dt.date()), 'close': round(float(value), 2)} for dt, value in points.items()]}
