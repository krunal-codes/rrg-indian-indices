"""REC regime-only evidence: exact original XBRL plus consolidated result notes."""
from decimal import Decimal
import json
import re
import subprocess
from audit_dvmg_membership import verified_bytes
from audit_dvmg_revision import parse_instance
from dvmg_remaining_scope import ISSUERS
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/rec-metadata-review'
REVIEW=DIRECTORY/'review.json'
XML_SHA='044c097a9cfaf97fc540e99ab8193bf4601abef644db28788a5c96c9a990bd6b'
PDF_SHA='a5576363b800f16dffe938b27eb0a536b18db5968cf204b56f295eecc18798d1'
PAGES=[18,20,22,23]


def check_framework(pages):
    notes=' '.join(pages[20].split())
    required=['Notes to the Consolidated financial results','April 28, 2026',
        'The consolidated financial results have been prepared in accordance',
        'Indian Accounting Standard (Ind-AS) notified under Section 133','Indian Accounting Standards) Rules, 2015']
    if not all(s in notes for s in required):raise ValueError('Missing exact consolidated REC framework note')
    p=pages[18]
    if 'Audited Consolidated Financial Results' not in p or 'crores' not in p or re.findall(r'\b\d{2}-\d{2}-20\d{2}\b',p)[:6]!=['31-03-2026','31-03-2026','31-12-2025','31-03-2025','31-03-2026','31-03-2025']:
        raise ValueError('Wrong REC consolidated year/table dates')
    for page in [22,23]:
        if 'Consolidated' not in pages[page] or 'Standalone' not in pages[page] or 'crores' not in pages[page]:raise ValueError('Missing separate consolidated column')
    # Exact reviewed source cells. This corroborates the same fiscal statement;
    # the claim reviews regime only, not metric definitions or absent values.
    for page,amount in [(18,'16,308.17'),(22,'6,40,158.00'),(22,'85,054.41'),(23,'5,971.57')]:
        if amount not in pages[page]:raise ValueError('REC source statement does not reconcile')


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at'])
    original=review['original'];framework=review['framework_source']
    if original['sha256']!=XML_SHA or framework['sha256']!=PDF_SHA:raise ValueError('Wrong REC source hash')
    raw=verified_bytes(ROOT,original);verified_bytes(ROOT,framework)
    if sorted(x['pdf_page_1_based'] for x in review['visual_renders'])!=PAGES:raise ValueError('Missing REC source renders')
    for x in review['visual_renders']:verified_bytes(ROOT,x)
    pages={p:subprocess.run(['pdftotext','-f',str(p),'-l',str(p),'-layout',str(ROOT/framework['local_path']),'-'],check=True,capture_output=True,text=True).stdout for p in PAGES}
    check_framework(pages);facts=parse_instance(raw);balance=ISSUERS['RECLTD'].source_facts(raw)
    if len(review['targets'])!=7:raise ValueError('Wrong REC legacy set')
    records=[]
    for target in review['targets']:
        row=target['observation'];p=json.loads(row['payload_json'])
        if (row['entity_ref']!='pilot:RECLTD' or p['source_sha256']!=XML_SHA or p['statement_basis']!='consolidated'
            or p['accounting_model']!='nbfc' or p['accounting_regime'] is not None
            or p['period_kind']!='annual' or p['period_start']!='2025-04-01' or p['period_end']!='2026-03-31'
            or not target['original_sources']):raise ValueError('REC target scope changed')
        if p['value_inr_crore'] is None:
            if p['metric']!='revenue_from_operations' or p['source_context_id'] is not None or p['availability']!='unavailable_for_cross_checked_field':raise ValueError('Unexpected unavailable REC fact')
        elif p['source_concept'] in balance:
            f=balance[p['source_concept']]
            if f['source_context_id']!=p['source_context_id'] or Decimal(f['value_inr_crore'])!=Decimal(p['value_inr_crore']):raise ValueError('REC instant fact changed')
        else:
            matches=[f for f in facts if f['aspects']['concept'].endswith('}'+p['source_concept']) and f['context_id']==p['source_context_id']]
            if len(matches)!=1:raise ValueError('Missing/ambiguous original REC fact')
            f=matches[0];ctx=f['aspects']['context'];parts=ctx[3]
            ns='{http://www.xbrl.org/2003/instance}'
            if len(parts)!=2:raise ValueError('Dimensional REC fact unsupported')
            entity=next(c for c in parts if c[0]==ns+'entity');period=next(c for c in parts if c[0]==ns+'period')
            if len(entity[3])!=1 or entity[3][0][2]!='532955' or entity[3][0][1].get('scheme')!='http://www.sebi.gov.in/in-capmkt/ScripCode':raise ValueError('Wrong REC fact entity')
            if [(c[0],c[2]) for c in period[3]]!=[(ns+'startDate','2025-04-01'),(ns+'endDate','2026-03-31')]:raise ValueError('Wrong REC fact duration')
            unit=f['aspects']['unit']
            if f['state']!='numeric' or not unit or len(unit[3])!=1 or unit[3][0][2]!='{http://www.xbrl.org/2003/iso4217}INR' or Decimal(f['value'])/10000000!=Decimal(p['value_inr_crore']):raise ValueError('REC value/unit changed')
        payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':p['metric'],
            'value_inr_crore':p['value_inr_crore'],'reviewed_metadata':{'accounting_regime':'Ind AS'},
            'source_sha256':XML_SHA,'source_url':original['url'],'metadata_source_url':framework['source_url'],
            'pdf_page_1_based':20,'classification_basis':'Regime only from exact-year consolidated note 2. Recorded NBFC model, stored annual scopes and prior separate instant claims are not reviewed or rewritten by this claim.',
            'model_is_research_classification':False,'definition_reviewed':False,'public_available_at':None,
            'point_in_time_ready':False,'historical_uniformity_certified':False,'original_record_rewrite_allowed':False,
            'missing_financial_value_filled':False}
        records.append({'entity_ref':'pilot:RECLTD','natural_key':'metadata-review:'+row['observation_key'],
            'payload':payload,'target':target,'quality':['regime_only','recorded_NBFC_and_scope_unchanged','missing_values_unchanged','uncertified_publication']})
    if len({r['payload']['metric'] for r in records})!=7:raise ValueError('Duplicate REC target')
    return {'sources':[original],'candidate_reviewed_at':review['reviewed_at'],
        'inputs':[original,framework,descriptor(REVIEW),*review['visual_renders']], 'records':records}

if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0}))
