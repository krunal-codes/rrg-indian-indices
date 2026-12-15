"""Reconcile one observed split against original bhavcopies and existing caches.

Offline pilot audit only: no series rewriting, portfolio returns or generic
corporate-action engine. Raw closes and already-adjusted closes stay separate.
"""
from decimal import Decimal
import csv
import gzip
import hashlib
import io
import json
import zipfile

from audit_dvmg_membership import verified_bytes
from dvmg_pilot import ROOT


def split_price_return(before: str, after: str, factor: str, *, basis: str) -> Decimal:
    if basis not in ('as_traded', 'split_adjusted'):
        raise ValueError('Explicit price basis required')
    values = [Decimal(x) for x in (before, after, factor)]
    if any(not x.is_finite() or x <= 0 for x in values):
        raise ValueError('Positive finite prices and split factor required')
    pre, post, split = values
    return post * (split if basis == 'as_traded' else 1) / pre - 1


def main():
    directory = ROOT / 'research/dvmg/reports/pilot-followup'
    entries = json.loads((directory / 'bhavcopy-sample.json').read_text())['sources']
    closes = {}
    for entry in entries:
        data = verified_bytes(ROOT, entry)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if len(archive.infolist()) != 1 or archive.infolist()[0].file_size > 10_000_000:
                raise ValueError('Unexpected bhavcopy archive')
            text = archive.read(archive.namelist()[0]).decode()
        rows = [r for r in csv.DictReader(io.StringIO(text))
                if r['SYMBOL'] == 'TATASTEEL' and r['SERIES'] == 'EQ']
        if len(rows) != 1 or rows[0] != entry['selected_row']:
            raise ValueError('Saved row does not match original bhavcopy')
        closes[rows[0]['TIMESTAMP']] = rows[0]['CLOSE']
    if set(closes) != {'27-JUL-2022', '28-JUL-2022'}:
        raise ValueError('Both adjacent trading dates are required')
    circular = json.loads((directory / 'corporate-action-source.json').read_text())
    verified_bytes(ROOT, circular)
    caches = {}
    for name in ['nifty500_stocks_daily.csv.gz', 'nifty500_stocks_unadj_daily.csv.gz']:
        path = ROOT / 'rrg-indian-indices/data/processed' / name
        with gzip.open(path, 'rt') as stream:
            selected = {r['Date']: r['TATASTEEL.NS'] for r in csv.DictReader(stream)
                        if r['Date'] in ('2022-07-27', '2022-07-28')}
        if len(selected) != 2:
            raise ValueError('Adjacent cache observations missing; do not fill')
        caches[name] = {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'observations': selected}
    raw_return = split_price_return(closes['27-JUL-2022'], closes['28-JUL-2022'], '10', basis='as_traded')
    cached = caches['nifty500_stocks_unadj_daily.csv.gz']['observations']
    pre_expected = Decimal(closes['27-JUL-2022']) / 10
    post_expected = Decimal(closes['28-JUL-2022'])
    pre_matches = abs(Decimal(cached['2022-07-27']) - pre_expected) < Decimal('.00001')
    post_matches = abs(Decimal(cached['2022-07-28']) - post_expected) < Decimal('.00001')
    if not (pre_matches and post_matches):
        raise ValueError('Cache split-basis hypothesis not reconciled to bhavcopy')
    cached_return = split_price_return(cached['2022-07-27'], cached['2022-07-28'], '10', basis='split_adjusted')
    if abs(cached_return - raw_return) > Decimal('.000001'):
        raise ValueError('Split-adjusted cache return differs beyond float tolerance')
    out = {'scope': 'One split event only; price return excludes distributions, taxes and transaction costs',
           'symbol': 'TATASTEEL', 'new_shares_per_old_share': '10', 'ex_date': '2022-07-28',
           'record_date': '2022-07-29', 'source_circular': circular, 'source_bhavcopies': entries,
           'cached_prices': caches, 'as_traded_split_price_return': str(raw_return),
           'split_adjusted_cache_price_return': str(cached_return),
           'cache_mislabel_detected': True,
           'interpretation': 'The cache named unadj is already split-adjusted for this event; do not apply the split twice',
           'identity_limit': 'Both bhavcopies report INE081A01012; retain source identifiers, do not impose a current ISIN retrospectively',
           'historical_financial_eps_share_basis_validated': False, 'complete_corporate_action_history': False}
    (directory / 'split-reconciliation.json').write_text(json.dumps(out, indent=2) + '\n')
    print('Split reconciled; price return:', format(raw_return * 100, '.6f') + '%')


if __name__ == '__main__':
    main()
