"""Unified Stock Data Hub combining prices, classifications, market caps, Stage 2, Top-Down, ATH, DVM, and Screener status."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from market_cap import enrich_market_caps, load_market_caps
from saved_stocks import normalize_symbol


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    except (OSError, ValueError):
        return {}


def load_nse_classification_map() -> dict[str, dict[str, str]]:
    """Return canonical official NSE Sector / Industry / Basic Industry by symbol."""
    cfg = _read_json(ROOT / 'config/india_rrg.json')
    rel = cfg.get('classification_file') or 'data/india-rrg/classification/nse-universe-2026-12-15.json'
    data = _read_json(ROOT / rel)
    names = {r['Symbol']: r.get('Company Name', r['Symbol']) for r in data.get('universe', []) if r.get('Symbol')}
    mapping: dict[str, dict[str, str]] = {}
    for row in data.get('stocks', []):
        sym = row.get('symbol')
        if not sym:
            continue
        mapping[sym] = {
            'name': names.get(sym, sym),
            'sector': row.get('sector') or 'Other',
            'industry': row.get('nseIndustry') or row.get('sector') or 'Other',
            'subIndustry': row.get('industry') or row.get('nseIndustry') or 'Other',
        }
    fallback_path = ROOT / 'data/top-down/classification/nse-basic-industries-2026-12-14.json'
    if fallback_path.exists():
        fb = _read_json(fallback_path)
        for row in fb.get('stocks', []):
            sym = row.get('symbol')
            if not sym or sym in mapping:
                continue
            mapping[sym] = {
                'name': names.get(sym, sym),
                'sector': row.get('sector') or 'Other',
                'industry': row.get('nseIndustry') or row.get('sector') or 'Other',
                'subIndustry': row.get('industry') or row.get('nseIndustry') or 'Other',
            }
    return mapping


def get_stock_hub_summary() -> dict:
    stage2 = _read_json(ROOT / 'src/data/stage2Stocks.json')
    top_down = _read_json(ROOT / 'src/data/topDown.json')
    ath = _read_json(ROOT / 'src/data/athBreakouts.json')
    yahoo_caps = load_market_caps()
    return {
        'asOfDate': stage2.get('asOfDate') or top_down.get('asOf') or '',
        'stage2Stocks': len(stage2.get('stocks', [])),
        'topDownStocks': len(top_down.get('stocks', [])),
        'athBreakoutStocks': len(ath.get('stocks', [])),
        'yahooMarketCaps': len(yahoo_caps),
        'marketCapPolicy': 'Yahoo Finance primary · Screener.in consolidated fallback',
    }


def get_stock_hub_record(raw_symbol: str) -> dict:
    symbol = normalize_symbol(raw_symbol)
    stage2 = _read_json(ROOT / 'src/data/stage2Stocks.json')
    top_down = _read_json(ROOT / 'src/data/topDown.json')
    ath = _read_json(ROOT / 'src/data/athBreakouts.json')

    s2 = next((r for r in stage2.get('stocks', []) if r.get('symbol') == symbol), None)
    td = next((r for r in top_down.get('stocks', []) if r.get('symbol') == symbol), None)
    ab = next((r for r in ath.get('stocks', []) if r.get('symbol') == symbol), None)
    if not any((s2, td, ab)):
        raise KeyError(f'Stock {symbol} not found in Stage 2, Top-Down, or ATH Breakout datasets')

    cap_row = {'symbol': symbol}
    enrich_market_caps([cap_row], refresh=False)

    from dvm_cache import get_dvm_cache
    dvm = get_dvm_cache().get('stocks', {}).get(symbol)
    from business_fundamentals import payload as get_business_payload
    fund = get_business_payload().get('stocks', {}).get(symbol)
    from saved_stocks import get_saved_stocks
    saved_syms = {s['symbol'] for s in get_saved_stocks().get('stocks', [])}

    return {
        'symbol': symbol,
        'name': (td or s2 or ab or {}).get('name', symbol),
        'sector': (td or s2 or ab or {}).get('sector', 'Unavailable'),
        'subIndustry': (td or s2 or ab or {}).get('subIndustry', 'Unavailable'),
        'price': (s2 or td or ab or {}).get('price') or (ab or {}).get('currentPrice'),
        'priceAsOf': (s2 or {}).get('above200SmaAsOf') or (td or {}).get('asOf') or stage2.get('asOfDate'),
        'marketCapCr': cap_row.get('marketCapCr'),
        'marketCapAsOf': cap_row.get('marketCapAsOf'),
        'marketCapSource': cap_row.get('marketCapSource'),
        'unifiedStage': td.get('stage') if td else None,
        'stage2': {
            'stage': td.get('stage') if td else s2.get('stage'),
            'daysInStage2': s2.get('daysInStage2'),
            'above200Sma': s2.get('above200Sma'),
            'daysAbove200Sma': s2.get('daysAbove200Sma'),
        } if (s2 or td) else None,
        'topDown': {
            'stage': td.get('stage'),
            'mrs': td.get('mrs'),
            'mrsChange': td.get('mrsChange'),
            'mrsState': td.get('mrsState'),
            'relativeVolume': td.get('relativeVolume'),
            'slope': td.get('slope'),
            'slopeLabel': td.get('slopeLabel'),
            'sma30': td.get('sma30'),
            'breakoutDate': td.get('breakoutDate'),
        } if td else None,
        'athBreakout': {
            'bucket': ab.get('bucket'),
            'priorAth': ab.get('priorAth'),
            'priorAthMonth': ab.get('priorAthMonth'),
            'pctAbovePriorAth': ab.get('pctAbovePriorAth'),
            'consolidationMonths': ab.get('consolidationMonths'),
            'monthlyRrgQuadrant': ab.get('monthlyRrgQuadrant'),
            'weeklyRrgQuadrant': ab.get('weeklyRrgQuadrant'),
        } if ab else None,
        'dvm': dvm,
        'fundamentalsAvailable': bool(fund and fund.get('available')),
        'saved': symbol in saved_syms,
    }
