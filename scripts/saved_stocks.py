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
ENV_PATH = ROOT / '.env.local'
_LOCK = RLock()
_CUSTOM = {}
_CLOUD_STATE = {'token': None, 'etag': None, 'lastPull': 0.0, 'lastSync': None}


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


def _read_env_local():
    values = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def _cloud_config():
    env_local = _read_env_local()
    gist_id = (os.environ.get('SAVED_STOCKS_GIST_ID') or env_local.get('SAVED_STOCKS_GIST_ID') or '').strip()
    if not gist_id:
        return None
    token = (os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or env_local.get('GITHUB_TOKEN') or env_local.get('GH_TOKEN') or _CLOUD_STATE.get('token') or '').strip()
    if not token:
        import shutil, subprocess
        gh = shutil.which('gh') or next((p for p in ('/opt/homebrew/bin/gh', '/usr/local/bin/gh') if Path(p).exists()), None)
        if gh:
            try:
                res = subprocess.run([gh, 'auth', 'token'], capture_output=True, text=True, timeout=5)
                if res.returncode == 0 and res.stdout.strip():
                    token = res.stdout.strip()
                    _CLOUD_STATE['token'] = token
            except Exception:
                pass
    return (gist_id, token) if token else None


def _gist_request(method, gist_id, token, body=None, etag=None):
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'rrg-indian-indices',
    }
    if etag:
        headers['If-None-Match'] = etag
    data = None
    if body is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(body).encode('utf-8')
    req = Request(f'https://api.github.com/gists/{gist_id}', data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read().decode('utf-8'))
    except HTTPError as err:
        if err.code == 304:
            return 304, dict(err.headers), None
        raise


def _push_cloud(entries):
    cfg = _cloud_config()
    if not cfg:
        return {'provider': 'github-gist', 'configured': False, 'ok': False}
    gist_id, token = cfg
    now = datetime.now(timezone.utc).isoformat()
    doc = {'version': 1, 'updatedAt': now, 'items': [{'symbol': e['symbol'], 'savedAt': e['savedAt']} for e in entries]}
    try:
        _, headers, _ = _gist_request('PATCH', gist_id, token, body={'files': {'saved_stocks.json': {'content': json.dumps(doc, indent=2)}}})
        if headers.get('ETag'):
            _CLOUD_STATE['etag'] = headers['ETag']
        status = {'provider': 'github-gist', 'configured': True, 'ok': True, 'updatedAt': now}
        _CLOUD_STATE['lastSync'] = status
        return status
    except Exception as exc:
        status = {'provider': 'github-gist', 'configured': True, 'ok': False, 'error': str(exc)}
        _CLOUD_STATE['lastSync'] = status
        return status


def _pull_cloud(entries):
    import time
    cfg = _cloud_config()
    if not cfg:
        return entries, {'provider': 'github-gist', 'configured': False, 'ok': False}
    now = time.monotonic()
    if entries and now - _CLOUD_STATE['lastPull'] < 30:
        return entries, _CLOUD_STATE.get('lastSync') or {'provider': 'github-gist', 'configured': True, 'ok': True}
    gist_id, token = cfg
    try:
        code, headers, payload = _gist_request('GET', gist_id, token, etag=_CLOUD_STATE.get('etag') if entries else None)
        _CLOUD_STATE['lastPull'] = now
        if headers.get('ETag'):
            _CLOUD_STATE['etag'] = headers['ETag']
        if code == 304 or not payload:
            status = _CLOUD_STATE.get('lastSync') or {'provider': 'github-gist', 'configured': True, 'ok': True}
            _CLOUD_STATE['lastSync'] = status
            return entries, status
        raw = ((payload.get('files') or {}).get('saved_stocks.json') or {}).get('content')
        if not raw:
            status = {'provider': 'github-gist', 'configured': True, 'ok': True}
            _CLOUD_STATE['lastSync'] = status
            return entries, status
        cloud = json.loads(raw)
        items = cloud.get('items') or []
        cloud_syms = [normalize_symbol(it['symbol']) for it in items if isinstance(it, dict) and it.get('symbol')]
        local_by_sym = {e['symbol']: e for e in entries}
        cloud_updated = cloud.get('updatedAt') or ''
        local_updated = max((e.get('savedAt', '') for e in entries), default='')
        if (not entries and cloud_syms) or (cloud_updated and cloud_updated > local_updated and set(cloud_syms) != set(local_by_sym)):
            current = _current()
            merged = []
            for it in items:
                sym = normalize_symbol(it['symbol'])
                if sym in local_by_sym:
                    merged.append(local_by_sym[sym])
                else:
                    row = current.get(sym) or _resolve_cached_stock(sym)
                    if row is not None:
                        merged.append({'symbol': sym, 'savedAt': it.get('savedAt') or cloud_updated or datetime.now(timezone.utc).isoformat(), 'snapshot': row})
            _write(merged)
            entries = merged
        status = {'provider': 'github-gist', 'configured': True, 'ok': True, 'updatedAt': cloud_updated or None}
        _CLOUD_STATE['lastSync'] = status
        return entries, status
    except Exception as exc:
        status = {'provider': 'github-gist', 'configured': True, 'ok': False, 'error': str(exc)}
        _CLOUD_STATE['lastSync'] = status
        return entries, status


def _payload(entries, cloud_sync=None):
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
    result = {'asOfDate': min(dates) if dates else '', 'universe': 'Saved Stocks', 'benchmark': 'Per-sector',
              'totalStocks': len(stocks), 'stocks': stocks,
              'stageCounts': {stage: sum(s.get('stage') == stage for s in stocks) for stage in ('Stage 1','Stage 2','Stage 3','Stage 4')}}
    if cloud_sync is not None:
        result['cloudSync'] = cloud_sync
    return result


def get_saved_stocks():
    with _LOCK:
        entries, cloud_sync = _pull_cloud(_read())
        return _payload(entries, cloud_sync)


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


def save_stocks(symbols):
    if not isinstance(symbols, list) or not symbols:
        raise ValueError('Select at least one stock to save')
    selected = dict.fromkeys(normalize_symbol(symbol) for symbol in symbols)
    with _LOCK:
        entries = _read()
        existing = {entry['symbol'] for entry in entries}
        new_symbols = [symbol for symbol in selected if symbol not in existing]
        if not new_symbols:
            return _payload(entries)
        current = _current()
        saved_at = datetime.now(timezone.utc).isoformat()
        for symbol in new_symbols:
            row = current.get(symbol) or _resolve_cached_stock(symbol)
            if row is None:
                raise ValueError(f'{symbol}: Stock data unavailable. Check this stock in Stage 2 before saving it.')
            entries.append({'symbol': symbol, 'savedAt': saved_at, 'snapshot': row})
        _write(entries)
        return _payload(entries, _push_cloud(entries))


def change_saved_stock(action, symbol):
    symbol = normalize_symbol(symbol)
    if action == 'save':
        return save_stocks([symbol])
    if action != 'remove':
        raise ValueError('Choose save or remove')
    with _LOCK:
        entries = [entry for entry in _read() if entry['symbol'] != symbol]
        _write(entries)
        return _payload(entries, _push_cloud(entries))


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
