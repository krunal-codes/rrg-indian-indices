"""Cross-issuer evidence readiness and acquisition queues; no financial scores."""
import argparse
from collections import Counter,defaultdict
import csv
from html import escape
import json
from pathlib import Path

from dvmg_store import ROOT,EvidenceStore,now,utc
from dvmg_coverage_ledger import cohort_at,ledger
from dvmg_tcs_reconciliation import reconciliation_view
from dvmg_polycab_admission import window_view
from dvmg_bse_scope import scope_view as bse_scope_view
from dvmg_idea_scope import scope_view as idea_scope_view
from dvmg_indhotel_scope import scope_view as indhotel_scope_view
from dvmg_remaining_scope import ISSUERS as SCOPE_ISSUERS
from dvmg_metadata_claims import metadata_view
from dvmg_definition_claims import definition_view

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/readiness-matrix'
BALANCE_CONCEPTS={'Assets','Liabilities','EquityAttributableToOwnersOfParent'}
REQUIRED_SCOPE=('statement_basis','accounting_model','accounting_regime','period_kind')


def matrix(store,as_of,*,cohort=(),cohort_status='not_supplied'):
    cutoff=utc(as_of);visible=store.query(cutoff);by_entity=defaultdict(list)
    for r in visible:
        if r['entity_ref'].startswith('pilot:'):
            by_entity[r['entity_ref']].append({**r,'payload':json.loads(r['payload_json'])})
    coverage=ledger(store,cutoff,cohort,cohort_status)
    associations=defaultdict(list)
    for r in coverage['cohort_rows']:
        if r['matched_candidate_entity']:associations[r['matched_candidate_entity']].append(r['cohort_isin'])
    # Reuse the validated, frozen, cutoff-aware views. A bare event count never
    # upgrades scope or definitions; missing/conflicting evidence withholds it.
    definition_keys={r['observation_key'] for r in definition_view(store,cutoff)['rows'] if r['status']=='current_period_definition_supported'}
    scope_keys=set();window_cells={}
    if 'pilot:TCS' in by_entity:
        view=reconciliation_view(store,cutoff)
        definition_keys.update(r['observation_key'] for r in view['rows'] if r.get('definition_review_status')=='current_period_scope_supported')
        window_cells['pilot:TCS']=sum(r['status']=='reviewed_observation' for r in view['rows'])
    if 'pilot:POLYCAB' in by_entity:
        view=window_view(store,cutoff)
        scope_keys={r['observation_key'] for r in view['rows'] if r.get('scope_review_status')=='source_instant_scope_supported'}
        window_cells['pilot:POLYCAB']=sum(r['status']=='reviewed_observation' for r in view['rows'])
    if 'pilot:BSE' in by_entity:
        view=bse_scope_view(store,cutoff)
        scope_keys.update(r['observation_key'] for r in view['rows'] if r['status']=='source_instant_scope_supported')
    if 'pilot:IDEA' in by_entity:
        view=idea_scope_view(store,cutoff)
        scope_keys.update(r['observation_key'] for r in view['rows'] if r['status']=='source_instant_scope_supported')
    if 'pilot:INDHOTEL' in by_entity:
        view=indhotel_scope_view(store,cutoff)
        scope_keys.update(r['observation_key'] for r in view['rows'] if r['status']=='source_instant_scope_supported')
    for symbol,issuer in SCOPE_ISSUERS.items():
        if 'pilot:'+symbol in by_entity:
            view=issuer.scope_view(store,cutoff)
            scope_keys.update(r['observation_key'] for r in view['rows'] if r['status']=='source_instant_scope_supported')
    metadata={r['observation_key']:r['reviewed_metadata'] for r in metadata_view(store,cutoff)['rows']
        if r['status']=='current_period_metadata_supported'}
    rows=[];candidates=[]
    for entity,observations in sorted(by_entity.items()):
        financial=[r for r in observations if r['kind']=='financial']
        events=[r for r in observations if r['kind']=='event']
        missing=Counter(k for r in financial for k in REQUIRED_SCOPE if not r['payload'].get(k))
        missing_def=[r for r in financial if not r['payload'].get('metric_definition')]
        incomplete=[r for r in financial if any(not r['payload'].get(k) for k in REQUIRED_SCOPE)]
        metadata_supported=sum(r['observation_key'] in metadata and all(r['payload'].get(k) or metadata[r['observation_key']].get(k) for k in REQUIRED_SCOPE) for r in incomplete)
        supported_defs=sum(r['observation_key'] in definition_keys for r in missing_def)
        balance=[r for r in financial if r['payload'].get('source_concept') in BALANCE_CONCEPTS
                 and (r['payload'].get('period_kind')!='instant' or r['payload'].get('period_start') is not None)]
        supported_scope=sum(r['observation_key'] in scope_keys for r in balance)
        for r in balance:
            p=r['payload'];candidates.append({'entity_ref':entity,'observation_key':r['observation_key'],
                'source_concept':p['source_concept'],'source_sha256':p.get('source_sha256'),
                'stored_period_kind':p.get('period_kind'),'stored_period_start':p.get('period_start'),
                'period_end':p.get('period_end'),'separate_instant_scope_supported':r['observation_key'] in scope_keys,
                'assessment':'Stored label conflicts with balance-sheet concept convention; exact-source review required before any annotation.',
                'automatic_rewrite_allowed':False})
        models=sorted({r['payload']['accounting_model'] for r in financial if r['payload'].get('accounting_model')})
        supported_models=sorted({metadata[r['observation_key']]['accounting_model'] for r in financial
            if metadata.get(r['observation_key'],{}).get('accounting_model')})
        periods=sorted({r['payload']['period_end'] for r in financial if r['payload'].get('period_end')})
        row={'entity_ref':entity,'cohort_candidate_isins':associations.get(entity,[]),
            'cohort_association':'symbol_candidate_only' if associations.get(entity) else 'no_unique_cohort_association_at_cutoff',
            'financial_observations':len(financial),'numeric_observations':sum(r['payload'].get('value_inr_crore') is not None for r in financial),
            'missing_value_observations':sum(r['payload'].get('value_inr_crore') is None for r in financial),
            'accounting_models_recorded':models,'accounting_models_separately_supported':supported_models,
            'specialized_model_required':any(m in ('bank','nbfc','insurance') for m in models+supported_models),
            'missing_scope_fields':dict(missing),'observations_with_incomplete_scope':sum(any(not r['payload'].get(k) for k in REQUIRED_SCOPE) for r in financial),
            'validated_separate_metadata_supports':metadata_supported,
            'metadata_reviews_pending':len(incomplete)-metadata_supported,
            'stored_definition_missing':len(missing_def),'validated_separate_definition_supports':supported_defs,
            'definition_reviews_pending':len(missing_def)-supported_defs,
            'balance_scope_candidates':len(balance),'validated_separate_instant_supports':supported_scope,
            'balance_scope_reviews_pending':len(balance)-supported_scope,
            'explicit_period_ends':periods,'observations_without_explicit_period_end':sum(not r['payload'].get('period_end') for r in financial),
            'validated_window_cells':window_cells.get(entity,0),'validated_window_periods':3 if window_cells.get(entity)==21 else None,
            'visible_definition_claim_events':sum(r['payload'].get('record_type')=='financial_definition_claim' for r in events),
            'visible_scope_claim_events':sum(r['payload'].get('record_type')=='financial_scope_claim' for r in events),
            'stored_instant_observations':sum(r['payload'].get('period_kind')=='instant' for r in financial),
            'complete_statements_certified':False,'historical_identity_certified':False,
            'original_publication_certified':False,'uniform_feature_inputs_certified':False,'phase4_ready':False}
        actions=[]
        if row['metadata_reviews_pending']:actions.append('review_missing_accounting_or_period_metadata')
        if row['balance_scope_reviews_pending']:actions.append('review_exact_source_balance_sheet_contexts')
        if row['definition_reviews_pending']:actions.append('review_source_definitions_without_rewriting_records')
        if row['validated_window_cells']!=21:actions.append('establish_bounded_history_after_scope_review')
        actions.append('obtain_independent_publication_and_identifier_evidence')
        row['next_evidence_actions']=actions;rows.append(row)
    summary={'pilot_entities_visible':len(rows),'financial_issuers':sum(bool(r['financial_observations']) for r in rows),
        'financial_observations':sum(r['financial_observations'] for r in rows),
        'observations_with_incomplete_scope':sum(r['observations_with_incomplete_scope'] for r in rows),
        'validated_separate_metadata_supports':sum(r['validated_separate_metadata_supports'] for r in rows),
        'metadata_reviews_pending':sum(r['metadata_reviews_pending'] for r in rows),
        'stored_definition_missing':sum(r['stored_definition_missing'] for r in rows),
        'validated_separate_definition_supports':sum(r['validated_separate_definition_supports'] for r in rows),
        'definition_reviews_pending':sum(r['definition_reviews_pending'] for r in rows),
        'balance_scope_candidates':len(candidates),'validated_separate_instant_supports':len(scope_keys),
        'balance_scope_reviews_pending':sum(r['balance_scope_reviews_pending'] for r in rows),
        'issuers_with_pending_balance_scope_reviews':sum(bool(r['balance_scope_reviews_pending']) for r in rows),
        'validated_three_period_windows':sum(r['validated_window_periods']==3 for r in rows),
        'specialized_accounting_model_entities':sum(r['specialized_model_required'] for r in rows),
        'phase4_ready_issuers':0}
    queue={name:[{'entity_ref':r['entity_ref'],'observations':r[field],
                 'accounting_models_recorded':r['accounting_models_recorded'],
                 'specialized_model_required':r['specialized_model_required']}
                for r in rows if r[field]] for name,field in [
                    ('accounting_scope_reviews','metadata_reviews_pending'),
                    ('balance_context_reviews','balance_scope_reviews_pending'),
                    ('definition_reviews','definition_reviews_pending')]}
    next_scope=next((r['entity_ref'] for r in rows if r['balance_scope_reviews_pending'] and
                     not r['specialized_model_required'] and not r['observations_with_incomplete_scope']),None)
    next_definition=next((r['entity_ref'] for r in rows if r['definition_reviews_pending']),None)
    queue.update(ordering='Queues are alphabetical worklists, not financial quality rankings or automatic provider requests.',
        bounded_next_step=('Review pending '+next_scope+' balance-sheet contexts using preserved sources; keep specialized financial models separate.')
            if next_scope else ('Review missing accounting metadata using exact preserved sources.' if summary['metadata_reviews_pending'] else
                'Review pending '+next_definition+' source definitions using preserved PDFs; do not infer global aliases.' if next_definition else
                'Obtain independent publication evidence before expanding acquisition.'),
        publication_constraint='Require a new independent witness before repeating exhausted publication probes.',
        uncovered_cohort_identities=[{'isin':r['cohort_isin'],'symbols':r['symbols']} for r in coverage['cohort_rows'] if not r['financial_observations']])
    return {'as_of':cutoff,'scope':'Observed pilot evidence, plus separately labelled two-date cohort candidates',
        'cohort_status':cohort_status,'rows':rows,'summary':summary,'balance_scope_candidates':candidates,
        'acquisition_queue':queue,'cohort_coverage_summary':coverage['summary'],'phase4_ready':False,
        'limitations':['Known balance-sheet concepts flag candidate scope conflicts; they do not certify source contexts.',
            'Missing definitions mean absent stored metadata, not absence of definitions in the underlying disclosures.',
            'Multiple values or periods do not establish complete statements, accounting comparability or original vintages.',
            'Only the explicit TCS/Polycab windows and explicitly profiled issuer scope reviews validate annotations; event counts alone do not.',
            'Cohort association is symbol-candidate evidence only, without historical ISIN-join permission.']}


