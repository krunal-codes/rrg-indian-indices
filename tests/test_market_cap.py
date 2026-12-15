"""Source units, currency guards and dated-cache retention for market cap."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import market_cap as caps


def test_quote_conversion_uses_inr_crore_and_source_observation_date():
    symbol, result = caps.parse_market_cap_quote({'symbol': 'TEST.NS', 'marketCap': 25_000_000_000, 'currency': 'INR', 'regularMarketTime': 1796638103})
    assert symbol == 'TEST' and result['marketCapCr'] == 2500
    assert result['marketCapAsOf'] == '2026-12-07'
    assert result['marketCapSource'] == 'Yahoo Finance'


@pytest.mark.parametrize('changes', [{'currency': 'USD'}, {'symbol': 'TEST.BO'}, {'marketCap': 0}, {'marketCap': float('nan')}, {'regularMarketTime': None}])
def test_unverified_or_wrong_currency_quotes_are_not_imported(changes):
    quote = {'symbol': 'TEST.NS', 'marketCap': 10_000_000, 'currency': 'INR', 'regularMarketTime': 1796638103}
    quote.update(changes)
    assert caps.parse_market_cap_quote(quote) is None


def test_source_failure_keeps_old_values_and_their_original_dates(tmp_path):
    path = tmp_path / 'caps.json'
    path.write_text('{"stocks":{"TEST":{"marketCapCr":2500,"marketCapAsOf":"2026-12-04"}}}')
    def fail(*_, **__):
        raise RuntimeError('offline')
    result = caps.refresh_market_caps(['TEST'], path=path, screen=fail)
    assert result['TEST']['marketCapCr'] == 2500
    assert result['TEST']['marketCapAsOf'] == '2026-12-04'


def test_bulk_pagination_collects_target_symbols_without_fabricating_missing(tmp_path):
    calls=[]
    def screen(_, offset, **__):
        calls.append(offset)
        symbol = 'ONE.NS' if offset == 0 else 'TWO.NS'
        return {'total': 2, 'quotes': [{'symbol': symbol, 'marketCap': 10_000_000, 'currency': 'INR', 'regularMarketTime': 1796638103}]}
    result = caps.refresh_market_caps(['ONE', 'TWO', 'MISSING'], path=tmp_path/'caps.json', screen=screen)
    assert calls == [0, 1]
    assert set(result) == {'ONE', 'TWO'}


def test_display_enrichment_prefers_yahoo_with_screener_fallback(monkeypatch, tmp_path):
    import top_down
    cache_path = tmp_path / 'caps.json'
    cache_path.write_text('{"stocks":{"YHOO":{"marketCapCr":2500,"marketCapAsOf":"2026-12-14","marketCapSource":"Yahoo Finance"}}}')
    monkeypatch.setattr(caps, 'CACHE_PATH', cache_path)
    monkeypatch.setattr(top_down, 'screener_caps', lambda _: {'SCRN': {'marketCapCr': 1234.5, 'marketCapAsOf': '2026-12-11', 'marketCapSource': 'Screener.in consolidated overview'}})
    rows = [{'symbol': 'YHOO'}, {'symbol': 'SCRN'}, {'symbol': 'UNKNOWN'}]
    caps.enrich_market_caps(rows, refresh=False)
    assert rows[0]['marketCapCr'] == 2500 and rows[0]['marketCapSource'] == 'Yahoo Finance'
    assert rows[1]['marketCapCr'] == 1234.5 and rows[1]['marketCapSource'].startswith('Screener')
    assert rows[2]['marketCapCr'] is None and rows[2]['marketCapSource'] is None
