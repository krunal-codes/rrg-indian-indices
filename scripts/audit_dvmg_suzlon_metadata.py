"""Five Suzlon metadata annotations, bound to original results and filed auditors."""
from decimal import Decimal
import json
import re
import subprocess
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/suzlon-metadata-review'
REVIEW=DIRECTORY/'review.json'
ANNUAL='c807764cf7fe69e9115fbf6c083071cf9510b07c9e8c25aacbd9eb024540b918'
QUARTER='41ed25f39ae79c39f7a4125cc963e569f54c3e69b9e0ed5dd8827e2e0983c26c'
AUDITS={'annual':'690874fde6826e6d65137928e004181974c4fee83835ced3a2d47ce78ac2e4bb',
    'q2':'84cab91dbca0bb0869e9458c38482a41b1b821bc2cb05e812d35d48db1596b60'}


def folded(text):return re.sub(r'\s+','',text).lower()


def row_value(text,label,count,index):
    matches=re.findall(r'(?m)^\s*'+label+r'\s{2,}(.+)$',text)
    if len(matches)!=1:raise ValueError('Missing/ambiguous Suzlon source row')
    cells=re.split(r'\s{2,}',matches[0].strip())
    if len(cells)!=count:raise ValueError('Wrong Suzlon source column count')
    value=re.sub(r'[\s,]','',cells[index])
    if not re.fullmatch(r'\d+\.\d{2}',value):raise ValueError('Malformed selected Suzlon value')
    return str(Decimal(value))


def check_auditor(text,kind):
    t=folded(text)
    tokens=['Suzlon Energy','Indian Accounting Standards','133','Consolidated Annual Financial Results','year ended 31 March 2026'] if kind=='annual' else [
        'Suzlon Energy','Indian Accounting Standard 34','Ind AS 34','Consolidated Unaudited Quarterly Financial Results','quarter ended 30 September 2026','1 April2026 to 30 September2026']
    if not all(folded(x) in t for x in tokens):raise ValueError('Wrong consolidated Suzlon auditor framework/period')


