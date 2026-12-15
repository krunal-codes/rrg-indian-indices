"""Exact consolidated NBFC line-item definitions, without industrial cash scoring."""
from decimal import Decimal
import json
import re
import subprocess
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from dvmg_definition_claims import SCOPE_FIELDS
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/bajfinance-definition-review'
PLAN=DIRECTORY/'review-plan.json'
REVIEW=DIRECTORY/'review.json'
SHA='2c28901f844de2daa482bd88f2c31ac41106587f955b6211eac970fbee3a2777'
PAGES=[13,14,15,16,19]
NUMBER=r'(?:\([\d,]+\.\d{2}\)|[\d,]+\.\d{2}|-)'
SPECS={
 'interest_income':(15,'Interest income','Reported consolidated NBFC annual interest income; one component of operating revenue, not total income or net interest income.'),
 'revenue_from_operations':(15,'Total revenue from operations','Reported consolidated NBFC operating revenue comprising interest, fees/commission, fair-value gains, services, derecognised-loan income and other operating income; excludes other income.'),
 'other_income':(15,'Other income','Reported annual consolidated other income, separately added to operating revenue; not other operating income.'),
 'total_income':(15,'Total income','Reported consolidated operating revenue plus other income, before expenses; not net interest income.'),
 'profit_before_exceptional_items_and_tax':(15,'Profit before exceptional items and tax','Reported consolidated annual profit including the presented share of associates, before the signed exceptional item and tax.'),
 'exceptional_items_signed':(15,'Exceptional items','Reported exceptional item with its source sign retained. The parenthesized current item is deducted when bridging pre-exceptional profit to profit before tax.'),
 'profit_before_tax':(15,'Profit before tax','Reported annual consolidated profit after the signed exceptional item and before total tax expense.'),
 'tax_expense':(15,'Total tax expense','Reported consolidated current-year tax, earlier-year current-tax adjustment and deferred-tax credit/charge combined with their presented signs.'),
 'profit_after_tax':(15,'Profit after tax','Reported consolidated group profit after total tax expense, including NCI; excludes OCI and differs from owners-only profit.'),
 'profit_attributable_to_parent':(16,"Owner's of the Company",'Reported annual consolidated profit after tax attributable to owners of the Company, from the profit-attribution block; excludes NCI and OCI.'),
 'profit_attributable_to_non_controlling_interests':(16,'Non-controlling interest','Reported annual consolidated after-tax profit attributable to NCI, from the profit-attribution block; excludes the OCI and comprehensive-income attribution blocks.'),
 'total_assets':(13,'Total assets','Reported consolidated financial plus non-financial assets at the balance-sheet date.'),
 'financial_liabilities':(13,'Unlabelled total beneath Financial liabilities','Reported consolidated financial-liability subtotal: derivatives, trade/other payables, debt securities, other borrowings, deposits, subordinated liabilities and other financial liabilities. Excludes non-financial liabilities and equity; not a total-debt alias.'),
 'non_financial_liabilities':(14,'Unlabelled total beneath Non-financial liabilities','Reported consolidated current-tax liabilities, provisions and other non-financial liabilities subtotal; excludes financial liabilities and equity.'),
 'total_equity':(14,'Total Equity','Reported consolidated total equity including owners equity and the separately presented non-controlling interest; not owners-only equity.'),
 'cash_flow_from_operations':(19,'Net cash used in operating activities (I)','Reported signed consolidated annual net operating cash after actual operating interest inflows/finance-cost outflows, lending working-capital movements and income tax. Negative source amount is retained; no industrial-company cash-quality interpretation is certified.'),
}


def number(value):
    if value=='-':return None
    return -Decimal(value[1:-1].replace(',','')) if value.startswith('(') else Decimal(value.replace(',',''))


def row(text,label):
    matches=re.findall(r'(?m)^\s*'+re.escape(label)+r'(?:\s+\d+)?\s+('+NUMBER+r')\s+('+NUMBER+r')\s*$',text)
    if len(matches)!=1:raise ValueError('Missing/ambiguous NBFC row: '+label)
    return [number(v) for v in matches[0]]


def pairs(text):
    found=[re.search(r'(?:^|\s)('+NUMBER+r')\s+('+NUMBER+r')\s*$',line) for line in text.splitlines()]
    return [[number(m[1]),number(m[2])] for m in found if m]


def totals(text):
    return [[number(a),number(b)] for a,b in re.findall(r'(?m)^\s*('+NUMBER+r')\s+('+NUMBER+r')\s*$',text)]


def add(*items):return [sum(x) for x in zip(*items)]
def subtract(a,b):return [x-y for x,y in zip(a,b)]


