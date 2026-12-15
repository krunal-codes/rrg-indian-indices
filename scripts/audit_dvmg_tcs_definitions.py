"""Bounded, offline PDF/BSE definition review; candidate claims only, no admission."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess

from audit_dvmg_exchange_sample import InlineNumbers,inline_number
from audit_dvmg_membership import verified_bytes
import audit_dvmg_tcs_window as window
from dvmg_store import ROOT,EvidenceStore,now,utc
from dvmg_pilot import preserve
from import_dvmg_tcs_window import BATCH

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/tcs-definitions'
REVIEW=DIRECTORY/'review.json'
SPECS=[
    ('RevenueFromOperations',168,'Revenue from operations',r'Revenue from operations\s+12\s+([\d,]+)\s+([\d,]+)',
     'Reported consolidated revenue from operations, excluding the separately presented other income line.'),
    ('ProfitLossForPeriod',168,'PROFIT FOR THE YEAR',r'PROFIT FOR THE YEAR\s+([\d,]+)\s+([\d,]+)',
     'Reported consolidated profit after tax including non-controlling interests; not owners-only profit or comprehensive income.'),
    ('ProfitOrLossAttributableToOwnersOfParent',168,'Shareholders of the Company',
     r'Profit for the year attributable to:\s+Shareholders of the Company\s+([\d,]+)\s+([\d,]+)',
     'Reported share of annual consolidated profit attributable to shareholders of the Company, excluding non-controlling interests.'),
    ('CashFlowsFromUsedInOperatingActivities',173,'Net cash flows generated from operating activities',
     r'Net cash flows generated from operating activities\s+([\d,]+)\s+([\d,]+)',
     'Reported net operating cash flow after taxes paid net of refunds; not the earlier cash-generated subtotal.'),
    ('Assets',167,'TOTAL ASSETS',r'TOTAL ASSETS\s+([\d,]+)\s+([\d,]+)',
     'Reported consolidated total assets at the balance-sheet date, covering current and non-current assets.')]


def pair(text,pattern):
    matches=re.findall(pattern,' '.join(text.split()))
    if len(matches)!=1:raise ValueError('Missing or ambiguous reviewed PDF row')
    return [str(Decimal(value.replace(',',''))) for value in matches[0]]


def pdf_pages(source):
    verified_bytes(ROOT,source)
    pages={}
    for page in (167,168,173):
        text=subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-layout','-enc','UTF-8',
            str(ROOT/source['local_path']),'-'],check=True,capture_output=True,text=True).stdout
        if 'Consolidated' not in text or 'crore' not in text or '2026' not in text or '2025' not in text:
            raise ValueError('Missing PDF basis/unit/year headings')
        pages[page]=text
    return pages


def diagnostics(text,raw,context):
    parser=InlineNumbers();parser.feed(raw.decode('utf-8'))
    wanted=['CashFlowsFromUsedInOperations','InterestReceivedClassifiedAsOperatingActivities',
        'DividendsReceivedClassifiedAsOperatingActivities','IncomeTaxesPaidRefundClassifiedAsOperatingActivities']
    values={}
    for concept in wanted:
        facts=[(a,t) for a,t in parser.facts if a.get('name')=='in-capmkt:'+concept and
               a.get('contextref')==context and a.get('unitref')=='INR']
        if len(facts)!=1:raise ValueError('Ambiguous BSE cash-flow diagnostic')
        a,t=facts[0];values[concept]=str(inline_number(t,a)/Decimal(10000000))
    pdf_subtotal=pair(text,r'Cash flows generated from operations\s+([\d,]+)\s+([\d,]+)')[0]
    pdf_tax=pair(text,r'Taxes paid \(net of refunds\)\s+\(([\d,]+)\)\s+\(([\d,]+)\)')[0]
    net=pair(text,SPECS[3][3])[0]
    signed=Decimal(values[wanted[0]])+Decimal(values[wanted[1]])+Decimal(values[wanted[2]])
    if signed!=Decimal(pdf_subtotal) or signed-Decimal(values[wanted[3]])!=Decimal(net):
        raise ValueError('Cash-flow layout reconciliation failed')
    if Decimal(pdf_subtotal)-Decimal(pdf_tax)!=Decimal(net):raise ValueError('PDF after-tax reconciliation failed')
    return {'bse_reported_signed_values_inr_crore':values,'pdf_cash_generated_subtotal_inr_crore':pdf_subtotal,
        'pdf_tax_paid_inr_crore':pdf_tax,'shared_net_operating_cash_flow_inr_crore':net,
        'layout_bridge_matches':True,'production_financial_observations_added':0,
        'note':'BSE subtracts the displayed operating interest/dividend adjustments before tax; the PDF subtotal already reflects them. No subtotal alias is authorized.'}


def reconstruct():
    batch=json.loads(BATCH.read_text())
    manifest_path=ROOT/'research/dvmg/reports/pilot-coverage-extension/artifact-manifest.json'
    manifest=json.loads(manifest_path.read_text())
    pdf=next(a for a in manifest['artifacts'] if a['id']=='tcs-annual-mirror')
    pages=pdf_pages(pdf)
    source_manifest=json.loads((window.DIRECTORY/'network-recovery.json').read_text())
    result=window.reconstruct(source_manifest)
    current=next(r for r in result['rows'] if r['period_end']=='2026-03-31')
    source=current['source'];primary={c['concept']:c for c in current['comparisons']}
    legacy={r['concept']:r for r in batch['reconciliations']};claims=[]
    for concept,page,label,pattern,definition in SPECS:
        values=pair(pages[page],pattern);old=legacy[concept]['legacy']['observation'];p=json.loads(old['payload_json'])
        amount=Decimal(primary[concept]['primary_value_inr'])/Decimal(10000000)
        if amount!=Decimal(values[0]) or amount!=Decimal(p['value_inr_crore']):raise ValueError('PDF/BSE/legacy value mismatch')
        claims.append({'observation_key':old['observation_key'],'stored_metric':p['metric'],
            'stored_metric_definition':p.get('metric_definition'),'source_concept':concept,
            'source_label':label,'reviewed_definition':definition,'pdf_page_1_based':page,
            'pdf_printed_page':{167:196,168:197,173:202}[page],
            'period_start':p['period_start'],'period_end':p['period_end'],'period_kind':p['period_kind'],
            'statement_basis':'consolidated','value_inr_crore':values[0],
            'status':'current_period_line_item_scope_supported',
            'historical_uniformity_certified':False,'original_publication_certified':False})
    cfo=primary['CashFlowsFromUsedInOperatingActivities']
    diag=diagnostics(pages[173],verified_bytes(ROOT,source),cfo['context_id'])
    inputs=[pdf,source]
    for path in (BATCH,manifest_path,window.DIRECTORY/'network-recovery.json'):
        raw=path.read_bytes();inputs.append({'local_path':str(path.relative_to(ROOT)),
            'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    return {'claims':claims,'inputs':inputs,'cash_flow_layout_diagnostic':diag,
        'scope':'Five TCS consolidated FY2026 legacy observations only',
        'pdf_provenance_limit':pdf['provenance_limit'],'uniform_feature_inputs_certified':False,
        'global_alias_merge_allowed':False,'admitted_observations':0}


def validate(review):
    if review['schema_version']!=1:raise ValueError('Unsupported definition review')
    utc(review['reviewed_at'])
    for entry in review['inputs']+review['visual_renders']:verified_bytes(ROOT,entry)
    expected=reconstruct()
    if any(review.get(k)!=v for k,v in expected.items()):raise ValueError('Definition review reconstruction mismatch')
    if sorted(r['pdf_page_1_based'] for r in review['visual_renders'])!=[167,168,173]:
        raise ValueError('Missing visual page review')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','validate'])
    args=parser.parse_args();DIRECTORY.mkdir(exist_ok=True)
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256']
        if args.command=='prepare':
            if REVIEW.exists():raise ValueError('Existing reviewed candidate preserved')
            renders=[]
            for name,page in [('balance',167),('profit',168),('cashflow',173)]:
                raw=(Path('/private/tmp/tcs-definition-review')/(name+'.png')).read_bytes()
                renders.append({**preserve(raw,'.png'),'pdf_page_1_based':page,
                                'review':'Entire page rendered and visually inspected in this session'})
            review={'schema_version':1,'reviewed_at':now(),'visual_renders':renders,**reconstruct()}
            REVIEW.write_text(json.dumps(review,indent=2)+'\n')
        review=json.loads(REVIEW.read_text());validate(review)
        visible={r['observation_key']:r for r in store.query(now(),kind='financial',entity='pilot:TCS')}
        for claim in review['claims']:
            p=json.loads(visible[claim['observation_key']]['payload_json'])
            if p['metric']!=claim['stored_metric'] or Decimal(p['value_inr_crore'])!=Decimal(claim['value_inr_crore']):
                raise ValueError('Stored observation differs from definition review')
        if store.snapshot()['logical_sha256']!=before:raise ValueError('Definition review changed database')
        validation={'checked_at':now(),'claims':len(review['claims']),'database_logical_sha256':before,
                    'database_unchanged':True,'admitted_observations':0,'cash_flow_layout_bridge_passed':True,
                    'provider_calls':0,'provider_payments_inr':0}
        (DIRECTORY/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
        print(json.dumps(validation,indent=2))
    finally:store.close()


if __name__=='__main__':main()