def html_report(result):
    def e(value):return escape(str(value))
    heads=['Issuer evidence key','Financial observations','Incomplete stored scope','Separate metadata supports','Pending metadata reviews','Missing stored definitions',
        'Separate definition supports','Pending balance contexts','Separate instant supports','Reviewed window cells','Recorded accounting models','Separately supported accounting models']
    keys=['entity_ref','financial_observations','observations_with_incomplete_scope','validated_separate_metadata_supports','metadata_reviews_pending','stored_definition_missing',
          'validated_separate_definition_supports','balance_scope_reviews_pending','validated_separate_instant_supports',
          'validated_window_cells','accounting_models_recorded','accounting_models_separately_supported']
    body=''.join('<tr>'+''.join('<td>'+e((', '.join(r[k]) or 'Unrecorded') if isinstance(r[k],list) else r[k])+'</td>' for k in keys)+'</tr>' for r in result['rows'])
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><title>DVMG evidence readiness</title>
<style>body{font:15px system-ui;margin:30px;color:#193044}table{border-collapse:collapse;width:100%}
td,th{padding:10px;border:1px solid #cbd8e1;text-align:left}th{background:#e9eff5}p{max-width:1200px;line-height:1.5}</style>
<h1>Cross-issuer evidence readiness</h1>'''+f'<p>Observed evidence cutoff: {e(result["as_of"])}.</p>'+'''
<p>These are evidence counts and worklists, not stock scores or investment rankings. Scope candidates require
exact-source review. Separately supported definitions and instants do not rewrite original stored records.</p>
<p>Complete statements, original publication, historical identity and uniform feature inputs remain uncertified.
Banks and NBFCs require separate accounting models. No issuer is marked ready for Phase 4.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+body+'</tbody></table></html>'


def write_matrix(store,as_of,output):
    before=store.snapshot()['logical_sha256'];cohort,status=cohort_at(as_of)
    result=matrix(store,as_of,cohort=cohort,cohort_status=status)
    if store.snapshot()['logical_sha256']!=before:raise ValueError('Readiness query changed DB')
    result.update(generated_at=now(),database_logical_sha256=before)
    output.mkdir(parents=True,exist_ok=True)
    (output/'readiness.json').write_text(json.dumps(result,indent=2)+'\n')
    (output/'acquisition-queue.json').write_text(json.dumps({'as_of':result['as_of'],**result['acquisition_queue']},indent=2)+'\n')
    fields=['entity_ref','financial_observations','numeric_observations','missing_value_observations',
        'observations_with_incomplete_scope','stored_definition_missing','validated_separate_definition_supports',
        'definition_reviews_pending','balance_scope_candidates','validated_separate_instant_supports',
        'balance_scope_reviews_pending','validated_window_cells','specialized_model_required','phase4_ready']
    with (output/'readiness.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in result['rows']:writer.writerow({k:r[k] for k in fields})
    (output/'readiness.html').write_text(html_report(result))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--as-of');parser.add_argument('--output',type=Path,default=DIRECTORY)
    args=parser.parse_args();store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:print(json.dumps(write_matrix(store,args.as_of or now(),args.output)['summary'],indent=2))
    finally:store.close()


if __name__=='__main__':main()
