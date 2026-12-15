"""Six exact-source APAR annual line-item definitions; no global metric aliases."""
from decimal import Decimal
import json
import re
import subprocess
import audit_dvmg_apar_metadata as metadata
from dvmg_store import ROOT,utc
from dvmg_definition_claims import SCOPE_FIELDS
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/apar-annual-definition-review'
REVIEW=DIRECTORY/'review.json'
SPECS={
    'total_assets':('TOTAL ASSETS','Reported consolidated total assets at the balance-sheet date, comprising the presented current and non-current asset totals.'),
    'total_equity':('Total Equity','Reported consolidated total equity comprising equity share capital and other equity. This statement does not separately present an NCI equity attribution; no owners-only alias is certified.'),
    'total_liabilities':('Total liabilities','Reported consolidated current plus non-current liabilities, excluding equity. This is not total debt or total equity and liabilities.'),
    'revenue_from_operations':('Revenue from operations','Reported consolidated annual revenue from operations, excluding the separately presented other income line; not total income.'),
    'profit_after_tax':('Profit for the year','Reported consolidated annual profit after total tax expense and the presented share of associates, before other comprehensive income. No separately presented owners-only profit attribution is certified by this statement.'),
    'net_operating_cash_flow':('Net cash generated from/(used in) operating activities','Reported annual consolidated net operating cash flow under the indirect method, after working-capital changes and tax paid. Interest paid is presented in financing and investment interest received in investing; those lines are not operating-cash-flow aliases.'),
}


def pair(text,label,note=None):
    pattern=re.escape(label)+(r'\s+'+str(note) if note else '')+r'\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})'
    matches=re.findall(pattern,' '.join(text.split()))
    if len(matches)!=1:raise ValueError('Missing/ambiguous definition diagnostic row: '+label)
    return [Decimal(v.replace(',','')) for v in matches[0]]


def diagnostics(pages):
    balance=pages[185];cash=pages[186];checks={}
    def add(name,left,right):
        if left!=right:raise ValueError('APAR definition arithmetic mismatch: '+name)
        checks[name]={'current_inr_crore':str(left[0]),'comparative_inr_crore':str(left[1]),'matches':True}
    def plus(a,b):return [x+y for x,y in zip(a,b)]
    def minus(a,b):return [x-y for x,y in zip(a,b)]
    assets=pair(balance,'TOTAL ASSETS');equity=pair(balance,'Total Equity');liabilities=pair(balance,'Total liabilities')
    add('assets_current_plus_noncurrent',plus(pair(balance,'Total non current assets'),pair(balance,'Total current assets')),assets)
    add('equity_capital_plus_other_equity',plus(pair(balance,'(a) Equity share capital',21),pair(balance,'(b) Other equity',22)),equity)
    add('liabilities_current_plus_noncurrent',plus(pair(balance,'Total non-current liabilities'),pair(balance,'Total current liabilities')),liabilities)
    add('assets_equal_equity_plus_liabilities',plus(equity,liabilities),assets)
    add('revenue_plus_other_income',plus(pair(balance,'Revenue from operations',32),pair(balance,'Other income',33)),pair(balance,'Total Income'))
    add('profit_after_total_tax',minus(pair(balance,'Profit before tax'),pair(balance,'Total tax expenses')),pair(balance,'Profit for the year'))
    profit_oci=plus(pair(balance,'Profit for the year'),pair(balance,'Total other comprehensive income/(loss)'))
    comprehensive=pair(balance,'Total comprehensive income/(loss) for the year')
    difference=minus(comprehensive,profit_oci)
    if difference!=[Decimal('0.01'),Decimal('0.00')]:raise ValueError('Changed printed comprehensive-income difference')
    checks['printed_profit_plus_oci_difference']={'current_inr_crore':str(difference[0]),'comparative_inr_crore':str(difference[1]),
        'status':'source_printed_difference_retained','financial_correction_allowed':False}
    left=cash
    # All intermediate signed operating adjustments, not an inferred subtotal.
    labels=[('Profit before share of profit/(loss) of an associates',1),('Depreciation/amortisation on expense',1),
        ('Losses/(Gains) on account of property, plant and equipment',1),('Interest expenses',1),
        ('Interest incomes on surplus funds',-1),('Provision for doubtful debts/advances (net)',1),
        ('Unrealised exchange loss/(gain)',1),('Equity settled share based payment expense',1),('Profit on sale of investments',-1),
        ('(Increase)/decrease in trade and other receivables',-1),('(Increase)/decrease in inventories',-1),
        ('Increase/(decrease) in trade and other payables',1),('Tax paid',-1)]
    total=[Decimal(0),Decimal(0)]
    for label,_ in labels:
        # Values in this table are parenthesized when deducted. The comparison
        # PP&E item is a gain, unlike the current-year loss.
        pattern=re.escape(label)+r'\s+(\(?[\d,]+\.\d{2}\)?)\s+(\(?[\d,]+\.\d{2}\)?)'
        matches=re.findall(pattern,' '.join(left.split()))
        if len(matches)!=1:raise ValueError('Missing/ambiguous operating adjustment: '+label)
        signed=[-Decimal(v[1:-1].replace(',','')) if v.startswith('(') else Decimal(v.replace(',','')) for v in matches[0]]
        total=plus(total,signed)
    add('net_operating_cash_after_working_capital_and_tax',total,pair(cash,'Net cash generated from/(used in) operating activities'))
    if 'Cash flow from financing activities' not in cash or 'Interest paid' not in cash.split('Cash flow from financing activities')[1] or 'Interest received on investment' not in cash.split('Cash flow from investing activities')[1].split('Cash flow from financing activities')[0]:
        raise ValueError('Missing source-specific interest classification')
    return checks


