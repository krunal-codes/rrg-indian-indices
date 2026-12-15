#!/usr/bin/env python3
"""Replay staged bank source reviews without modifying admitted inputs or scores."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/dvmg/current/nifty500'
STAGING = BASE / 'next-bank-review'
GROWTH_KEYS = {'lender_nii_cagr_3y', 'lender_pat_cagr_3y', 'lender_nii_yoy',
               'lender_pat_yoy', 'lender_nii_acceleration', 'lender_pat_acceleration',
               'lender_nii_consistency'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(ref):
    path = (STAGING / ref['path']).resolve()
    if not path.is_relative_to(STAGING.resolve()) or sha(path) != ref['sha256']:
        raise ValueError('Staged source missing, changed or outside review directory')
    return path


def audit():
    active_path = ROOT / 'data/dvmg/current/active.json'
    active_bytes = active_path.read_bytes()
    pointer = json.loads(active_bytes)
    snapshot_path = active_path.parent / pointer['snapshot']
    if sha(snapshot_path) != pointer['sha256']:
        raise ValueError('Active snapshot digest mismatch')
    snapshot = json.loads(snapshot_path.read_text())
    protected = {snapshot_path: sha(snapshot_path),
                 ROOT / 'data/dvmg/evidence.sqlite': sha(ROOT / 'data/dvmg/evidence.sqlite')}
    for item in snapshot['input_manifest']:
        path = ROOT / item['path']
        if sha(path) != item['sha256']:
            raise ValueError(f'Active input changed: {item["path"]}')
        protected[path] = item['sha256']
    payload = json.loads((STAGING / 'review.json').read_text())
    if payload['production_admission'] is not False:
        raise ValueError('This audit supports staging only')
    stocks = {r['symbol']: r for r in snapshot['stocks']}
    results = []
    pages_by_symbol = {}
    seen = set()
    for review in payload['reviews']:
        symbol = review['symbol']
        stock = stocks[symbol]
        if symbol in seen or stock['isin'] != review['isin'] or stock['model'] != 'bank':
            raise ValueError('Duplicate or mismatched reviewed bank identity')
        seen.add(symbol)
        if (review['status'] != 'visual_page_reviewed_staging_only'
                or review['statement_basis'] != 'consolidated'
                or not review['production_blockers']):
            raise ValueError('Unreviewed scope or lost admission blocker')
        pdf, text, retrieval, _ = [checked(review[k]) for k in ('pdf', 'text', 'retrieval', 'render')]
        metadata = json.loads(retrieval.read_text())
        if metadata['sha256'] != sha(pdf) or metadata['url'] != review['source_url']:
            raise ValueError('Source retrieval provenance mismatch')
        regenerated = subprocess.run(['pdftotext', '-layout', str(pdf), '-'],
                                     capture_output=True, check=True).stdout
        if hashlib.sha256(regenerated).hexdigest() != sha(text):
            raise ValueError('Native text does not reconstruct exactly')
        pages = [re.sub(r'\s+', ' ', p) for p in regenerated.decode().split('\f')]
        pages_by_symbol[symbol] = pages
        page = pages[review['pdf_page'] - 1]
        scope = review['scope_anchor']
        if 'consolidated' not in scope.lower() or any(
                g not in page for g in [scope, review['effective_date_anchor'], *review['page_guards']]):
            raise ValueError('Exact native policy or consolidated scope guard absent')
        for support in review['support_reviews']:
            checked(support['render'])
            if any(g not in pages[support['pdf_page'] - 1] for g in support['guards']):
                raise ValueError('Supporting full-page context differs')
        candidates = []
        for key in sorted(GROWTH_KEYS):
            cell = stock['features'][key]
            if cell.get('reporting_basis') != review['statement_basis']:
                raise ValueError('Current feature accounting perimeter differs')
            periods = cell.get('observation_periods', [])
            if cell['status'] == 'available' and any(p < '2025-03-31' for p in periods) and any(p >= '2025-03-31' for p in periods):
                candidates.append(key)
        results.append({'symbol': symbol, 'isin': review['isin'], 'pdf_page': review['pdf_page'],
                        'reviewed_pages': [review['pdf_page'], *[r['pdf_page'] for r in review['support_reviews']]],
                        'source_url': review['source_url'], 'native_text_reconstructed': True,
                        'matching_current_feature_basis': True,
                        'prospective_cross_policy_exclusions': candidates,
                        'latest_YoY_comparability': 'Not certified; FY2026 source review pending',
                        'production_blockers': review['production_blockers']})
    for rejected in payload['rejected_scope_pages']:
        checked(rejected['render'])
        if rejected['page_guard'] not in pages_by_symbol[rejected['symbol']][rejected['pdf_page'] - 1]:
            raise ValueError('Standalone rejection context absent')
    if active_path.read_bytes() != active_bytes or any(sha(p) != digest for p, digest in protected.items()):
        raise ValueError('Active inputs changed during isolated review')
    return {'status': 'passed_staging_only', 'as_of': payload['as_of'],
            'active_model': snapshot['model_version'], 'active_snapshot_sha256': pointer['sha256'],
            'review_sha256': sha(STAGING / 'review.json'), 'reviewed_banks': results,
            'rejected_scope_pages': payload['rejected_scope_pages'], 'production_admission': False,
            'all_active_inputs_unchanged': True,
            'historical_database_sha256': protected[ROOT / 'data/dvmg/evidence.sqlite']}


if __name__ == '__main__':
    report = audit()
    (ROOT / 'research/dvmg/reports/current-next-bank-source-review.json').write_text(
        json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