def parse_pages(pages):
    for p in PAGES:
        t=pages[p]
        if not all(x in t for x in ['Consolidated','in crore','2026','2025']):raise ValueError('Wrong NBFC consolidated year/unit header')
        if not re.search(r'2026\s+2025',t):raise ValueError('Wrong NBFC year column order')
    if any('As at 31 March' not in pages[p] for p in [13,14]) or any('For the year ended 31 March' not in pages[p] for p in [15,16,19]):raise ValueError('Wrong NBFC instant/duration headings')
    bs,eq,pl,attr,cash=[pages[p] for p in PAGES];checks={}
    def check(name,left,right):
        if left!=right:raise ValueError('NBFC arithmetic mismatch: '+name)
        checks[name]={'current_inr_crore':str(left[0]),'comparative_inr_crore':str(left[1]),'matches':True}
    unlabelled=totals(bs)
    if len(unlabelled)!=3 or len(totals(eq))!=1:raise ValueError('Changed reviewed unlabelled liability layout')
    fa=pairs(bs.split('Financial assets')[1].split('Non-financial assets')[0])
    nfa=pairs(bs.split('Non-financial assets')[1].split('Total assets')[0])
    fl=pairs(bs.split('Financial liabilities')[1])
    nfl=pairs(eq.split('Non-financial liabilities')[1].split('Equity')[0])
    if [len(x) for x in [fa,nfa,fl,nfl]]!=[8,9,11,4]:raise ValueError('Changed NBFC component layout')
    for name,components,total in [('financial_assets',fa,unlabelled[0]),('non_financial_assets',nfa,unlabelled[1]),('financial_liabilities',fl,unlabelled[2]),('non_financial_liabilities',nfl,totals(eq)[0])]:
        check(name+'_component_total',add(*components[:-1]),total)
    check('assets_by_class',add(unlabelled[0],unlabelled[1]),row(bs,'Total assets'))
    check('owners_equity',add(row(eq,'Equity share capital'),row(eq,'Other equity')),row(eq,'Equity attributable to owners of the Company'))
    check('equity_including_nci',add(row(eq,'Equity attributable to owners of the Company'),row(eq,'Non-controlling interest')),row(eq,'Total Equity'))
    check('assets_liabilities_equity',add(unlabelled[2],totals(eq)[0],row(eq,'Total Equity')),row(bs,'Total assets'))
    check('printed_liabilities_equity_total',row(eq,'Total liabilities and equity'),row(bs,'Total assets'))
    revenue_labels=['Interest income','Fees and commission income','Net gain on fair value changes','Sale of services','Income on derecognised (assigned) loans','Other operating income']
    check('operating_revenue_components',add(*(row(pl,x) for x in revenue_labels)),row(pl,'Total revenue from operations'))
    check('income',add(row(pl,'Total revenue from operations'),row(pl,'Other income')),row(pl,'Total income'))
    check('pre_exception_profit',add(subtract(row(pl,'Total income'),row(pl,'Total expenses')),row(pl,'Share of profit/(loss) from associates')),row(pl,'Profit before exceptional items and tax'))
    exceptional=row(pl,'Exceptional items')
    if exceptional[0] is None or exceptional[0]>=0 or exceptional[1] is not None:raise ValueError('Changed signed exceptional item or comparative marker')
    if row(pl,'Profit before exceptional items and tax')[0]+exceptional[0]!=row(pl,'Profit before tax')[0] or row(pl,'Profit before exceptional items and tax')[1]!=row(pl,'Profit before tax')[1]:raise ValueError('Exceptional profit bridge failed')
    checks['exceptional_item']={'signed_current_inr_crore':str(exceptional[0]),'comparative_printed_marker':'-','comparative_financial_zero_inferred':False}
    check('total_tax',add(row(pl,'Current year'),row(pl,'Earlier years'),row(pl,'Deferred tax (credit)/charge')),row(pl,'Total tax expense'))
    check('group_profit',subtract(row(pl,'Profit before tax'),row(pl,'Total tax expense')),row(pl,'Profit after tax'))
    section=attr.split('Profit after tax attributable to')
    if len(section)!=2:raise ValueError('Missing exact profit-attribution block')
    profit_block=section[1].split('Other comprehensive income attributable to')[0]
    parent=row(profit_block,"Owner's of the Company");nci=row(profit_block,'Non-controlling interest')
    check('profit_owner_plus_nci',add(parent,nci),row(pl,'Profit after tax'))
    check('profit_plus_oci',add(row(pl,'Profit after tax'),row(pl,'Total other comprehensive income for the year (net of tax)')),row(pl,'Total comprehensive income'))
    operating=cash.split('(I)',1)[1].split('(II)',1)[0]
    subtotals=totals(operating)
    if len(subtotals)!=2:raise ValueError('Changed NBFC operating subtotal layout')
    before_actual=operating.split('Cash inflow from interest on loans')[0]
    adjustments=pairs(before_actual)
    if len(adjustments)!=13:raise ValueError('Changed operating adjustment rows')
    check('operating_adjustments',add(*adjustments[:-1]),subtotals[0])
    check('actual_interest_and_finance_flows',add(subtotals[0],row(operating,'Cash inflow from interest on loans'),row(operating,'Cash inflow from interest on investments'),row(operating,'Cash inflow from servicing of assigned loans'),row(operating,'Cash outflow towards finance cost')),row(operating,'Cash generated from operation before working capital changes'))
    wc=pairs(operating.split('Working capital changes:')[1].split('Income tax paid (net of refunds)')[0])
    if len(wc)!=13:raise ValueError('Changed lending working-capital layout')
    check('lending_working_capital',add(*wc[:-1]),subtotals[1])
    check('net_operating_cash_after_tax',add(row(operating,'Cash generated from operation before working capital changes'),subtotals[1],row(operating,'Income tax paid (net of refunds)')),row(operating,'Net cash used in operating activities (I)'))
    values={metric:(unlabelled[2][0] if metric=='financial_liabilities' else totals(eq)[0][0] if metric=='non_financial_liabilities' else parent[0] if metric=='profit_attributable_to_parent' else nci[0] if metric=='profit_attributable_to_non_controlling_interests' else row(pages[page],label)[0]) for metric,(page,label,_) in SPECS.items()}
    return {k:str(v) for k,v in values.items()},checks


