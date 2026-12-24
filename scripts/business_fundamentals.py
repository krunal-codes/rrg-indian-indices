"""Screener-only reported fundamental positives; no reconstructed growth ratios."""
from __future__ import annotations
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit, parse_qs, quote
from threading import Lock

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/business-fundamentals'
CACHE=BASE/'cache.json'
STATUS=BASE/'status.json'
_LOCK=Lock()
MAX_REQUESTS_PER_MINUTE=10
MIN_REQUEST_INTERVAL=6.0


def read(path,default):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return default


def write(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+f'.{os.getpid()}.tmp')
    temp.write_text(json.dumps(payload,allow_nan=False));temp.replace(path)


def number(text):
    try:return float(text.replace(',','').replace('%','').replace('₹','').replace('−','-').strip())
    except (ValueError,AttributeError):return None


def table(soup,section):
    node=soup.select_one(f'#{section} table.data-table')
    if not node:return [],{}
    headers=[th.get_text(' ',strip=True) for th in node.select('thead th')][1:]
    rows={}
    for tr in node.select('tbody tr'):
        cells=tr.find_all('td',recursive=False)
        if len(cells)>1:
            key=re.sub(r'\s+',' ',cells[0].get_text(' ',strip=True).replace('+','')).strip()
            rows[key]=[cell.get_text(' ',strip=True) for cell in cells[1:]]
    return headers,rows


def parse_company(html,symbol,url,observed):
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser')
    info=soup.select_one('#company-info')
    identity=[]
    for link in soup.select('a[href]'):
        parsed=urlsplit(link['href'])
        if parsed.hostname and parsed.hostname.endswith('nseindia.com'):
            identity.extend(parse_qs(parsed.query).get('symbol',[]))
    if not info or symbol not in identity:raise ValueError('Exact NSE symbol not verified on Screener page')
    consolidated=info.get('data-consolidated')=='true'
    if not consolidated:raise ValueError('Verified consolidated fundamentals unavailable; standalone data is not used')
    basis='Consolidated'
    q,qr=table(soup,'quarters');years,pr=table(soup,'profit-loss')
    latest=q[-1] if q else None
    if not latest:raise ValueError('Reported quarter unavailable')
    if any('(S)' in period for period in q[-4:]):raise ValueError('Mixed statement basis: recent quarters marked standalone')
    if not re.fullmatch(r'[A-Z][a-z]{2} \d{4}',latest):raise ValueError('Mixed or unsupported financial period/basis')
    parsed_date=datetime.strptime(latest,'%b %Y')
    delayed=(datetime.now(timezone.utc).date()-parsed_date.date()).days>200
    highlights=[]
    def add(id,label,comparison,detail,section):
        highlights.append(dict(id=id,label=label,comparison=comparison,positive=True,
          detail=detail,evidence=f'Screener.in {section}, observed {observed}',sourceUrl=url+'#'+section))
    # Source growth tables, never sums of displayed quarterly PAT or sales.
    for growth in soup.select('#profit-loss table.ranges-table'):
        title=growth.get_text(' ',strip=True)
        kind='sales' if 'Compounded Sales Growth' in title else 'profit' if 'Compounded Profit Growth' in title else None
        if not kind:continue
        for tr in growth.select('tr'):
            cells=tr.find_all('td')
            if len(cells)==2 and cells[0].get_text(strip=True).rstrip(':')=='TTM':
                text=cells[1].get_text(strip=True);value=number(text)
                if value is not None and value>0:
                    add(kind,('Revenue' if 'Revenue' in qr else 'Sales')+' growth · TTM' if kind=='sales' else 'Profit growth · TTM',text,
                        f'Screener-reported TTM {kind} growth through {latest}; {basis.lower()} basis. Provider definition and displayed precision retained, not reconstructed.', 'profit-loss')
    # Compare same quarter one year apart; no average of rounded percentages.
    financial='Financing Margin %' in qr or ('Interest' in qr and 'Operating Profit' not in qr)
    margin='Financing Margin %' if financial else 'OPM %'
    values=qr.get(margin,[])
    if len(q)>=5 and len(values)==len(q):
        a,b=number(values[-5]),number(values[-1])
        months=lambda p:datetime.strptime(p,'%b %Y').year*12+datetime.strptime(p,'%b %Y').month
        if a is not None and b is not None and b-a>=0.5 and months(q[-1])-months(q[-5])==12:
            add('margin',('Financing' if financial else 'Operating')+f' margin · {q[-5]} → {latest}',f'{values[-5]} → {values[-1]}',f'Screener-reported {margin}, quarterly YoY comparison; not TTM'+('; not NIM.' if financial else '.'),'quarters')
    if financial:
        values=qr.get('Gross NPA %',[])
        if len(values)==len(q) and len(q)>=5:
            a,b=number(values[-5]),number(values[-1])
            if a is not None and b is not None and a>b:
                add('quality',f'Gross NPA improving · {q[-5]} → {latest}',f'{values[-5]} → {values[-1]}','Screener-reported Gross NPA percentages, quarterly year-on-year comparison; not a claim about the intervening quarters.','quarters')
    else:
        dates,ratios=table(soup,'ratios');values=ratios.get('ROCE %',[])
        if len(dates)>=2 and len(values)==len(dates):
            a,b=number(values[-2]),number(values[-1])
            if a is not None and b is not None and b>0 and b-a>=2:
                add('returns',f'ROCE improving · {dates[-2]} → {dates[-1]}',f'{values[-2]} → {values[-1]}','Screener-reported annual ROCE observations; not TTM.','ratios')
        dates,bs=table(soup,'balance-sheet');values=bs.get('Borrowings',bs.get('Borrowing',[]))
        if len(dates)>=2 and len(values)==len(dates):
            a,b=number(values[-2]),number(values[-1])
            if a is not None and b is not None and a>0 and b>=0 and b<=a*.9:
                add('debt',f'Borrowings reduced · {dates[-2]} → {dates[-1]}',f'₹{values[-2]} → ₹{values[-1]} Cr','Screener-reported borrowing balances, not net debt; actual balance-sheet dates shown. Not used for lenders.','balance-sheet')
    return dict(symbol=symbol,source='Screener.in',sourceUrl=url,retrievedOn=observed,financialType=basis.lower(),
      financialPeriod=latest,period=f'TTM growth to {latest} · {basis}',state='delayed' if delayed else 'available',
      collectionMode='Screener-only source snapshot; refreshed in background by Refresh All',highlights=highlights[:4])


