"""Bounded three-year source audit with explicit issuer identity; TCS CLI default."""
from collections import Counter
import json

from audit_dvmg_exchange_sample import comparisons, inline_facts, xml_facts
from audit_dvmg_filing_sample import InlineIdentity, envelope, unique_text
from audit_dvmg_membership import verified_bytes
from collect_dvmg_tcs_window import DIRECTORY
from dvmg_store import ROOT, EvidenceStore, now, utc

ENDS = ['2024-03-31','2025-03-31','2026-03-31']


def window_periods(response, *, symbol='TCS',isin='INE467B01029'):
    """Require exactly the requested annual scopes, never borrow another basis."""
    data = response['data']
    if (data.get('isin'), data.get('nse_symbol'), data.get('currency'), data.get('period_type')) != (
            isin,symbol,'INR','annual'):
        raise ValueError('Wrong issuer/currency/period type')
    if data.get('statement_type') != 'consolidated' or data.get('statement_scope',{}).get('served') != 'consolidated':
        raise ValueError('Reporting basis mismatch')
    if any(data.get(k) for k in ('has_more','next_cursor','truncated')):
        raise ValueError('Incomplete vendor window')
    periods = data['periods']
    if len(periods) != 3 or sorted(p['period_end'] for p in periods) != ENDS:
        raise ValueError('Missing/duplicate annual period')
    for p in periods:
        start = str(int(p['period_end'][:4])-1)+'-04-01'
        if (p.get('period_start'),p.get('months'),p.get('flow_basis'),p.get('balance_sheet_as_of'),
                p.get('statement_type'),p.get('basis_fallback')) != (
                start,12,'annual',p['period_end'],'consolidated',False):
            raise ValueError('Wrong annual scope or basis fallback')
        utc(p['filed_at'])  # A syntactically valid vendor claim, not certification.
    return {p['period_end']:p for p in periods}


def primary_facts(raw, year, *, symbol='TCS',isin='INE467B01029',scrip_code='532540'):
    if year in ('2025','2026'):
        facts = inline_facts(raw, concept_namespace=f'http://www.sebi.gov.in/xbrl/{year}-01-31/in-capmkt')
        parser = InlineIdentity(); parser.feed(raw.decode('utf-8')); identity = parser.facts
    elif year == '2024':
        # Restrict this historical taxonomy to the exact observed namespace.
        from audit_dvmg_revision import parse_instance
        parsed = parse_instance(raw)
        audited = {r['concept'] for r in comparisons([], {}, scrip_code)}
        expected = '{http://www.bseindia.com/xbrl/fin/2020-03-31/in-bse-fin}'
        for fact in parsed:
            concept = fact['aspects']['concept']
            if concept.split('}')[-1] in audited and not concept.startswith(expected):
                raise ValueError('Unexpected historical concept namespace')
        facts, identity = xml_facts(raw)
    else:
        raise ValueError('Unsupported filing year')
    for key,value in [('ISIN',isin),('Symbol',symbol),
                      ('ScripCode',scrip_code),('NatureOfReportStandaloneConsolidated','Consolidated')]:
        if unique_text(identity,key) != value:
            raise ValueError('Primary identity or reporting basis mismatch')
    return facts


def compare_period(facts, period, *, scrip_code='532540'):
    return comparisons(facts,period,scrip_code,period_start=period['period_start'],period_end=period['period_end'])


def reconstruct(manifest, *, symbol='TCS',isin='INE467B01029',scrip_code='532540'):
    provider_raw = verified_bytes(ROOT,manifest['provider'])
    response,error = envelope(json.loads(provider_raw))
    if error: raise ValueError(error)
    periods = window_periods(response,symbol=symbol,isin=isin)
    attempts = manifest['attempts']
    if len(attempts) != 3 or sorted(a['period_end'] for a in attempts) != ENDS:
        raise ValueError('Incomplete primary window')
    rows=[];comparatives=[];facts_by_end={}
    for entry in attempts:
        period = periods[entry['period_end']]
        if entry['status'] != 'bytes_preserved_unreviewed' or entry.get('http_status') != 200:
            raise ValueError('Primary source unavailable')
        if entry['url'] != period['source_document_url'] or entry['final_url'] != entry['url']:
            raise ValueError('Source URL mismatch')
        utc(entry['retrieved_at'])
        raw = verified_bytes(ROOT,entry)
        facts = primary_facts(raw,entry['period_end'][:4],symbol=symbol,isin=isin,scrip_code=scrip_code)
        facts_by_end[entry['period_end']]=facts
        checked = compare_period(facts,period,scrip_code=scrip_code)
        rows.append({'period_start':period['period_start'],'period_end':period['period_end'],
            'statement_basis':'consolidated','source':entry,'comparisons':checked,
            'filed_at_vendor_claim':period['filed_at'],'public_available_at':None,
            'point_in_time_ready':False,'complete_statement_verified':False})
    for previous,later in zip(ENDS,ENDS[1:]):
        comparatives.append({'period_end':previous,'presented_in_filing_year':later,
            'comparisons_against_prior_source_checked_vendor':compare_period(facts_by_end[later],periods[previous],scrip_code=scrip_code),
            'vintage_selection_allowed':False,
            'note':'Later comparative presentation is separate evidence; never backfill the earlier vintage.'})
    states=Counter(c['status'] for r in rows for c in r['comparisons'])
    comparative_states=Counter(c['status'] for r in comparatives for c in r['comparisons_against_prior_source_checked_vendor'])
    return {'rows':sorted(rows,key=lambda r:r['period_end']),'comparative_presentations':comparatives,
        'summary':{'annual_periods':3,'selected_fields_per_period':7,'comparison_status_counts':dict(states),
                   'later_comparative_status_counts':dict(comparative_states),
                   'original_vintage_certified':False,'admitted_financial_observations':0},
        'provider_history_limits':response.get('meta',{}).get('history'),
        'provider_cached_at':response.get('cached_at'),'provider_stale_flag':response.get('stale'),
        'provider_latency_trusted':response.get('freshness',{}).get('period',{}).get('latency_trusted')}


def main():
    manifest=json.loads((DIRECTORY/'network-recovery.json').read_text())
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256']
        result={'checked_at':now(),'scope':'TCS consolidated FY2024–26, seven selected monetary fields',
                'retrieval_manifest':'research/dvmg/reports/phase-3/tcs-window/network-recovery.json',
                **reconstruct(manifest),'database_logical_sha256':before,
                'limitations':['Current bytes only; original publication and version history unverified.',
                    'Three annual observations span two growth intervals, not a three-year CAGR.',
                    'Selected fields and later comparative equality do not certify complete statements.',
                    'No historical identity join, financial ratios, scores or backtest acceptance.']}
        if store.snapshot()['logical_sha256'] != before: raise ValueError('Read-only audit changed database')
        result['database_unchanged']=True
        (DIRECTORY/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result['summary'],indent=2))
    finally: store.close()


if __name__=='__main__': main()
