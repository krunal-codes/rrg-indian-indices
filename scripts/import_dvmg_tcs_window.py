"""Offline TCS admission: 16 new facts, five timed support links, one review event."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

from audit_dvmg_membership import verified_bytes
import audit_dvmg_tcs_window as audit
from dvmg_store import ROOT, EvidenceStore, canonical, now, utc
from import_dvmg_reviewed import METRICS

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/tcs-admission'
BATCH=DIRECTORY/'batch.json'
SCOPE='TCS-consolidated-FY2024-FY2026-reviewed-window'
OVERLAPS={'RevenueFromOperations':'revenue_from_operations',
    'ProfitLossForPeriod':'profit_after_tax',
    'ProfitOrLossAttributableToOwnersOfParent':'profit_attributable_to_parent',
    'CashFlowsFromUsedInOperatingActivities':'cash_flow_from_operations','Assets':'total_assets'}
INSTANTS={'Assets','Liabilities','EquityAttributableToOwnersOfParent'}


def descriptor(path):
    raw=path.read_bytes()
    return {'local_path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}


def plan(result,legacy):
    """Reconcile only the five explicitly reviewed aliases; no global metric merge."""
    old={json.loads(r['observation']['payload_json'])['metric']:r for r in legacy['rows']}
    if len(old)!=5 or set(old)!=set(OVERLAPS.values()):raise ValueError('Unexpected legacy fields')
    records=[];matches=[]
    for row in result['rows']:
        for c in row['comparisons']:
            if c['status']!='exact_match':raise ValueError('Unresolved or missing source value')
            concept=c['concept'];metric=METRICS[concept];instant=concept in INSTANTS
            value=format(Decimal(c['primary_value_inr'])/Decimal(10000000),'f')
            if row['period_end']=='2026-03-31' and concept in OVERLAPS:
                entry=old[OVERLAPS[concept]];prior=entry['observation'];p=json.loads(prior['payload_json'])
                expected=(OVERLAPS[concept],'instant' if instant else 'annual',
                          None if instant else row['period_start'],row['period_end'])
                if (p.get('metric'),p.get('period_kind'),p.get('period_start'),p.get('period_end'))!=expected:
                    raise ValueError('Legacy metric/period scope mismatch')
                if (prior['entity_ref']!='pilot:TCS' or p.get('symbol')!='TCS' or
                    p.get('statement_basis')!='consolidated' or p.get('accounting_model')!='non_financial' or
                    p.get('accounting_regime')!='Ind AS' or Decimal(p['value_inr_crore'])!=Decimal(value)):
                    raise ValueError('Legacy identity/basis/value mismatch')
                if not entry['original_sources']:raise ValueError('Missing legacy original evidence')
                matches.append({'concept':concept,'period_end':row['period_end'],
                    'value_inr_crore':value,'legacy':entry,
                    'interpretation':'Exact value on explicitly reviewed local scope; no global alias or publication certification'})
                continue
            definition='reported_revenue_scope_unverified' if metric=='revenue_from_operations' else metric
            f={'symbol':'TCS','filing_isin':'INE467B01029','metric':metric,'metric_definition':definition,
                'statement_basis':'consolidated','accounting_regime':'Ind AS','accounting_model':'non_financial',
                'period_start':None if instant else row['period_start'],'period_end':row['period_end'],
                'period_kind':'instant' if instant else 'annual','reported_unit':'INR',
                'reported_value':c['primary_value_inr'],'value_inr_crore':value,
                'availability':'reported_value_cross_checked','source_concept':concept,
                'source_context_id':c['context_id'],'source_url':row['source']['url'],
                'source_sha256':row['source']['sha256'],'filed_at_vendor_claim':row['filed_at_vendor_claim'],
                'public_available_at':None,'point_in_time_ready':False,
                'scope_note':'Selected reported observation; incomplete statement and uncertified publication/version history.'}
            quality=['uncertified_publication','historical_security_mapping_unverified','selected_fields_only',
                     'comparative_history_unverified']
            if metric=='revenue_from_operations':quality+=['revenue_comparability_unverified']
            records.append({'entity_ref':'pilot:TCS','natural_key':'reviewed-window:'+row['period_end']+':'+concept,
                            'payload':f,'quality':sorted(quality)})
    if len(records)!=16 or len(matches)!=5:raise ValueError('Unexpected admission size')
    return records,matches


def reconstruct():
    manifest_path=audit.DIRECTORY/'network-recovery.json'
    legacy_path=DIRECTORY/'legacy-review.json'
    manifest=json.loads(manifest_path.read_text());legacy=json.loads(legacy_path.read_text())
    utc(legacy['reviewed_at']);result=audit.reconstruct(manifest)
    records,matches=plan(result,legacy)
    return {'inputs':[descriptor(manifest_path),descriptor(legacy_path),manifest['provider'],
                     *[r['source'] for r in result['rows']]],
        'sources':[r['source'] for r in result['rows']],
        'provider':{**manifest['provider'],'retrieved_at':manifest['captured_at']},
        'records':records,'reconciliations':matches,
        'review_event':{'record_type':'financial_window_reconciliation','symbol':'TCS',
            'statement_basis':'consolidated','financial_period_ends':audit.ENDS,
            'new_financial_observations':16,'existing_observations_supported':5,
            'existing_observation_keys':[r['legacy']['observation']['observation_key'] for r in matches],
            'reviewed_aliases':OVERLAPS,'global_alias_merge_allowed':False,
            'comparative_presentations':result['comparative_presentations'],
            'provider_history_limits':result['provider_history_limits'],
            'complete_statement_verified':False,'public_available_at':None,'point_in_time_ready':False,
            'historical_backtest_allowed':False,'note':'No duplicate FY2026 financial facts; late support remains cutoff-aware.'}}


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported batch')
    utc(batch['reviewed_at'])
    for entry in batch['inputs']:verified_bytes(ROOT,entry)
    expected=reconstruct()
    if any(batch.get(k)!=value for k,value in expected.items()):raise ValueError('Source reconstruction mismatch')


def import_batch(store,batch,path,*,validator=None,source_prefix='tcs-window',entity='pilot:TCS'):
    (validator or validate_batch)(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Batch file mismatch')
    # Existing fact clocks cannot move. Refuse a future-dated review rather than
    # exposing its supporting links before that review has occurred.
    if utc(batch['reviewed_at'])>utc(store.observed_at):raise ValueError('Review clock is later than admission')
    before=store.snapshot()['logical_sha256'];keys=[];supported=[]
    with store.db:
        _,review=store.report(str(path.relative_to(store.root)))
        originals={}
        for entry in batch['sources']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'])
            originals[entry['period_end']]=store.source(source_prefix+'-primary:'+entry['sha256'],entry,artifact_sha=sha)
        vendor=batch['provider']
        sha=store.artifact(vendor['local_path'],expected_sha=vendor['sha256'],expected_bytes=vendor['bytes'],freeze=True)
        vendor_key=store.source(source_prefix+'-provider:'+vendor['sha256'],vendor,artifact_sha=sha)
        for match in batch['reconciliations']:
            legacy=match['legacy'];row=legacy['observation'];key=row['observation_key']
            actual=store.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone()
            if actual is None or dict(actual)!=row:raise ValueError('Legacy observation changed or missing')
            original_keys=[r['source_key'] for r in store.db.execute(
                "SELECT source_key FROM evidence_links WHERE observation_key=? AND role='original' ORDER BY source_key",(key,))]
            if sorted(original_keys)!=sorted(legacy['original_sources']):raise ValueError('Legacy provenance changed')
            # Re-observe the exact old payload/provenance. INSERT OR IGNORE preserves
            # its first clock; new links carry their own later knowledge clocks.
            actual_key=store.observe('financial',row['entity_ref'],row['natural_key'],json.loads(row['payload_json']),
                links=[*( (k,'original') for k in original_keys),
                       (originals[match['period_end']],'supporting'),(review,'curation')],
                quality=json.loads(row['quality_json']),security=row['security_key'],
                period_start=row['period_start'],period_end=row['period_end'],reviewed_at=batch['reviewed_at'])
            if actual_key!=key:raise ValueError('Legacy reconciliation duplicated a financial observation')
            supported.append(key)
        for record in batch['records']:
            p=record['payload'];keys.append(store.observe('financial',record['entity_ref'],record['natural_key'],p,
                links=[(originals[p['period_end']],'original'),(vendor_key,'supporting'),(review,'curation')],
                quality=record['quality'],period_start=p['period_start'],period_end=p['period_end'],reviewed_at=batch['reviewed_at']))
        for record in batch.get('scope_claims',[]):
            p=record['payload']
            keys.append(store.observe('event',record['entity_ref'],record['natural_key'],p,
                links=[(originals[p['period_end']],'original'),(review,'curation')],quality=record['quality'],
                period_end=p['period_end'],reviewed_at=batch['reviewed_at']))
        keys.append(store.observe('event',entity,'reviewed-window-reconciliation',batch['review_event'],
            links=[*( (k,'supporting') for k in originals.values()),(review,'curation')],
            quality=['uncertified_publication','comparative_history_unverified','no_global_alias_merge'],reviewed_at=batch['reviewed_at']))
    return {'before_logical_sha256':before,**store.verify(),'batch_observation_keys':keys,
            'supported_legacy_observation_keys':supported}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','validate','import'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/dvmg/evidence.sqlite');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing review batch preserved')
        batch={'schema_version':1,'scope':SCOPE,'reviewed_at':now(),**reconstruct()}
        BATCH.write_text(json.dumps(batch,indent=2)+'\n');print('Prepared 16 new facts, five support links and one event');return
    batch=json.loads(BATCH.read_text());validate_batch(batch)
    if args.command=='validate':print('Batch reconstructed from original sources');return
    directory=args.database.parent/'backups';directory.mkdir(exist_ok=True)
    backup=directory/(args.database.stem+'-before-tcs-'+now().replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Backup exists')
    prior=EvidenceStore.readonly(args.database);destination=sqlite3.connect(backup)
    try:prior.db.backup(destination)
    finally:destination.close();prior.close()
    store=EvidenceStore(args.database)
    try:
        result=import_batch(store,batch,BATCH)
        (ROOT/'data/dvmg/evidence-snapshot.json').write_text(json.dumps(store.snapshot(),indent=2)+'\n')
        result.update(backup=str(backup.relative_to(ROOT)),import_observed_at=store.observed_at)
        report=DIRECTORY/'import-validation.json'
        if not (report.exists() and result['before_logical_sha256']==result['logical_sha256']):
            report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if not k.endswith('observation_keys')},indent=2))
    finally:store.close()


if __name__=='__main__':main()
