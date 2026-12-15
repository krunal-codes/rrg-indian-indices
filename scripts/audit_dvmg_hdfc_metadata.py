"""HDFCBANK quarter metadata from exact banking statement and regime note."""
from decimal import Decimal
import json
import re
import subprocess

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/hdfc-metadata-review'
REVIEW=DIRECTORY/'review.json'
SOURCE_SHA='7e9df95fb8f4bedaf9fe5873d20aa0f99aede0ae2cc212719737f85c18dec531'
REGIME='AS / Banking Regulation Act / RBI / applicable IRDAI'


def number(token):
    # This preserved OCR layer uses uppercase O for zero inside numeric cells.
    # Convert numeric-cell tokens only; never globally change source prose.
    token=token.replace('O','0').replace(',','')
    return -Decimal(token[1:-1]) if token.startswith('(') and token.endswith(')') else Decimal(token)


def parse_pages(statement,notes):
    compact=' '.join(statement.split());note=' '.join(notes.split())
    if not all(t in compact for t in ['HDFC BANK LIMITED','UNAUDITED CONSOLIDATED FINANCIAL RESULTS',
        'FOR THE QUARTER AND HALF YEAR','Quarter ended','Half year ended','Year ended','in crore']):
        raise ValueError('Wrong banking issuer, basis, period or unit headings')
    dates=re.findall(r'[\dO]{2}\.[\dO]{2}\.[\dO]{4}',statement)
    if [d.replace('O','0') for d in dates]!=['30.09.2026','30.06.2026','30.09.2025','30.09.2026','30.09.2025','31.03.2026']:
        raise ValueError('Wrong banking date column order')
    if not all(t in note for t in ['consolidated financial results of HDFC Bank Limited','Accounting Standards',
        'Section 133 of the Companies Act, 2013','Banking Regulation Act, 1949','Reserve Bank of India',
        'Insurance Regulatory and Development Authority of India','to the extent applicable for insurance entities']):
        raise ValueError('Missing banking/group accounting framework evidence')
    def first(row,label):
        lines=[line for line in statement.splitlines() if re.match(r'^\s*'+str(row)+r'\s+'+re.escape(label),line)]
        if len(lines)!=1:raise ValueError('Missing/ambiguous banking row')
        tokens=re.findall(r'\(?[\dO,]+\.[\dO]{2}\)?',lines[0])
        if len(tokens)!=6:raise ValueError('Wrong banking numeric column count')
        return number(tokens[0])
    interest=first(1,'Interest earned');profit=first(16,'Net profit for the period')
    before=first(14,'Net profit for the period before minority interest');minority=first(15,'Less: Minority Interest')
    if before-minority!=profit:raise ValueError('After-minority row diagnostic failed')
    return {'interest_earned':str(interest),'profit_after_minority_interest':str(profit)}


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);source=review['source']
    if source['sha256']!=SOURCE_SHA or source['symbol']!='HDFCBANK':raise ValueError('Wrong HDFCBANK original')
    verified_bytes(ROOT,source);renders=review['visual_renders']
    if sorted(r['pdf_page_1_based'] for r in renders)!=[8,11]:raise ValueError('Missing full banking source page review')
    for render in renders:verified_bytes(ROOT,render)
    pages={page:subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',str(ROOT/source['local_path']),'-'],
        check=True,capture_output=True,text=True).stdout for page in [8,11]}
    values=parse_pages(pages[8],pages[11]);records=[]
    if len(review['targets'])!=2:raise ValueError('Wrong HDFCBANK target count')
    for target in review['targets']:
        row=target['observation'];p=json.loads(row['payload_json'])
        if (row['entity_ref']!='pilot:HDFCBANK' or p['source_sha256']!=SOURCE_SHA or p['statement_basis']!='consolidated' or
            p['period_start']!='2026-07-01' or p['period_end']!='2026-09-30' or p['pdf_page_1_based']!=8 or
            Decimal(p['value_inr_crore'])!=Decimal(values[p['metric']]) or not target['original_sources'] or
            any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):
            raise ValueError('Banking old target/source/value/scope mismatch')
        metadata={'statement_basis':'consolidated','accounting_model':'bank','accounting_regime':REGIME,
            'period_kind':'quarter','period_start':'2026-07-01','period_end':'2026-09-30'}
        payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':p['metric'],
            'value_inr_crore':values[p['metric']],'reviewed_metadata':metadata,'source_sha256':SOURCE_SHA,
            'source_url':source['url'],'pdf_page_1_based':8,'regime_note_page_1_based':11,
            'classification_basis':'Bank model research classification from the issuer identity and disclosed Banking Regulation Act/RBI framework; consolidated insurance subsidiaries retain applicable IRDAI caveat.',
            'model_is_research_classification':True,'regime_is_ind_as':False,'definition_reviewed':False,
            'public_available_at':None,'point_in_time_ready':False,'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
        records.append({'entity_ref':'pilot:HDFCBANK','natural_key':'metadata-review:'+row['observation_key'],'payload':payload,
            'target':target,'quality':['bank_model_separate','stored_metadata_unchanged','uncertified_publication']})
    if {r['payload']['metric'] for r in records}!=set(values):raise ValueError('Wrong/duplicate banking metrics')
    return {'sources':[source],'candidate_reviewed_at':review['reviewed_at'],'inputs':[source,descriptor(REVIEW),*renders],'records':records}


if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'regime':REGIME,'new_financials':0},indent=2))