def evidence():
    base=metadata.reconstruct()
    source=base['sources'][0]
    pages={p:subprocess.run(['pdftotext','-f',str(p),'-l',str(p),'-layout',str(ROOT/source['local_path']),'-'],check=True,capture_output=True,text=True).stdout for p in [185,186]}
    diag=diagnostics(pages);records=[]
    for old in base['records']:
        target=old['target'];row=target['observation'];f=json.loads(row['payload_json']);p=old['payload'];label,definition=SPECS[f['metric']]
        if f.get('metric_definition') is not None:raise ValueError('Unexpected stored APAR definition')
        payload={'record_type':'financial_definition_claim','observation_key':row['observation_key'],'metric':f['metric'],
            'stored_definition':f.get('metric_definition'),'stored_scope':{k:f.get(k) for k in SCOPE_FIELDS},
            'reviewed_scope':p['reviewed_metadata'],'source_label':label,'reviewed_definition':definition,
            'value_inr_crore':p['value_inr_crore'],'source_sha256':source['sha256'],'source_url':source['url'],
            'pdf_page_1_based':p['pdf_page_1_based'],'printed_page':368 if p['pdf_page_1_based']==186 else 366 if f['metric'] in ['total_assets','total_equity','total_liabilities'] else 367,
            'reported_unit':'INR crore','global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,
            'historical_uniformity_certified':False,'original_record_rewrite_allowed':False,'public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:APARINDS','natural_key':'definition-review:'+row['observation_key'],
            'payload':payload,'target':target,'quality':['current_source_line_item_only','stored_definition_unchanged','no_global_alias','uncertified_publication']})
    return {'sources':base['sources'],'inputs':base['inputs'],'records':records,'source_diagnostics':diag}


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);expected=evidence()
    if review.get('schema_version')!=1 or any(review.get(k)!=v for k,v in expected.items()):raise ValueError('APAR definition source review mismatch')
    return {'sources':expected['sources'],'candidate_reviewed_at':review['reviewed_at'],
        'inputs':[*expected['inputs'],descriptor(REVIEW)],'records':expected['records'],'source_diagnostics':expected['source_diagnostics']}

if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0}))
