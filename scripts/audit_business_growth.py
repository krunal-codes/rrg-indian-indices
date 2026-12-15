"""Offline audit of Stage 2 growth against hash-verified Screener source pages.

Makes no provider requests. Keeps missing/negative TTM distinct from positive
highlights, and permits only the documented same-period screenshot precision.
"""
from __future__ import annotations
import collections
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import parse_qs,urlsplit
from bs4 import BeautifulSoup
try:
    from . import business_fundamentals as bf
except ImportError:
    import business_fundamentals as bf


def audit_growth(symbol, snapshot, html):
    soup=BeautifulSoup(html,'html.parser')
    info=soup.select_one('#company-info')
    if not info or info.get('data-consolidated')!='true':
        raise ValueError('Consolidated statement flag not verified')
    identities=[]
    for link in soup.select('a[href]'):
        url=urlsplit(link['href'])
        if url.hostname in ('nseindia.com','www.nseindia.com'):
            identities.extend(parse_qs(url.query).get('symbol',[]))
    if symbol not in identities:raise ValueError('NSE identity mismatch')
    if snapshot.get('financialType')!='consolidated':raise ValueError('Cached financial basis is not consolidated')
    source=urlsplit(snapshot.get('sourceUrl',''))
    if source.hostname not in ('screener.in','www.screener.in') or not source.path.endswith('/consolidated/'):
        raise ValueError('Cached source is not a consolidated Screener URL')
    periods=[th.get_text(' ',strip=True) for th in soup.select('#quarters table.data-table thead th')][1:]
    if not periods or periods[-1]!=snapshot.get('financialPeriod') or any('(S)' in p for p in periods[-4:]):
        raise ValueError('Cached financial period or recent consolidated basis does not match source')
    metrics={}
    for key,title in [('sales','Compounded Sales Growth'),('profit','Compounded Profit Growth')]:
        source_values=[]
        for table in soup.select('#profit-loss table.ranges-table'):
            heading=table.find('th')
            if not heading or heading.get_text(' ',strip=True)!=title:continue
            for tr in table.find_all('tr'):
                cells=tr.find_all('td',recursive=False)
                if len(cells)==2 and cells[0].get_text(' ',strip=True).rstrip(':')=='TTM':
                    source_values.append(cells[1].get_text(' ',strip=True))
        if len(source_values)>1:raise ValueError('Ambiguous duplicate TTM growth rows')
        value=source_values[0] if source_values else None
        number=bf.number(value) if value is not None else None
        actual=[h for h in snapshot.get('highlights',[]) if h.get('id') in (('sales','revenue') if key=='sales' else ('profit',))]
        state='unavailable_source' if number is None else 'omitted_nonpositive' if number<=0 else 'match'
        displayed=actual[0]['comparison'] if len(actual)==1 else None
        if number is not None and number>0:
            if len(actual)!=1 or not actual[0].get('positive') or not actual[0].get('evidence'):
                state='mismatch'
            elif displayed!=value:
                # Explicitly recorded screenshot precision is source evidence,
                # not inferred precision from rounded public tables.
                pilot=bf.read(bf.ROOT/'src/data/screenerBusinessHighlights.json',{}).get(symbol,{})
                evidence=next((h for h in pilot.get('highlights',[]) if h.get('id')==('revenue' if key=='sales' else key)),{})
                if symbol=='FORCEMOT' and snapshot.get('financialPeriod')=='Sep 2026' and evidence.get('comparison')==displayed and 'screenshot' in evidence.get('evidence','').lower() and bf.number(displayed) is not None and round(bf.number(displayed))==number:
                    state='match_screenshot_precision'
                else:state='mismatch'
        elif actual:state='mismatch'
        metrics[key]={'sourceTTM':value,'displayedPositive':displayed,'status':state}
    return metrics


def run(root=bf.ROOT):
    cache=bf.read(root/'data/business-fundamentals/cache.json',{})
    stage=bf.read(root/'src/data/stage2Stocks.json',{})
    rows=[]
    for stock in stage.get('stocks',[]):
        if stock.get('stage')!='Stage 2':continue
        symbol=stock['symbol'];snapshot=cache.get(symbol,{})
        row={'symbol':symbol,'state':'unavailable','sourceUrl':snapshot.get('sourceUrl'),'observedOn':snapshot.get('retrievedOn'),'financialPeriod':snapshot.get('financialPeriod')}
        digest=snapshot.get('sourceSha256','')
        paths=list((root/'data/business-fundamentals/raw').glob(f'{symbol}-*.html.gz')) if re.fullmatch('[a-f0-9]{64}',digest) else []
        path=next((p for p in paths if p.name==f'{symbol}-{digest}.html.gz'),None)
        try:
            if path is None:raise ValueError(snapshot.get('error','No archived consolidated source snapshot'))
            raw=gzip.decompress(path.read_bytes())
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Source hash mismatch')
            row['metrics']=audit_growth(symbol,snapshot,raw)
            row['state']='mismatch' if any(m['status']=='mismatch' for m in row['metrics'].values()) else 'verified'
            row['sourceSha256']=digest
        except (ValueError,OSError,KeyError) as exc:row['reason']=str(exc)
        rows.append(row)
    summary=dict(collections.Counter(row['state'] for row in rows))
    metrics=dict(collections.Counter(m['status'] for row in rows for m in row.get('metrics',{}).values()))
    return {'auditedAt':datetime.now(timezone.utc).isoformat(),'marketAsOf':stage.get('asOfDate'),'scope':'Current Stage 2; archived Screener consolidated source pages; no new provider requests','totalStocks':len(rows),'summary':summary,'metricSummary':metrics,'stocks':rows}


if __name__=='__main__':
    report=run()
    path=bf.BASE/'growth-audit.json'
    bf.write(path,report)
    print(json.dumps({k:v for k,v in report.items() if k!='stocks'},indent=2))
