"""Offline validation of the bounded Nifty 100 additions/removals filing sample."""
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
import json

from audit_dvmg_membership import verified_bytes
from audit_dvmg_revision import parse_instance
from dvmg_store import ROOT, EvidenceStore, now

DIRECTORY = ROOT/'research/dvmg/reports/phase-3/filing-sample'


def envelope(wrapper):
    if wrapper.get('isError'):
        return None, 'tool_unavailable'
    texts=[c['text'] for c in wrapper.get('content',[]) if c['type']=='text']
    if len(texts)!=1: raise ValueError('Ambiguous provider envelope')
    result=json.loads(texts[0])
    if result.get('status')!='success' or result.get('stale') is not False:
        return None,'provider_unavailable_or_stale'
    return result,None


def validate_period(response, isin, basis):
    d=response['data']
    if d.get('isin')!=isin: raise ValueError('Wrong security returned')
    periods=d['periods']
    if d.get('has_more') or d.get('next_cursor') or d.get('truncated') or len(periods)>1:
        raise ValueError('Incomplete or excessive one-period answer')
    if not periods: return None
    p=periods[0]
    if (d.get('statement_type')!=basis or p.get('statement_type')!=basis or
        p.get('basis_fallback') is not False or d.get('statement_scope',{}).get('served')!=basis):
        raise ValueError('Reporting basis mismatch or fallback')
    if (p.get('period_start'),p.get('period_end'),p.get('months'),p.get('flow_basis')) != ('2025-04-01','2026-03-31',12,'annual'):
        raise ValueError('Wrong annual financial window')
    if d.get('currency')!='INR': raise ValueError('Unverified currency')
    return p


class InlineIdentity(HTMLParser):
    """Read text identity fields only; never interpret inline numeric transforms."""
    def __init__(self):
        super().__init__();self.active=None;self.parts=[];self.facts=[]
    def handle_starttag(self,tag,attrs):
        if tag=='ix:nonnumeric':
            if self.active is not None: raise ValueError('Nested inline identity')
            self.active=dict(attrs);self.parts=[]
    def handle_data(self,text):
        if self.active is not None:self.parts.append(text)
    def handle_endtag(self,tag):
        if tag=='ix:nonnumeric' and self.active is not None:
            if self.active.get('continuedat'):raise ValueError('Continued inline text unsupported')
            self.facts.append((self.active.get('name','').split(':')[-1],''.join(self.parts).strip()))
            self.active=None


def unique_text(facts,concept):
    values={value for name,value in facts if name==concept}
    if len(values)!=1:raise ValueError('Missing or conflicting identity field: '+concept)
    return next(iter(values))


def compare_bse(facts,period):
    # Explicit contexts and units, not context IDs or neighbouring quarter columns.
    def get(concept,instant=False):
        matches=[]
        for f in facts:
            if f['aspects']['concept'].split('}')[-1]!=concept:continue
            ctx=f['aspects']['context']
            entity=next(c for c in ctx[3] if c[0].endswith('}entity'))
            identity=entity[3][0][2]
            dates=next(c for c in ctx[3] if c[0].endswith('}period'))
            span={c[0].split('}')[-1]:c[2] for c in dates[3]}
            wanted={'instant':'2026-03-31'} if instant else {'startDate':'2025-04-01','endDate':'2026-03-31'}
            if identity!='BSE' or span!=wanted or len(ctx[3])!=2:continue
            unit=f['aspects']['unit']
            if f['state']!='numeric' or unit is None or unit[3][0][2]!='{http://www.xbrl.org/2003/iso4217}INR':
                raise ValueError('Wrong primary numeric state/unit')
            matches.append(f)
        if len(matches)!=1:raise ValueError('Ambiguous primary financial context: '+concept)
        return matches[0]
    fields=[('RevenueFromOperations','income','revenue_from_operations',False),
        ('ProfitLossForPeriod','income','net_income',False),
        ('ProfitOrLossAttributableToOwnersOfParent','income','net_income_owners',False),
        ('Assets','balance_sheet','total_assets',True),
        ('Liabilities','balance_sheet','total_liabilities',True),
        ('EquityAttributableToOwnersOfParent','balance_sheet','stockholders_equity',True),
        ('CashFlowsFromUsedInOperatingActivities','cash_flow','operating_cash_flow',False)]
    comparisons=[]
    for concept,block,key,instant in fields:
        f=get(concept,instant);original=Decimal(f['value']);vendor=Decimal(str(period[block][key]))
        comparisons.append({'concept':concept,'provider_field':block+'.'+key,'context_id':f['context_id'],
            'primary_value_inr':str(original),'provider_value_inr':str(vendor),'difference_inr':str(vendor-original),
            'matches_exactly':vendor==original})
    return comparisons


