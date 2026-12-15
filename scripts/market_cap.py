"""Dated INR market-cap snapshots from Yahoo Finance's NSE equity screener."""
from __future__ import annotations
from datetime import datetime, timezone
import json
import math
from pathlib import Path

CACHE_PATH = Path(__file__).resolve().parents[1] / 'data/stock_market_caps.json'


def parse_market_cap_quote(quote: dict) -> tuple[str, dict] | None:
    symbol = str(quote.get('symbol', ''))
    value = quote.get('marketCap')
    observed = quote.get('regularMarketTime')
    if not symbol.endswith('.NS') or quote.get('currency') != 'INR':
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        return None
    if not isinstance(observed, (int, float)) or not math.isfinite(observed) or observed <= 0:
        return None
    try:
        date = datetime.fromtimestamp(observed, timezone.utc).date().isoformat()
    except (ValueError, OSError, OverflowError):
        return None
    return symbol[:-3], {'marketCapCr': round(value / 10_000_000, 2), 'marketCapAsOf': date, 'marketCapSource': 'Yahoo Finance', 'marketCapSourceUrl': f'https://finance.yahoo.com/quote/{symbol}/'}


def load_market_caps(path: Path | None = None) -> dict:
    try:
        return json.loads((path or CACHE_PATH).read_text()).get('stocks', {})
    except (OSError, ValueError):
        return {}


def refresh_market_caps(symbols: list[str], path: Path = CACHE_PATH, screen=None) -> dict:
    import yfinance as yf
    from yfinance import EquityQuery
    query = EquityQuery('and', [EquityQuery('eq', ['region', 'in']), EquityQuery('eq', ['exchange', 'NSI']), EquityQuery('gt', ['intradaymarketcap', 0])])
    cached = load_market_caps(path)
    wanted = set(symbols)
    found = set()
    call = screen or yf.screen
    offset = 0
    try:
        while True:
            response = call(query, offset=offset, size=250, sortField='intradaymarketcap', sortAsc=False)
            quotes = response.get('quotes', []) if isinstance(response, dict) else []
            if not quotes:
                break
            for quote in quotes:
                parsed = parse_market_cap_quote(quote)
                if parsed:
                    symbol, row = parsed
                    old = cached.get(symbol)
                    if old is None or old['marketCapAsOf'] <= row['marketCapAsOf']:
                        cached[symbol] = row
                    if symbol in wanted:
                        found.add(symbol)
            offset += len(quotes)
            if found == wanted or offset >= int(response.get('total', offset)):
                break
    except Exception as exc:
        print(f'Market cap: retaining dated cache after source failure ({exc})')
    if cached:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.json.tmp')
        temporary.write_text(json.dumps({'source': 'Yahoo Finance NSE equity screener', 'lastAttemptAt': datetime.now(timezone.utc).isoformat(), 'stocks': cached}, separators=(',', ':')))
        temporary.replace(path)
    return cached


def enrich_market_caps(stocks: list[dict], refresh: bool = False) -> None:
    """Populate marketCapCr across modules: Yahoo Finance primary, Screener.in consolidated fallback."""
    from top_down import screener_caps
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    symbols = [row['symbol'] for row in stocks if row.get('symbol')]
    yahoo = refresh_market_caps(symbols) if refresh else load_market_caps()
    cutoff = (datetime.now(ZoneInfo('Asia/Kolkata')).date() + timedelta(days=1)).isoformat()
    screener = screener_caps(cutoff)
    for row in stocks:
        sym = row['symbol']
        observed = yahoo.get(sym) or screener.get(sym)
        if observed and observed.get('marketCapCr') is not None:
            row.update({
                'marketCapCr': observed.get('marketCapCr'),
                'marketCapAsOf': observed.get('marketCapAsOf'),
                'marketCapSource': observed.get('marketCapSource') or ('Yahoo Finance' if sym in yahoo else 'Screener.in consolidated overview'),
                'marketCapSourceUrl': observed.get('marketCapSourceUrl'),
            })
        else:
            row.update({'marketCapCr': None, 'marketCapAsOf': None, 'marketCapSource': None, 'marketCapSourceUrl': None})
        if observed:row['marketCapSourceUrl']=f"https://www.screener.in/company/{row['symbol']}/consolidated/"
