"""Read-only, cutoff-aware display of the explicitly reviewed TCS window.

The admission event and its frozen batch gate the view. This never renames a
stored metric or authorizes feature computation, original vintages or backtests.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from dvmg_store import ROOT,EvidenceStore,relative_file,utc,now
from import_dvmg_reviewed import METRICS
from query_dvmg_evidence import financial_view,amount
from dvmg_tcs_definition_claims import overlay


def frozen_batch(store,event,cutoff,*,expected_scope='TCS-consolidated-FY2024-FY2026-reviewed-window'):
    candidates=[]
    for source in store.evidence_at(event['observation_key'],cutoff):
        if source['role']!='curation' or source['status']!='verified':continue
        artifact=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(source['artifact_sha256'],)).fetchone()
        if artifact is None:raise ValueError('Missing reconciliation curation artifact')
        raw=relative_file(store.root,artifact['local_path']).read_bytes()
        if len(raw)!=artifact['bytes'] or hashlib.sha256(raw).hexdigest()!=source['artifact_sha256']:
            raise ValueError('Reconciliation curation hash/length mismatch')
        batch=json.loads(raw)
        if batch.get('scope')==expected_scope:
            candidates.append((batch,source['source_key']))
    if len(candidates)!=1:raise ValueError('Missing or ambiguous reconciliation curation')
    batch,source_key=candidates[0]
    if batch.get('schema_version')!=1 or utc(batch['reviewed_at'])>cutoff:
        raise ValueError('Unsupported or future reconciliation review')
    if batch.get('review_event')!=json.loads(event['payload_json']):
        raise ValueError('Review event differs from its frozen batch')
    return batch,source_key


def reconciliation_view(store,as_of,*,mode='observed',entity='pilot:TCS',
                        batch_scope='TCS-consolidated-FY2024-FY2026-reviewed-window'):
    if mode not in ('observed','original-vintage'):raise ValueError('Unsupported evidence mode')
    cutoff=utc(as_of)
    output={'view':entity.split(':')[-1]+'_reviewed_financial_window','as_of':cutoff,'mode':mode,'rows':[],
        'status':'review_not_observed','review_observation_key':None,
        'summary':{'displayed_cells':0,'available_cells':0},
        'global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,
        'original_publication_certified':False,'historical_backtest_allowed':False,
        'limitation':'A scoped evidence display; stored metrics/definitions and missing publication/comparatives remain explicit.'}
    events=[r for r in store.query(cutoff,kind='event',entity=entity,mode=mode)
            if json.loads(r['payload_json']).get('record_type')=='financial_window_reconciliation']
    if not events:return output
    if len(events)!=1:
        output['status']='review_conflict';return output
    event=events[0];batch,curation=frozen_batch(store,event,cutoff,expected_scope=batch_scope)
    visible=store.query(cutoff,kind='financial',entity=entity,mode=mode)
    by_key={r['observation_key']:r for r in visible}
    groups=financial_view(store,cutoff,entity=entity,mode=mode)['groups']
    resolution={key:g for g in groups for key in g['candidate_observation_keys']}
    specs=[]
    for record in batch['records']:
        p=record['payload']
        matches=[r for r in visible if r['natural_key']==record['natural_key'] and json.loads(r['payload_json'])==p]
        specs.append((p['source_concept'],p['period_end'],p,matches,False))
    for match in batch['reconciliations']:
        prior=match['legacy']['observation'];p=json.loads(prior['payload_json'])
        row=by_key.get(prior['observation_key'])
        matches=[row] if row is not None and row==prior else []
        specs.append((match['concept'],match['period_end'],p,matches,True))
    identities=[(concept,end) for concept,end,*_ in specs]
    if (len(identities)!=21 or len(set(identities))!=21 or
        set(identities)!={(concept,end) for concept in METRICS for end in ('2024-03-31','2025-03-31','2026-03-31')}):
        raise ValueError('Unexpected or duplicate reviewed window cells')
    for concept,end,p,matches,legacy in sorted(specs,key=lambda spec:(spec[1],METRICS[spec[0]])):
        result={'metric':METRICS[concept],'source_concept':concept,'period_end':end,
            'period_start':p['period_start'],'period_kind':p['period_kind'],
            'statement_basis':p['statement_basis'],'accounting_model':p['accounting_model'],
            'accounting_regime':p['accounting_regime'],'stored_metric':p['metric'],
            'stored_metric_definition':p.get('metric_definition'),
            'legacy_observation':legacy,'reviewed_local_alias':p['metric']!=METRICS[concept],
            'definition_status':'recorded' if p.get('metric_definition') else 'legacy_definition_unrecorded',
            'status':'observation_unavailable','value_inr_crore':None,'observation_key':None,'evidence':[]}
        if len(matches)>1:result['status']='ambiguous_observation'
        elif len(matches)==1:
            row=matches[0];key=row['observation_key'];evidence=store.evidence_at(key,cutoff)
            source=next(s for s in batch['sources'] if s['period_end']==end)
            role='supporting' if legacy else 'original'
            checked=[s for s in evidence if s['role']==role and s['status']=='verified'
                     and s['artifact_sha256']==source['sha256'] and s['source_url']==source['url']]
            curated=any(s['role']=='curation' and s['source_key']==curation and s['status']=='verified' for s in evidence)
            result['observation_key']=key
            if not checked or not curated:result['status']='review_evidence_unavailable'
            elif resolution.get(key,{}).get('status') not in ('selected','consistent_observations'):
                result['status']='financial_scope_conflict'
            elif (resolution[key]['value']!=amount(p['value_inr_crore']) or
                  not {s['source_key'] for s in evidence if s['role']=='original'} & set(resolution[key]['selected_source_keys'])):
                result['status']='financial_scope_superseded'
            else:
                result.update(status='reviewed_observation',value_inr_crore=amount(p['value_inr_crore']),
                    available_observed_at=row['available_observed_at'],
                    evidence=[{k:s[k] for k in ('source_key','source_url','artifact_sha256','role',
                                               'retrieved_at','first_observed_at','link_observed_at')} for s in checked])
        output['rows'].append(result)
    if entity=='pilot:TCS':overlay(store,cutoff,output['rows'],mode=mode)
    output['definition_claim_summary']={
        'supported_current_period_cells':sum(r.get('definition_review_status')=='current_period_scope_supported' for r in output['rows']),
        'stored_legacy_definitions_changed':False,'historical_uniformity_certified':False}
    review=json.loads(event['payload_json'])
    output.update(status='reviewed_window_visible',review_observation_key=event['observation_key'],
        review_available_observed_at=event['available_observed_at'],
        comparative_presentations=review['comparative_presentations'],
        provider_history_limits=review['provider_history_limits'],
        summary={'displayed_cells':21,'available_cells':sum(r['status']=='reviewed_observation' for r in output['rows']),
                 'cell_status_counts':dict(Counter(r['status'] for r in output['rows'])),
                 'stored_metric_aliases':sum(r['reviewed_local_alias'] for r in output['rows']),
                 'legacy_definitions_unrecorded':sum(r['definition_status']=='legacy_definition_unrecorded' for r in output['rows'])})
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of',default=None)
    parser.add_argument('--mode',choices=['observed','original-vintage'],default='observed')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args();store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256'];result=reconciliation_view(store,args.as_of or now(),mode=args.mode)
        if store.snapshot()['logical_sha256']!=before:raise ValueError('View changed database')
        raw=json.dumps({**result,'database_logical_sha256':before},indent=2)+'\n'
        if args.output:args.output.write_text(raw)
        else:print(raw,end='')
    finally:store.close()


if __name__=='__main__':main()
