"""APAR quarter line-item endpoints; original and later comparative stay separate."""
from decimal import Decimal
import json
import re
import subprocess
import audit_dvmg_apar_quarterly_metadata as metadata
from dvmg_store import ROOT,utc
from dvmg_definition_claims import SCOPE_FIELDS
from import_dvmg_tcs_window import descriptor

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/apar-quarterly-definition-review'
REVIEW=DIRECTORY/'review.json'


def values_before(text,label,count,occurrence=None,*,allow_reviewed_sales_gap=False):
    lines=[line for line in text.splitlines() if re.search(label,line)]
    if occurrence is None:
        if len(lines)!=1:raise ValueError('Missing/ambiguous quarterly definition row')
        line=lines[0]
    else:
        if len(lines)!=3:raise ValueError('Changed owners profit/OCI/comprehensive layout')
        line=lines[occurrence]
    prefix=re.split(label,line,maxsplit=1)[0]
    values=re.findall(r'(?<![\w.])\(?-?[\d,]+\.\d{2}\)?',prefix)
    if len(values)!=count:
        if not (allow_reviewed_sales_gap and count==6 and len(values)==5 and 'o,5a6.az' in text):
            raise ValueError('Wrong consolidated column count')
        # Exact original Q2 native-text defect in a non-selected comparative
        # sales cell. Only the visually checked first cell is used below; the
        # defective cell is not repaired or used as a comparative value.
    return [(-Decimal(v[1:-1].replace(',','')) if v.startswith('(') else Decimal(v.replace(',',''))) for v in values]


def diagnostics(text,count):
    def row(label,occurrence=None):return values_before(text,label,count,occurrence)
    revenue=row('Revenue from operations')[0];sales=values_before(text,r'\bSales\b',count,allow_reviewed_sales_gap=True)[0];operating=row('Other operating income')[0]
    other=row('Other income')[0];total=row('Total income')[0]
    profit=row('Profit after tax')[0];pretax=row(r'Profit before tax \(9\+10\)')[0]
    current_tax=row('Current tax(?! in respect)')[0];deferred=row('Deferred tax')[0]
    owners=row(r'Owners of\s*the Company',0);oci=row(r'Owners of\s*the Company',1);comprehensive=row(r'Owners of\s*the Company',2)
    if sales+operating!=revenue or revenue+other!=total or pretax-current_tax-deferred!=profit or owners[0]!=profit or profit+oci[0]!=comprehensive[0]:
        raise ValueError('Quarter endpoint arithmetic mismatch')
    nci=[line for line in text.splitlines() if re.search('Non-controlling interest',line,re.I)]
    if len(nci)!=3:raise ValueError('Changed NCI attribution layout')
    prefix=re.split('Non-controlling interest',nci[0],flags=re.I)[0]
    if re.findall(r'^\s*(\S+)',prefix)!=['-']:raise ValueError('Expected reviewed non-numeric NCI marker')
    if re.search(r'\d+\.\d{2}',prefix):raise ValueError('Unexpected numeric NCI amount')
    # Earlier-years current-tax row has no current-column number in the source;
    # never turn that marker into a stored or inferred financial amount.
    earlier=[line for line in text.splitlines() if re.search(r'Current [tf]ax in respect of earlier years',line)]
    if len(earlier)!=1 or earlier[0].strip().split()[0] not in ['.','-']:raise ValueError('Changed earlier-years tax marker')
    return {'current_revenue_sales_plus_operating_income_matches':True,'current_total_income_matches':True,
        'current_profit_after_printed_tax_matches':True,'current_owner_profit_matches_group':True,
        'current_profit_plus_oci_matches_comprehensive':True,'printed_nci_marker':'-',
        'earlier_year_tax_current_column':'no_numeric_amount_printed','missing_markers_converted_to_financial_zero':False,
        'comparative_sales_native_text_unreliable':count==6 and 'o,5a6.az' in text,
        'comparative_sales_repair_allowed':False,
        'owner_profit_columns':[str(v) for v in owners],'owner_oci_columns':[str(v) for v in oci],
        'owner_comprehensive_columns':[str(v) for v in comprehensive]}