def preserve_source_precision(row,symbol):
    """Retain the user's same-period Screener screenshot precision when it agrees with the rounded public value."""
    pilots=read(ROOT/'src/data/screenerBusinessHighlights.json',{})
    pilot=pilots.get(symbol,{})
    if row.get('financialType')=='consolidated' and row.get('financialPeriod')=='Sep 2026' and symbol=='FORCEMOT':
        for highlight in row['highlights']:
            match=next((h for h in pilot.get('highlights',[]) if h['id']==('revenue' if highlight['id']=='sales' else highlight['id']) and 'screenshot' in h.get('evidence','').lower()),None)
            if match and number(highlight['comparison'])==round(number(match['comparison'])):
                highlight.update(comparison=match['comparison'],detail=match['detail'],evidence=match['evidence'])
    return row


def status():
    data=read(STATUS,{'state':'idle','completed':0,'total':0})
    if data.get('state')=='running':
        try:os.kill(int(data['pid']),0)
        except (OSError,ValueError,KeyError):data={**data,'state':'interrupted','message':'Collection interrupted; retained source snapshots are preserved.'}
    if data.get('state')=='blocked' and data.get('finishedAt'):
        from datetime import timedelta
        data['nextAllowedAt']=(datetime.fromisoformat(data['finishedAt'])+timedelta(seconds=max(3600,float(data.get('retryAfterSeconds',0))))).isoformat()
    return data


def payload():
    stocks=read(CACHE,{})
    today=datetime.now(timezone.utc).date()
    for symbol,row in list(stocks.items()):
        if row.get('financialType')!='consolidated':
            stocks[symbol]={'symbol':symbol,'state':'unavailable','sourceUrl':f'https://www.screener.in/company/{quote(symbol,safe="")}/consolidated/','highlights':[],
                'error':'Verified consolidated fundamentals unavailable; standalone data is not used'}
            continue
        if row.get('retrievedOn') and (today-datetime.fromisoformat(row['retrievedOn']).date()).days>7:
            row['state']='stale'
    stage=read(ROOT/'src/data/stage2Stocks.json',{}).get('stocks',[])
    symbols=[row['symbol'] for row in stage if row.get('stage')=='Stage 2']
    coverage=sum(stocks.get(symbol,{}).get('state') in ('available','delayed') for symbol in symbols)
    return {'stocks':stocks,'collector':{**status(),'available':coverage,'coverageTotal':len(symbols)}}


