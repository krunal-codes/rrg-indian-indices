"""Daily close/200-SMA screening, independent of Stage 2 conditions."""
from __future__ import annotations

import pandas as pd


def above_sma200_status(series: pd.Series) -> dict:
    closes = pd.to_numeric(series, errors='coerce').dropna().sort_index()
    closes = closes[~closes.index.duplicated(keep='last')]
    averages = closes.rolling(200, min_periods=200).mean()
    frame = pd.DataFrame({'close': closes, 'sma': averages}).dropna()
    result = {
        'above200Sma': None, 'daysAbove200Sma': None,
        'above200SmaSince': None, 'above200SmaStartKnown': False,
        'above200SmaAsOf': str(closes.index[-1].date()) if len(closes) else None,
    }
    if frame.empty:
        return result
    above = frame['close'] > frame['sma']
    result['above200Sma'] = bool(above.iloc[-1])
    count = 0
    for value in reversed(above.tolist()):
        if not value:
            break
        count += 1
    result['daysAbove200Sma'] = count
    result['above200SmaStartKnown'] = count < len(frame)
    if count:
        result['above200SmaSince'] = str(frame.index[-count].date())
    return result
