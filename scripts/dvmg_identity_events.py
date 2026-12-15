"""Bounded identity-event claims; never constructs a tradability interval."""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess

from audit_dvmg_filing_sample import InlineIdentity, unique_text
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT, EvidenceStore, canonical, now, utc

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/identity-events'
BATCH=DIRECTORY/'batch.json'


def transfer_claim(text):
    flat=' '.join(text.split())
    required=['NSE/CML/74703','June 15, 2026','NSE/CML/74659','series: BE','Series: EQ','June 30, 2026']
    if any(s not in flat for s in required) or not re.search(r'^\s*VAML\s+Vedanta Aluminium Metal Limited\s*$',text,re.M):
        raise ValueError('Transfer circular identity/date/series mismatch')
    return {'claim_type':'announced_series_transfer','claimed_effective_date':'2026-06-30',
        'assertion_level':'exchange_announcement','symbol':'VAML','claimed_isin':None,
        'series_before':'BE','series_after':'EQ','source_printed_date':'2026-06-15',
        'identity_basis':'symbol_and_company_name_only; ISIN not printed in circular'}


def build():
    captures=json.loads((DIRECTORY/'capture-manifest.json').read_text())
    for e in captures['artifacts']:verified_bytes(ROOT,e)
    retrieval=json.loads((DIRECTORY/'primary-retrieval.json').read_text())
    circular=next(e for e in retrieval['attempts'] if e['id']=='NSE-CML-74703')
    verified_bytes(ROOT,circular)
    text=subprocess.check_output(['pdftotext','-layout',str(ROOT/circular['local_path']),'-'],text=True)
    transfer=transfer_claim(text)
    previous=ROOT/'research/dvmg/reports/phase-3/filing-sample/primary-retrieval.json'
    issuer=next(e for e in json.loads(previous.read_text())['attempts'] if e['symbol']=='VAML')
    parser=InlineIdentity();parser.feed(verified_bytes(ROOT,issuer).decode())
    if unique_text(parser.facts,'ISIN')!='INE1CDF01017' or unique_text(parser.facts,'Symbol')!='VAML':
        raise ValueError('Issuer document identity mismatch')
    note=unique_text(parser.facts,'DisclosureOfNotesOnFinancialResultsExplanatoryTextBlock')
    if 'effective on 01 May 2026' not in note or 'listed on the Stock Exchanges on 15 June 2026' not in note:
        raise ValueError('Issuer event note changed')
    claims=[]
    for kind,day in [('issuer_demerger_effective','2026-05-01'),('issuer_listing_date','2026-06-15')]:
        claims.append({'source_id':'issuer','claim':{'claim_type':kind,'claimed_effective_date':day,
            'assertion_level':'issuer_statement','symbol':'VAML','claimed_isin':'INE1CDF01017',
            'series_before':None,'series_after':None,'source_note':note,
            'identity_basis':'same preserved filing prints ISIN and symbol; not an exchange validity interval'}})
    claims.append({'source_id':'transfer','claim':transfer})
    inputs=[DIRECTORY/'capture-manifest.json',DIRECTORY/'primary-retrieval.json',previous]
    inputs += [ROOT/e['local_path'] for e in [issuer,circular,*captures['artifacts']]]
    return {'claims':claims,'sources':{'issuer':issuer,'transfer':circular},'captures':captures,
        'missing_listing_circular':next(e for e in retrieval['attempts'] if e['id']=='NSE-CML-74659'),
        'inputs':[{'local_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
            'bytes':p.stat().st_size} for p in sorted(set(inputs))]}


def validate(batch):
    utc(batch['reviewed_at'])
    for entry in batch['inputs']:verified_bytes(ROOT,entry)
    expected=build()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Identity batch differs from original evidence')