def evidence():
    plan=json.loads(PLAN.read_text());utc(plan['reviewed_at']);source=plan['source']
    if source['sha256']!=SHA or plan['entity_ref']!='pilot:BAJFINANCE':raise ValueError('Wrong NBFC original source')
    verified_bytes(ROOT,source)
    if sorted(r['pdf_page_1_based'] for r in plan['visual_renders'])!=PAGES:raise ValueError('Missing NBFC full-page review')
    for r in plan['visual_renders']:verified_bytes(ROOT,r)
    pages={p:subprocess.run(['pdftotext','-f',str(p),'-l',str(p),'-layout',str(ROOT/source['local_path']),'-'],check=True,capture_output=True,text=True).stdout for p in PAGES}
    values,diagnostics=parse_pages(pages);records=[]
    if len(plan['targets'])!=16:raise ValueError('Wrong NBFC target count')
    for target in plan['targets']:
        old=target['observation'];f=json.loads(old['payload_json']);metric=f['metric'];page,label,definition=SPECS[metric]
        scope={k:f.get(k) for k in SCOPE_FIELDS};instant=page in [13,14]
        if (old['entity_ref']!='pilot:BAJFINANCE' or f['source_sha256']!=SHA or f.get('metric_definition') is not None or f['reported_unit']!='INR crore'
            or f['pdf_page_1_based']!=page or f['statement_basis']!='consolidated' or f['accounting_model']!='nbfc' or f['accounting_regime']!='Ind AS'
            or f['period_kind']!=('instant' if instant else 'annual') or f['period_start']!=(None if instant else '2025-04-01') or f['period_end']!='2026-03-31'
            or Decimal(f['value_inr_crore'])!=Decimal(values[metric]) or not target['original_sources']):raise ValueError('NBFC target/value/scope changed')
        payload={'record_type':'financial_definition_claim','observation_key':old['observation_key'],'metric':metric,'stored_definition':None,
            'stored_scope':scope,'reviewed_scope':scope,'source_label':label,'reviewed_definition':definition,'value_inr_crore':values[metric],
            'source_sha256':SHA,'source_url':source['url'],'pdf_page_1_based':page,'reported_unit':'INR crore',
            'global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,'historical_uniformity_certified':False,
            'original_record_rewrite_allowed':False,'public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:BAJFINANCE','natural_key':'definition-review:'+old['observation_key'],'payload':payload,
            'target':{'observation':old,'original_sources':target['original_sources']},'quality':['NBFC_scope_only','stored_definition_unchanged','no_global_alias','uncertified_publication']})
    if {r['payload']['metric'] for r in records}!=set(SPECS):raise ValueError('Wrong NBFC target set')
    return {'sources':[source],'inputs':[source,descriptor(PLAN),*plan['visual_renders']],'records':records,'source_diagnostics':diagnostics}


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);expected=evidence()
    if review.get('schema_version')!=1 or any(review.get(k)!=v for k,v in expected.items()):raise ValueError('NBFC definition review mismatch')
    return {'sources':expected['sources'],'candidate_reviewed_at':review['reviewed_at'],'inputs':[*expected['inputs'],descriptor(REVIEW)],'records':expected['records'],'source_diagnostics':expected['source_diagnostics']}

if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0}))
