"""Observed sector-vs-market and stock-vs-sector rotation; no basket proxies."""
import re
import pandas as pd
from stock_mini_charts import _frame, _column, ROOT
from rrg_math import compute_rrg_style_series, classify_quadrant

# Broad industry mappings only where a corresponding official index exists.
SECTORS = {
 'Financial Services': 'NIFTY_FINANCIAL_SERVICES', 'Information Technology': 'NIFTY_IT',
 'Healthcare': 'NIFTY_HEALTHCARE', 'Automobile and Auto Components': 'NIFTY_AUTO',
 'Fast Moving Consumer Goods': 'NIFTY_FMCG', 'Metals & Mining': 'NIFTY_METAL',
 'Oil Gas & Consumable Fuels': 'NIFTY_OIL_GAS', 'Realty': 'NIFTY_REALTY',
 'Consumer Durables': 'NIFTY_CONSUMER_DURABLES', 'Consumer Services': 'NIFTY_CONSUMER_SERVICES',
 'Chemicals': 'NIFTY_CHEMICALS', 'Capital Goods': 'NIFTY_CAPITAL_GOODS',
 'Power': 'NIFTY_POWER', 'Telecommunication': 'NIFTY_TELECOMMUNICATIONS',
 'Construction Materials': 'NIFTY_CEMENT', 'Construction': 'NIFTY_CONSTRUCTION',
 'Media Entertainment & Publication': 'NIFTY_MEDIA',
}
CACHE = ROOT / 'rrg-indian-indices/data/processed'


def rotation_series(stock, benchmark, cutoff):
    out = {}
    for tf, freq in [('weekly', 'W-FRI'), ('monthly', 'ME')]:
        # A shared observed cutoff prevents a newer stock being compared to an older index.
        a, b = stock.loc[:cutoff].dropna(), benchmark.loc[:cutoff].dropna()
        if a.empty or b.empty:
            out[tf] = {'points': [], 'status': 'unavailable', 'asOf': None}
            continue
        end = min(a.index[-1], b.index[-1], cutoff)
        a, b = a.loc[:end].resample(freq).last(), b.loc[:end].resample(freq).last()
        ratio, momentum, short = compute_rrg_style_series(a, b)
        valid = pd.DataFrame({'rsRatio': ratio, 'rsMomentum': momentum}).dropna().tail(8)
        points = [{'date': str(min(date, end).date()), 'rsRatio': round(float(row.rsRatio), 3),
                   'rsMomentum': round(float(row.rsMomentum), 3), 'partial': bool(date > end)}
                  for date, row in valid.iterrows()]
        out[tf] = {'points': points, 'status': ('short_window' if short else 'ok') if points else 'unavailable',
                   'asOf': str(end.date()), 'quadrant': classify_quadrant(float(valid.iloc[-1].rsRatio), float(valid.iloc[-1].rsMomentum)) if points else None}
    return out


def build_stage_rotation(symbols, as_of):
    if not isinstance(symbols, list) or len(symbols) > 2000 or any(not isinstance(s, str) or not re.fullmatch(r'[A-Z0-9&_.-]{1,30}', s) for s in symbols):
        raise ValueError('Provide at most 2000 valid stock symbols')
    if not isinstance(as_of, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', as_of):
        raise ValueError('Provide an ISO asOf date')
    cutoff = pd.Timestamp(as_of)
    indices = pd.read_csv(CACHE / 'official_daily_prices.csv.gz', parse_dates=['date'], index_col='date').sort_index()
    frames = [_frame(CACHE / name) for name in ('nse_expanded_adj_daily.csv.gz', 'nifty500_stocks_daily.csv.gz')]
    metadata = {}
    for name in ('nse_expanded_constituents.csv', 'nifty500_constituents.csv'):
        path = ROOT / 'data' / name
        if path.exists():
            for _, row in pd.read_csv(path).iterrows():
                metadata[str(row['Symbol'])] = str(row.get('Industry', ''))
    sectors, stocks = {}, {}
    for symbol in dict.fromkeys(symbols):
        industry = metadata.get(symbol, '')
        index = SECTORS.get(industry)
        if not index or index not in indices or 'NIFTY_500' not in indices:
            stocks[symbol] = {'sector': industry or None, 'benchmark': None, 'reason': 'No verified sector index mapping', 'series': {}}
            continue
        if industry not in sectors:
            sectors[industry] = {'id': industry, 'name': industry, 'benchmark': 'NIFTY_500', 'index': index,
                                 'series': rotation_series(indices[index], indices['NIFTY_500'], cutoff)}
        source = next(((f, _column(f, symbol)) for f in frames if _column(f, symbol)), None)
        stocks[symbol] = {'sector': industry, 'benchmark': index,
                         'reason': None if source else 'Price history unavailable',
                         'series': rotation_series(source[0][source[1]], indices[index], cutoff) if source else {}}
    return {'sectors': list(sectors.values()), 'stocks': stocks, 'asOf': as_of}