def admit(store,batch,path):
    validate(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Batch file mismatch')
    keys=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)))
        sources={}
        for name,entry in batch['sources'].items():
            artifact=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            sources[name]=store.source('identity-primary:'+entry['sha256'],entry,artifact_sha=artifact)
        supporting=[]
        for entry in batch['captures']['artifacts']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            key=store.source('identity-provider:'+sha,{**entry,'retrieved_at':batch['captures']['captured_no_later_than'],
                'admission_status':'candidate_only; no-data EQ or stale BE response, no executable prices'},status='candidate',artifact_sha=sha)
            supporting.append((key,'supporting'))
        for item in batch['claims']:
            claim=item['claim'];date.fromisoformat(claim['claimed_effective_date'])
            payload={'record_type':'identity_event_claim',**claim,'validity_interval_certified':False,
                'trade_eligibility':None,'public_available_at':None,'point_in_time_ready':False}
            keys.append(store.observe('event','pilot:VAML','identity:'+claim['claim_type'],payload,
                links=[(sources[item['source_id']],'original'),(review,'curation'),*supporting],
                quality=['uncertified_publication','claim_not_validity_interval','trading_eligibility_unresolved']+
                    (['circular_has_no_isin'] if claim['claimed_isin'] is None else []),
                period_end=claim['claimed_effective_date'],reviewed_at=batch['reviewed_at']))
        missing=batch['missing_listing_circular']
        unavailable=store.source('identity-unavailable:'+missing['id'],missing,status='unavailable')
        keys.append(store.observe('evidence_issue','pilot:VAML','identity:listing-circular-unavailable',missing,
            links=[(unavailable,'supporting'),(review,'curation')],
            quality=['original_listing_notice_unavailable','not_evidence_of_no_listing'],reviewed_at=batch['reviewed_at']))
    return keys


def identity_view(store,as_of,entity='pilot:VAML',mode='observed'):
    grouped=defaultdict(list)
    for row in store.query(as_of,kind='event',entity=entity,mode=mode):
        claim=json.loads(row['payload_json'])
        if claim.get('record_type')!='identity_event_claim':continue
        originals=[e['source_key'] for e in store.evidence_at(row['observation_key'],as_of)
            if e['role']=='original' and e['status']=='verified']
        grouped[claim['claim_type']].append({'claim':claim,'observation_key':row['observation_key'],
            'original_source_keys':originals,'quality':json.loads(row['quality_json'])})
    result=[]
    for kind,items in sorted(grouped.items()):
        values={canonical({k:i['claim'].get(k) for k in ['claimed_effective_date','claimed_isin','symbol','series_before','series_after']}) for i in items}
        status='evidence_unavailable' if any(not i['original_source_keys'] for i in items) else 'conflict' if len(values)>1 else 'asserted'
        result.append({'claim_type':kind,'status':status,'evidence':items})
    return {'view':'identity_events','as_of':utc(as_of),'entity':entity,'claims':result,
        'validity_interval':None,'trading_eligibility':'unresolved','allow_historical_join':False,
        'limitation':'Observed document assertions only; announcements do not prove executed series changes or complete identity validity.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','import','query'])
    parser.add_argument('--as-of',default='now');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing identity batch preserved')
        batch={'reviewed_at':now(),**build()};BATCH.write_text(json.dumps(batch,indent=2)+'\n');print('Prepared three claims and one missing-source issue');return
    db=ROOT/'data/dvmg/evidence.sqlite'
    if args.command=='query':
        store=EvidenceStore.readonly(db)
        try:print(json.dumps(identity_view(store,now() if args.as_of=='now' else args.as_of),indent=2))
        finally:store.close()
        return
    batch=json.loads(BATCH.read_text());validate(batch)
    clock=now();backup=db.parent/'backups'/('evidence-before-identity-'+clock.replace(':','').replace('.','')+'.sqlite')
    backup.parent.mkdir(exist_ok=True)
    if backup.exists():raise ValueError('Existing backup preserved')
    original=EvidenceStore.readonly(db);before=original.snapshot();destination=sqlite3.connect(backup)
    try:original.db.backup(destination)
    finally:destination.close();original.close()
    store=EvidenceStore(db)
    try:
        keys=admit(store,batch,BATCH);result={**store.verify(),'before_logical_sha256':before['logical_sha256'],
            'backup':str(backup.relative_to(ROOT)),'import_observed_at':store.observed_at,'observation_keys':keys}
        report=DIRECTORY/'import-validation.json'
        if not(report.exists() and before['logical_sha256']==result['logical_sha256']):report.write_text(json.dumps(result,indent=2)+'\n')
        (db.parent/'evidence-snapshot.json').write_text(json.dumps(store.snapshot(),indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='observation_keys'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
