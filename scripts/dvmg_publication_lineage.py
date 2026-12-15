"""KEI publication-lineage observations; never certifies original availability."""
import argparse
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from audit_dvmg_membership import verified_bytes
from audit_dvmg_revision import parse_instance
from dvmg_pilot import normalize_record
from dvmg_store import ROOT,EvidenceStore,canonical,now,utc

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/kei-publication'
BATCH=DIRECTORY/'batch.json'


def metadata_pair(payload):
    rows=payload.get('data')
    if not isinstance(rows,list) or payload.get('totalCount')!=len(rows):raise ValueError('Incomplete metadata window')
    result={}
    for sequence,label in [('181927','Original'),('181957','Revision')]:
        selected=[r for r in rows if str(r.get('seq_Id'))==sequence]
        if len(selected)!=1:raise ValueError('Missing or duplicate sequence ID')
        row=selected[0]
        if row.get('symbol')!='KEI' or row.get('consolidated')!='Standalone' or row.get('qe_Date')!='30-JUN-2026' or row.get('type_Sub')!=label:
            raise ValueError('Unexpected issuer/basis/period/version label')
        result[sequence]=normalize_record(row,'KEI')
    return result


def filename_diagnostic(url,claimed_at):
    name=Path(urlsplit(url).path).name
    match=re.search(r'_(\d{8})(\d{6})_',name)
    if not match:return {'filename':name,'clock_text':None,'interpretation':'unavailable; not a publication clock'}
    stamp=datetime.strptime(''.join(match.groups()),'%d%m%Y%H%M%S')
    if claimed_at:utc(claimed_at)
    local=datetime.fromisoformat(claimed_at).astimezone(ZoneInfo('Asia/Kolkata')).replace(tzinfo=None) if claimed_at else None
    return {'filename':name,'clock_text':stamp.isoformat(),'timezone_certified':False,
        'seconds_from_metadata_if_read_as_local_24h':(stamp-local).total_seconds() if local else None,
        'interpretation':'Literal unzoned filename; no AM/PM/timezone correction or availability inference'}


def assess(metadata,source,previous,archive_rows):
    claimed=metadata['conservative_metadata_available_at'];headers=source.get('response_headers',{})
    modified=parsedate_to_datetime(headers['Last-Modified']) if headers.get('Last-Modified') else None
    if modified and (modified.tzinfo is None or modified.utcoffset() is None):raise ValueError('HTTP modification claim requires an explicit timezone')
    if modified:modified=modified.astimezone(timezone.utc)
    if claimed:utc(claimed)
    candidate=datetime.fromisoformat(claimed) if claimed else None
    return {'sequence_id':metadata['sequence_id'],'record_type':'publication_lineage_observation',
        'issuer':'KEI','isin':'INE878B01027','statement_basis':'standalone','period_end':'2026-06-30',
        'exchange_metadata':metadata,'metadata_event_time_claim':claimed,
        'current_xml_sha256':source['sha256'],'prior_xml_sha256':previous['sha256'],
        'current_bytes_match_prior_capture':source['sha256']==previous['sha256'],
        'prior_local_retrieved_at':previous['retrieved_at'],'current_local_retrieved_at':source['retrieved_at'],
        'http_last_modified_claim':modified.isoformat() if modified else None,
        'last_modified_seconds_after_metadata_claim':(modified-candidate).total_seconds() if modified and candidate else None,
        'http_etag':headers.get('ETag'),'http_etag_is_weak':str(headers.get('ETag','')).startswith('W/'),
        'http_headers_are_publication_attestation':False,
        'xml_filename':filename_diagnostic(metadata['xbrl_url'],claimed),
        'html_filename':filename_diagnostic(metadata['html_url'],claimed),
        'archive_index_result_rows':archive_rows,'archive_capture_bytes_verified':False,
        'publication_assessment':'insufficient_for_original_vintage',
        'blocking_requirements':['Contemporary exact-byte availability witness not verified','Complete intervening revision chain not verified'],
        'certified_public_available_at':None,'public_available_at':None,'point_in_time_ready':False,
        'original_vintage_certified':False,'historical_trade_start':None}


