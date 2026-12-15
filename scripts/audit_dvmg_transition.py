"""Bounded offline membership reconciliation; never fill or trim a universe."""
from __future__ import annotations

from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess

from audit_dvmg_membership import verified_bytes

ROOT = Path(__file__).resolve().parents[1]


def assemble_pages(pages: list[dict], as_of: str, *, index_id: str = 'nse:nifty_500') -> list[dict]:
    if not pages:
        raise ValueError('No membership pages')
    rows, seen, symbols = [], set(), set()
    total = pages[0]['data']['total_members']
    for number, envelope in enumerate(pages, 1):
        d = envelope['data']
        if envelope['status'] != 'success' or envelope['stale'] is not False:
            raise ValueError('Failed/stale response is not a verified membership page')
        if d['index_id'] != index_id or d['as_of'] != as_of or d['total_members'] != total:
            raise ValueError('Index/date/count changed during pagination')
        batch = d['constituents']
        if d['offset'] != len(rows) or d['page']['rows_before'] != len(rows) or d['page']['number'] != number:
            raise ValueError('Missing, overlapping or reordered membership page')
        if d['count'] != len(batch) or d['returned_rows'] != len(batch):
            raise ValueError('Page row count mismatch')
        for r in batch:
            isin, symbol = r.get('isin'), r.get('nse_symbol')
            if not isinstance(isin, str) or not re.fullmatch(r'IN[A-Z0-9]{10}', isin) or not symbol:
                raise ValueError('Missing/malformed security identity')
            if isin in seen or symbol in symbols:
                raise ValueError('Duplicate security; do not deduplicate a partial answer')
            rows.append(r); seen.add(isin); symbols.add(symbol)
        more = number < len(pages)
        if bool(d['has_more']) != more or bool(d['next_cursor']) != more:
            raise ValueError('Incomplete or extraneous pagination')
        if d['page']['rows_after'] != total - len(rows):
            raise ValueError('Inconsistent remaining row count')
    if len(rows) != total:
        raise ValueError('Incomplete membership; never truncate to the index name')
    return rows


def reconcile(before: list[dict], after: list[dict], additions: list[str], removals: list[str]) -> dict:
    pre, post = ({r['isin']: r for r in rows} for rows in [before, after])
    if len(pre) != len(before) or len(post) != len(after):
        raise ValueError('Duplicate identifiers')
    added = [post[i] for i in sorted(post.keys() - pre.keys())]
    removed = [pre[i] for i in sorted(pre.keys() - post.keys())]
    a, r = {x['nse_symbol'] for x in added}, {x['nse_symbol'] for x in removed}
    return {'before_count': len(before), 'after_count': len(after), 'added': added, 'removed': removed,
            'expected_additions_not_observed': sorted(set(additions) - a),
            'unexpected_additions': sorted(a - set(additions)),
            'expected_removals_not_observed': sorted(set(removals) - r),
            'unexpected_removals': sorted(r - set(removals)),
            'symbol_changes_same_isin': [{'isin': i, 'before': pre[i]['nse_symbol'], 'after': post[i]['nse_symbol']}
                                       for i in sorted(pre.keys() & post.keys()) if pre[i]['nse_symbol'] != post[i]['nse_symbol']],
            'membership_transition_matches': a == set(additions) and r == set(removals)}


def extract_uti_table(text: str) -> list[dict]:
    heading = 'The constituents of the Nifty 500 Index as on June 30, 2026 are;'
    end = 'Reconstitution & Rebalancing criteria'
    if text.count(heading) != 1 or end not in text.split(heading)[1]:
        raise ValueError('Ambiguous/missing candidate table boundaries')
    active, finished, rows = False, False, []
    for number, page in enumerate(text.split('\f'), 1):
        for line in page.splitlines():
            if heading in line:
                active = True
                continue
            if active and end in line:
                active = False; finished = True
            if not active:
                continue
            m = re.fullmatch(r'\s*(\S.*?)\s+(\d+\.\d+)%\s*', line)
            if m:
                rows.append({'name_raw': m[1], 'reported_weight_percent': m[2], 'pdf_page_1_based': number})
            elif '%' in line:
                raise ValueError('Malformed candidate row')
    if not finished or not rows or len({r['name_raw'] for r in rows}) != len(rows):
        raise ValueError('Incomplete/duplicate candidate table')
    return rows


