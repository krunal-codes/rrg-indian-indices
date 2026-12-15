"""LODHA legal-name assertions and exact-session exchange display names."""
import argparse
import hashlib
import json
import re
import sqlite3
import subprocess

from audit_dvmg_filing_sample import envelope
from audit_dvmg_membership import verified_bytes
from dvmg_series_sessions import session_identity,session_view
from dvmg_store import ROOT,EvidenceStore,canonical,now,utc

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/lodha-identity'
BATCH=DIRECTORY/'batch.json'
ISIN='INE670K01029'


def parse_name_claim(text,domain):
    flat=' '.join(text.split())
    names=['Macrotech Developers Limited','Lodha Developers Limited']
    if any(n not in flat for n in names):raise ValueError('Name change identity mismatch')
    if domain=='exchange_display_name':
        if 'NSE/CML/68976' not in flat or 'July 07, 2025' not in flat or 'effective from July 11, 2025' not in flat or not re.search(r'\b1\s+LODHA\s+Macrotech Developers Limited\s+Lodha Developers Limited',flat):
            raise ValueError('Exchange name/date table mismatch')
        day='2025-07-11';authority='exchange_announcement'
    elif domain=='legal_name_issuer_assertion':
        if 'with effect from June 16, 2025' not in flat or 'Registrar of Companies' not in flat or 'Trading Symbol: LODHA' not in flat or '543287' not in flat:
            raise ValueError('Issuer legal-name assertion mismatch')
        day='2025-06-16';authority='issuer_statement_about_registry_approval'
    else:raise ValueError('Unsupported name domain')
    return {'record_type':'identity_name_change_claim','name_domain':domain,'claimed_effective_date':day,
        'old_name':names[0],'new_name':names[1],'symbol':'LODHA','claimed_isin':None,
        'identity_basis':'Document prints symbol, not ISIN; session identity checked separately',
        'assertion_level':authority,'public_available_at':None,'point_in_time_ready':False,
        'full_name_validity_interval_certified':False}


