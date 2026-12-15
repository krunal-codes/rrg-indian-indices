"""Admit separately timed definition claims; never rewrite financial observations."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

import audit_dvmg_tcs_definitions as review
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,EvidenceStore,now,utc,relative_file

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/tcs-definition-admission'
BATCH=DIRECTORY/'batch.json'
SCOPE='TCS-FY2026-five-separate-definition-claims'


def reconstruct():
    candidate=json.loads(review.REVIEW.read_text());review.validate(candidate)
    raw=review.REVIEW.read_bytes()
    candidate_source={'local_path':str(review.REVIEW.relative_to(ROOT)),
        'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    pdf,bse=candidate['inputs'][:2]
    records=[]
    for claim in candidate['claims']:
        payload={**claim,'record_type':'financial_definition_claim',
            'review_candidate_sha256':candidate_source['sha256'],
            'pdf_sha256':pdf['sha256'],'bse_sha256':bse['sha256'],
            'pdf_provenance_limit':candidate['pdf_provenance_limit'],
            'global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,
            'public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:TCS','natural_key':'definition-review:'+claim['observation_key'],
            'payload':payload,'quality':['current_period_scope_only','uncertified_publication',
                'historical_comparability_unverified','legacy_definition_unchanged']})
    return {'candidate_review':candidate_source,'review_candidate_at':candidate['reviewed_at'],
        'sources':[pdf,bse], 'inputs':[candidate_source,*candidate['inputs'],*candidate['visual_renders']],
        'records':records}


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported definition batch')
    utc(batch['reviewed_at'])
    for entry in batch['inputs']:verified_bytes(ROOT,entry)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('Definition batch reconstruction mismatch')
    if utc(batch['review_candidate_at'])>utc(batch['reviewed_at']):raise ValueError('Candidate review clock is later than admission review')


def import_batch(store,batch,path):
    validate_batch(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Definition batch file mismatch')
    if utc(batch['reviewed_at'])>utc(store.observed_at):raise ValueError('Review clock is later than admission')
    before=store.snapshot()['logical_sha256'];keys=[]
    with store.db:
        _,curation=store.report(str(path.relative_to(store.root)))
        _,candidate=store.report(batch['candidate_review']['local_path'])
        source_keys=[]
        for entry in batch['sources']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            source_keys.append(store.source('tcs-definition-source:'+sha,entry,artifact_sha=sha))
        for record in batch['records']:
            p=record['payload'];target=store.db.execute('SELECT * FROM observations WHERE observation_key=?',
                (p['observation_key'],)).fetchone()
            if target is None or target['kind']!='financial' or target['entity_ref']!=record['entity_ref']:
                raise ValueError('Definition target missing or wrong kind/issuer')
            f=json.loads(target['payload_json'])
            for field in ['period_start','period_end','period_kind','statement_basis']:
                if f.get(field)!=p[field]:raise ValueError('Definition target scope mismatch')
            if (f['metric']!=p['stored_metric'] or f.get('metric_definition')!=p['stored_metric_definition'] or
                Decimal(f['value_inr_crore'])!=Decimal(p['value_inr_crore']) or
                f.get('source_sha256')!=p['pdf_sha256']):
                raise ValueError('Definition target metric/value/source mismatch')
            keys.append(store.observe('event',record['entity_ref'],record['natural_key'],p,
                links=[(source_keys[0],'original'),(source_keys[1],'supporting'),(candidate,'curation'),(curation,'curation')],
                quality=record['quality'],reviewed_at=batch['reviewed_at'],
                period_start=p['period_start'],period_end=p['period_end']))
    return {'before_logical_sha256':before,**store.verify(),'batch_observation_keys':keys}


def overlay(store,cutoff,rows,*,mode='observed'):
    """Only visible, frozen, source-supported claims can annotate a visible cell."""
    cutoff=utc(cutoff);claims={}
    for event in store.query(cutoff,kind='event',entity='pilot:TCS',mode=mode):
        p=json.loads(event['payload_json'])
        if p.get('record_type')=='financial_definition_claim':claims.setdefault(p['observation_key'],[]).append((event,p))
    for row in rows:
        row.update(definition_review_status='not_observed',reviewed_definition=None,definition_claim_observation_key=None)
        matches=claims.get(row.get('observation_key'),[])
        if not matches:continue
        if len(matches)!=1:
            row['definition_review_status']='claim_conflict';continue
        event,p=matches[0]
        if row['status']!='reviewed_observation':
            row['definition_review_status']='financial_observation_unavailable';continue
        if (any(p.get(k)!=row.get(k) for k in ['period_start','period_end','period_kind','statement_basis',
                                              'stored_metric','stored_metric_definition','source_concept']) or
            Decimal(p['value_inr_crore'])!=Decimal(row['value_inr_crore'])):
            row['definition_review_status']='claim_scope_conflict';continue
        evidence=[e for e in store.evidence_at(event['observation_key'],cutoff) if e['status']=='verified']
        original=any(e['role']=='original' and e['artifact_sha256']==p['pdf_sha256'] for e in evidence)
        bse=any(e['role']=='supporting' and e['artifact_sha256']==p['bse_sha256'] for e in evidence)
        review_seen=any(e['role']=='curation' and e['artifact_sha256']==p['review_candidate_sha256'] for e in evidence)
        frozen=[]
        for e in evidence:
            if e['role']!='curation' or e['artifact_sha256']==p['review_candidate_sha256']:continue
            a=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(e['artifact_sha256'],)).fetchone()
            if a is None:raise ValueError('Missing definition curation artifact')
            raw=relative_file(store.root,a['local_path']).read_bytes()
            if len(raw)!=a['bytes'] or hashlib.sha256(raw).hexdigest()!=e['artifact_sha256']:
                raise ValueError('Definition curation hash/length mismatch')
            batch=json.loads(raw)
            if batch.get('scope')==SCOPE and utc(batch['reviewed_at'])<=cutoff:
                frozen += [r for r in batch['records'] if r['payload']==p and r['natural_key']==event['natural_key']]
        if not (original and bse and review_seen and len(frozen)==1):
            row['definition_review_status']='claim_evidence_unavailable';continue
        row.update(definition_review_status='current_period_scope_supported',reviewed_definition=p['reviewed_definition'],
            definition_claim_observation_key=event['observation_key'],
            definition_claim_available_observed_at=event['available_observed_at'],
            definition_review_pdf_page_1_based=p['pdf_page_1_based'],
            definition_review_source_label=p['source_label'],historical_uniformity_certified=False)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','validate','import'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/dvmg/evidence.sqlite');args=parser.parse_args()
    DIRECTORY.mkdir(exist_ok=True)
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing definition batch preserved')
        BATCH.write_text(json.dumps({'schema_version':1,'scope':SCOPE,'reviewed_at':now(),**reconstruct()},indent=2)+'\n')
        print('Prepared five separately timed definition claims');return
    batch=json.loads(BATCH.read_text());validate_batch(batch)
    if args.command=='validate':print('Definition batch reconstructed');return
    directory=args.database.parent/'backups';directory.mkdir(exist_ok=True)
    backup=directory/(args.database.stem+'-before-definitions-'+now().replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Backup exists')
    prior=EvidenceStore.readonly(args.database);dest=sqlite3.connect(backup)
    try:prior.db.backup(dest)
    finally:dest.close();prior.close()
    store=EvidenceStore(args.database)
    try:
        result=import_batch(store,batch,BATCH)
        (ROOT/'data/dvmg/evidence-snapshot.json').write_text(json.dumps(store.snapshot(),indent=2)+'\n')
        result.update(backup=str(backup.relative_to(ROOT)),import_observed_at=store.observed_at)
        report=DIRECTORY/'import-validation.json'
        if not (report.exists() and result['before_logical_sha256']==result['logical_sha256']):
            report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='batch_observation_keys'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
