"""Exact-source definition claims, separate from stored financial facts and aliases."""
from decimal import Decimal
import json

from audit_dvmg_membership import verified_bytes
from dvmg_store import utc
from query_dvmg_evidence import financial_view,eligible_versions

SUPPORTED_SCOPES={'APARINDS-FY2026-six-annual-definition-claims':'pilot:APARINDS',
    'APARINDS-FY2027-five-quarterly-definition-claims':'pilot:APARINDS',
    'BAJFINANCE-FY2026-sixteen-definition-claims':'pilot:BAJFINANCE'}
SCOPE_FIELDS=('statement_basis','period_kind','period_start','period_end','accounting_model','accounting_regime')


def same_value(left,right):
    return left is None and right is None if left is None or right is None else Decimal(left)==Decimal(right)


def valid_claim(payload,financial):
    scope=payload.get('reviewed_scope',{})
    return (payload.get('record_type')=='financial_definition_claim'
        and isinstance(payload.get('reviewed_definition'),str) and bool(payload['reviewed_definition'].strip())
        and isinstance(payload.get('source_label'),str) and bool(payload['source_label'].strip())
        and payload.get('stored_definition')==financial.get('metric_definition')
        and payload.get('stored_scope')=={k:financial.get(k) for k in SCOPE_FIELDS}
        and set(scope)==set(SCOPE_FIELDS)
        and all(bool(v) or (k=='period_start' and v is None) for k,v in scope.items())
        and not any(financial.get(k) is not None and financial[k]!=v for k,v in scope.items())
        and payload.get('global_alias_merge_allowed') is False
        and payload.get('uniform_feature_inputs_certified') is False
        and payload.get('metric')==financial.get('metric')
        and payload.get('source_sha256')==financial.get('source_sha256')
        and same_value(payload.get('value_inr_crore'),financial.get('value_inr_crore')))


def import_claims(store,batch,path,validator):
    validator(batch)
    if json.loads(path.read_text())!=batch:raise ValueError('Definition batch file mismatch')
    if utc(batch['reviewed_at'])>utc(store.observed_at):raise ValueError('Future definition review clock')
    before=store.snapshot()['logical_sha256'];keys=[]
    with store.db:
        _,curation=store.report(str(path.relative_to(store.root)));inputs=[]
        primary_shas={s['sha256'] for s in batch['sources']}
        for entry in batch['inputs']:
            sha=store.artifact(entry['local_path'],expected_sha=entry['sha256'],expected_bytes=entry['bytes'],freeze=True)
            source=store.source('definition-input:'+sha,entry,artifact_sha=sha)
            inputs.append((source,'original' if sha in primary_shas else 'supporting'))
        for record in batch['records']:
            p=record['payload'];old=record['target']['observation'];key=p['observation_key']
            actual=store.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone()
            if actual is None or dict(actual)!=old or old['kind']!='financial' or old['entity_ref']!=record['entity_ref']:
                raise ValueError('Definition target changed or wrong issuer/kind')
            originals=sorted(r['source_key'] for r in store.db.execute("SELECT source_key FROM evidence_links WHERE observation_key=? AND role='original'",(key,)))
            if originals!=sorted(record['target']['original_sources']):raise ValueError('Definition target provenance changed')
            f=json.loads(old['payload_json'])
            if (batch.get('scope') not in SUPPORTED_SCOPES or SUPPORTED_SCOPES[batch['scope']]!=record['entity_ref']
                or not valid_claim(p,f)):
                raise ValueError('Definition target scope/issuer mismatch')
            if f['metric']!=p['metric'] or f.get('source_sha256')!=p['source_sha256'] or p['source_sha256'] not in primary_shas or not same_value(f['value_inr_crore'],p['value_inr_crore']):
                raise ValueError('Definition target metric/value/source mismatch')
            keys.append(store.observe('event',record['entity_ref'],record['natural_key'],p,
                links=[*inputs,(curation,'curation')],quality=record['quality'],reviewed_at=batch['reviewed_at'],
                period_start=p['reviewed_scope']['period_start'],period_end=p['reviewed_scope']['period_end']))
    return {'before_logical_sha256':before,**store.verify(),'batch_observation_keys':keys}


