"""Prepare/import the fixed nine-issuer source-checked sample, offline only."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

from audit_dvmg_exchange_sample import inline_facts, xml_facts, comparisons
from audit_dvmg_filing_sample import compare_bse, envelope, unique_text, validate_period
from audit_dvmg_membership import verified_bytes
from audit_dvmg_revision import parse_instance
from dvmg_store import ROOT, EvidenceStore, now, utc

BASE=ROOT/'research/dvmg/reports/phase-3'
BATCH=BASE/'reviewed-admission/batch.json'
METRICS={'RevenueFromOperations':'revenue_from_operations','ProfitLossForPeriod':'profit_after_tax_including_nci',
 'ProfitOrLossAttributableToOwnersOfParent':'profit_attributable_to_parent','Assets':'total_assets',
 'Liabilities':'total_liabilities','EquityAttributableToOwnersOfParent':'equity_attributable_to_parent',
 'CashFlowsFromUsedInOperatingActivities':'net_operating_cash_flow'}


def reconstruct():
    """Recompute comparisons from preserved primary bytes; never trust report values alone."""
    report_paths=[BASE/'filing-sample/validation.json',BASE/'filing-verification/validation.json']
    inputs=set(report_paths);sources=[];records=[]
    old,new=[json.loads(p.read_text()) for p in report_paths]
    entries=list(new['rows'])
    bse=next(e for e in old['primary_retrieval']['attempts'] if e['symbol']=='BSE')
    entries.append({'symbol':'BSE','isin':'INE118H01025','basis':'consolidated','source':bse,
        'comparisons':old['primary_checks']['BSE']['comparisons']})
    capture=json.loads((BASE/'filing-sample/capture-manifest.json').read_text())
    captures={a['local_path']:a for a in capture['artifacts']}
    captures.update({a['local_path']:a for a in json.loads((BASE/'filing-verification/capture-manifest.json').read_text())['artifacts']})
    inputs.update([BASE/'filing-sample/capture-manifest.json',BASE/'filing-verification/capture-manifest.json'])
    for entry in entries:
        symbol=entry['symbol'];source=entry['source'];raw=verified_bytes(ROOT,source)
        path=source.get('provider_response',f'research/dvmg/reports/phase-3/filing-sample/{symbol}-financial-response.json')
        if path not in captures:raise ValueError('Provider response missing capture hash')
        response_raw=verified_bytes(ROOT,captures[path]);response,error=envelope(json.loads(response_raw))
        if error:raise ValueError(error)
        period=validate_period(response,entry['isin'],entry['basis'])
        if period['source_document_url']!=source['url']:raise ValueError('Source URL mismatch')
        if symbol=='BSE':
            facts=parse_instance(raw)
            identity=[(f['aspects']['concept'].split('}')[-1],f['value']) for f in facts if f['state']=='text']
            for key,wanted in [('ISIN',entry['isin']),('Symbol',symbol),('NatureOfReportStandaloneConsolidated','Consolidated')]:
                if unique_text(identity,key)!=wanted:raise ValueError('BSE identity/basis mismatch')
            actual=compare_bse(facts,period)
            if actual!=entry['comparisons']:raise ValueError('BSE comparison changed')
            checked=[{**c,'status':'exact_match' if c['matches_exactly'] else 'difference'} for c in actual]
        else:
            if source['local_path'].endswith('.html'):facts=inline_facts(raw)
            else:facts,_=xml_facts(raw)
            entity=None
            from audit_dvmg_filing_sample import InlineIdentity
            if source['local_path'].endswith('.html'):
                parser=InlineIdentity();parser.feed(raw.decode());identity=parser.facts
            else:_,identity=xml_facts(raw)
            for key,wanted in [('ISIN',entry['isin']),('Symbol',symbol),('NatureOfReportStandaloneConsolidated',entry['basis'].title())]:
                if unique_text(identity,key)!=wanted:raise ValueError('Original identity/basis mismatch')
            entity=unique_text(identity,'ScripCode');checked=comparisons(facts,period,entity)
            if checked!=entry['comparisons']:raise ValueError('Primary comparison changed')
        if any(c['status']=='difference' for c in checked):raise ValueError('Unresolved numeric difference')
        sources.append({'symbol':symbol,'primary':source,'provider':captures[path]})
        inputs.update([ROOT/source['local_path'],ROOT/path])
        for c in checked:
            metric=METRICS[c['concept']];available=c['status']=='exact_match'
            definition=('reported_including_excise_duty' if symbol=='UNITDSPR' else 'reported_revenue_scope_unverified') if metric=='revenue_from_operations' else metric
            payload={'symbol':symbol,'filing_isin':entry['isin'],'metric':metric,'metric_definition':definition,
                'statement_basis':entry['basis'],'accounting_regime':None if symbol=='RECLTD' else 'Ind AS',
                'accounting_model':'nbfc' if symbol=='RECLTD' else 'non_financial',
                'period_start':'2025-04-01','period_end':'2026-03-31','period_kind':'annual',
                'reported_unit':'INR','reported_value':c.get('primary_value_inr') if available else None,
                'value_inr_crore':format(Decimal(c['primary_value_inr'])/Decimal(10000000),'f') if available else None,
                'availability':'reported_value_cross_checked' if available else 'unavailable_for_cross_checked_field',
                'missing_detail':None if available else {'primary_present':c['primary_present'],'provider_present':c['provider_present']},
                'source_concept':c['concept'],'source_context_id':c.get('context_id'),
                'source_url':source['url'],'source_sha256':source['sha256'],
                'public_available_at':None,'point_in_time_ready':False,
                'scope_note':'Selected source-checked observation, not a complete statement or certified financial quality.'}
            quality=['uncertified_publication','historical_security_mapping_unverified','selected_fields_only']
            if symbol=='RECLTD':quality+=['nbfc_accounting_model','accounting_regime_unverified']
            if metric=='revenue_from_operations':quality+=['revenue_comparability_unverified']
            if symbol=='UNITDSPR':quality+=entry.get('quality_flags',[])
            if not available:quality+=['cross_checked_field_unavailable']
            records.append({'entity_ref':'pilot:'+symbol,'natural_key':'reviewed-FY2026:'+c['concept'],
                'payload':payload,'quality':sorted(set(quality))})
    return {'sources':sources,'records':records,'inputs':[{'local_path':str(p.relative_to(ROOT)),
        'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(inputs)]}


def validate_batch(batch):
    utc(batch['reviewed_at'])
    if batch['schema_version']!=1 or batch['scope']!='nine-issuer-FY2026-source-checked':raise ValueError('Unsupported review batch')
    for entry in batch['inputs']:verified_bytes(ROOT,entry)
    expected=reconstruct()
    if any(batch[k]!=expected[k] for k in expected):raise ValueError('Review batch differs from source reconstruction')


def import_batch(store,batch,batch_path):
    validate_batch(batch)
    if json.loads(batch_path.read_text())!=batch:raise ValueError('Review file differs from admitted batch')
    before=store.snapshot()['logical_sha256'];keys=[]
    with store.db:
        _,review=store.report(str(batch_path.relative_to(store.root)))
        links={}
        for source in batch['sources']:
            p=source['primary'];v=source['provider']
            original=store.source('reviewed-primary:'+p['sha256'],p,artifact_sha=store.artifact(p['local_path'],expected_sha=p['sha256'],expected_bytes=p['bytes']))
            vendor=store.source('reviewed-provider:'+v['sha256'],v,artifact_sha=store.artifact(v['local_path'],expected_sha=v['sha256'],expected_bytes=v['bytes'],freeze=True))
            links[source['symbol']]=[(original,'original'),(vendor,'supporting'),(review,'curation')]
        for record in batch['records']:
            f=record['payload']
            keys.append(store.observe('financial',record['entity_ref'],record['natural_key'],f,
                links=links[f['symbol']],quality=record['quality'],reviewed_at=batch['reviewed_at'],
                period_start=f['period_start'],period_end=f['period_end']))
    return {'before_logical_sha256':before,**store.verify(),'batch_observation_keys':keys}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','validate','import'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/dvmg/evidence.sqlite');args=parser.parse_args()
    if args.command=='prepare':
        if BATCH.exists():raise ValueError('Existing review batch preserved; use validate')
        batch={'schema_version':1,'scope':'nine-issuer-FY2026-source-checked','reviewed_at':now(),**reconstruct()}
        BATCH.parent.mkdir(parents=True,exist_ok=True);BATCH.write_text(json.dumps(batch,indent=2)+'\n')
        print(json.dumps({'records':len(batch['records']),'reviewed_at':batch['reviewed_at']}));return
    batch=json.loads(BATCH.read_text());validate_batch(batch)
    if args.command=='validate':print('Review batch and original-source reconstruction match');return
    # Preserve a consistent pre-admission database before opening the writable store.
    clock=now();directory=args.database.parent/'backups';directory.mkdir(exist_ok=True)
    backup=directory/(args.database.stem+'-before-reviewed-'+clock.replace(':','').replace('.','')+'.sqlite')
    if backup.exists():raise ValueError('Existing backup preserved')
    original=EvidenceStore.readonly(args.database);destination=sqlite3.connect(backup)
    try:original.db.backup(destination)
    finally:destination.close();original.close()
    store=EvidenceStore(args.database)
    try:
        result=import_batch(store,batch,BATCH)
        (store.root/'data/dvmg/evidence-snapshot.json').write_text(json.dumps(store.snapshot(),indent=2)+'\n')
        result.update(backup=str(backup.relative_to(ROOT)),import_observed_at=store.observed_at)
        report=BATCH.parent/'import-validation.json'
        # Preserve the first admission clock/backup on an idempotent replay.
        if not (report.exists() and result['before_logical_sha256']==result['logical_sha256']):
            report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='batch_observation_keys'},indent=2))
    finally:store.close()


if __name__=='__main__':main()
