"""Bounded, explicit collection of the eight remaining exact filing URLs.

Run once with --collect. Existing attempts are preserved and never retried here.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from audit_dvmg_filing_sample import envelope
from dvmg_pilot import ROOT, preserve

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/filing-verification'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect',action='store_true',required=True)
    parser.parse_args()
    path=DIRECTORY/'primary-retrieval.json'
    if path.exists():raise ValueError('Attempts already preserved; do not overwrite or retry')
    jobs=[]
    for symbol in ['POWERINDIA','POLYCAB','IDEA','INDHOTEL','LODHA','RECLTD','SHREECEM','UNITDSPR']:
        if symbol=='UNITDSPR':response=DIRECTORY/'UNITDSPR-retry-response.json'
        else:
            suffix='standalone' if symbol=='POWERINDIA' else 'financial'
            response=ROOT/'research/dvmg/reports/phase-3/filing-sample'/f'{symbol}-{suffix}-response.json'
        result,error=envelope(json.loads(response.read_text()))
        if error:raise ValueError('Unavailable provider response: '+symbol)
        periods=result['data']['periods']
        if len(periods)!=1:raise ValueError('Expected one source per security')
        url=periods[0]['source_document_url'];parsed=urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or parsed.hostname not in ['www.bseindia.com','nsearchives.nseindia.com','nsearchives.nseindia.in']:
            raise ValueError('Unexpected original host')
        jobs.append({'symbol':symbol,'isin':result['data']['isin'],'basis':periods[0]['statement_type'],
            'provider_response':str(response.relative_to(ROOT)),'url':url})
    manifest={'scope':'Eight remaining exact provider-linked sources; no URL guessing','attempts':[]}
    for job in jobs:
        attempt={**job,'retrieved_at':datetime.now(timezone.utc).isoformat()}
        try:
            with urllib.request.urlopen(urllib.request.Request(job['url'],headers={'User-Agent':'DVMG bounded public filing verification'}),timeout=15) as response:
                raw=response.read(4000001)
                if len(raw)>4000000:raise ValueError('Bounded response size exceeded')
                attempt.update(status='bytes_preserved_unreviewed',http_status=response.status,final_url=response.url,
                    content_type=response.headers.get('Content-Type'),**preserve(raw,Path(urllib.parse.urlsplit(job['url']).path).suffix))
        except Exception as error:
            attempt.update(status='unavailable',error=type(error).__name__+': '+str(error))
            if isinstance(error,urllib.error.HTTPError) and error.code in [401,403,429]:
                manifest['stopped_for_access']=True
        manifest['attempts'].append(attempt)
        path.write_text(json.dumps(manifest,indent=2)+'\n')
        print(job['symbol'],attempt['status'],flush=True)
        if manifest.get('stopped_for_access'):break


if __name__=='__main__':main()
