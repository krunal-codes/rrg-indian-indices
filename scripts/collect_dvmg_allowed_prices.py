#!/usr/bin/env python3
"""Only yfinance: preserve adjusted and price-only closes, volume and splits."""
import csv
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import yfinance as yf
from collect_dvmg_current_screener import write

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/dvmg/current/screener-yfinance'


def finite(value):
    try:
        return not isinstance(value, bool) and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def main():
    metadata=BASE/'universe-metadata.csv'
    if not metadata.exists():metadata.write_bytes((ROOT/'data/nifty500_constituents.csv').read_bytes())
    symbols = [r['Symbol'] for r in csv.DictReader(metadata.open())]
    destination = BASE / 'price-batches'
    destination.mkdir(parents=True, exist_ok=True)
    tickers = [s + '.NS' for s in symbols] + ['^NSEI']
    stocks, benchmark = {}, []
    for start in range(0, len(tickers), 40):
        path = destination / f'{start:04d}.json'
        if not path.exists():
            requested = tickers[start:start + 40]
            frame = yf.download(requested, period='2y', auto_adjust=False, actions=True,
                                threads=3, progress=False, timeout=15, group_by='ticker')
            batch = {}
            for ticker in requested:
                try:
                    values = frame[ticker]
                except KeyError:
                    batch[ticker] = []
                    continue
                rows = []
                for date, r in values.iterrows():
                    adjusted, close = r.get('Adj Close'), r.get('Close')
                    if ticker == '^NSEI':
                        adjusted = close
                    if not finite(adjusted) or float(adjusted) <= 0 or not finite(close) or float(close) <= 0:
                        continue
                    rows.append({'date': date.date().isoformat(), 'close': float(adjusted),
                                 'price_close': float(close),
                                 'volume': float(r['Volume']) if finite(r.get('Volume')) else None,
                                 'split': float(r['Stock Splits']) if finite(r.get('Stock Splits')) else None})
                batch[ticker] = rows
            write(path, {'provider': 'yfinance', 'retrieved_at': datetime.now(timezone.utc).isoformat(),
                         'requested': requested, 'series': batch})
        saved = json.loads(path.read_text())
        for ticker, rows in saved['series'].items():
            if ticker == '^NSEI':
                benchmark = rows
            else:
                stocks[ticker[:-3]] = rows
        print(json.dumps({'batch': start // 40 + 1, 'completed': min(start + 40, len(tickers))}), flush=True)
    if not benchmark:
        raise RuntimeError('Yahoo price benchmark unavailable; no replacement fabricated')
    write(BASE / 'prices.json', {'source': 'yfinance', 'retrieved_at': datetime.now(timezone.utc).isoformat(),
                                'stocks': stocks, 'benchmark': benchmark,
                                'price_basis': 'close: dividend-adjusted stock close; price_close: Yahoo split-adjusted price excluding cash dividends',
                                'benchmark_basis': 'Nifty50 price index, ^NSEI; price-only RS uses price_close on both sides',
                                'failures': [s for s in symbols if not stocks.get(s)]})


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,default=BASE);args=parser.parse_args();BASE=args.directory.resolve()
    if not BASE.is_relative_to(ROOT/'data/dvmg/current'):raise ValueError('Output outside current-data root')
    main()
