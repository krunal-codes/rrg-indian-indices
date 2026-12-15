"""KEI metadata review: exact million-unit columns and reproducible OCR inputs."""
from decimal import Decimal
import hashlib
import json
import re
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/kei-metadata-review'
REVIEW=DIRECTORY/'review.json'
PROFILES={
 'kei-annual':dict(sha='f7d967e4339b4f78243663d73dc083659995b05b8ae2a5870d71927d2fa60483',pages=[5,6,7,8],statement=5,notes=8,
    dates=['31-03-2026','31-12-2025','31-03-2025','31-03-2026','31-03-2025'],column=3,start='2025-04-01',end='2026-03-31',kind='annual'),
 'kei-q1-revised':dict(sha='c9f538fbd51779772ebca5797e9bb588eba15e32f65698c250b6cfd916e93350',pages=[4,5],statement=4,notes=5,
    dates=['30-06-2026','31-03-2026','30-06-2025','31-03-2026'],column=0,start='2026-04-01',end='2026-06-30',kind='quarter'),
 'kei-q2':dict(sha='c07e68062d411f009fbe233c7aac87f5acd2bd69796f5dad1593d81cc206b603',pages=[5,8],statement=5,notes=8,
    dates=['30-09-2026','30-06-2026','30-09-2025','30-09-2026','30-09-2025','31-03-2026'],column=0,start='2026-07-01',end='2026-09-30',kind='quarter')}


def row_amount(text,label,columns,column):
    lines=[line for line in text.splitlines() if re.search(label,line,re.I)]
    if len(lines)!=1:raise ValueError('Missing/ambiguous KEI source row: '+label)
    suffix=re.split(label,lines[0],maxsplit=1,flags=re.I)[1]
    values=re.findall(r'\(?-?[\d,]+\.\d{2}\)?',suffix)
    if len(values)!=columns:raise ValueError('Wrong KEI amount column count')
    token=values[column].replace(',','');amount=-Decimal(token[1:-1]) if token.startswith('(') else Decimal(token)
    return str(amount/Decimal(10))  # INR million to INR crore; never lakh-to-crore conversion.


def parse_pages(pages,profile):
    statement=pages[profile['statement']];compact=' '.join(statement.split());notes=' '.join(pages[profile['notes']].split())
    if not all(token in compact for token in ['KEI INDUSTRIES LIMITED','CONSOLIDATED FINANCIAL RESULTS','in Million']):
        raise ValueError('Wrong KEI identity, consolidated basis or million unit')
    dates=re.findall(r'\b\d{2}-\d{2}-20\d{2}\b',statement)
    if dates[:len(profile['dates'])]!=profile['dates']:raise ValueError('Wrong KEI date columns')
    if not re.search(r'consolidated financial results.*?prepared in accordance',notes,re.I) or not re.search(r'Ind\s+AS\s*110',notes,re.I) or '2015' not in notes:
        raise ValueError('Missing source consolidated Ind AS note')
    if not re.search(r'Segment\s*-\s*Cables\s*&\s*Wires',statement,re.I):raise ValueError('Missing business-model classification evidence')
    n=len(profile['dates']);column=profile['column']
    values={'revenue_from_operations':row_amount(statement,r'\(a\)\s*Revenue from operations',n,column),
        'profit_after_tax':row_amount(statement,r'Profit for the period\s*\(7-8\)',n,column)}
    if profile['kind']=='annual':
        for page in [6,7]:
            text=pages[page]
            if 'CONSOLIDATED STATEMENT' not in text or 'in Million' not in text or re.findall(r'\b\d{2}-\d{2}-20\d{2}\b',text)[:2]!=['31-03-2026','31-03-2025']:
                raise ValueError('Wrong balance/cash-flow scope or unit')
        for metric,label in [('total_assets',r'^\s*Total Assets\b'),('total_equity',r'^\s*Total Equity(?=\s+[\d,(])'),
            ('noncurrent_liabilities',r'^\s*Total Non-Current Liabilities\b'),('current_liabilities',r'^\s*Total Current Liabilities\b')]:
            values[metric]=row_amount(pages[6],label,2,0)
        values['net_operating_cash_flow']=row_amount(pages[7],r'Net cash flows from/\(used in\) operating activities\s*\(A\)',2,0)
    return values


