"""Bounded June 15-30 session coverage; exact local reconciliation only."""
import argparse
from datetime import date,datetime,timedelta
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import urllib.error
import urllib.request

from audit_dvmg_membership import verified_bytes
from dvmg_pilot import preserve
from dvmg_series_sessions import ISIN,session_identity,session_view
from dvmg_store import ROOT,EvidenceStore,canonical,now,utc

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/session-window'
BATCH=DIRECTORY/'batch.json'
START='2026-06-15';END='2026-06-30'


def calendar_grid(start,end,holidays,special_open=()):
    a,b=date.fromisoformat(start),date.fromisoformat(end)
    if a>b or (b-a).days>31:raise ValueError('Calendar window must be bounded to 32 dates')
    if set(holidays)&set(special_open):raise ValueError('Conflicting holiday and special-open evidence')
    rows=[]
    while a<=b:
        day=a.isoformat()
        state='planned_open' if day in special_open else 'declared_holiday' if day in holidays else 'weekend' if a.weekday()>=5 else 'planned_open'
        rows.append({'date':day,'calendar_status':state});a+=timedelta(days=1)
    return rows


def calendar_evidence():
    entry=json.loads((DIRECTORY/'calendar-retrieval.json').read_text());verified_bytes(ROOT,entry)
    text=subprocess.check_output(['pdftotext','-layout',str(ROOT/entry['local_path']),'-'],text=True)
    if 'NSE/CMTR/71775' not in text or 'CAPITAL MARKET SEGMENT' not in text or 'Trading holidays for the calendar year 2026' not in text:
        raise ValueError('Wrong calendar source')
    first=text.split('\f')[0]
    rows=re.findall(r'^\s*(\d+)\s+([A-Z][a-z]+ \d{2}, 2026)\s+\w+\s+(.+?)\s*$',first,re.M)
    if [int(r[0]) for r in rows]!=list(range(1,16)):raise ValueError('Incomplete holiday table')
    holidays={datetime.strptime(r[1],'%B %d, %Y').date().isoformat():r[2] for r in rows}
    if holidays.get('2026-06-26')!='Muharram':raise ValueError('Bounded-window holiday mismatch')
    grid=calendar_grid(START,END,holidays)
    return entry,grid


def collect():
    path=DIRECTORY/'daily-retrieval.json'
    if path.exists():raise ValueError('Existing attempts preserved; no automatic replay')
    _,grid=calendar_evidence()
    old=json.loads((ROOT/'research/dvmg/reports/phase-3/series-sessions/retrieval-manifest.json').read_text())
    present={e['id'] for e in old['attempts'] if e.get('local_path')}
    result={'scope':'Eight missing planned sessions only; no holiday/weekend probing','attempts':[]}
    for cell in grid:
        day=cell['date'];key=day.replace('-','')
        if cell['calendar_status']!='planned_open' or key in present:continue
        url=f'https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{key}_F_0000.csv.zip'
        entry={'id':key,'url':url,'retrieved_at':now()}
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'DVMG bounded session-window verification'}),timeout=15) as f:
                raw=f.read(6000001)
                if len(raw)>6000000 or not raw.startswith(b'PK'):raise ValueError('Not a bounded daily ZIP')
                session_identity(raw,day)
                entry.update(status='daily_identity_checked',http_status=f.status,final_url=f.url,**preserve(raw,'.zip'))
        except Exception as error:
            entry.update(status='unavailable',error=type(error).__name__+': '+str(error))
            if isinstance(error,urllib.error.HTTPError) and error.code in [401,403,429]:result['stopped_for_access']=True
        result['attempts'].append(entry);path.write_text(json.dumps(result,indent=2)+'\n')
        print(day,entry['status'],flush=True)
        if result.get('stopped_for_access'):break


