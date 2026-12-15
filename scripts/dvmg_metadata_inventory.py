"""Read-only source worklist for incomplete financial metadata; no inferred claims."""
from collections import Counter
from html import escape
import json
from pathlib import Path

from dvmg_store import ROOT,EvidenceStore,now,utc
from dvmg_readiness_matrix import REQUIRED_SCOPE
from audit_dvmg_membership import verified_bytes
from dvmg_metadata_claims import metadata_view

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/metadata-inventory'


def source_route(store,observation,payload,cutoff,checked):
    originals=[]
    for source in store.evidence_at(observation['observation_key'],cutoff):
        if source['role']!='original':continue
        artifact=None;sha=source['artifact_sha256']
        if sha:
            raw=store.db.execute('SELECT * FROM artifacts WHERE sha256=?',(sha,)).fetchone()
            artifact=dict(raw) if raw is not None else None
        status='unavailable'
        if source['status']=='verified' and artifact is not None:
            if sha not in checked:
                verified_bytes(store.root,{'local_path':artifact['local_path'],'sha256':sha,'bytes':artifact['bytes']})
                checked[sha]=True
            status='preserved_bytes_only'
        path=artifact['local_path'] if artifact else None
        suffix=Path(path).suffix.lower() if path else None
        originals.append({'source_key':source['source_key'],'source_url':source['source_url'],
            'artifact_sha256':sha,'local_path':path,'bytes':artifact['bytes'] if artifact else None,
            'format':{'.pdf':'pdf','.xml':'xml','.html':'inline_html'}.get(suffix,'other_or_unavailable'),
            'source_status':source['status'],'byte_status':status,
            'matches_observation_source_sha':bool(sha and sha==payload.get('source_sha256')),
            'source_first_observed_at':source['first_observed_at'],'link_observed_at':source['link_observed_at']})
    bound=[s for s in originals if s['matches_observation_source_sha'] and s['byte_status']=='preserved_bytes_only']
    formats={s['format'] for s in bound}
    route='review_preserved_pdf_page' if formats=={'pdf'} and payload.get('pdf_page_1_based') else (
        'review_preserved_machine_context' if formats and formats<={'xml','inline_html'} else 'resolve_exact_source_or_locator')
    return originals,route


def inventory(store,as_of):
    cutoff=utc(as_of);rows=[];checked={}
    supported={r['observation_key']:r for r in metadata_view(store,cutoff)['rows'] if r['status']=='current_period_metadata_supported'}
    for observation in store.query(cutoff,kind='financial'):
        payload=json.loads(observation['payload_json'])
        missing=[field for field in REQUIRED_SCOPE if not payload.get(field)]
        if not missing:continue
        complete_support=all(supported.get(observation['observation_key'],{}).get('reviewed_metadata',{}).get(k) for k in missing)
        originals,route=source_route(store,observation,payload,cutoff,checked)
        rows.append({'observation_key':observation['observation_key'],'entity_ref':observation['entity_ref'],
            'metric':payload.get('metric'),'statement_basis_stored':payload.get('statement_basis'),
            'accounting_model_stored':payload.get('accounting_model'),'accounting_regime_stored':payload.get('accounting_regime'),
            'period_kind_stored':payload.get('period_kind'),'period_start':payload.get('period_start'),
            'period_end':payload.get('period_end'),'pdf_page_1_based':payload.get('pdf_page_1_based'),
            'missing_fields':missing,'original_sources':originals,'review_route':route,
            'metadata_claim_supported':complete_support,
            'reviewed_metadata':supported.get(observation['observation_key'],{}).get('reviewed_metadata'),
            'automatic_rewrite_allowed':False})
    rows.sort(key=lambda r:(r['entity_ref'],r['observation_key']))
    return {'as_of':cutoff,'scope':'Incomplete stored financial metadata; preserved bytes are not reviewed metadata claims',
        'summary':{'incomplete_observations':len(rows),'issuers':len({r['entity_ref'] for r in rows}),
            'missing_field_counts':dict(Counter(k for r in rows for k in r['missing_fields'])),
            'review_route_counts':dict(Counter(r['review_route'] for r in rows)),
            'unique_visible_original_artifacts_checked':len(checked),
            'validated_separate_metadata_supports':sum(r['metadata_claim_supported'] for r in rows),
            'metadata_reviews_pending':sum(not r['metadata_claim_supported'] for r in rows),'new_claims':0},
        'rows':rows,'financial_rows_rewritten':False,'publication_certified':False,'phase4_ready':False}


def html_report(result):
    def e(value):return escape(str(value if value is not None else 'Unrecorded'))
    headers=['Issuer','Metric','Missing fields','Stored model','Stored basis','Period end','PDF page','Separate metadata support','Review route']
    rows=[]
    for row in result['rows']:
        values=[row['entity_ref'],row['metric'],', '.join(row['missing_fields']),row['accounting_model_stored'],
            row['statement_basis_stored'],row['period_end'],row['pdf_page_1_based'],row['metadata_claim_supported'],row['review_route']]
        rows.append('<tr>'+''.join('<td>'+e(value)+'</td>' for value in values)+'</tr>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><title>DVMG missing metadata source inventory</title>
<style>body{font:14px system-ui;color:#193044;margin:28px}table{border-collapse:collapse}th,td{border:1px solid #ccd8e0;padding:8px;text-align:left}th{background:#eaf0f5}p{max-width:1100px;line-height:1.5}</style>
<h1>Missing financial metadata: preserved-source worklist</h1>'''+f'<p>Observed cutoff: {e(result["as_of"])}. {len(result["rows"])} incomplete stored observations. This inventory admits no claims; separate validated supports are labelled.</p>'+'''
<p>Source hashes and observation bindings are checked. Preserved bytes and page locators do not establish accounting models, regimes or period kinds. Unrecorded model tags remain unrecorded. Original values and clocks remain unchanged; no feature or backtest acceptance.</p>
<table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'


def write_inventory(store,as_of,directory=DIRECTORY):
    result=inventory(store,as_of);directory.mkdir(exist_ok=True)
    (directory/'current.json').write_text(json.dumps(result,indent=2)+'\n')
    (directory/'current.html').write_text(html_report(result))
    return result


def main():
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256'];result=write_inventory(store,now())
        if store.snapshot()['logical_sha256']!=before:raise ValueError('Read-only inventory changed evidence')
        print(json.dumps({'summary':result['summary'],'database_unchanged':True,'logical_sha256':before},indent=2))
    finally:store.close()


if __name__=='__main__':main()