def ocr_text(source,recipe):
    verified_bytes(ROOT,recipe['render']);expected=verified_bytes(ROOT,recipe['text'])
    with TemporaryDirectory() as tmp:
        prefix=Path(tmp)/'page'
        subprocess.run(['pdftoppm','-f',str(recipe['page']),'-l',str(recipe['page']),'-singlefile','-scale-to',str(recipe['scale_to']),
            '-png',str(ROOT/source['local_path']),str(prefix)],check=True,capture_output=True)
        image=prefix.with_suffix('.png').read_bytes()
        if hashlib.sha256(image).hexdigest()!=recipe['render']['sha256']:raise ValueError('OCR render reconstruction changed')
        raw=subprocess.run(['tesseract',str(prefix.with_suffix('.png')),'stdout','--psm',str(recipe['psm'])],check=True,capture_output=True).stdout
    if raw!=expected:raise ValueError('OCR output changed; explicit re-review required')
    return raw.decode()


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);records=[];inputs=[descriptor(REVIEW)]
    if len(review['targets'])!=11:raise ValueError('Wrong KEI target set')
    for source in review['sources']:
        profile=PROFILES[source['id']]
        if source['sha256']!=profile['sha']:raise ValueError('Wrong KEI original')
        verified_bytes(ROOT,source);renders=[r for r in review['visual_renders'] if r['source_id']==source['id']]
        if sorted(r['pdf_page_1_based'] for r in renders)!=profile['pages']:raise ValueError('Missing KEI visual source pages')
        for render in renders:verified_bytes(ROOT,render)
        pages={page:subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',str(ROOT/source['local_path']),'-'],
            check=True,capture_output=True,text=True).stdout for page in profile['pages']}
        recipes=[r for r in review['ocr_recipes'] if r['source_id']==source['id']]
        for recipe in recipes:pages[recipe['page']]=ocr_text(source,recipe);inputs.extend([recipe['render'],recipe['text']])
        values=parse_pages(pages,profile);targets=[r for r in review['targets'] if json.loads(r['observation']['payload_json'])['source_id']==source['id']]
        if len(targets)!=len(values):raise ValueError('KEI selected targets/source values differ')
        for target in targets:
            row=target['observation'];p=json.loads(row['payload_json']);metric=p['metric'];instant=metric in ['total_assets','total_equity','noncurrent_liabilities','current_liabilities']
            start=None if instant else profile['start'];kind='instant' if instant else profile['kind']
            if (row['entity_ref']!='pilot:KEI' or p['source_sha256']!=source['sha256'] or p['statement_basis']!='consolidated' or
                p['period_start']!=start or p['period_end']!=profile['end'] or p['reported_unit']!='INR million' or
                Decimal(p['value_inr_crore'])!=Decimal(values[metric]) or not target['original_sources'] or
                any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):raise ValueError('KEI target/source/value/scope mismatch')
            metadata={'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS',
                'period_kind':kind,'period_start':start,'period_end':profile['end']}
            payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':metric,
                'value_inr_crore':values[metric],'reviewed_metadata':metadata,'source_sha256':source['sha256'],'source_url':source['url'],
                'pdf_page_1_based':p['pdf_page_1_based'],'classification_basis':'Research non-financial model from disclosed Cables & Wires / EPC operating segments; source-specific Ind AS and dates independently checked.',
                'model_is_research_classification':True,'definition_reviewed':False,'reported_unit':'INR million',
                'reading_method':'reproduced_OCR_and_visual_review' if recipes else 'PDF_text_and_visual_review',
                'public_available_at':None,'point_in_time_ready':False,'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
            records.append({'entity_ref':'pilot:KEI','natural_key':'metadata-review:'+row['observation_key'],'payload':payload,
                'target':target,'quality':['stored_metadata_unchanged','exact_million_unit_and_period_column','uncertified_publication']})
        inputs.extend([source,*renders])
    if len({r['payload']['observation_key'] for r in records})!=11:raise ValueError('Duplicate KEI targets')
    return {'sources':review['sources'],'candidate_reviewed_at':review['reviewed_at'],'inputs':inputs,'records':records}


if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0},indent=2))