def definition_view(store,as_of,*,entity=None,mode='observed'):
    cutoff=utc(as_of);visible={r['observation_key']:r for r in store.query(cutoff,kind='financial',entity=entity,mode=mode)}
    groups=financial_view(store,cutoff,entity=entity,mode=mode)['groups']
    resolved={key:g for g in groups for key in g['candidate_observation_keys']};by_target={}
    for event in store.query(cutoff,kind='event',entity=entity,mode=mode):
        p=json.loads(event['payload_json'])
        if event['entity_ref'] in set(SUPPORTED_SCOPES.values()) and p.get('record_type')=='financial_definition_claim':by_target.setdefault(p['observation_key'],[]).append((event,p))
    edges,_=eligible_versions(store,cutoff) if mode=='observed' else ([],[])
    superseded={e['before_source_key'] for e in edges}
    rows=[];checked={}
    for key,matches in sorted(by_target.items()):
        row={'observation_key':key,'status':'claim_conflict' if len(matches)!=1 else 'evidence_unavailable','reviewed_definition':None}
        if len(matches)!=1 or key not in visible:rows.append(row);continue
        event,p=matches[0];evidence=[e for e in store.evidence_at(event['observation_key'],cutoff) if e['status']=='verified'];frozen=[]
        for e in evidence:
            if e['role']!='curation':continue
            artifact=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(e['artifact_sha256'],)).fetchone()
            if artifact is None:continue
            raw=verified_bytes(store.root,{'local_path':artifact['local_path'],'sha256':artifact['sha256'],'bytes':artifact['bytes']})
            batch=json.loads(raw)
            if SUPPORTED_SCOPES.get(batch.get('scope'))==event['entity_ref'] and batch.get('schema_version')==1 and utc(batch['reviewed_at'])<=cutoff:
                frozen.extend((r,batch) for r in batch['records'] if r['payload']==p and r['natural_key']==event['natural_key'] and r['entity_ref']==event['entity_ref'])
        group=resolved.get(key,{})
        if len(frozen)!=1 or group.get('status') not in ('selected','consistent_observations'):rows.append(row);continue
        record,batch=frozen[0];f=json.loads(visible[key]['payload_json'])
        if (visible[key]!=record['target']['observation'] or not valid_claim(p,f) or
            not same_value(group['value'],p['value_inr_crore'])):rows.append(row);continue
        source_hashes={e['artifact_sha256'] for e in evidence if e['role']=='original'}
        if p['source_sha256'] not in source_hashes:rows.append(row);continue
        available={e['artifact_sha256'] for e in evidence if e['role'] in ('original','supporting')}
        if not all(entry['sha256'] in available for entry in batch['inputs']):rows.append(row);continue
        for entry in batch['inputs']:
            sha=entry['sha256']
            if sha in checked:continue
            artifact=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(sha,)).fetchone()
            if artifact is None:raise ValueError('Missing definition input artifact')
            verified_bytes(store.root,{'local_path':artifact['local_path'],'sha256':sha,'bytes':entry['bytes']});checked[sha]=True
        original_keys={e['source_key'] for e in store.evidence_at(key,cutoff) if e['role']=='original' and e['status']=='verified'}
        if original_keys!=set(record['target']['original_sources']) or not (original_keys & set(group['selected_source_keys'])) or original_keys & superseded:rows.append(row);continue
        row.update(status='current_period_definition_supported',entity_ref=visible[key]['entity_ref'],metric=p['metric'],
            value_inr_crore=p['value_inr_crore'],stored_definition=f.get('metric_definition'),reviewed_definition=p['reviewed_definition'],source_label=p['source_label'],
            stored_scope=p['stored_scope'],reviewed_scope=p['reviewed_scope'],
            source_url=p['source_url'],pdf_page_1_based=p['pdf_page_1_based'],
            definition_source_url=p.get('definition_source_url',p['source_url']),financial_status=group['status'],
            claim_available_observed_at=event['available_observed_at'],claim_observation_key=event['observation_key'])
        rows.append(row)
    return {'view':'separate_financial_definition','entity_ref':entity,'as_of':cutoff,'mode':mode,'rows':rows,
        'supported_definition_count':sum(r['status']=='current_period_definition_supported' for r in rows),
        'stored_definitions_rewritten':False,'historical_uniformity_certified':False,'original_publication_certified':False}
