"""Exact consolidated quarter columns, independent of half-year/standalone values."""
from decimal import Decimal
import json
import re
import subprocess

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor
import audit_dvmg_apar_metadata as annual

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/apar-quarterly-review'
REVIEW=DIRECTORY/'review.json'
PROFILES={
    'apar-q1':dict(sha='c0c2b2fa5510a776331c2092f03301c65dbea5a98ee42ecbc31f768513278612',
        short_date='Jun 30, 2026',long_date='June 30, 2026',start='2026-04-01',end='2026-06-30',columns=4,auditor_page=8),
    'apar-q2':dict(sha='dc2e41f901b101b6ff6089bc12f3079762f180621748795cdca383cde98b837e',
        short_date='Sep 30, 2026',long_date='September 30, 2026',start='2026-07-01',end='2026-09-30',columns=6,auditor_page=10),
}


def parse_quarter(text,notes,auditor,profile):
    compact=' '.join(text.split());note=' '.join(notes.split());audit=' '.join(auditor.split())
    if (not all(t in compact for t in ['APAR INDUSTRIES LIMITED','For the quarter ended',profile['short_date']]) or
        'Consolidated' not in compact or 'Standalone' not in compact or compact.index('Consolidated')>compact.index('Standalone')):
        raise ValueError('Wrong issuer, basis column ordering or quarter heading')
    if profile['columns']==6 and 'For the half year ended' not in compact:raise ValueError('Missing separate half-year columns')
    if not all(t in note for t in ['Notes to published results','consolidated','Indian Accounting Standard','2015']):raise ValueError('Missing consolidated accounting note')
    if not all(t in audit for t in ['Consolidated Financial Results','Apar Industries Limited',profile['long_date'],
                                  'Indian Accounting Standard 34','Ind AS']):raise ValueError('Wrong consolidated review/standard/period')
    n=profile['columns'];result={}
    expected_dates=([profile['short_date'],'Mar 31, 2026','Jun 30, 2025','Mar 31, 2026'] if n==4 else
        [profile['short_date'],'Jun 30, 2026','Sep 30, 2025',profile['short_date'],'Sep 30, 2025','Mar 31, 2026'])
    date_lines=[line for line in text.splitlines() if re.match(r'^\s*'+re.escape(profile['short_date']),line)]
    if len(date_lines)!=1 or re.findall(r'(?:Jun|Mar|Sep|Sap) \d{1,2}, \d{4}',date_lines[0])[:n]!=expected_dates:
        raise ValueError('Wrong consolidated date column order')
    for metric,label in [('revenue_from_operations','Revenue from operations'),('profit_after_tax','Profit after tax')]:
        lines=[line for line in text.splitlines() if label in line]
        if len(lines)!=1:raise ValueError('Missing/ambiguous quarter row')
        prefix=lines[0].split(label)[0]
        numbers=re.findall(r'(?<![\w.])\(?-?[\d,]+\.\d{2}\)?',prefix)
        if len(numbers)!=n:raise ValueError('Unexpected consolidated column count')
        result[metric]=str(Decimal(numbers[0].replace(',','')))
    if n==4:
        owners=[line for line in text.splitlines() if 'Owners of the Company' in line]
        if len(owners)!=3:raise ValueError('Ambiguous owner/OCI layout')
        amounts=re.findall(r'(?<![\w.])\(?-?[\d,]+\.\d{2}\)?',owners[0].split('Owners of the Company')[0])
        if len(amounts)!=n or Decimal(amounts[0].replace(',',''))!=Decimal(result['profit_after_tax']):raise ValueError('Owner row value/layout mismatch')
        result['profit_attributable_to_parent']=str(Decimal(amounts[0].replace(',','')))
    return result


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);annual_notes=json.loads(annual.NOTES.read_text())
    annual.reconstruct()  # Recheck the explicit business-classification evidence; no identity/model inference.
    records=[];sources=review['sources'];inputs=[descriptor(REVIEW),descriptor(annual.NOTES),annual_notes['source'],
        next(r for r in annual_notes['rendered_and_visually_checked_pages'] if r['pdf_page_1_based']==187)]
    for source in sources:
        profile=PROFILES[source['id']]
        if source['sha256']!=profile['sha']:raise ValueError('Wrong quarter source bytes')
        verified_bytes(ROOT,source);renders=[r for r in review['visual_renders'] if r['source_id']==source['id']]
        if sorted(r['pdf_page_1_based'] for r in renders)!=sorted([3,5,profile['auditor_page']]):raise ValueError('Missing reviewed full quarter pages')
        for render in renders:verified_bytes(ROOT,render)
        pages={page:subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',str(ROOT/source['local_path']),'-'],
            capture_output=True,text=True,check=True).stdout for page in [3,5,profile['auditor_page']]}
        facts=parse_quarter(pages[3],pages[5],pages[profile['auditor_page']],profile)
        targets=[t for t in review['targets'] if json.loads(t['observation']['payload_json'])['source_id']==source['id']]
        if len(targets)!=(3 if profile['columns']==4 else 2):raise ValueError('Wrong quarterly target count')
        for target in targets:
            row=target['observation'];p=json.loads(row['payload_json'])
            if (row['entity_ref']!='pilot:APARINDS' or p['source_sha256']!=profile['sha'] or
                p['period_start']!=profile['start'] or p['period_end']!=profile['end'] or p['statement_basis']!='consolidated' or
                Decimal(p['value_inr_crore'])!=Decimal(facts[p['metric']]) or p['pdf_page_1_based']!=3 or not target['original_sources'] or
                any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):raise ValueError('Quarter target/source/value/scope mismatch')
            metadata={'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
                'period_kind':'quarter','period_start':profile['start'],'period_end':profile['end']}
            payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':p['metric'],
                'value_inr_crore':facts[p['metric']],'reviewed_metadata':metadata,'source_sha256':source['sha256'],
                'source_url':source['url'],'pdf_page_1_based':3,'model_is_research_classification':True,
                'classification_basis':'Research classification from disclosed engineering/manufacturing operations in annual PDF page 187; quarterly report scope independently checked.',
                'column_scope':'First consolidated quarter column; half-year, year and standalone columns excluded.',
                'definition_reviewed':False,'public_available_at':None,'point_in_time_ready':False,
                'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
            records.append({'entity_ref':'pilot:APARINDS','natural_key':'metadata-review:'+row['observation_key'],
                'payload':payload,'target':target,'quality':['stored_metadata_unchanged','quarter_column_only',
                    'model_is_research_classification','uncertified_publication']})
        inputs.extend([source,*renders])
    if len(records)!=5:raise ValueError('Wrong quarterly claim set')
    return {'sources':sources,'candidate_reviewed_at':review['reviewed_at'],'inputs':inputs,'records':records}


if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0},indent=2))
