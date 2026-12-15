"""Observation dates, never file modification or generation dates, drive freshness."""
from datetime import datetime,timedelta
from pathlib import Path
import json,re
from zoneinfo import ZoneInfo
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
FILES={'india':'indianIndicesBootstrap','world':'worldIndicesBootstrap','riskRegime':'riskRegimeData','stage2':'stage2Stocks','athBreakouts':'athBreakouts','terminal':'terminalIntelligence'}
LABELS={'india':'India RRG','world':'World RRG','riskRegime':'Risk Regime','stage2':'Stage 2 prices','athBreakouts':'ATH prices'}


def iso_date(value):
    if not value:return None
    try:return str(pd.Timestamp(re.sub(r'(\d)(st|nd|rd|th)',r'\1',str(value))).date())
    except (ValueError,TypeError):return None


def target_session(now=None):
    local=now or datetime.now(ZoneInfo('Asia/Kolkata'))
    day=local.date()
    if local.hour<16:day-=timedelta(days=1)
    while day.weekday()>4:day-=timedelta(days=1)
    return str(day)


def payload_freshness(step,payload,target=None):
    target=target or target_session()
    rows=[]
    def add(label,value,allowance=0):
        date=iso_date(value)
        age=(pd.Timestamp(target)-pd.Timestamp(date)).days if date else None
        status='Unavailable' if date is None else 'Stale' if age>allowance else 'Current' if age<=0 else 'Release lag'
        rows.append({'label':label,'date':date,'status':status})
    if step!='terminal':
        if step in ('india','world'):
            dates=[point.get('date') for instrument in payload.get('instruments',[]) for points in instrument.get('series',{}).values() for point in points if not point.get('isPartial')]
            add(LABELS[step],max((iso_date(d) or '' for d in dates),default=None) if dates else payload.get('asOfDate'))
        else:add(LABELS[step],payload.get('asOfDate'))
        if step=='stage2':
            stocks=payload.get('stocks',[])
            latest=iso_date(payload.get('asOfDate'))
            older=sum(iso_date(row.get('above200SmaAsOf'))!=latest for row in stocks)
            if older:rows.append({'label':f'Stage 2 individual coverage: {older}/{len(stocks)} older or undated','date':None,'status':'Partial'})
            missing_caps=sum(s.get('marketCapCr') is None or s.get('marketCapSource')!='Screener.in consolidated overview' for s in stocks)
            if missing_caps:rows.append({'label':f'Screener market caps: {len(stocks)-missing_caps}/{len(stocks)} verified consolidated snapshots','date':None,'status':'Partial'})
        if step=='athBreakouts':
            stocks=payload.get('stocks',[])
            older=sum(not (r.get('athTrend') or {}).get('points') or r['athTrend']['points'][-1]['date']!=iso_date(payload.get('asOfDate')) for r in stocks)
            if older:rows.append({'label':f'ATH individual coverage: {older}/{len(stocks)} older or undated','date':None,'status':'Partial'})
    else:
        add('Nifty 500 price / phase',payload.get('nifty500Phase',{}).get('latestDate'))
        breadth=payload.get('marketRisk',{}).get('breadth',{})
        add('Nifty 500 stock breadth',breadth.get('nifty500Above200Dma',{}).get('latestDate'))
        flows=payload.get('institutionalFlows',{})
        add('Cash FII/DII daily',max((iso_date(row.get('date')) or '' for row in flows.get('fiiDiiDaily',[])),default=None))
        for row in payload.get('indicators',[]):
            allowance={'Daily':7,'Weekly':21,'Monthly':140,'Quarterly':220,'Annual':550}.get(row.get('freq'),7)
            add(row.get('name',row.get('id','Macro series')),row.get('observationDate'),allowance)
        sector=flows.get('nsdlSectorFpi',{})
        periods=sector.get('periods',[])
        add('NSDL sector flows (fortnightly)',max((p.get('fortnightEnd','') for p in periods),default=None),35)
    return rows


def freshness_report(root=None,now=None):
    root=root or ROOT;target=target_session(now);rows=[]
    for step,filename in FILES.items():
        try:payload=json.loads((root/'src/data'/f'{filename}.json').read_text());rows.extend(payload_freshness(step,payload,target))
        except (OSError,ValueError):rows.append({'label':LABELS.get(step,'Macro & Breadth'),'date':None,'status':'Unavailable'})
    try:
        stock_report=json.loads((root/'.runtime/stock-refresh-report.json').read_text())
        stage=json.loads((root/'src/data/stage2Stocks.json').read_text())
        stock_dates={r['symbol']:r.get('above200SmaAsOf') for r in stage.get('stocks',[])}
        revisions=set(stock_report.get('unresolvedRevisions',[]))
        for ticker in stock_report.get('missingOrOlderSymbols',[]):
            symbol=ticker.removesuffix('.NS').removesuffix('.BO')
            rows.append({'label':f'{symbol}: '+('revised history not verified' if ticker in revisions else 'latest quote unavailable'),
                         'date':stock_dates.get(symbol),'status':'Partial'})
    except (OSError,ValueError):pass
    try:
        fundamentals=json.loads((root/'data/business-fundamentals/cache.json').read_text())
        stage=json.loads((root/'src/data/stage2Stocks.json').read_text())
        symbols=[r['symbol'] for r in stage.get('stocks',[]) if r.get('stage')=='Stage 2']
        missing=sum(fundamentals.get(s,{}).get('state') not in ('available','delayed') for s in symbols)
        old=sum(fundamentals.get(s,{}).get('retrievedOn','')<str(pd.Timestamp(target)-pd.Timedelta(days=7))[:10] for s in symbols if fundamentals.get(s,{}).get('retrievedOn'))
        rows.append({'label':f'Screener fundamentals: {len(symbols)-missing}/{len(symbols)} Stage 2 source snapshots; {old} older than 7 days',
                     'date':None,'status':'Partial' if missing else 'Stale' if old else 'Current'})
    except (OSError,ValueError):pass
    return {'targetSession':target,'calendarNote':'Latest weekday close; exchange holidays are not inferred. Check source dates on holidays.',
            'issues':sum(r['status'] in ('Stale','Unavailable','Partial') for r in rows),'rows':rows}


def freshness_warnings(step,payload):
    return [f"{r['label']}: {r['status'].lower()} (observed {r['date'] or 'unavailable'}; target {target_session()})."
            for r in payload_freshness(step,payload) if r['status'] in ('Stale','Unavailable','Partial')]