def build():
    calendar,grid=calendar_evidence()
    attempts=json.loads((DIRECTORY/'daily-retrieval.json').read_text())['attempts']
    seen=set();records=[]
    for e in attempts:
        if e['id'] in seen:raise ValueError('Duplicate retrieval date')
        seen.add(e['id']);day=datetime.strptime(e['id'],'%Y%m%d').date().isoformat()
        if day not in {r['date'] for r in grid if r['calendar_status']=='planned_open'}:raise ValueError('Source outside planned window')
        if e.get('local_path'):records.append({'source_id':e['id'],'payload':session_identity(verified_bytes(ROOT,e),day)})
    payload={'record_type':'exchange_calendar_scope','start':START,'end':END,'grid':grid,
        'calendar_basis':'CMTR71775 holidays plus ordinary weekday policy; exceptional openings outside reviewed evidence not excluded',
        'weekend_policy_source':'https://www.nseindia.in/resources/exchange-communication-holidays',
        'point_in_time_ready':False,'public_available_at':None,'full_calendar_certified':False}
    paths=[DIRECTORY/'calendar-retrieval.json',DIRECTORY/'daily-retrieval.json',ROOT/calendar['local_path']]
    paths += [ROOT/e['local_path'] for e in attempts if e.get('local_path')]
    return {'calendar_source':calendar,'calendar_record':payload,'sources':attempts,'records':records,
        'inputs':[{'local_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(set(paths))]}


def validate(batch):
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=build()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Window batch differs from original evidence')


def admit(store,batch,path):
    validate(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Batch file mismatch')
    keys=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)))
        entry=batch['calendar_source'];sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
        calendar=store.source('calendar-primary:'+sha,entry,artifact_sha=sha)
        keys.append(store.observe('event','calendar:NSE:CM','window:'+START+':'+END,batch['calendar_record'],
            links=[(calendar,'original'),(review,'curation')],reviewed_at=batch['reviewed_at'],
            quality=['reviewed_planned_calendar_only','uncertified_publication'],period_start=START,period_end=END))
        sources={}
        for entry in batch['sources']:
            if not entry.get('local_path'):continue
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            sources[entry['id']]=store.source('series-primary:'+sha,entry,artifact_sha=sha)
        for record in batch['records']:
            f=record['payload'];keys.append(store.observe('event','pilot:VAML','series-session:'+f['session_date'],f,
                links=[(sources[record['source_id']],'original'),(review,'curation')],reviewed_at=batch['reviewed_at'],
                quality=['uncertified_publication','sampled_identity_evidence_not_continuous_interval','not_executable_fill'],period_end=f['session_date']))
    return keys


def exact_reconciliation(store,as_of,day,*,symbol,isin,series):
    """Authorizes only a local same-day identity match, never historical backtests."""
    view=session_view(store,as_of,day)
    match=(symbol=='VAML' and isin==ISIN and view['status']=='observed' and view['security_presence']=='observed' and view['selected_series']==series)
    return {'session_date':day,'as_of':utc(as_of),'symbol':symbol,'isin':isin,'requested_series':series,
        'status':'exact_identity_observed' if match else 'unresolved',
        'local_reconciliation_allowed':match,'historical_backtest_allowed':False,'executable_fill_allowed':False,
        'evidence_observation_keys':[e['observation_key'] for e in view['evidence']] if match else []}


def window_view(store,as_of):
    calendars=[]
    for row in store.query(as_of,kind='event',entity='calendar:NSE:CM'):
        f=json.loads(row['payload_json'])
        if f.get('record_type')=='exchange_calendar_scope' and f['start']==START and f['end']==END:
            originals=[s for s in store.evidence_at(row['observation_key'],as_of) if s['role']=='original' and s['status']=='verified']
            if originals:calendars.append(f)
    variants={canonical(f) for f in calendars}
    if len(variants)!=1:return {'status':'calendar_unavailable' if not calendars else 'calendar_conflict','dates':[],
        'complete_for_reviewed_plan':False,'historical_backtest_allowed':False}
    dates=[]
    for cell in calendars[0]['grid']:
        if cell['calendar_status']=='planned_open':
            v=session_view(store,as_of,cell['date'])
            dates.append({**cell,'evidence_status':v['status'],'security_presence':v['security_presence'],'observed_series':v['selected_series']})
        else:
            v=session_view(store,as_of,cell['date'])
            dates.append({**cell,'evidence_status':'calendar_evidence_conflict' if v['evidence'] else 'not_required_by_reviewed_plan',
                'security_presence':v['security_presence'],'observed_series':v['selected_series']})
    planned=[d for d in dates if d['calendar_status']=='planned_open']
    conflict=any(d['evidence_status']=='calendar_evidence_conflict' for d in dates)
    complete=not conflict and bool(planned) and all(d['evidence_status']=='observed' and d['security_presence']=='observed' for d in planned)
    return {'status':'calendar_conflict' if conflict else 'covered_reviewed_plan' if complete else 'incomplete','as_of':utc(as_of),'dates':dates,
        'planned_sessions':len(planned),'observed_sessions':sum(d['evidence_status']=='observed' and d['security_presence']=='observed' for d in planned),
        'complete_for_reviewed_plan':complete,'continuous_validity_certified':False,'historical_backtest_allowed':False,
        'limitation':'Coverage of an explicit reviewed calendar plan only; no first-publication, exceptional-session or business-continuity certification.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['collect','prepare','import','query','resolve'])
    parser.add_argument('--as-of',default='now');parser.add_argument('--session-date')
    parser.add_argument('--symbol');parser.add_argument('--isin');parser.add_argument('--series');args=parser.parse_args()
    if args.command=='collect':collect();return
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing batch preserved')
        BATCH.write_text(json.dumps({'reviewed_at':now(),**build()},indent=2)+'\n');print('Prepared bounded window batch');return
    db=ROOT/'data/dvmg/evidence.sqlite'
    if args.command in ['query','resolve']:
        if args.command=='resolve' and not all([args.session_date,args.symbol,args.isin,args.series]):
            parser.error('resolve requires --session-date, --symbol, --isin and --series')
        s=EvidenceStore.readonly(db)
        try:
            cutoff=now() if args.as_of=='now' else args.as_of
            result=window_view(s,cutoff) if args.command=='query' else exact_reconciliation(s,cutoff,args.session_date,symbol=args.symbol,isin=args.isin,series=args.series)
            print(json.dumps(result,indent=2))
        finally:s.close()
        return
    batch=json.loads(BATCH.read_text());validate(batch);clock=now()
    backup=db.parent/'backups'/('evidence-before-window-'+clock.replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Existing backup preserved')
    old=EvidenceStore.readonly(db);before=old.snapshot();destination=sqlite3.connect(backup)
    try:old.db.backup(destination)
    finally:destination.close();old.close()
    s=EvidenceStore(db)
    try:
        keys=admit(s,batch,BATCH);result={**s.verify(),'backup':str(backup.relative_to(ROOT)),
            'before_logical_sha256':before['logical_sha256'],'import_observed_at':s.observed_at,'observation_keys':keys}
        report=DIRECTORY/'import-validation.json'
        if not(report.exists() and before['logical_sha256']==result['logical_sha256']):report.write_text(json.dumps(result,indent=2)+'\n')
        (db.parent/'evidence-snapshot.json').write_text(json.dumps(s.snapshot(),indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='observation_keys'},indent=2))
    finally:s.close()


if __name__=='__main__':main()
