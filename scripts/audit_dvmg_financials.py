"""Offline evidence checks for the small curated DVMG financial pilot.

This verifies provenance, units and selected identities. It does not certify
first-publication vintages or calculate scores. No network calls are made.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from decimal import Decimal
import json
import io
import re
import subprocess
import zipfile

from audit_dvmg_membership import verified_bytes
from dvmg_pilot import ROOT, amount_in_crore


def aware_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError('Availability timestamps require an explicit timezone')
    return parsed


def observed_available_at(source: dict, review: dict) -> str:
    """A claimed old filing date cannot move first-observed evidence backwards."""
    return max(aware_time(source['retrieved_at']), aware_time(review['reviewed_at'])).isoformat()


def validate_identity(terms: list[tuple[dict, int]]) -> str:
    """Terms must share issuer, period, reporting basis and accounting regime."""
    dimensions = ['symbol', 'period_start', 'period_end', 'statement_basis', 'accounting_regime', 'period_kind']
    required = [key for key in dimensions if key != 'period_start']
    if any(any(f.get(key) is None for key in required) for f, _ in terms):
        raise ValueError('Reconciliation dimensions must be explicit')
    if not terms or any(any(f.get(k) != terms[0][0].get(k) for k in dimensions) for f, _ in terms):
        raise ValueError('Do not reconcile across companies, periods or accounting bases')
    return format(sum(Decimal(f['value_inr_crore']) * sign for f, sign in terms), 'f')


def verify_archive_member(root, source):
    """Check the exact PDF-to-container relationship without extracting paths."""
    if 'container' not in source:
        return
    container = verified_bytes(root, source['container'])
    with zipfile.ZipFile(io.BytesIO(container)) as archive:
        members = [m for m in archive.infolist() if m.filename == source['archive_member']]
        if len(members) != 1 or members[0].file_size != source['bytes']:
            raise ValueError('Missing, duplicate or differently sized archive member')
        if archive.read(members[0]) != verified_bytes(root, source):
            raise ValueError('Preserved PDF differs from the named archive member')


def main():
    base = ROOT / 'research/dvmg/reports'
    extension = base / 'pilot-coverage-extension'
    sources = {}
    for manifest in [base / 'pilot/artifact-manifest.json', *sorted(extension.rglob('artifact-manifest.json'))]:
        for entry in json.loads(manifest.read_text())['artifacts']:
            if entry.get('status') != 'original_pdf_preserved':
                continue
            if entry['id'] in sources:
                raise ValueError('Duplicate source ID')
            verified_bytes(ROOT, entry)
            verify_archive_member(ROOT, entry)
            sources[entry['id']] = entry
    original = json.loads((base / 'pilot/curated-financial-facts.json').read_text())['facts']
    added = json.loads((extension / 'curated-financial-facts.json').read_text())
    counts = Counter()
    page_counts = {}
    keys = set()
    for fact in original + added['facts']:
        source = sources[fact['source_id']]
        if source['symbol'] != fact['symbol'] or source['sha256'] != fact['source_sha256']:
            raise ValueError('Fact issuer/hash does not match its source')
        if source['url'] != fact['source_url']:
            raise ValueError('Fact URL does not match its preserved source')
        if amount_in_crore(fact['reported_value'], fact['reported_unit']) != fact['value_inr_crore']:
            raise ValueError('Reported monetary amount/unit does not match normalization')
        if fact['point_in_time_ready'] is not False or fact['public_available_at'] is not None:
            raise ValueError('Pilot facts must not silently acquire historical PIT status')
        if fact['source_id'] not in page_counts:
            info = subprocess.check_output(['pdfinfo', str(ROOT / source['local_path'])], text=True)
            page_counts[fact['source_id']] = int(re.search(r'Pages:\s+(\d+)', info)[1])
        if not 1 <= fact['pdf_page_1_based'] <= page_counts[fact['source_id']]:
            raise ValueError('Fact cites a nonexistent PDF page')
        key = tuple(fact.get(k) for k in ['symbol', 'source_id', 'statement_basis', 'period_start', 'period_end', 'metric'])
        if key in keys:
            raise ValueError('Duplicate fact within the same source/basis/period')
        keys.add(key)
        counts[fact['symbol']] += 1
    facts = {f['fact_id']: f for f in added['facts']}
    residuals = {}
    for equation in added['identities']:
        residual = validate_identity([(facts[t['fact_id']], t['sign']) for t in equation['terms']])
        if Decimal(residual) != 0:
            raise ValueError(f"Financial identity failed: {equation['id']} = {residual}")
        residuals[equation['id']] = residual
    observations = []
    for fact in added['facts']:
        observations.append({'fact_id': fact['fact_id'],
                             'safe_observed_available_at': observed_available_at(sources[fact['source_id']], fact if 'reviewed_at' in fact else added),
                             'historical_publication_certified': False})
    result = {'scope': 'Small-sample financial evidence checks only; no scoring/backtest certification',
              'original_fact_count': len(original), 'additional_fact_count': len(added['facts']),
              'total_fact_count': sum(counts.values()), 'issuer_fact_counts': dict(sorted(counts.items())),
              'issuers_with_curated_financial_facts': len(counts), 'original_vintage_pit_ready_facts': 0,
              'identity_residuals_inr_crore': residuals, 'new_fact_observations': observations}
    (extension / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'new_fact_observations'}, indent=2))


if __name__ == '__main__':
    main()