def build():
    manifest=json.loads((DIRECTORY/'retrieval-manifest.json').read_text());records=[]
    for entry in manifest['attempts']:
        raw=verified_bytes(ROOT,entry)
        if entry['id'].endswith('change'):
            text=subprocess.check_output(['pdftotext','-layout',str(ROOT/entry['local_path']),'-'],text=True)
            domain='exchange_display_name' if entry['id']=='exchange-name-change' else 'legal_name_issuer_assertion'
            payload=parse_name_claim(text,domain)
        else:
            key=entry['id'];day=f'{key[:4]}-{key[4:6]}-{key[6:]}'
            payload=session_identity(raw,day,symbol='LODHA',isin=ISIN,include_name=True)
        records.append({'source_id':entry['id'],'payload':payload})
    capture=json.loads((DIRECTORY/'capture-manifest.json').read_text());vendor=capture['artifacts'][0]
    response,error=envelope(json.loads(verified_bytes(ROOT,vendor)))
    if error:raise ValueError(error)
    results=response['data']['results']
    legacy=[r for r in results if r['query']=='Macrotech Developers Limited']
    if len(legacy)!=1 or legacy[0].get('ambiguous') is not True:raise ValueError('Expected preserved ambiguous name result')
    issue={'record_type':'ambiguous_name_lookup','query':'Macrotech Developers Limited','ambiguous':True,
        'candidate_count':len(legacy[0]['candidates']),'selected_candidate':None,
        'resolution_policy':'No automatic name-only join; original session identity is independent',
        'public_available_at':None,'point_in_time_ready':False}
    paths=[DIRECTORY/'retrieval-manifest.json',DIRECTORY/'capture-manifest.json',ROOT/vendor['local_path']]
    paths += [ROOT/e['local_path'] for e in manifest['attempts']]
    return {'sources':manifest['attempts'],'records':records,'capture':capture,'ambiguity_issue':issue,
        'inputs':[{'local_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(set(paths))]}


def validate(batch):
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=build()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Renamed-issuer batch changed from original evidence')


def admit(store,batch,path):
    validate(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Review file mismatch')
    keys=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)));sources={}
        for entry in batch['sources']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            sources[entry['id']]=store.source('renamed-issuer-primary:'+sha,entry,artifact_sha=sha)
        for record in batch['records']:
            f=record['payload'];day=f.get('session_date',f.get('claimed_effective_date'))
            keys.append(store.observe('event','pilot:LODHA','renamed-issuer:'+record['source_id'],f,
                links=[(sources[record['source_id']],'original'),(review,'curation')],reviewed_at=batch['reviewed_at'],period_end=day,
                quality=['uncertified_publication','original_names_not_rewritten','name_domain_separate_from_security_identity']))
        entry=batch['capture']['artifacts'][0];sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'],freeze=True)
        candidate=store.source('ambiguous-name-provider:'+sha,{**entry,'retrieved_at':batch['capture']['captured_no_later_than']},status='candidate',artifact_sha=sha)
        keys.append(store.observe('evidence_issue','pilot:LODHA','legacy-name-ambiguity',batch['ambiguity_issue'],
            links=[(candidate,'supporting'),(review,'curation')],reviewed_at=batch['reviewed_at'],
            quality=['ambiguous_name_only_lookup','no_automatic_alias_merge']))
    return keys


def name_view(store,as_of,day):
    session=session_view(store,as_of,day,entity='pilot:LODHA')
    claims=[]
    for row in store.query(as_of,kind='event',entity='pilot:LODHA'):
        f=json.loads(row['payload_json'])
        if f.get('record_type')=='identity_name_change_claim':
            original=[e['source_key'] for e in store.evidence_at(row['observation_key'],as_of) if e['role']=='original' and e['status']=='verified']
            if original:claims.append({'claim':f,'observation_key':row['observation_key'],'original_source_keys':original})
    names={r['source_name'] for e in session['evidence'] for r in e['payload']['observed_rows'] if r.get('source_name') is not None}
    raw_name=next(iter(names)) if session['status']=='observed' and len(names)==1 else None
    domains={}
    for c in claims:
        f=c['claim'];domains.setdefault(f['name_domain'],set()).add(canonical(f))
    return {'session_date':day,'as_of':utc(as_of),'status':session['status'],'source_name_exact':raw_name,
        'symbol':'LODHA','isin':ISIN,'series':session['selected_series'],'name_change_claims':claims,
        'session_observation_keys':[e['observation_key'] for e in session['evidence']],
        'claim_domain_status':{domain:'asserted' if len(values)==1 else 'conflict' for domain,values in domains.items()},
        'name_domain_dates_are_distinct':True,'name_only_join_allowed':False,'historical_backtest_allowed':False,
        'limitation':'Exact sampled display name only; legal and exchange name dates stay separate, without rewriting history.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','import','query'])
    parser.add_argument('--as-of',default='now');parser.add_argument('--session-date');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing batch preserved')
        BATCH.write_text(json.dumps({'reviewed_at':now(),**build()},indent=2)+'\n');print('Prepared two name-domain claims, four sessions and one ambiguity issue');return
    db=ROOT/'data/dvmg/evidence.sqlite'
    if args.command=='query':
        if not args.session_date:parser.error('--session-date required')
        s=EvidenceStore.readonly(db)
        try:print(json.dumps(name_view(s,now() if args.as_of=='now' else args.as_of,args.session_date),indent=2))
        finally:s.close()
        return
    batch=json.loads(BATCH.read_text());validate(batch);clock=now()
    backup=db.parent/'backups'/('evidence-before-rename-'+clock.replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Existing backup preserved')
    old=EvidenceStore.readonly(db);before=old.snapshot();dest=sqlite3.connect(backup)
    try:old.db.backup(dest)
    finally:dest.close();old.close()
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
