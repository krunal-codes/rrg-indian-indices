"""Original NSE session identity evidence, without inferring unsampled intervals."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import zipfile

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,EvidenceStore,canonical,now,utc

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/series-sessions'
BATCH=DIRECTORY/'batch.json'
ISIN='INE1CDF01017'


def archive_members(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items=z.infolist()
        if not items or len(items)>5 or sum(i.file_size for i in items)>12_000_000:
            raise ValueError('Unexpected bounded archive contents')
        if len({i.filename for i in items})!=len(items) or any(i.flag_bits&1 for i in items):
            raise ValueError('Duplicate or encrypted archive member')
        return {i.filename:z.read(i) for i in items}


def listing_identity(text):
    flat=' '.join(text.split())
    for required in ['NSE/CML/74659','June 11, 2026','June 15, 2026','Vedanta Aluminium Metal Limited',
                     'INE1CDF01017','BE - Trade for Trade','May 01, 2026']:
        if required not in flat:raise ValueError('Listing notice identity/date mismatch')
    if not re.search(r'^\s*Symbol\s+VAML\s*$',text,re.M):raise ValueError('Listing symbol table missing')
    return {'record_type':'identity_event_claim','claim_type':'exchange_listing_admission',
        'claimed_effective_date':'2026-06-15','assertion_level':'exchange_announcement',
        'symbol':'VAML','claimed_isin':ISIN,'series_before':None,'series_after':'BE',
        'source_printed_date':'2026-06-11','identity_basis':'ISIN and series printed in recovered exchange annexure',
        'validity_interval_certified':False,'trade_eligibility':None,'point_in_time_ready':False,'public_available_at':None}


def session_identity(raw,day,*,symbol='VAML',isin=ISIN,include_name=False):
    date.fromisoformat(day);members=archive_members(raw)
    if len(members)!=1:raise ValueError('Expected one daily CSV member')
    name,data=next(iter(members.items()))
    if name!=f"BhavCopy_NSE_CM_0_0_0_{day.replace('-','')}_F_0000.csv":
        raise ValueError('Daily archive member/session mismatch')
    reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
    required={'TradDt','BizDt','Sgmt','Src','FinInstrmTp','ISIN','TckrSymb','SctySrs','TtlTradgVol','TtlNbOfTxsExctd'}
    if include_name:required.add('FinInstrmNm')
    if not reader.fieldnames or len(reader.fieldnames)!=len(set(reader.fieldnames)) or not required<=set(reader.fieldnames):
        raise ValueError('Incomplete or ambiguous daily CSV header')
    selected=[];count=0
    for i,row in enumerate(reader,2):
        count+=1
        if None in row or any(v is None for v in row.values()) or row['TradDt']!=day or row['BizDt']!=day:
            raise ValueError('Wrong-session or malformed daily row; absence cannot be established')
        if row['TckrSymb']!=symbol and row['ISIN']!=isin:continue
        if row['TckrSymb']!=symbol or row['ISIN']!=isin or row['Sgmt']!='CM' or row['Src']!='NSE' or row['FinInstrmTp']!='STK':
            raise ValueError('Conflicting symbol/ISIN or wrong instrument/market')
        if row['SctySrs'] not in ['BE','EQ']:raise ValueError('Unexpected observed equity series')
        if any(not re.fullmatch(r'\d+',row[k]) for k in ['TtlTradgVol','TtlNbOfTxsExctd']):
            raise ValueError('Invalid reported volume/trade count')
        selected.append({'symbol':symbol,'isin':isin,'series':row['SctySrs'],'csv_line_1_based':i,
            'row_sha256':hashlib.sha256(canonical(row).encode()).hexdigest(),
            'trades_reported':int(row['TtlTradgVol'])>0 and int(row['TtlNbOfTxsExctd'])>0})
        if include_name:
            if not row['FinInstrmNm'].strip():raise ValueError('Missing original instrument name')
            selected[-1]['source_name']=row['FinInstrmNm']
    if not count:raise ValueError('Empty daily file is not evidence of absence')
    if len(selected)>1:raise ValueError('Ambiguous same-security daily rows; do not choose one')
    return {'record_type':'identity_session_observation','session_date':day,'symbol':symbol,'isin':isin,
        'observation_status':'observed' if selected else 'not_observed_in_received_cm_file',
        'observed_rows':selected,'source_member':name,'received_file_rows':count,
        'series':selected[0]['series'] if selected else None,'validity_interval_certified':False,
        'executable_fill_allowed':False,'point_in_time_ready':False,'public_available_at':None}


def build():
    manifest=json.loads((DIRECTORY/'retrieval-manifest.json').read_text());entries={e['id']:e for e in manifest['attempts']}
    archive=entries['listing-archive'];content=archive_members(verified_bytes(ROOT,archive))
    if 'CML74659.pdf' not in content:raise ValueError('Listing PDF missing from original ZIP')
    listing=next(e for e in json.loads((DIRECTORY/'listing-member-manifest.json').read_text())['members'] if e['archive_member']=='CML74659.pdf')
    pdf=verified_bytes(ROOT,listing)
    if pdf!=content['CML74659.pdf'] or listing['archive_sha256']!=archive['sha256']:raise ValueError('PDF archive-member mismatch')
    text=subprocess.check_output(['pdftotext','-layout',str(ROOT/listing['local_path']),'-'],text=True)
    records=[{'source_id':'listing-archive','payload':listing_identity(text)}]
    for day in ['2026-06-12','2026-06-15','2026-06-29','2026-06-30']:
        key=day.replace('-','');records.append({'source_id':key,'payload':session_identity(verified_bytes(ROOT,entries[key]),day)})
    inputs=[DIRECTORY/'retrieval-manifest.json',DIRECTORY/'listing-member-manifest.json',ROOT/listing['local_path']]
    inputs += [ROOT/e['local_path'] for e in entries.values()]
    return {'sources':list(entries.values()),'listing_member':listing,'records':records,
        'inputs':[{'local_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(set(inputs))]}


def validate(batch):
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=build()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Session batch differs from original evidence')


def admit(store,batch,path):
    validate(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Batch file mismatch')
    keys=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)));sources={}
        for entry in batch['sources']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            sources[entry['id']]=store.source('series-primary:'+sha,entry,artifact_sha=sha)
        member=batch['listing_member'];sha=store.artifact(member['local_path'],expected_sha=member['sha256'],expected_bytes=member['bytes'])
        pdf=store.source('series-listing-member:'+sha,member,artifact_sha=sha)
        for record in batch['records']:
            f=record['payload'];links=[(sources[record['source_id']],'original'),(review,'curation')]
            if record['source_id']=='listing-archive':links.append((pdf,'supporting'))
            natural='series-session:'+f.get('session_date','listing-admission')
            keys.append(store.observe('event','pilot:VAML',natural,f,links=links,reviewed_at=batch['reviewed_at'],
                period_end=f.get('session_date',f.get('claimed_effective_date')),
                quality=['uncertified_publication','sampled_identity_evidence_not_continuous_interval','not_executable_fill']))
        # Preserve the earlier failed PDF attempt and append a resolution instead
        # of deleting history or claiming that the PDF URL now works.
        missing=store.db.execute("SELECT observation_key FROM observations WHERE entity_ref='pilot:VAML' AND natural_key='identity:listing-circular-unavailable'").fetchone()
        resolution={'record_type':'evidence_resolution','resolved_issue_key':missing[0] if missing else None,
            'resolution':'Original circular recovered inside officially linked CML74659.zip; standalone PDF URL failure remains valid',
            'listing_archive_sha256':next(e['sha256'] for e in batch['sources'] if e['id']=='listing-archive'),
            'point_in_time_ready':False,'public_available_at':None}
        keys.append(store.observe('event','pilot:VAML','listing-archive-recovery',resolution,
            links=[(sources['listing-archive'],'original'),(review,'curation')],reviewed_at=batch['reviewed_at'],
            quality=['source_gap_resolved_by_archive_member','uncertified_publication']))
    return keys


def session_view(store,as_of,day,mode='observed',*,entity='pilot:VAML'):
    date.fromisoformat(day);items=[]
    for row in store.query(as_of,kind='event',entity=entity,mode=mode):
        f=json.loads(row['payload_json'])
        if f.get('record_type')!='identity_session_observation' or f['session_date']!=day:continue
        original=[e['source_key'] for e in store.evidence_at(row['observation_key'],as_of) if e['role']=='original' and e['status']=='verified']
        items.append({'payload':f,'observation_key':row['observation_key'],'original_source_keys':original})
    variants={canonical({k:i['payload'][k] for k in ['observation_status','series','observed_rows']}) for i in items}
    status='unavailable' if not items else 'evidence_unavailable' if any(not i['original_source_keys'] for i in items) else 'conflict' if len(variants)>1 else 'observed'
    return {'session_date':day,'as_of':utc(as_of),'status':status,'evidence':items,
        'security_presence':items[0]['payload']['observation_status'] if status=='observed' else None,
        'selected_series':items[0]['payload']['series'] if status=='observed' else None,
        'allow_historical_join':False,'validity_interval':None,'executable_fill_allowed':False,
        'limitation':'Exact sampled date only; no interpolation, continuous validity, or historical-publication certification.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','import','query'])
    parser.add_argument('--as-of',default='now');parser.add_argument('--session-date');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing review batch preserved')
        BATCH.write_text(json.dumps({'reviewed_at':now(),**build()},indent=2)+'\n');print('Prepared listing plus four session observations');return
    db=ROOT/'data/dvmg/evidence.sqlite'
    if args.command=='query':
        if not args.session_date:parser.error('--session-date is required')
        s=EvidenceStore.readonly(db)
        try:print(json.dumps(session_view(s,now() if args.as_of=='now' else args.as_of,args.session_date),indent=2))
        finally:s.close()
        return
    batch=json.loads(BATCH.read_text());validate(batch);clock=now()
    backup=db.parent/'backups'/('evidence-before-sessions-'+clock.replace(':','').replace('.','')+'.sqlite')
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