def main():
    base = ROOT / 'research/dvmg/reports'
    directory = base / 'pilot-membership-transition'
    snapshots, provenance = [], []
    for label, date in [('pre', '20260929'), ('post', '20260930')]:
        pages = []
        for suffix in ['', '-page2']:
            path = directory / f'dalalos-{label}-{date}{suffix}.json'
            raw = path.read_bytes(); pages.append(json.loads(raw))
            provenance.append({'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(raw).hexdigest()})
        snapshots.append(assemble_pages(pages, f'{date[:4]}-{date[4:6]}-{date[6:]}'))
    change = json.loads((base / 'pilot-followup/membership-change-reconciliation.json').read_text())
    notices = {r['id']: r for r in json.loads((directory / 'browser-artifact-manifest.json').read_text())['artifacts']}
    for notice in notices.values():
        verified_bytes(ROOT, notice)
    release = subprocess.check_output(['pdftotext', '-layout', str(ROOT / notices['nifty-rebalance-20260810']['local_path']), '-'], text=True)
    section = re.search(r'2\)\s+Nifty 500(.*?)3\)\s+Nifty 100', release, re.S)
    if not section:
        raise ValueError('Missing/ambiguous Nifty 500 notice section')
    excluded, included = re.split(r'The following companies are being included:', section[1])
    def notice_symbols(block):
        values = re.findall(r'^\s*\d+\s+.+?\s+([A-Z0-9&-]+)\s*$', block, re.M)
        if len(values) != 27 or len(set(values)) != 27:
            raise ValueError('Incomplete notice symbol table')
        return values
    if set(notice_symbols(excluded)) != set(change['removed_symbols']) or set(notice_symbols(included)) != set(change['added_symbols']):
        raise ValueError('Preserved notice disagrees with earlier change transcription')
    result = reconcile(*snapshots, change['added_symbols'], change['removed_symbols'])
    anchor = json.loads((base / 'pilot-followup/membership-anchor.json').read_text())
    verified_bytes(ROOT, anchor['source'])
    # Work with immutable extracted ISINs, never today's ticker fuzzy matches.
    post = {r['isin']: r for r in snapshots[1]}
    anchor_ids = {r['isin'] for r in anchor['rows']}
    result['vendor_post_not_in_fund_anchor'] = [post[i] for i in sorted(post.keys() - anchor_ids)]
    result['fund_anchor_not_in_vendor_post'] = sorted(anchor_ids - post.keys())
    source = json.loads((directory / 'artifact-manifest.json').read_text())['artifacts'][0]
    verified_bytes(ROOT, source)
    text = subprocess.check_output(['pdftotext', '-layout', str(ROOT / source['local_path']), '-'], text=True)
    candidate = extract_uti_table(text)
    candidate_result = {'source': source, 'claimed_as_of': '2026-06-30', 'document_edition': 'November 2026',
                        'extracted_name_rows': len(candidate),
                        'reported_weight_sum_percent': str(sum(Decimal(r['reported_weight_percent']) for r in candidate)),
                        'identity_coverage': 'names only, no ISIN in this table; no guessed symbol mappings',
                        'admission_status': 'quarantined_date_and_scope_evidence',
                        'reason': 'Later document contains a June heading, September inclusion names and both HEG name rows; not an independently certified June anchor',
                        'rows': candidate, 'point_in_time_ready': False}
    (directory / 'uti-candidate-table.json').write_text(json.dumps(candidate_result, indent=2) + '\n')
    result.update(scope='Adjacent vendor snapshots checked against official change symbols and independent fund table',
                  requested_dates=['2026-09-29', '2026-09-30'], vendor_pages=provenance,
                  official_notice_url=change['source_url'], official_notice_sha256=notices['nifty-rebalance-20260810']['sha256'],
                  notice_evidence=list(notices.values()),
                  dummy_component_evidence={'announced_date':'2026-09-03','effective_from':'2026-09-07',
                      'effective_after_close':'2026-09-04','historical_symbol':'DUMMYHEG',
                      'vendor_resolved_symbol':'HEGRAPHITE','vendor_isin':'INE0Y9J01020',
                      'listing_date_reported_in_december_notice':'2026-11-27',
                      'exclusion_effective_from':'2026-12-07','exclusion_after_close':'2026-12-04',
                      'inclusion_at_zero_price':'index accounting instruction only, never an executable stock price',
                      'source_ids':['heg-dummy-inclusion','heg-dummy-exclusion'],
                      'historical_isin_continuity_independently_verified':False},
                  independent_full_pre_event_anchor_verified=False, point_in_time_ready=False,
                  identity_limit='Vendor historical rows use resolved current symbols; historical dummy-symbol/ISIN continuity not certified',
                  credit_limit='Four MCP calls; responses expose no measured credit charge. First pages say next_charged=true despite tool text saying free continuation.')
    (directory / 'reconciliation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['before_count', 'after_count', 'membership_transition_matches',
                                          'vendor_post_not_in_fund_anchor', 'fund_anchor_not_in_vendor_post']}))


if __name__ == '__main__':
    main()
