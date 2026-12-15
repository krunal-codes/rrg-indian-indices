"""Eight legacy Polycab PDF metadata claims, separate from the BSE window."""
from decimal import Decimal
import json
import re
import subprocess

from audit_dvmg_membership import verified_bytes
from audit_dvmg_kei_metadata import row_amount
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/polycab-metadata-review'
REVIEW=DIRECTORY/'review.json'
SHA='20d0e7c8d76806fe584036df2720f2c9f787a82eb0d96c8b46989cd31492a167'
PAGES=[4,8,9,10,11,12]


def parse_pages(pages):
    p=pages[8];audit=' '.join(pages[4].split());notes=' '.join(pages[12].split())
    if not all(t in p for t in ['Polycab India Limited','CONSOLIDATED FINANCIAL RESULTS','million','Year ended']):raise ValueError('Wrong Polycab P&L scope/unit')
    if re.findall(r'\b\d{2} (?:Mar|Dec) \d{2}\b',p)[:5]!=['31 Mar 26','31 Dec 25','31 Mar 25','31 Mar 26','31 Mar 25']:raise ValueError('Wrong annual date columns')
    if not all(t in audit for t in ['Consolidated Annual Financial Results','Indian Accounting Standards','Polycab India Limited']):raise ValueError('Wrong accounting audit basis')
    if 'Ind AS 103' not in notes or 'Indian Accounting Standards' not in notes or 'Wires and Cables' not in pages[9]:raise ValueError('Missing standard/model evidence')
    values={'revenue_from_operations':row_amount(p,r'\(a\) Revenue from operations',5,3),
        'profit_after_tax_including_nci':row_amount(p,r'Profit for the period \(5-6\)',5,3)}
    owner=p.split('Profit for the period attributable to:')
    if len(owner)!=2:raise ValueError('Missing/ambiguous profit-owner section')
    section=owner[1].split('Other comprehensive income')[0]
    values['profit_attributable_to_parent']=row_amount(section,r'Equity shareholders of parent company',5,3)
    group_nci=row_amount(section,r'Non controlling interests',5,3)
    if Decimal(values['profit_attributable_to_parent'])+Decimal(group_nci)!=Decimal(values['profit_after_tax_including_nci']):raise ValueError('Parent/group profit diagnostic failed')
    for page in [10,11]:
        if 'CONSOLIDATED STATEMENT' not in pages[page] or 'million' not in pages[page] or re.findall(r'\b\d{2} Mar \d{2}\b',pages[page])[:2]!=['31 Mar 26','31 Mar 25']:
            raise ValueError('Wrong balance/cash flow date/basis/unit')
    balance=pages[10]
    totals=re.findall(r'(?m)^\s*([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s*$',balance)
    # Exact reviewed layout: owner equity subtotal, equity incl. NCI, obscured
    # provisions row, current-liability total, grand total. Never a generic row guess.
    if len(totals)!=5:raise ValueError('Changed unlabeled PDF total layout')
    pairs=[[Decimal(v.replace(',',''))/10 for v in row] for row in totals]
    nci=row_amount(balance,r'Non-controlling interests',2,0)
    noncurrent=row_amount(balance,r'Total Non-Current liabilities',2,0)
    assets=row_amount(balance,r'Total Assets',2,0)
    if pairs[0][0]+Decimal(nci)!=pairs[1][0] or pairs[1][0]+Decimal(noncurrent)+pairs[3][0]!=pairs[4][0] or pairs[4][0]!=Decimal(assets):
        raise ValueError('Equity/NCI/liability layout diagnostic failed')
    values.update(total_assets=assets,total_equity_including_nci=str(pairs[1][0]),
        current_liabilities=str(pairs[3][0]),noncurrent_liabilities=noncurrent,
        net_operating_cash_flow=row_amount(pages[11],r'Net cash generated from operating activities \(A\)',2,0))
    return values


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);source=review['source']
    if source['sha256']!=SHA or source['symbol']!='POLYCAB':raise ValueError('Wrong Polycab PDF source')
    verified_bytes(ROOT,source)
    if sorted(r['pdf_page_1_based'] for r in review['visual_renders'])!=PAGES:raise ValueError('Missing full source-page review')
    for render in review['visual_renders']:verified_bytes(ROOT,render)
    pages={page:subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',str(ROOT/source['local_path']),'-'],
        check=True,capture_output=True,text=True).stdout for page in PAGES}
    values=parse_pages(pages);records=[]
    if len(review['targets'])!=8:raise ValueError('Wrong Polycab PDF target count')
    for target in review['targets']:
        row=target['observation'];p=json.loads(row['payload_json']);metric=p['metric'];instant=p['pdf_page_1_based']==10
        start=None if instant else '2025-04-01'
        if (row['entity_ref']!='pilot:POLYCAB' or p['source_sha256']!=SHA or p['statement_basis']!='consolidated' or
            p['period_start']!=start or p['period_end']!='2026-03-31' or p['reported_unit']!='INR million' or
            Decimal(p['value_inr_crore'])!=Decimal(values[metric]) or not target['original_sources'] or
            any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):raise ValueError('Old Polycab PDF target/value/scope mismatch')
        metadata={'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
            'period_kind':'instant' if instant else 'annual','period_start':start,'period_end':'2026-03-31'}
        payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':metric,
            'value_inr_crore':values[metric],'reviewed_metadata':metadata,'source_sha256':SHA,'source_url':source['url'],
            'pdf_page_1_based':p['pdf_page_1_based'],'classification_basis':'Research non-financial model from consolidated Wires and Cables / FMEG / EPC segment disclosure; original PDF accounting regime independently checked.',
            'model_is_research_classification':True,'definition_reviewed':False,'BSE_window_merge_allowed':False,
            'public_available_at':None,'point_in_time_ready':False,'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
        records.append({'entity_ref':'pilot:POLYCAB','natural_key':'metadata-review:'+row['observation_key'],'payload':payload,
            'target':target,'quality':['stored_metadata_unchanged','legacy_PDF_separate_from_BSE_window','uncertified_publication']})
    if {r['payload']['metric'] for r in records}!=set(values):raise ValueError('Wrong/duplicate PDF metadata target set')
    return {'sources':[source],'candidate_reviewed_at':review['reviewed_at'],'inputs':[source,descriptor(REVIEW),*review['visual_renders']],'records':records}


if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0},indent=2))