def main():
    manifest=json.loads((DIRECTORY/'capture-manifest.json').read_text())
    captured={}
    for entry in manifest['artifacts']:
        raw=verified_bytes(ROOT,entry)
        captured[entry['local_path'].split('/')[-1]]=json.loads(raw)
    cohort=json.loads((ROOT/'research/dvmg/reports/phase-3/nifty100/coverage.json').read_text())
    rows=[];periods={}
    for row in cohort['rows']:
        if row['member_before']==row['member_after']:continue
        symbol=row['current_local_symbol'];isin=row['isin'];attempts=[]
        for basis,suffix in [('consolidated','financial'),('standalone','standalone')]:
            name=f'{symbol}-{suffix}-response.json'
            if name not in captured:continue
            response,error=envelope(captured[name]);period=None if error else validate_period(response,isin,basis)
            status=error or ('period_available' if period else 'no_period_for_requested_basis')
            attempts.append({'requested_basis':basis,'status':status,
                'provider_no_data_reason':response.get('no_data_reason') if response else None,
                'series_coverage':response['data'].get('series_coverage') if response else None,
                'period':{k:period.get(k) for k in ['period_start','period_end','statement_type','months','flow_basis','filed_at','source','source_document_url','document_check','data_basis']} if period else None})
            if period:periods[(symbol,basis)]=period
        rows.append({'isin':isin,'symbol':symbol,'cohort_role':'addition' if row['member_after'] else 'removal',
            'attempts':attempts,'historical_identity_certified':False,'original_publication_certified':False})
    primary=json.loads((DIRECTORY/'primary-retrieval.json').read_text());checks={}
    for entry in primary['attempts']:
        if not entry.get('local_path'):continue
        raw=verified_bytes(ROOT,entry)
        if entry['symbol']=='BSE':
            facts=parse_instance(raw)
            identity=[(f['aspects']['concept'].split('}')[-1],f['value']) for f in facts if f['state']=='text']
            if unique_text(identity,'ISIN')!='INE118H01025' or unique_text(identity,'Symbol')!='BSE' or unique_text(identity,'NatureOfReportStandaloneConsolidated')!='Consolidated':
                raise ValueError('BSE primary identity/basis mismatch')
            checks['BSE']={'identity_matches':True,'basis':'consolidated',
                'comparisons':compare_bse(facts,periods[('BSE','consolidated')])}
        elif entry['symbol']=='VAML':
            parser=InlineIdentity();parser.feed(raw.decode())
            expected={'ISIN':'INE1CDF01017','Symbol':'VAML','NatureOfReportStandaloneConsolidated':'Standalone',
                'DateOfStartOfFinancialYear':'01-04-2025','DateOfEndOfFinancialYear':'31-03-2026'}
            observed={k:unique_text(parser.facts,k) for k in expected}
            if observed!=expected:raise ValueError('VAML primary identity/basis mismatch')
            checks['VAML']={'identity_matches':True,'observed_fields':observed,'numeric_values_checked':False,
                'source_notes':{k:unique_text(parser.facts,k) for k in [
                    'NoteForNonApplicabilityOfTheDisclosureForTheDefaultOnLoansAndDebtSecuritiesToTheEntity',
                    'RemarksForInterestServiceCoverageRatio','DisclosureOfNotesOnFinancialResultsExplanatoryTextBlock']},
                'quality_flags':['pre_demerger_financial_period','source_states_no_operations',
                    'pre_listing_period_not_tradable_history','operating_business_continuity_unverified'],
                'limitation':'Filing identity and printed financial year only; no listing-date/validity or publication certification.'}
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');digest=store.snapshot()['logical_sha256'];store.close()
    result={'validated_at':now(),'scope':'Ten index additions/removals; one FY2026 period per requested basis',
        'capture_manifest':manifest,'primary_retrieval':primary,'primary_checks':checks,'rows':rows,
        'summary':{'securities_requested':len(rows),'securities_with_period':len({s for s,_ in periods}),
            'periods_by_basis':dict(Counter(b for _,b in periods)),
            'attempt_status_counts':dict(Counter(a['status'] for r in rows for a in r['attempts'])),
            'primary_identity_matches':len(checks),'primary_numeric_comparisons':sum(len(c.get('comparisons',[])) for c in checks.values()),
            'primary_numeric_exact_matches':sum(x['matches_exactly'] for c in checks.values() for x in c.get('comparisons',[])),
            'certified_historical_identities':0,'certified_original_vintage_facts':0},
        'database_logical_sha256':digest,'admitted_financial_observations':0,
        'limitations':['Vendor as_filed/filed_at are not original-byte availability certification.',
            'Standalone is separately requested and never substituted into consolidated data.',
            'VAML pre-listing period does not establish pre-listing tradability or predecessor continuity.',
            'Exact filing identity is a dated-document observation, not a complete identifier validity interval.']}
    (DIRECTORY/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['summary'],indent=2))


if __name__=='__main__':main()
