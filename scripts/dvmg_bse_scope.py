"""Exact-source BSE scope claims, admitted separately from immutable financials."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

from audit_dvmg_revision import parse_instance
from audit_dvmg_filing_sample import unique_text
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,EvidenceStore,now,utc,relative_file
from import_dvmg_reviewed import BATCH as REVIEWED_BATCH
from import_dvmg_tcs_window import descriptor
from query_dvmg_evidence import financial_view

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/bse-scope'
BATCH=DIRECTORY/'batch.json'
SCOPE='BSE-FY2026-three-exact-source-instant-claims'
CONCEPTS={'Assets','Liabilities','EquityAttributableToOwnersOfParent'}
NS='http://www.xbrl.org/2003/instance'


def source_facts(raw,*,symbol='BSE',isin='INE118H01025',basis='Consolidated',
                 entity_identifier=None,entity_scheme='http://www.sebi.gov.in/in-capmkt/Symbol',scrip_code=None):
    facts=parse_instance(raw)
    identity=[(f['aspects']['concept'].split('}')[-1],f['value']) for f in facts if f['state']=='text']
    expected=[('ISIN',isin),('Symbol',symbol),('NatureOfReportStandaloneConsolidated',basis)]
    if scrip_code is not None:expected.append(('ScripCode',scrip_code))
    for key,value in expected:
        if unique_text(identity,key)!=value:raise ValueError('Wrong '+symbol+' source identity/basis')
    selected={}
    for concept in sorted(CONCEPTS):
        matches=[]
        for f in facts:
            if f['aspects']['concept']!='{http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt}'+concept:continue
            ctx=f['aspects']['context'];children=ctx[3]
            if len(children)!=2:continue
            entity=next((c for c in children if c[0]=='{'+NS+'}entity'),None)
            period=next((c for c in children if c[0]=='{'+NS+'}period'),None)
            if (not entity or len(entity[3])!=1 or entity[3][0][0]!='{'+NS+'}identifier' or entity[3][0][2]!=(entity_identifier or symbol) or
                entity[3][0][1].get('scheme')!=entity_scheme):continue
            if not period or len(period[3])!=1 or period[3][0][0]!='{'+NS+'}instant' or period[3][0][2]!='2026-03-31':continue
            unit=f['aspects']['unit']
            if (f['state']!='numeric' or unit is None or len(unit[3])!=1 or
                unit[3][0][0]!='{'+NS+'}measure' or unit[3][0][2]!='{http://www.xbrl.org/2003/iso4217}INR'):
                raise ValueError('Invalid monetary fact state/unit')
            matches.append(f)
        if len(matches)!=1:raise ValueError('Missing/ambiguous exact BSE instant context')
        f=matches[0];selected[concept]={'source_context_id':f['context_id'],'source_entity_identifier':entity_identifier or symbol,
            'reviewed_source_period_kind':'instant','reviewed_source_period_start':None,'period_end':'2026-03-31',
            'value_inr_crore':format(Decimal(f['value'])/Decimal(10000000),'f')}
    return selected


def reconstruct(*,symbol='BSE',directory=None,source_parser=None,basis='consolidated',accounting_model=None):
    directory=directory or DIRECTORY
    previous=json.loads(REVIEWED_BATCH.read_text())
    source=next(s['primary'] for s in previous['sources'] if s['symbol']==symbol)
    facts=(source_parser or source_facts)(verified_bytes(ROOT,source))
    path=directory/'legacy-review.json';legacy=json.loads(path.read_text());utc(legacy['reviewed_at'])
    if len(legacy['rows'])!=3:raise ValueError('Unexpected legacy set')
    records=[]
    for entry in legacy['rows']:
        row=entry['observation'];p=json.loads(row['payload_json']);f=facts[p['source_concept']]
        if (row['entity_ref']!='pilot:'+symbol or p['statement_basis']!=basis or
            (accounting_model is not None and p['accounting_model']!=accounting_model) or
            p['source_sha256']!=source['sha256'] or p['source_context_id']!=f['source_context_id'] or
            p['period_end']!=f['period_end'] or Decimal(p['value_inr_crore'])!=Decimal(f['value_inr_crore']) or
            p['period_kind']!='annual' or p['period_start']!='2025-04-01' or not entry['original_sources']):
            raise ValueError('BSE legacy/source scope-value mismatch')
        payload={'record_type':'financial_scope_claim','symbol':symbol,'observation_key':row['observation_key'],
            'source_concept':p['source_concept'],'metric':p['metric'],'metric_definition':p['metric_definition'],
            'statement_basis':p['statement_basis'],'accounting_model':p['accounting_model'],'accounting_regime':p['accounting_regime'],
            'stored_period_kind':p['period_kind'],'stored_period_start':p['period_start'],**f,
            'source_sha256':source['sha256'],'source_url':source['url'],
            'original_record_rewrite_allowed':False,'historical_uniformity_certified':False,
            'public_available_at':None,'point_in_time_ready':False,'historical_backtest_allowed':False}
        records.append({'entity_ref':'pilot:'+symbol,'natural_key':'scope-review:'+row['observation_key'],
            'payload':payload,'target':entry,'quality':['stored_scope_unchanged','exact_source_instant_scope_supported',
                'uncertified_publication','historical_comparability_unverified']})
    if {r['payload']['source_concept'] for r in records}!=CONCEPTS:raise ValueError('Missing/duplicate BSE claim')
    return {'source':source,'records':records,'inputs':[source,descriptor(path),descriptor(REVIEWED_BATCH)]}


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported BSE scope batch')
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('BSE scope reconstruction mismatch')


def import_batch(store,batch,path,*,validator=None,entity='pilot:BSE',source_prefix='bse-scope-primary:'):
    (validator or validate_batch)(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('BSE batch file mismatch')
    if utc(batch['reviewed_at'])>utc(store.observed_at):raise ValueError('Future review clock')
    before=store.snapshot()['logical_sha256'];keys=[]
    with store.db:
        _,curation=store.report(str(path.relative_to(store.root)));s=batch['source']
        sha=store.artifact(s['local_path'],expected_sha=s['sha256'],expected_bytes=s['bytes'])
        primary=store.source(source_prefix+sha,s,artifact_sha=sha)
        for record in batch['records']:
            p=record['payload'];target=record['target'];old=target['observation'];key=p['observation_key']
            actual=store.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone()
            if actual is None or dict(actual)!=old:raise ValueError('Old BSE row changed or missing')
            originals=[r['source_key'] for r in store.db.execute("SELECT source_key FROM evidence_links WHERE observation_key=? AND role='original'",(key,))]
            if sorted(originals)!=sorted(target['original_sources']):raise ValueError('Old BSE provenance changed')
            if record['entity_ref']!=entity or old['entity_ref']!=entity:raise ValueError('Scope issuer mismatch')
            keys.append(store.observe('event',entity,record['natural_key'],p,
                links=[(primary,'original'),(curation,'curation')],quality=record['quality'],
                period_end=p['period_end'],reviewed_at=batch['reviewed_at']))
    return {'before_logical_sha256':before,**store.verify(),'batch_observation_keys':keys}


def scope_view(store,as_of,*,mode='observed',entity='pilot:BSE',expected_scope=SCOPE):
    cutoff=utc(as_of);visible={r['observation_key']:r for r in store.query(cutoff,kind='financial',entity=entity,mode=mode)}
    groups=financial_view(store,cutoff,entity=entity,mode=mode)['groups']
    resolved={k:g for g in groups for k in g['candidate_observation_keys']}
    by_target={}
    for event in store.query(cutoff,kind='event',entity=entity,mode=mode):
        p=json.loads(event['payload_json'])
        if p.get('record_type')=='financial_scope_claim':by_target.setdefault(p['observation_key'],[]).append((event,p))
    rows=[]
    for key,matches in sorted(by_target.items()):
        row={'observation_key':key,'status':'claim_conflict' if len(matches)!=1 else 'evidence_unavailable',
            'reviewed_source_period_kind':None}
        if len(matches)!=1 or key not in visible:rows.append(row);continue
        event,p=matches[0];evidence=store.evidence_at(event['observation_key'],cutoff);frozen=[]
        primary=any(e['role']=='original' and e['status']=='verified' and e['artifact_sha256']==p['source_sha256'] for e in evidence)
        for e in evidence:
            if e['role']!='curation' or e['status']!='verified':continue
            a=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(e['artifact_sha256'],)).fetchone()
            if a is None:raise ValueError('Missing BSE curation artifact')
            raw=relative_file(store.root,a['local_path']).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=e['artifact_sha256'] or len(raw)!=a['bytes']:raise ValueError('BSE frozen batch hash/length mismatch')
            b=json.loads(raw)
            if b.get('scope')==expected_scope and b.get('schema_version')==1 and utc(b['reviewed_at'])<=cutoff:
                frozen += [r for r in b['records'] if r['payload']==p and r['natural_key']==event['natural_key']]
        group=resolved.get(key,{})
        if primary and len(frozen)==1 and visible[key]==frozen[0]['target']['observation'] and group.get('status') in ('selected','consistent_observations'):
            originals={e['source_key'] for e in store.evidence_at(key,cutoff) if e['role']=='original' and e['status']=='verified'}
            if originals & set(group['selected_source_keys']) and Decimal(group['value'])==Decimal(p['value_inr_crore']):
                row.update(status='source_instant_scope_supported',reviewed_source_period_kind='instant',
                    metric=p['metric'],value_inr_crore=p['value_inr_crore'],stored_period_kind=p['stored_period_kind'],
                    stored_period_start=p['stored_period_start'],period_end=p['period_end'],
                    source_context_id=p['source_context_id'],source_url=p['source_url'],
                    claim_observation_key=event['observation_key'],claim_available_observed_at=event['available_observed_at'])
        rows.append(row)
    return {'view':entity.split(':')[-1]+'_exact_source_scope_review','as_of':cutoff,'mode':mode,'rows':rows,
        'supported_scope_count':sum(r['status']=='source_instant_scope_supported' for r in rows),
        'stored_scopes_rewritten':False,'historical_uniformity_certified':False,'original_publication_certified':False}


def run_cli(module):
    symbol=getattr(module,'SYMBOL','BSE')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','validate','import','view'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/dvmg/evidence.sqlite');parser.add_argument('--as-of')
    args=parser.parse_args();module.DIRECTORY.mkdir(exist_ok=True)
    if args.command=='view':
        s=EvidenceStore.readonly(args.database)
        try:print(json.dumps(module.scope_view(s,args.as_of or now()),indent=2))
        finally:s.close()
        return
    if args.command=='prepare':
        if module.BATCH.exists():raise ValueError('Existing scope review preserved')
        module.BATCH.write_text(json.dumps({'schema_version':1,'scope':module.SCOPE,'reviewed_at':now(),**module.reconstruct()},indent=2)+'\n')
        print('Prepared '+getattr(module,'CLAIM_COUNT_LABEL','three')+' exact-source '+symbol+' claims');return
    batch=json.loads(module.BATCH.read_text());module.validate_batch(batch)
    if args.command=='validate':print('Exact '+symbol+' context review reconstructed');return
    directory=args.database.parent/'backups';directory.mkdir(exist_ok=True)
    backup=directory/(args.database.stem+'-before-'+symbol.lower()+'-scope-'+now().replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Backup exists')
    prior=EvidenceStore.readonly(args.database);dest=sqlite3.connect(backup)
    try:prior.db.backup(dest)
    finally:dest.close();prior.close()
    s=EvidenceStore(args.database)
    try:
        result=module.import_batch(s,batch,module.BATCH)
        (ROOT/'data/dvmg/evidence-snapshot.json').write_text(json.dumps(s.snapshot(),indent=2)+'\n')
        result.update(backup=str(backup.relative_to(ROOT)),import_observed_at=s.observed_at)
        report=module.DIRECTORY/'import-validation.json'
        if not (report.exists() and result['before_logical_sha256']==result['logical_sha256']):report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='batch_observation_keys'},indent=2))
    finally:s.close()


def main():run_cli(sys.modules[__name__])


if __name__=='__main__':main()
