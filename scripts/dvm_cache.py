"""Validated local cache of observed browser DVM scores; never fetches provider data."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
import json
import math
from pathlib import Path
import re
import tempfile
import os
import sys
import fcntl
from urllib.parse import urlsplit

CACHE_PATH = Path(__file__).resolve().parents[1] / 'data' / 'trendlyne_dvm.json'
METRICS = ('durability', 'valuation', 'momentum')


def validate_row(row):
    if not isinstance(row, dict):
        raise ValueError('Invalid DVM row')
    symbol = row.get('symbol', '')
    if not isinstance(symbol, str) or not re.fullmatch(r'[A-Z0-9&_.-]{1,30}', symbol):
        raise ValueError('Invalid DVM symbol')
    url = urlsplit(row.get('sourceUrl', ''))
    if (url.scheme != 'https' or url.netloc != 'trendlyne.com' or url.query or url.fragment
            or not re.fullmatch(r'/equity/\d+/' + re.escape(symbol) + r'/[^/]+/', url.path)):
        raise ValueError('DVM source must match the stock overview URL')
    try:
        fetched = datetime.fromisoformat(row['fetchedAt'].replace('Z', '+00:00'))
        if fetched.tzinfo is None or fetched > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise ValueError('Invalid retrieval timestamp')
    except (KeyError, TypeError, AttributeError):
        raise ValueError('Missing retrieval timestamp') from None
    clean = {key: row.get(key) for key in ('symbol', 'sourceUrl', 'fetchedAt')}
    # Score cards do not expose an independent provider timestamp.
    clean['scoreAsOf'] = None
    for metric in METRICS:
        value = row.get(metric)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 100):
            raise ValueError('DVM scores must be null or a number from 0 to 100')
        clean[metric] = value
    clean['status'] = row.get('status', 'unavailable')
    if clean['status'] not in ('available', 'partial', 'unavailable', 'blocked'):
        raise ValueError('Invalid DVM status')
    count = sum(clean[key] is not None for key in METRICS)
    if (clean['status'] == 'available' and count != 3) or (clean['status'] == 'partial' and not 0 < count < 3):
        raise ValueError('DVM status does not match available scores')
    if clean['status'] in ('unavailable', 'blocked') and count:
        raise ValueError('Unavailable DVM row contains scores')
    clean['lastAttemptAt'] = row.get('lastAttemptAt', row['fetchedAt'])
    attempt = datetime.fromisoformat(clean['lastAttemptAt'].replace('Z', '+00:00'))
    if attempt.tzinfo is None or attempt < fetched or attempt > datetime.now(timezone.utc) + timedelta(minutes=5):
        raise ValueError('Invalid last attempt timestamp')
    clean['lastAttemptStatus'] = row.get('lastAttemptStatus', clean['status'])
    if clean['lastAttemptStatus'] not in ('available', 'partial', 'unavailable', 'blocked'):
        raise ValueError('Invalid last attempt status')
    clean['error'] = str(row.get('error') or '')[:300] or None
    return clean


def get_dvm_cache():
    if not CACHE_PATH.exists():
        return {'source': 'Trendlyne browser observations', 'stocks': {}}
    raw = json.loads(CACHE_PATH.read_text())
    stocks = raw.get('stocks')
    if not isinstance(stocks, dict):
        raise ValueError('Unreadable DVM cache; original file preserved')
    result = {}
    for symbol, row in stocks.items():
        clean = validate_row(row)
        if symbol != clean['symbol']:
            raise ValueError('DVM cache symbol mismatch')
        result[symbol] = clean
    return {'source': 'Trendlyne browser observations', 'stocks': result}


def merge_dvm_rows(rows):
    """Import observed results atomically; failed/partial refresh retains prior full scores."""
    validated = [validate_row(row) for row in rows]
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CACHE_PATH.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        payload = get_dvm_cache()
        for row in validated:
            previous = payload['stocks'].get(row['symbol'])
            if previous and datetime.fromisoformat(row['fetchedAt'].replace('Z', '+00:00')) < datetime.fromisoformat(previous['lastAttemptAt'].replace('Z', '+00:00')):
                continue
            if previous and previous['status'] == 'available' and row['status'] != 'available':
                row = {**previous, 'lastAttemptAt': row['fetchedAt'], 'lastAttemptStatus': row['status'], 'error': row['error']}
            payload['stocks'][row['symbol']] = row
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=CACHE_PATH.parent, prefix='.dvm-', suffix='.tmp', delete=False) as file:
                temporary = file.name
                json.dump(payload, file, allow_nan=False, indent=2)
                file.write('\n')
            os.replace(temporary, CACHE_PATH)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return payload


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-file', required=True, help='JSON array (or {stocks: [...]}) of observed browser results')
    args = parser.parse_args()
    document = json.loads(sys.stdin.read() if args.import_file == '-' else Path(args.import_file).read_text())
    rows = document if isinstance(document, list) else document['stocks']
    result = merge_dvm_rows(rows)
    print(f"DVM cache now contains {len(result['stocks'])} stocks")