def build():
    manifest=json.loads((DIRECTORY/'recapture-manifest.json').read_text());entries={e['id']:e for e in manifest['attempts']}
    fresh=json.loads(verified_bytes(ROOT,entries['exchange-metadata']));pair=metadata_pair(fresh)
    discovery=ROOT/'research/dvmg/reports/pilot/metadata-discovery.json'
    old_entry=next(e for e in json.loads(discovery.read_text())['requests'] if e['symbol']=='KEI' and not e['legacy'])
    old_pair=metadata_pair(json.loads(verified_bytes(ROOT,old_entry)))
    old_xml=json.loads((ROOT/'research/dvmg/reports/pilot-kei-revision/xml-retrieval.json').read_text())
    previous={e['sequence_id']:e for e in old_xml['attempts']}
    archive=json.loads((DIRECTORY/'archive-attempt.json').read_text());archive_rows=None
    if archive.get('local_path'):
        index=json.loads(verified_bytes(ROOT,archive))
        if not isinstance(index,list):raise ValueError('Invalid archive index shape')
        if index and (index[0]!=['timestamp','original','statuscode','mimetype','digest'] or
            any(not isinstance(r,list) or len(r)!=5 or r[1]!=archive['target_source_url'] or r[2]!='200' for r in index[1:])):
            raise ValueError('Archive index identity/status scope mismatch')
        archive_rows=max(0,len(index)-1) if index else 0
    observations=[]
    for key in ['181927','181957']:
        source=entries[key];old=previous[key]
        if source['url']!=pair[key]['xbrl_url'] or old['url']!=old_pair[key]['xbrl_url']:raise ValueError('Metadata-to-exact-URL mismatch')
        verified_bytes(ROOT,old);facts=parse_instance(verified_bytes(ROOT,source))
        for name,value in [('Symbol','KEI'),('ISIN','INE878B01027'),('NatureOfReportStandaloneConsolidated','Standalone')]:
            matches=[f for f in facts if f['context_id']=='OneD' and f['aspects']['concept'].endswith('}'+name)]
            if len(matches)!=1 or matches[0]['value']!=value:raise ValueError('Current XML identity/basis mismatch')
        record=assess(pair[key],source,old,archive_rows)
        record['metadata_fields_match_prior_capture']=pair[key]==old_pair[key]
        record['archive_query_covers_this_url']=archive['target_source_url']==source['url']
        if not record['archive_query_covers_this_url']:record['archive_index_result_rows']=None
        observations.append({'source_id':key,'payload':record})
    issue={'record_type':'publication_lineage_gap','issuer':'KEI','sequence_ids':['181927','181957'],
        'gap':'Contemporary exact-byte witness and complete revision chain unverified',
        'archive_scope':archive['scope'],'archive_target_source_url':archive['target_source_url'],
        'archive_index_rows':archive_rows,'archive_index_status':archive['status'],
        'interpretation':'Scoped empty/unavailable index is not proof that no historical capture exists elsewhere',
        'public_available_at':None,'point_in_time_ready':False}
    paths=[DIRECTORY/'recapture-manifest.json',DIRECTORY/'archive-attempt.json',discovery,
        ROOT/'research/dvmg/reports/pilot-kei-revision/xml-retrieval.json',ROOT/old_entry['local_path']]
    paths += [ROOT/e['local_path'] for e in [*entries.values(),*previous.values()] if e.get('local_path')]
    if archive.get('local_path'):paths.append(ROOT/archive['local_path'])
    return {'sources':list(entries.values()),'prior_xml_sources':list(previous.values()),'prior_metadata_source':old_entry,
        'archive_source':archive,'records':observations,'gap_issue':issue,
        'inputs':[{'local_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(set(paths))]}


def validate(batch):
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=build()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Publication batch changed from source reconstruction')


def admit(store,batch,path):
    validate(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Batch file mismatch')
    keys=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)));sources={}
        for entry in batch['sources']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            sources[entry['id']]=store.source('publication-primary:'+sha,entry,artifact_sha=sha)
        prior=[]
        for entry in [batch['prior_metadata_source'],*batch['prior_xml_sources']]:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            prior.append((store.source('publication-prior:'+sha,entry,artifact_sha=sha),'supporting'))
        entry=batch['archive_source'];sha=None
        if entry.get('local_path'):sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
        archive=store.source('publication-archive-index',entry,status='candidate' if sha else 'unavailable',artifact_sha=sha)
        for record in batch['records']:
            keys.append(store.observe('event','pilot:KEI','publication:'+record['source_id'],record['payload'],
                links=[(sources[record['source_id']],'original'),(sources['exchange-metadata'],'supporting'),(review,'curation'),(archive,'supporting'),*prior],
                reviewed_at=batch['reviewed_at'],period_end='2026-06-30',
                quality=['uncertified_publication','http_headers_not_first_publication_proof','filename_clock_untrusted','current_recapture_only']))
        keys.append(store.observe('evidence_issue','pilot:KEI','publication-lineage-gap',batch['gap_issue'],
            links=[(sources['exchange-metadata'],'original'),(archive,'supporting'),(review,'curation')],reviewed_at=batch['reviewed_at'],
            quality=['contemporary_exact_byte_witness_unverified','revision_history_completeness_unverified']))
    return keys


def publication_view(store,as_of):
    rows=[]
    for row in store.query(as_of,kind='event',entity='pilot:KEI'):
        p=json.loads(row['payload_json'])
        if p.get('record_type')!='publication_lineage_observation':continue
        originals=[s['source_key'] for s in store.evidence_at(row['observation_key'],as_of) if s['role']=='original' and s['status']=='verified']
        rows.append({'observation_key':row['observation_key'],'status':'observed_uncertified' if originals else 'evidence_unavailable',
            'original_source_keys':originals,'assessment':p})
    return {'as_of':utc(as_of),'observations':rows,'certified_original_vintage':False,
        'historical_trade_start':None,'historical_backtest_allowed':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','import','query'])
    parser.add_argument('--as-of',default='now');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing batch preserved')
        BATCH.write_text(json.dumps({'reviewed_at':now(),**build()},indent=2)+'\n');print('Prepared two lineage observations and one explicit gap');return
    db=ROOT/'data/dvmg/evidence.sqlite'
    if args.command=='query':
        s=EvidenceStore.readonly(db)
        try:print(json.dumps(publication_view(s,now() if args.as_of=='now' else args.as_of),indent=2))
        finally:s.close()
        return
    batch=json.loads(BATCH.read_text());validate(batch);clock=now()
    backup=db.parent/'backups'/('evidence-before-publication-'+clock.replace(':','').replace('.','')+'.sqlite')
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
