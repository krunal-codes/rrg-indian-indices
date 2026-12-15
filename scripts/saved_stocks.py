"""A local, atomic shortlist. Membership never depends on screening conditions."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from threading import RLock

ROOT = Path(__file__).resolve().parents[1]
SAVED_PATH = ROOT / 'data' / 'saved_stocks.json'
STAGE_PATH = ROOT / 'src' / 'data' / 'stage2Stocks.json'
_LOCK = RLock()
_CUSTOM = {}


def normalize_symbol(value):
    if not isinstance(value, str):
        raise ValueError('Provide a stock symbol')
    symbol = value.strip().upper()
    if symbol.endswith('.NS'):
        symbol = symbol[:-3]
    if not re.fullmatch(r'[A-Z0-9&_-]{1,30}', symbol):
        raise ValueError('Invalid stock symbol')
    return symbol


def _dated(row, as_of):
    return {**deepcopy(row), 'savedDataAsOf': row.get('asOfDate') or row.get('above200SmaAsOf') or as_of}


def remember_custom_stocks(payload):
    with _LOCK:
        for row in payload.get('stocks', []):
            _CUSTOM[row['symbol']] = _dated(row, payload.get('asOfDate', ''))


def _current():
    payload = json.loads(STAGE_PATH.read_text()) if STAGE_PATH.exists() else {}
    rows = {r['symbol']: _dated(r, payload.get('asOfDate', '')) for r in payload.get('stocks', [])}
    for symbol, row in _CUSTOM.items():
        if symbol not in rows or row['savedDataAsOf'] > rows[symbol]['savedDataAsOf']:
            rows[symbol] = deepcopy(row)
    return rows


def _read():
    if not SAVED_PATH.exists():
        return []
    data = json.loads(SAVED_PATH.read_text())
    if data.get('version') != 1 or not isinstance(data.get('entries'), list):
        raise ValueError('Saved stock file is invalid; existing file has been preserved')
    for entry in data['entries']:
        if normalize_symbol(entry['symbol']) != entry['symbol'] or not isinstance(entry.get('snapshot'), dict):
            raise ValueError('Saved stock entry is invalid; existing file has been preserved')
    return data['entries']


def _write(entries):
    SAVED_PATH.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=SAVED_PATH.parent, prefix='.saved-stocks-', suffix='.tmp', delete=False) as file:
            name = file.name
            json.dump({'version': 1, 'entries': entries}, file, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, SAVED_PATH)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def _payload(entries):
    current = _current()
    stocks = []
    for entry in entries:
        row = entry['snapshot']
        latest = current.get(entry['symbol'])
        if latest and latest['savedDataAsOf'] >= row.get('savedDataAsOf', ''):
            row = latest
        stocks.append({**deepcopy(row), 'savedAt': entry['savedAt']})
    from market_cap import enrich_market_caps
    enrich_market_caps(stocks)
    dates = [s.get('savedDataAsOf', '') for s in stocks if s.get('savedDataAsOf')]
    return {'asOfDate': min(dates) if dates else '', 'universe': 'Saved Stocks', 'benchmark': 'Per-sector',
            'totalStocks': len(stocks), 'stocks': stocks,
            'stageCounts': {stage: sum(s.get('stage') == stage for s in stocks) for stage in ('Stage 1','Stage 2','Stage 3','Stage 4')}}


def get_saved_stocks():
    with _LOCK:
        return _payload(_read())


def _resolve_cached_stock(symbol):
    """RRG/ATH can include observed stocks absent from the full Stage 2 screen."""
    import pandas as pd
    from stock_mini_charts import _frame, _column, PRICE_PATHS
    from generate_stage2_stocks import _analyze_stock_series, INDIA_INDICES_CACHE
    from stock_trend import build_stock_trend
    from sma_screen import above_sma200_status
    from volume_spikes import VOLUME_CACHE, volume_signal
    source = next(((frame, _column(frame, symbol)) for frame in [_frame(path) for path in PRICE_PATHS] if _column(frame, symbol)), None)
    if source is None:
        return None
    frame, column = source
    closes = pd.to_numeric(frame[column], errors='coerce').dropna()
    if closes.empty:
        return None
    info = {'name': symbol, 'sector': 'Unavailable', 'subIndustry': 'Unavailable'}
    for filename in ('nse_expanded_constituents.csv', 'nifty500_constituents.csv'):
        path = ROOT / 'data' / filename
        if path.exists():
            meta = pd.read_csv(path)
            rows = meta[meta['Symbol'] == symbol]
            if not rows.empty:
                r = rows.iloc[0]
                info = {'name': str(r.get('Company Name', symbol)), 'sector': str(r.get('Industry', 'Unavailable')),
                        'subIndustry': str(r.get('SubIndustry', 'Unavailable'))}
    indices = pd.read_csv(INDIA_INDICES_CACHE, parse_dates=['date'], index_col='date')
    benchmark = indices['NIFTY_50'].dropna().resample('W-FRI').last().dropna()
    volumes = _frame(VOLUME_CACHE)
    vcol = _column(volumes, symbol)
    volume = volumes[vcol] if vcol else None
    row = _analyze_stock_series(symbol, closes, benchmark, info, s_volume=volume)
    date = str(closes.index[-1].date())
    if row is None:
        row = {'symbol': symbol, **info, 'stage': 'Unavailable', 'daysInStage2': 0, 'price': float(closes.iloc[-1]),
               'trend1y': build_stock_trend(closes, date, basis='adjusted'), **above_sma200_status(closes),
               'volumeSignal': volume_signal(volume if volume is not None else pd.Series(dtype=float), closes, frame.index, date)}
    return _dated(row, date)


def change_saved_stock(action, symbol):
    symbol = normalize_symbol(symbol)
    if action not in ('save', 'remove'):
        raise ValueError('Choose save or remove')
    with _LOCK:
        entries = _read()
        if action == 'remove':
            entries = [entry for entry in entries if entry['symbol'] != symbol]
        elif not any(entry['symbol'] == symbol for entry in entries):
            row = _current().get(symbol) or _resolve_cached_stock(symbol)
            if row is None:
                raise ValueError('Stock data unavailable. Check this stock in Stage 2 before saving it.')
            entries.append({'symbol': symbol, 'savedAt': datetime.now(timezone.utc).isoformat(), 'snapshot': row})
        _write(entries)
        return _payload(entries)


def refresh_saved_stocks():
    """Called inside Refresh All; retain prior dated rows if a symbol cannot refresh."""
    from generate_stage2_stocks import analyze_custom_symbols
    with _LOCK:
        symbols = [entry['symbol'] for entry in _read()]
    if not symbols:
        return []
    warnings = []
    try:
        payload = analyze_custom_symbols(symbols)
        remember_custom_stocks(payload)
        missing = set(symbols) - {r['symbol'] for r in payload.get('stocks', [])}
        if missing:
            warnings.append('Saved stocks retained older data: ' + ', '.join(sorted(missing)))
    except Exception as exc:
        warnings.append('Saved stocks retained older data: ' + str(exc))
    with _LOCK:
        # Re-read membership so a concurrent remove is never undone by refresh.
        entries, current = _read(), _current()
        for entry in entries:
            row = current.get(entry['symbol'])
            if row and row['savedDataAsOf'] >= entry['snapshot'].get('savedDataAsOf', ''):
                entry['snapshot'] = row
        _write(entries)
    return warnings