def evidence():
    base=metadata.reconstruct();sources={s['sha256']:s for s in base['sources']};diags={};records=[]
    for source in base['sources']:
        text=subprocess.run(['pdftotext','-f','3','-l','3','-layout',str(ROOT/source['local_path']),'-'],check=True,capture_output=True,text=True).stdout
        diags[source['id']]=diagnostics(text,metadata.PROFILES[source['id']]['columns'])
    q1,q2=diags['apar-q1'],diags['apar-q2']
    if q1['owner_profit_columns'][0]!=q2['owner_profit_columns'][1]:raise ValueError('Selected original/comparative Q1 PAT changed')
    diags['cross_filing_June_OCI']={'original_Q1_inr_crore':q1['owner_oci_columns'][0],
        'later_Q2_comparative_inr_crore':q2['owner_oci_columns'][1],
        'difference_inr_crore':str(Decimal(q2['owner_oci_columns'][1])-Decimal(q1['owner_oci_columns'][0])),
        'status':'unreconciled_non_target_cross_filing_difference','replacement_or_normalization_allowed':False}
    for old in base['records']:
        target=old['target'];row=target['observation'];f=json.loads(row['payload_json']);p=old['payload'];source=sources[p['source_sha256']]
        if f.get('metric_definition') is not None:raise ValueError('Unexpected original quarter definition')
        if f['metric']=='revenue_from_operations':
            label='Revenue from operations (1+2)';definition='Reported consolidated revenue for the selected quarter, comprising sales plus other operating income and excluding separately presented other income. Half-year, annual and standalone columns are excluded.'
        elif f['metric']=='profit_after_tax':
            label='Profit after tax (11-12)';definition='Reported consolidated group profit after tax for the selected quarter, after the presented share of associates and before OCI. The separately presented owners attribution remains a distinct line and metric.'
        else:
            label='Owners of the Company - profit attribution';definition='Reported quarter consolidated profit attributable to owners of the Company, excluding the separately presented non-controlling-interest attribution. Equal reported group profit does not authorize merging the two metrics.'
        payload={'record_type':'financial_definition_claim','observation_key':row['observation_key'],'metric':f['metric'],
            'stored_definition':None,'stored_scope':{k:f.get(k) for k in SCOPE_FIELDS},'reviewed_scope':p['reviewed_metadata'],
            'source_label':label,'reviewed_definition':definition,'value_inr_crore':p['value_inr_crore'],
            'source_sha256':source['sha256'],'source_url':source['url'],'pdf_page_1_based':3,'reported_unit':'INR crore',
            'global_alias_merge_allowed':False,'uniform_feature_inputs_certified':False,'historical_uniformity_certified':False,
            'original_record_rewrite_allowed':False,'public_available_at':None,'point_in_time_ready':False}
        records.append({'entity_ref':'pilot:APARINDS','natural_key':'definition-review:'+row['observation_key'],
            'payload':payload,'target':target,'quality':['quarter_column_only','parent_group_metrics_separate','cross_filing_OCI_unreconciled','uncertified_publication']})
    return {'sources':base['sources'],'inputs':base['inputs'],'records':records,'source_diagnostics':diags}


def reconstruct():
    review=json.loads(REVIEW.read_text());utc(review['reviewed_at']);expected=evidence()
    if review.get('schema_version')!=1 or any(review.get(k)!=v for k,v in expected.items()):raise ValueError('Quarterly definition source review mismatch')
    return {'sources':expected['sources'],'candidate_reviewed_at':review['reviewed_at'],
        'inputs':[*expected['inputs'],descriptor(REVIEW)],'records':expected['records'],'source_diagnostics':expected['source_diagnostics']}

if __name__=='__main__':print(json.dumps({'reconstructed_claims':len(reconstruct()['records']),'new_financials':0}))
