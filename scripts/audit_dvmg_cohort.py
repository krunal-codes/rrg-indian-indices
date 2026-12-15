"""Bounded Nifty 100 feasibility audit. No downloads, imputations or DB writes."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
import csv
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

from audit_dvmg_membership import current_mapping, verified_bytes
from audit_dvmg_transition import assemble_pages, reconcile
from dvmg_store import EvidenceStore, ROOT, now

DIRECTORY = ROOT / 'research/dvmg/reports/phase-3/nifty100'


def notice_changes(text):
    start, end = '3) Nifty 100', '4) Nifty Midcap 150'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Ambiguous Nifty 100 notice boundaries')
    section = text.split(start)[1].split(end)[0]
    removed, included = section.split('The following companies are being included:')
    def symbols(part):
        rows = re.findall(r'^\s*(\d+)\s+.+?\s+([A-Z0-9&-]+)\s*$',part,re.M)
        if [int(n) for n,_ in rows] != list(range(1,len(rows)+1)) or not rows:
            raise ValueError('Incomplete notice table')
        return [symbol for _,symbol in rows]
    additions, removals = symbols(included), symbols(removed)
    if len(additions) != len(set(additions)) or len(removals) != len(set(removals)):
        raise ValueError('Duplicate notice symbol')
    return additions, removals


def price_coverage(path, symbols):
    """Read finite positive closes only; never forward fill or infer trading sessions."""
    out = {s: {'column_present':False,'first':None,'last':None,'observations':0,'invalid_cells':0} for s in symbols}
    with gzip.open(path,'rt',newline='') as f:
        reader = csv.reader(f); header = next(reader)
        if len(header) != len(set(header)) or header[0] != 'Date':
            raise ValueError('Ambiguous price columns')
        positions = {i:s for i,c in enumerate(header) for s in symbols if c == s + '.NS'}
        for s in positions.values(): out[s]['column_present'] = True
        last = None
        for row in reader:
            if len(row) != len(header) or (last is not None and row[0] <= last):
                raise ValueError('Malformed or unordered price dates')
            if date.fromisoformat(row[0]).isoformat() != row[0]:
                raise ValueError('Price dates must use YYYY-MM-DD')
            last = row[0]
            for i,s in positions.items():
                value = row[i].strip()
                if not value: continue
                try: valid = Decimal(value).is_finite() and Decimal(value) > 0
                except InvalidOperation: valid = False
                if not valid:
                    out[s]['invalid_cells'] += 1
                    continue
                d = out[s]
                if d['first'] is None: d['first'] = row[0]
                d['last'] = row[0]; d['observations'] += 1
    return out


def main():
    manifest = json.loads((DIRECTORY/'capture-manifest.json').read_text())
    snapshots = []
    for entry in manifest['artifacts']:
        raw = verified_bytes(ROOT,entry)
        wrapper = json.loads(raw)
        if wrapper.get('isError'): raise ValueError('Provider returned a tool error')
        content = [json.loads(c['text']) for c in wrapper['content'] if c['type']=='text']
        if len(content) != 1: raise ValueError('Ambiguous response envelope')
        snapshots.append(assemble_pages(content,entry['claimed_date'],index_id='nse:nifty_100'))
    pre,post = snapshots
    notice_manifest = ROOT/'research/dvmg/reports/pilot-membership-transition/browser-artifact-manifest.json'
    notice = next(a for a in json.loads(notice_manifest.read_text())['artifacts'] if a['id']=='nifty-rebalance-20260810')
    verified_bytes(ROOT,notice)
    text = subprocess.check_output(['pdftotext','-layout',str(ROOT/notice['local_path']),'-'],text=True)
    additions,removals = notice_changes(text)
    transition = reconcile(pre,post,additions,removals)
    if not transition['membership_transition_matches']:
        raise ValueError('Nifty 100 transition disagrees with official notice')
    by_date = {date:{r['isin']:r for r in rows} for date,rows in zip(['2026-09-29','2026-09-30'],snapshots)}
    # Independently assembled Nifty 500 snapshots supply an exact-identifier subset
    # check, not a second primary anchor or proof of historical symbol continuity.
    subset = {}
    for label,date in [('pre','20260929'),('post','20260930')]:
        pages = [json.loads((ROOT/f'research/dvmg/reports/pilot-membership-transition/dalalos-{label}-{date}{suffix}.json').read_text()) for suffix in ['', '-page2']]
        larger = {r['isin'] for r in assemble_pages(pages,f'{date[:4]}-{date[4:6]}-{date[6:]}')}
        residual = sorted(set(by_date[f'{date[:4]}-{date[4:6]}-{date[6:]}'])-larger)
        subset[label] = {'missing_from_nifty500':residual}
        if residual: raise ValueError('Nifty 100 identifiers outside saved parent snapshot')
    mapping_path = ROOT/'data/nifty500_constituents.csv'
    with mapping_path.open() as f: mapping = current_mapping(list(csv.DictReader(f)))
    cohort = sorted(set(by_date['2026-09-29']) | set(by_date['2026-09-30']))
    symbols = {r['nse_symbol'] for rows in snapshots for r in rows}
    price_path = ROOT/'rrg-indian-indices/data/processed/nse_expanded_adj_daily.csv.gz'
    prices = price_coverage(price_path,symbols)
    store = EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    digest = store.snapshot()['logical_sha256']
    facts = defaultdict(list)
    for row in store.query(now(),kind='financial'):
        fact = json.loads(row['payload_json'])
        facts[fact['symbol']].append((row,fact))
    rows=[]
    for isin in cohort:
        observed = {date:r[isin]['nse_symbol'] for date,r in by_date.items() if isin in r}
        aliases = set(observed.values())
        symbol = next(iter(aliases)) if len(aliases)==1 else None
        matching = facts.get(symbol,[]) if symbol else []
        current = mapping.get(isin)
        rows.append({'isin':isin,'observed_symbols':observed,
            'member_before':isin in by_date['2026-09-29'],'member_after':isin in by_date['2026-09-30'],
            'current_local_symbol':current['Symbol'] if current else None,
            'current_symbol_agrees':bool(current and symbol and current['Symbol']==symbol),
            'financial_candidate_match_basis':'exact returned symbol only; historical identity unverified',
            'financial_candidate_count':len(matching),
            'financial_observation_keys':[r['observation_key'] for r,_ in matching],
            'financial_period_ends':sorted({f['period_end'] for _,f in matching}),
            'financial_statement_bases':sorted({f['statement_basis'] for _,f in matching}),
            'financial_accounting_models':sorted({f.get('accounting_model','unknown') for _,f in matching}),
            'financial_quality_flags':sorted({flag for r,_ in matching for flag in json.loads(r['quality_json'])}),
            'certified_original_vintage_facts':sum(r['certified_public_available_at'] is not None for r,_ in matching),
            'historical_identity_certified':False,
            'adjusted_price_candidates_by_symbol':{s:prices[s] for s in sorted(aliases)},
            'price_basis':'current-universe adjusted cache; historical identity and adjustments unverified'})
    assert store.snapshot()['logical_sha256']==digest
    store.close()
    result = {'generated_at':now(),'scope':'Two adjacent vendor-claimed dates only; 105-identity feasibility cohort, not a historical scoring universe',
        'capture_manifest':manifest,'notice':notice,'transition':transition,'nifty500_subset_check':subset,
        'database_logical_sha256':digest,'database_unchanged':True,
        'input_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [mapping_path,price_path]},
        'summary':{'union_identities':len(rows),'members_before':len(pre),'members_after':len(post),
            'current_isin_matches':sum(r['current_local_symbol'] is not None for r in rows),
            'current_symbol_agreements':sum(r['current_symbol_agrees'] for r in rows),
            'issuers_with_symbol_matched_financial_candidates':sum(bool(r['financial_candidate_count']) for r in rows),
            'symbol_matched_financial_candidates':sum(r['financial_candidate_count'] for r in rows),
            'identities_with_any_symbol_price_candidates':sum(any(p['observations'] for p in r['adjusted_price_candidates_by_symbol'].values()) for r in rows),
            'certified_historical_identities':0,'certified_original_vintage_facts':0},
        'limitations':['Vendor history_start is a coverage claim, not an independently tested history.',
            'Official notice verifies changes only; full independent primary snapshots are unavailable.',
            'Symbol-matched financial/price candidates are not certified historical ISIN joins.',
            'Price bounds/counts do not certify sessions, liquidity, tradability, or corporate-action accuracy.',
            'Cohort is not representative of delisted failures; retain separate DHFL terminal stress tests.'],
        'rows':rows}
    (DIRECTORY/'coverage.json').write_text(json.dumps(result,indent=2)+'\n')
    with (DIRECTORY/'coverage.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['isin','member_before','member_after','current_local_symbol','current_symbol_agrees','financial_candidate_count','certified_original_vintage_facts','historical_identity_certified'])
        writer.writeheader();writer.writerows({k:r[k] for k in writer.fieldnames} for r in rows)
    print(json.dumps(result['summary'],indent=2))


if __name__=='__main__': main()
