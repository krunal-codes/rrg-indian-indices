"""Bounded TCS/Polycab FY2024–26 collection; no automatic retries or DB writes."""
import argparse
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from audit_dvmg_filing_sample import envelope
from dvmg_pilot import preserve
from dvmg_store import ROOT, now

DIRECTORY = ROOT/'research/dvmg/reports/phase-3/tcs-window'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--network-recovery', action='store_true')
    parser.add_argument('--issuer',choices=['TCS','POLYCAB'],default='TCS')
    args = parser.parse_args()
    symbol=args.issuer
    directory=DIRECTORY if symbol=='TCS' else ROOT/'research/dvmg/reports/phase-3/polycab-window'
    directory.mkdir(parents=True, exist_ok=True)
    target = directory/'retrieval.json'
    if args.network_recovery:
        prior = json.loads(target.read_text())
        if len(prior['attempts']) != 3 or any('[Errno 8]' not in a.get('error','') for a in prior['attempts']):
            raise ValueError('Recovery allowed only for the recorded local DNS failures')
        target = directory/'network-recovery.json'
    if target.exists():
        raise ValueError('Existing attempts preserved; no automatic retry')
    raw = (ROOT/('data/dvmg/'+symbol.lower()+'-window-response.json')).read_bytes()
    response, error = envelope(json.loads(raw))
    if error:
        raise ValueError(error)
    data = response['data']
    expected_isin={'TCS':'INE467B01029','POLYCAB':'INE455K01017'}[symbol]
    if data['isin'] != expected_isin or data['nse_symbol'] != symbol:
        raise ValueError('Wrong issuer')
    # Entire price-bearing vendor response remains in ignored raw storage.
    result = {'captured_at': now(), 'provider': preserve(raw, '.json'),
              'provider_calls': 1, 'credits_charged': response.get('meta', {}).get('credits_charged'),
              'scope': f'Three explicit annual consolidated {symbol} filing URLs', 'attempts': []}
    if args.network_recovery:
        result['provider_calls'] = 0
        result['credits_charged'] = 0
        result['recovery_of'] = 'retrieval.json (local DNS failures; no exchange HTTP response)'
    periods = data['periods']
    if len(periods) != 3 or {p['period_end'] for p in periods} != {'2024-03-31','2025-03-31','2026-03-31'}:
        raise ValueError('Unexpected period window')
    for period in periods:
        url = period['source_document_url']
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != 'https' or parsed.netloc != 'www.bseindia.com' or not parsed.path.startswith('/XBRLFILES/'):
            raise ValueError('Unexpected source host/path')
        attempt = {'period_end': period['period_end'], 'url': url, 'retrieval_started_at': now()}
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'DVMG bounded public filing verification'})
            with urllib.request.urlopen(request, timeout=20) as reply:
                content = reply.read(4_000_001)
                if len(content) > 4_000_000:
                    raise ValueError('Response exceeds bounded size')
                final = urllib.parse.urlsplit(reply.url)
                if final.scheme != 'https' or final.netloc != 'www.bseindia.com':
                    raise ValueError('Unexpected redirect')
                attempt.update(status='bytes_preserved_unreviewed', http_status=reply.status,
                               final_url=reply.url, content_type=reply.headers.get('Content-Type'),
                               **preserve(content, Path(parsed.path).suffix))
        except Exception as error:
            attempt.update(status='unavailable', error=type(error).__name__+': '+str(error))
            if isinstance(error, urllib.error.HTTPError) and error.code in (401,403,429):
                result['stopped_for_access'] = True
        attempt['retrieved_at'] = now()
        result['attempts'].append(attempt)
        target.write_text(json.dumps(result, indent=2)+'\n')
        print(period['period_end'], attempt['status'], flush=True)
        if result.get('stopped_for_access'):
            break


if __name__ == '__main__':
    main()