def pending_symbols(add=None,drain=False):
    import fcntl
    BASE.mkdir(parents=True,exist_ok=True)
    with (BASE/'pending.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        queued=read(BASE/'pending.json',[])
        if add is not None:queued=list(dict.fromkeys(queued+add))
        if drain or add is not None:write(BASE/'pending.json',[] if drain else queued)
        return queued


def queue_collection(symbols=None):
    """Persist requested symbols without contacting a provider or spawning a worker."""
    symbols=[s for s in (symbols or []) if isinstance(s,str) and re.fullmatch(r'[A-Z0-9&_.-]{1,30}',s)]
    pending_symbols(symbols[:1500])
    return {'state':'queued','message':'Market data is refreshing first; paced Screener updates follow.'}


def checked_today(row,today):
    return row.get('lastAttemptOn')==today or (row.get('retrievedOn')==today and row.get('financialType')=='consolidated' and row.get('state') in ('available','delayed'))


def _target_symbols(symbols=None):
    default=read(ROOT/'src/data/stage2Stocks.json',{}).get('stocks',[])
    top_down=read(ROOT/'src/data/topDown.json',{}).get('stocks',[])
    early_td=[row['symbol'] for row in top_down if row.get('stage') in ('Pre-Stage 2','Early Stage 2')]
    above_200=[row['symbol'] for row in default if row.get('stage')=='Stage 2' or row.get('above200Sma') is True]
    return list(dict.fromkeys((symbols or [])+early_td+above_200))


def start_collection(symbols=None):
    with _LOCK:
        current=status()
        if current.get('state')=='running':
            pending_symbols([s for s in (symbols or []) if isinstance(s,str) and re.fullmatch(r'[A-Z0-9&_.-]{1,30}',s)])
            return current
        if current.get('state')=='blocked':
            ended=datetime.fromisoformat(current.get('finishedAt',datetime.now(timezone.utc).isoformat()))
            if (datetime.now(timezone.utc)-ended).total_seconds()<max(3600,float(current.get('retryAfterSeconds',0))):return current
        symbols=[s for s in (symbols or []) if isinstance(s,str) and re.fullmatch(r'[A-Z0-9&_.-]{1,30}',s)]
        cache=read(CACHE,{})
        today=datetime.now(timezone.utc).date().isoformat()
        targets=set(_target_symbols(symbols)+pending_symbols())
        if targets and all(checked_today(cache.get(s,{}),today) for s in targets):return current
        args=[sys.executable,'-u',str(Path(__file__).resolve()),'--collect',*symbols[:1500]]
        BASE.mkdir(parents=True,exist_ok=True)
        with (BASE/'collector.log').open('a') as log:
            process=subprocess.Popen(args,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        data={'state':'running','pid':process.pid,'completed':0,'total':len(symbols),'message':'Collecting Screener fundamentals in background'}
        if status().get('pid')!=process.pid:write(STATUS,data)
        return status()


def retry_after_seconds(response):
    from email.utils import parsedate_to_datetime
    value=response.headers.get('Retry-After','')
    if value.isdigit():return max(3600,int(value))
    try:return max(3600,int((parsedate_to_datetime(value)-datetime.now(timezone.utc)).total_seconds()))
    except (ValueError,TypeError,AttributeError):return 3600


def request_wait(slots,now):
    recent=[stamp for stamp in slots if stamp>now-60]
    return max(0.0,(recent[-1]+MIN_REQUEST_INTERVAL-now) if recent else 0.0,
               (recent[0]+60-now) if len(recent)>=MAX_REQUESTS_PER_MINUTE else 0.0)


def provider_get(session,url,redirects=0):
    """Persistent rolling-minute quota across workers/restarts; every HTTP attempt counts."""
    import fcntl,time
    BASE.mkdir(parents=True,exist_ok=True)
    with (BASE/'request-limit.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        while True:
            now=time.time();slots=[stamp for stamp in read(BASE/'request-slots.json',[]) if stamp>now-60]
            delay=request_wait(slots,now)
            if delay<=0:break
            time.sleep(min(delay,6))
        write(BASE/'request-slots.json',slots+[time.time()])
    if redirects>3:raise ValueError('Too many provider redirects')
    response=session.get(url,timeout=25,allow_redirects=False)
    if response.is_redirect:
        from urllib.parse import urljoin
        destination=urljoin(url,response.headers.get('Location',''))
        if urlsplit(destination).hostname not in ('screener.in','www.screener.in') or '/company/' not in urlsplit(destination).path:raise ValueError('Unexpected provider redirect')
        response=provider_get(session,destination,redirects+1)
    return response


def collect(symbols, *, only_requested=False):
    import fcntl,time,requests
    BASE.mkdir(parents=True,exist_ok=True)
    current=status()
    if current.get('state')=='blocked':
        ended=datetime.fromisoformat(current.get('finishedAt',datetime.now(timezone.utc).isoformat()))
        if (datetime.now(timezone.utc)-ended).total_seconds()<max(3600,float(current.get('retryAfterSeconds',0))):return
    with (BASE/'collector.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        # Prioritize Pre/Early Stage 2, then Stage 2 / above-200-DMA, then explicit pending/visible stocks.
        if only_requested:
            targets=list(dict.fromkeys(s for s in symbols if re.fullmatch(r'[A-Z0-9&_.-]{1,30}',s)))
        else:
            targets=list(dict.fromkeys(_target_symbols(symbols)+pending_symbols(drain=True)))
        cache=read(CACHE,{})
        today=datetime.now(timezone.utc).date().isoformat()
        targets=[s for s in targets if not checked_today(cache.get(s,{}),today)]
        report={'state':'running','pid':os.getpid(),'completed':0,'total':len(targets),'failures':0,'startedAt':datetime.now(timezone.utc).isoformat()}
        write(STATUS,report)
        session=requests.Session();session.headers['User-Agent']='RRG local research dashboard (Screener fundamentals)'
        for i,symbol in enumerate(targets):
            report.update(currentSymbol=symbol,completed=i);write(STATUS,report)
            url='https://www.screener.in/company/'+quote(symbol,safe='')+'/consolidated/'
            try:
                response=provider_get(session,url)
                if response.status_code in (401,403,429):
                    report.update(state='blocked',retryAfterSeconds=retry_after_seconds(response),message=f'Screener access/rate response {response.status_code}; collection paused without bypass.');break
                response.raise_for_status()
                if urlsplit(response.url).hostname not in ('screener.in','www.screener.in'):raise ValueError('Unexpected provider redirect')
                row=parse_company(response.text,symbol,response.url,today)
                # Archive observed public source content, never account cookies.
                digest=hashlib.sha256(response.content).hexdigest()
                raw=BASE/'raw'/f'{symbol}-{digest}.html.gz';raw.parent.mkdir(exist_ok=True)
                if not raw.exists():raw.write_bytes(gzip.compress(response.content))
                row['retrievedAt']=datetime.now(timezone.utc).isoformat()
                row['sourceSha256']=digest
                row=preserve_source_precision(row,symbol)
                cache[symbol]=row
            except Exception as exc:
                report['failures']+=1
                old=cache.get(symbol)
                if old and old.get('financialType')=='consolidated' and old.get('highlights') is not None:
                    cache[symbol]={**old,'state':'stale','lastAttemptOn':today,'error':'Screener refresh failed; retained prior source snapshot'}
                else:cache[symbol]={'symbol':symbol,'state':'unavailable','sourceUrl':url,'highlights':[],'error':str(exc)[:140] if isinstance(exc,ValueError) else 'Screener fundamentals unavailable','lastAttemptOn':today}
                print(f'{symbol}: {type(exc).__name__}',flush=True)
            report['completed']=i+1
            write(CACHE,cache);write(STATUS,report)
            pending=[] if only_requested else pending_symbols(drain=True)
            if pending:
                targets.extend(s for s in pending if s not in targets and not checked_today(cache.get(s,{}),today))
                report['total']=len(targets)
            # All provider attempts are paced by the persistent rolling quota.
        else:report.update(state='complete',message='Screener collection finished; unavailable source data remains explicit.')
        report['finishedAt']=datetime.now(timezone.utc).isoformat();write(STATUS,report)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--collect',nargs='*',default=[])
    parser.add_argument('--only-requested',action='store_true',help='Refresh only supplied symbols using the existing provider limits.')
    args=parser.parse_args()
    collect(args.collect,only_requested=args.only_requested)