def parse_pages(pages,auditors):
    for kind in ['annual','q2']:check_auditor(auditors[kind],kind)
    values={}
    for kind,count,index,heading in [('annual',5,3,'QUARTER AND YEAR ENDED MARCH 31, 2026'),('q2',6,0,'QUARTER AND HALF YEAR ENDED SEPTEMBER 30, 2026')]:
        p=pages[kind,1];t=folded(p)
        if not all(folded(x) in t for x in ['SUZLON ENERGY LIMITED','CONSOLIDATED FINANCIAL RESULTS',heading,'in crores']):raise ValueError('Wrong Suzlon results scope/date/unit')
        header=p.split('Income')[0]
        # Preserve and explicitly bind the reviewed five/six-column year order.
        # Native text renders the annual prior-year digit 5 as S; only this
        # heading glyph is normalized, never a financial value.
        h=re.sub(r'\s+','',header).replace('202S','2025')
        years=re.findall(r'20(?:25|26)',h)
        expected=['2026','2025','2025','2026','2025'] if kind=='annual' else ['2026','2026','2025','2026','2025','2026']
        months=re.findall(r'(March31|December31|September30|June30),',h)
        expected_months=['March31','December31','March31','March31','March31'] if kind=='annual' else ['September30','June30','September30','September30','September30','March31']
        if years[-count:]!=expected or months[-count:]!=expected_months:raise ValueError('Wrong Suzlon column date order')
        values[kind,'revenue_from_operations']=row_value(p,r'a\) Revenue from operations',count,index)
        values[kind,'profit_after_tax']=row_value(p,r'7\s+Net profit after tax\s*\(\s*5\s*-\s*6\)',count,index)
    cash=pages['annual',6];t=folded(cash)
    if not all(folded(x) in t for x in ['Statement of cashflows','Standalone','Consolidated','Year ended','March 31,','2026','2025','in crores']):raise ValueError('Wrong Suzlon annual cash-flow scope')
    values['annual','net_operating_cash_flow']=row_value(cash,r'Net cash \(used in\)/ generated from operating activities - A',4,2)
    if 'Wind Turbine Generator' not in pages['annual',4] or 'Renewable Energy Solutions' not in pages['q2',4]:raise ValueError('Missing current-period model evidence')
    return values


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at'])
    sources={s['sha256']:s for s in review['sources']};frameworks=review['framework_sources']
    if set(sources)!={ANNUAL,QUARTER} or {k:v['sha256'] for k,v in frameworks.items()}!=AUDITS:raise ValueError('Wrong Suzlon exact source set')
    for s in [*sources.values(),*frameworks.values()]:verified_bytes(ROOT,s)
    for r in review['visual_renders']:verified_bytes(ROOT,r)
    expected_renders={(ANNUAL,1),(ANNUAL,4),(ANNUAL,6),(QUARTER,1),(QUARTER,4),(AUDITS['annual'],13),(AUDITS['q2'],18)}
    if {(r['source_sha256'],r['pdf_page_1_based']) for r in review['visual_renders']}!=expected_renders:raise ValueError('Missing Suzlon source renders')
    def page(source,n):return subprocess.run(['pdftotext','-f',str(n),'-l',str(n),'-layout',str(ROOT/source['local_path']),'-'],check=True,capture_output=True,text=True).stdout
    pages={(kind,n):page(sources[sha],n) for kind,sha,ns in [('annual',ANNUAL,[1,4,6]),('q2',QUARTER,[1,4])] for n in ns}
    auditors={k:page(frameworks[k],13 if k=='annual' else 18) for k in frameworks}
    # The complete audit/review attachments contain exactly the same statements.
    for kind,old_page,new_page in [('annual',1,2),('annual',6,7),('q2',1,9)]:
        if folded(pages[kind,old_page])!=folded(page(frameworks[kind],new_page)):raise ValueError('Suzlon original/BSE statement mismatch')
    values=parse_pages(pages,auditors);records=[]
    if len(review['targets'])!=5:raise ValueError('Wrong Suzlon target count')
    for target in review['targets']:
        row=target['observation'];p=json.loads(row['payload_json']);kind='annual' if p['source_sha256']==ANNUAL else 'q2';source=sources[p['source_sha256']]
        start,end=('2025-04-01','2026-03-31') if kind=='annual' else ('2026-07-01','2026-09-30')
        if (row['entity_ref']!='pilot:SUZLON' or p['statement_basis']!='consolidated' or p['period_start']!=start or p['period_end']!=end
            or p['reported_unit']!='INR crore' or p['pdf_page_1_based']!=(6 if p['metric']=='net_operating_cash_flow' else 1)
            or Decimal(p['value_inr_crore'])!=Decimal(values[kind,p['metric']]) or not target['original_sources']
            or any(p.get(k) for k in ['accounting_model','accounting_regime','period_kind'])):raise ValueError('Old Suzlon target/value/scope mismatch')
        payload={'record_type':'financial_metadata_claim','observation_key':row['observation_key'],'metric':p['metric'],
            'value_inr_crore':values[kind,p['metric']],'reviewed_metadata':{'statement_basis':'consolidated','accounting_model':'non_financial','accounting_regime':'Ind AS' if kind=='annual' else 'Ind AS 34','period_kind':'annual' if kind=='annual' else 'quarter','period_start':start,'period_end':end},
            'source_sha256':source['sha256'],'source_url':source['url'],'pdf_page_1_based':p['pdf_page_1_based'],
            'metadata_source_url':frameworks[kind]['source_url'],'framework_pdf_page_1_based':13 if kind=='annual' else 18,
            'classification_basis':'Research non-financial model from current-period wind/renewable solutions, maintenance and foundry/forging segment disclosure. Framework comes from separate consolidated audit/review, matched to original statement.',
            'model_is_research_classification':True,'definition_reviewed':False,'public_available_at':None,'point_in_time_ready':False,'historical_uniformity_certified':False,'original_record_rewrite_allowed':False}
        records.append({'entity_ref':'pilot:SUZLON','natural_key':'metadata-review:'+row['observation_key'],'payload':payload,'target':target,'quality':['stored_metadata_unchanged','exact_statement_framework_match','uncertified_publication']})
    if len({(r['payload']['source_sha256'],r['payload']['metric']) for r in records})!=5:raise ValueError('Duplicate Suzlon target')
    return {'sources':list(sources.values()),'candidate_reviewed_at':review['reviewed_at'],'inputs':[*sources.values(),*frameworks.values(),descriptor(REVIEW),*review['visual_renders']],'records':records}

if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0}))
