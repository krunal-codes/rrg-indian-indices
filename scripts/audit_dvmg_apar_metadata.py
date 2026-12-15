"""Offline reconstruction of six source-reviewed APARINDS annual metadata claims."""
from decimal import Decimal
import json
import re
import subprocess

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/apar-metadata'
NOTES=DIRECTORY/'review-notes.json'
LEGACY=DIRECTORY/'legacy-review.json'
SOURCE_SHA='85527d3a3a97132514652443fc114d915e9020c6097775c225e7004a1918986a'
SPECS={
    'total_assets':(185,r'TOTAL ASSETS\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','instant'),
    'total_equity':(185,r'Total Equity\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','instant'),
    'total_liabilities':(185,r'Total liabilities\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','instant'),
    'revenue_from_operations':(185,r'Revenue from operations\s+32\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','annual'),
    'profit_after_tax':(185,r'Profit for the year\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','annual'),
    'net_operating_cash_flow':(186,r'Net cash generated from/\(used in\) operating activities\s+([\d,]+\.\d{2})\s+[\d,]+\.\d{2}','annual'),
}


def parse_pages(pages):
    compact={page:' '.join(text.split()) for page,text in pages.items()}
    for page in [185,186,187]:
        text=compact[page]
        if not all(token in text for token in ['Consolidated','March 31, 2026','2025','crore']):
            raise ValueError('Missing exact PDF basis, date, comparative or unit heading')
    if not all(token in compact[185] for token in ['Consolidated Balance sheet','as at March 31, 2026',
            'Consolidated Statement of Profit and Loss','for the year ended March 31, 2026']):
        raise ValueError('Wrong annual/instant PDF headings')
    if 'Consolidated Statement of Cash Flows' not in compact[186] or 'Ind AS 7' not in compact[186]:
        raise ValueError('Missing cash-flow statement/standard')
    if not all(token in compact[187] for token in ['Apar Industries Limited','Indian Accounting','Standards (Ind AS) to comply with Section 133',
            'electrical and metallurgical engineering','manufacturing plants','Power & Telecom Cables']):
        raise ValueError('Missing issuer, accounting-standard or business-classification evidence')
    values={}
    for metric,(page,pattern,kind) in SPECS.items():
        matches=re.findall(pattern,compact[page])
        if len(matches)!=1:raise ValueError('Missing/ambiguous exact PDF row: '+metric)
        values[metric]={'value_inr_crore':str(Decimal(matches[0].replace(',',''))),'period_kind':kind,'pdf_page_1_based':page}
    return values


def reconstruct():
    notes=json.loads(NOTES.read_text());utc(notes['reviewed_at']);source=notes['source']
    if source['sha256']!=SOURCE_SHA or source['symbol']!='APARINDS':raise ValueError('Wrong APAR annual source')
    verified_bytes(ROOT,source)
    renders=notes['rendered_and_visually_checked_pages']
    if sorted(r['pdf_page_1_based'] for r in renders)!=[185,186,187]:raise ValueError('Missing full-page visual review')
    for render in renders:verified_bytes(ROOT,render)
    pages={page:subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',
        str(ROOT/source['local_path']),'-'],capture_output=True,text=True,check=True).stdout for page in [185,186,187]}
    values=parse_pages(pages);legacy=json.loads(LEGACY.read_text());records=[]
    reviewed={r['target_observation']['observation_key']:r for r in notes['rows']}
    if len(legacy['rows'])!=6 or len(reviewed)!=6:raise ValueError('Wrong annual target set')
    for target in legacy['rows']:
        row=target['observation'];p=json.loads(row['payload_json']);metric=p['metric'];fact=values[metric]
        start=None if fact['period_kind']=='instant' else '2025-04-01'
        if (row!=reviewed[row['observation_key']]['target_observation'] or row['entity_ref']!='pilot:APARINDS' or
            p['source_sha256']!=SOURCE_SHA or p['statement_basis']!='consolidated' or p['period_end']!='2026-03-31' or
            p['period_start']!=start or Decimal(p['value_inr_crore'])!=Decimal(fact['value_inr_crore']) or
            p['pdf_page_1_based']!=fact['pdf_page_1_based'] or not target['original_sources'] or
            any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):
            raise ValueError('Exact old annual target/source/value/scope mismatch')
        metadata={'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
            'period_kind':fact['period_kind'],'period_start':start,'period_end':'2026-03-31'}
        if reviewed[row['observation_key']]['proposed_metadata']!={k:metadata[k] for k in ['accounting_model','accounting_regime','period_kind']}:
            raise ValueError('Review notes differ from reconstruction')
        payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],
            'metric':metric,'value_inr_crore':fact['value_inr_crore'],'reviewed_metadata':metadata,
            'source_sha256':SOURCE_SHA,'source_url':source['url'],'pdf_page_1_based':fact['pdf_page_1_based'],
            'classification_basis':reviewed[row['observation_key']]['classification_basis'],
            'model_is_research_classification':True,'public_available_at':None,'point_in_time_ready':False,
            'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
        records.append({'entity_ref':'pilot:APARINDS','natural_key':'metadata-review:'+row['observation_key'],
            'payload':payload,'target':target,'quality':['stored_metadata_unchanged','source_reviewed_metadata',
                'model_is_research_classification','uncertified_publication']})
    if {r['payload']['metric'] for r in records}!=set(SPECS):raise ValueError('Wrong/duplicate metrics')
    return {'sources':[source],'candidate_reviewed_at':notes['reviewed_at'],
        'inputs':[source,descriptor(NOTES),descriptor(LEGACY),*renders],'records':records}


if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0},indent=2))
