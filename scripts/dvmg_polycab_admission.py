"""Reviewed Polycab window: 14 facts, three scope claims, seven old-row supports."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from audit_dvmg_membership import verified_bytes
import audit_dvmg_polycab_window as audit
from dvmg_store import ROOT,EvidenceStore,now,utc
from import_dvmg_reviewed import METRICS
from import_dvmg_tcs_window import descriptor,import_batch as admit_window
from dvmg_tcs_reconciliation import reconciliation_view,frozen_batch

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/polycab-admission'
BATCH=DIRECTORY/'batch.json'
SCOPE='POLYCAB-consolidated-FY2024-FY2026-reviewed-window'


def plan(result,legacy):
    old={json.loads(r['observation']['payload_json'])['source_concept']:r for r in legacy['rows']}
    if len(old)!=7 or set(old)!=set(METRICS):raise ValueError('Unexpected existing field set')
    records=[];matches=[];claims=[]
    overlap={r['source_concept']:r for r in result['fy2026_overlap_review']}
    for row in result['rows']:
        for c in row['comparisons']:
            if c['status']!='exact_match':raise ValueError('Missing or unresolved source value')
            concept=c['concept'];metric=METRICS[concept];instant=concept in audit.INSTANTS
            value=format(Decimal(c['primary_value_inr'])/Decimal(10000000),'f')
            if row['period_end']=='2026-03-31':
                previous=old[concept];prior=previous['observation'];p=json.loads(prior['payload_json'])
                if (prior['entity_ref']!='pilot:POLYCAB' or p!=overlap[concept]['existing_reviewed_record']['payload'] or
                    Decimal(p['value_inr_crore'])!=Decimal(value) or p['source_sha256']!=row['source']['sha256'] or
                    not previous['original_sources']):raise ValueError('Existing identity/value/scope/source mismatch')
                matches.append({'concept':concept,'period_end':row['period_end'],'value_inr_crore':value,'legacy':previous})
                if overlap[concept]['scope_review_required']:
                    payload={'record_type':'financial_scope_claim','symbol':'POLYCAB','observation_key':prior['observation_key'],
                        'source_concept':concept,'metric':metric,'metric_definition':p['metric_definition'],
                        'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
                        'period_end':p['period_end'],'stored_period_kind':p['period_kind'],
                        'stored_period_start':p['period_start'],'reviewed_source_period_kind':'instant',
                        'reviewed_source_period_start':None,'source_context_id':c['context_id'],
                        'source_sha256':row['source']['sha256'],'value_inr_crore':value,
                        'public_available_at':None,'point_in_time_ready':False,'original_record_rewrite_allowed':False,
                        'historical_uniformity_certified':False,'historical_backtest_allowed':False}
                    claims.append({'entity_ref':'pilot:POLYCAB','natural_key':'scope-review:'+prior['observation_key'],
                        'payload':payload,'quality':['stored_scope_unchanged','source_instant_scope_supported',
                            'uncertified_publication','historical_comparability_unverified']})
                continue
            definition='reported_revenue_scope_unverified' if metric=='revenue_from_operations' else metric
            payload={'symbol':'POLYCAB','filing_isin':'INE455K01017','metric':metric,'metric_definition':definition,
                'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
                'period_start':None if instant else row['period_start'],'period_end':row['period_end'],
                'period_kind':'instant' if instant else 'annual','reported_unit':'INR','reported_value':c['primary_value_inr'],
                'value_inr_crore':value,'availability':'reported_value_cross_checked','source_concept':concept,
                'source_context_id':c['context_id'],'source_url':row['source']['url'],'source_sha256':row['source']['sha256'],
                'filed_at_vendor_claim':row['filed_at_vendor_claim'],'public_available_at':None,'point_in_time_ready':False,
                'scope_note':'Selected source-checked field, not a complete statement or certified original vintage.'}
            quality=['selected_fields_only','uncertified_publication','historical_security_mapping_unverified',
                     'comparative_history_unverified']
            if metric=='revenue_from_operations':quality+=['revenue_comparability_unverified']
            records.append({'entity_ref':'pilot:POLYCAB','natural_key':'reviewed-window:'+row['period_end']+':'+concept,
                            'payload':payload,'quality':sorted(quality)})
    if (len(records),len(matches),len(claims))!=(14,7,3):raise ValueError('Unexpected Polycab admission unit')
    return records,matches,claims


def reconstruct():
    result=audit.reconstruct();legacy_path=DIRECTORY/'legacy-review.json'
    legacy=json.loads(legacy_path.read_text());utc(legacy['reviewed_at'])
    records,matches,claims=plan(result,legacy)
    manifest=json.loads((audit.DIRECTORY/'retrieval.json').read_text())
    return {'inputs':[descriptor(legacy_path),*result['inputs'],manifest['provider'],*[r['source'] for r in result['rows']]],
        'sources':[r['source'] for r in result['rows']],
        'provider':{**manifest['provider'],'retrieved_at':manifest['captured_at']},
        'records':records,'reconciliations':matches,'scope_claims':claims,
        'review_event':{'record_type':'financial_window_reconciliation','symbol':'POLYCAB',
            'statement_basis':'consolidated','financial_period_ends':['2024-03-31','2025-03-31','2026-03-31'],
            'new_financial_observations':14,'existing_observations_supported':7,'new_scope_claims':3,
            'existing_observation_keys':[r['legacy']['observation']['observation_key'] for r in matches],
            'comparative_presentations':result['comparative_presentations'],'provider_history_limits':result['provider_history_limits'],
            'public_available_at':None,'point_in_time_ready':False,'complete_statement_verified':False,
            'global_alias_merge_allowed':False,'historical_backtest_allowed':False}}


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported Polycab batch')
    utc(batch['reviewed_at'])
    for item in batch['inputs']:verified_bytes(ROOT,item)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('Polycab reconstruction mismatch')


def import_batch(store,batch,path):
    return admit_window(store,batch,path,validator=validate_batch,source_prefix='polycab-window',entity='pilot:POLYCAB')


def window_view(store,as_of,*,mode='observed'):
    cutoff=utc(as_of)
    view=reconciliation_view(store,cutoff,mode=mode,entity='pilot:POLYCAB',batch_scope=SCOPE)
    if not view['rows']:return view
    event=next(r for r in store.query(cutoff,kind='event',entity='pilot:POLYCAB',mode=mode)
               if r['observation_key']==view['review_observation_key'])
    batch,curation=frozen_batch(store,event,cutoff,expected_scope=SCOPE)
    visible={}
    for row in store.query(cutoff,kind='event',entity='pilot:POLYCAB',mode=mode):
        p=json.loads(row['payload_json'])
        if p.get('record_type')=='financial_scope_claim':visible.setdefault(p['observation_key'],[]).append((row,p))
    expected={r['payload']['observation_key']:r for r in batch['scope_claims']}
    for row in view['rows']:
        row.update(scope_review_status='not_required_for_this_reviewed_cell',reviewed_source_period_kind=None,
                   reviewed_source_period_start=None,scope_claim_observation_key=None)
        key=row['observation_key']
        if key not in expected:continue
        matches=visible.get(key,[]);row['scope_review_status']='scope_claim_unavailable'
        if len(matches)>1:row['scope_review_status']='scope_claim_conflict';continue
        if not matches or row['status']!='reviewed_observation':continue
        claim,p=matches[0]
        if (p!=expected[key]['payload'] or p['stored_period_kind']!=row['period_kind'] or
            p['stored_period_start']!=row['period_start'] or p['period_end']!=row['period_end'] or
            p['source_concept']!=row['source_concept'] or Decimal(p['value_inr_crore'])!=Decimal(row['value_inr_crore'])):
            row['scope_review_status']='scope_claim_conflict';continue
        evidence=store.evidence_at(claim['observation_key'],cutoff)
        if not (any(e['role']=='original' and e['status']=='verified' and e['artifact_sha256']==p['source_sha256'] for e in evidence)
            and any(e['role']=='curation' and e['status']=='verified' and e['source_key']==curation for e in evidence)):continue
        row.update(scope_review_status='source_instant_scope_supported',reviewed_source_period_kind='instant',
            reviewed_source_period_start=None,scope_claim_observation_key=claim['observation_key'],
            scope_claim_available_observed_at=claim['available_observed_at'])
    view['scope_claim_summary']={'supported_instant_scopes':sum(r['scope_review_status']=='source_instant_scope_supported' for r in view['rows']),
                                'stored_scopes_rewritten':False,'historical_uniformity_certified':False}
    return view


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','validate','import','view'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/dvmg/evidence.sqlite')
    parser.add_argument('--as-of');args=parser.parse_args();DIRECTORY.mkdir(exist_ok=True)
    if args.command=='view':
        s=EvidenceStore.readonly(args.database)
        try:print(json.dumps(window_view(s,args.as_of or now()),indent=2))
        finally:s.close()
        return
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing Polycab batch preserved')
        BATCH.write_text(json.dumps({'schema_version':1,'scope':SCOPE,'reviewed_at':now(),**reconstruct()},indent=2)+'\n')
        print('Prepared 14 financial records, three scope claims and one review event');return
    batch=json.loads(BATCH.read_text());validate_batch(batch)
    if args.command=='validate':print('Polycab sources and plan reconstructed');return
    directory=args.database.parent/'backups';directory.mkdir(exist_ok=True)
    backup=directory/(args.database.stem+'-before-polycab-'+now().replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Backup exists')
    prior=EvidenceStore.readonly(args.database);dest=sqlite3.connect(backup)
    try:prior.db.backup(dest)
    finally:dest.close();prior.close()
    s=EvidenceStore(args.database)
    try:
        result=import_batch(s,batch,BATCH)
        (ROOT/'data/dvmg/evidence-snapshot.json').write_text(json.dumps(s.snapshot(),indent=2)+'\n')
        result.update(backup=str(backup.relative_to(ROOT)),import_observed_at=s.observed_at)
        report=DIRECTORY/'import-validation.json'
        if not (report.exists() and result['before_logical_sha256']==result['logical_sha256']):
            report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if not k.endswith('observation_keys')},indent=2))
    finally:s.close()


if __name__=='__main__':main()
