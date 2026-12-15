"""Read-only exact-source worklist for missing stored financial definitions."""
from collections import Counter
from html import escape
import json
from dvmg_store import ROOT,EvidenceStore,now,utc
from dvmg_metadata_inventory import source_route
from dvmg_tcs_reconciliation import reconciliation_view
from dvmg_definition_claims import definition_view

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/definition-inventory'


def inventory(store,as_of):
    cutoff=utc(as_of);financial=store.query(cutoff,kind='financial');checked={};rows=[]
    support={r['observation_key']:r for r in reconciliation_view(store,cutoff)['rows']
        if r.get('definition_review_status')=='current_period_scope_supported'} if any(r['entity_ref']=='pilot:TCS' for r in financial) else {}
    support.update({r['observation_key']:r for r in definition_view(store,cutoff)['rows']
        if r['status']=='current_period_definition_supported'})
    for observation in financial:
        p=json.loads(observation['payload_json'])
        if p.get('metric_definition'):continue
        originals,route=source_route(store,observation,p,cutoff,checked)
        reviewed=support.get(observation['observation_key'])
        rows.append({'observation_key':observation['observation_key'],'entity_ref':observation['entity_ref'],
            'metric':p.get('metric'),'stored_metric_definition':None,'value_inr_crore':p.get('value_inr_crore'),
            'statement_basis_stored':p.get('statement_basis'),'accounting_model_stored':p.get('accounting_model'),
            'period_kind_stored':p.get('period_kind'),'period_start':p.get('period_start'),'period_end':p.get('period_end'),
            'pdf_page_1_based':p.get('pdf_page_1_based'),'source_concept':p.get('source_concept'),
            'source_context_id':p.get('source_context_id'),'original_sources':originals,'review_route':route,
            'definition_claim_supported':reviewed is not None,'reviewed_definition':reviewed.get('reviewed_definition') if reviewed else None,
            'automatic_alias_allowed':False,'automatic_rewrite_allowed':False})
    rows.sort(key=lambda r:(r['entity_ref'],r['observation_key']))
    pending=[r for r in rows if not r['definition_claim_supported']]
    queue=[{'entity_ref':issuer,'pending_observations':sum(r['entity_ref']==issuer for r in pending),
        'source_formats':sorted({s['format'] for r in pending if r['entity_ref']==issuer for s in r['original_sources'] if s['matches_observation_source_sha']})}
        for issuer in sorted({r['entity_ref'] for r in pending})]
    return {'as_of':cutoff,'scope':'Absent stored definitions; preserved source bytes and metadata support do not establish a metric definition',
        'summary':{'stored_definition_missing':len(rows),'validated_separate_definition_supports':len(rows)-len(pending),
            'definition_reviews_pending':len(pending),'issuers_with_pending_reviews':len(queue),
            'review_route_counts':dict(Counter(r['review_route'] for r in pending)),
            'unique_visible_original_artifacts_checked':len(checked),'new_claims':0},
        'rows':rows,'review_queue':queue,'queue_ordering':'Alphabetical worklist, not investment merit',
        'financial_rows_rewritten':False,'global_aliases_inferred':False,'publication_certified':False,'phase4_ready':False}


def html_report(result):
    def e(value):return escape(str(value if value is not None else 'Unrecorded'))
    headings=['Issuer','Metric','Stored basis','Period','PDF page / concept / context','Separate definition support','Source review route']
    rows=[]
    for r in result['rows']:
        values=[r['entity_ref'],r['metric'],r['statement_basis_stored'],str(r['period_start'] or 'Instant')+' to '+str(r['period_end']),
            ' / '.join(e(r[k]) for k in ['pdf_page_1_based','source_concept','source_context_id']),r['definition_claim_supported'],r['review_route']]
        rows.append('<tr>'+''.join('<td>'+e(v)+'</td>' for v in values)+'</tr>')
    s=result['summary']
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>DVMG source-definition worklist</title><style>body{font:14px system-ui;margin:28px;color:#193044}table{border-collapse:collapse}th,td{padding:9px;border:1px solid #ccd8e0;text-align:left}</style><h1>Source-definition review worklist</h1>'+f'<p>Cutoff {e(result["as_of"])}. {s["stored_definition_missing"]} missing stored definitions; {s["validated_separate_definition_supports"]} validated separate supports; {s["definition_reviews_pending"]} pending reviews.</p>'+'<p>Preserved bytes and matching numbers are not definitions or permission to merge metric names. Review exact source labels, parent/group endpoints, units, scope and periods. No financial rewrite or Phase 4 certification.</p><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headings)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'


def write_inventory(store,as_of,directory=DIRECTORY):
    result=inventory(store,as_of);directory.mkdir(exist_ok=True)
    (directory/'current.json').write_text(json.dumps(result,indent=2)+'\n');(directory/'current.html').write_text(html_report(result))
    return result


if __name__=='__main__':
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256'];result=write_inventory(store,now())
        if store.snapshot()['logical_sha256']!=before:raise ValueError('Definition inventory mutated evidence')
        print(json.dumps({'summary':result['summary'],'database_unchanged':True,'logical_sha256':before},indent=2))
    finally:store.close()
