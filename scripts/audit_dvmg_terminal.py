"""Offline DHFL evidence audit; no successor splice, assumed exit or write-off date."""
from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import zipfile

from audit_dvmg_membership import verified_bytes

ROOT = Path(__file__).resolve().parents[1]
OLD_ISIN = 'INE202B01012'


def select_equity_row(rows: list[dict], session: str) -> dict | None:
    expected = date.fromisoformat(session)
    if not rows or any(datetime.strptime(r['TIMESTAMP'], '%d-%b-%Y').date() != expected for r in rows):
        raise ValueError('Missing or wrong-session bhavcopy; absence is not verified')
    matches = [r for r in rows if r['SYMBOL'] == 'DHFL' and r['SERIES'] == 'EQ']
    if len(matches) > 1 or any(r['ISIN'] != OLD_ISIN for r in matches):
        raise ValueError('Ambiguous or changed equity identity')
    return matches[0] if matches else None


def observed_equity_close(row: dict | None, session: str, suspension_from: str) -> str | None:
    """Same-session observed close only; never an assumed executable fill."""
    if row is None or date.fromisoformat(session) >= date.fromisoformat(suspension_from):
        return None
    if row['SYMBOL'] != 'DHFL' or row['SERIES'] != 'EQ' or row['ISIN'] != OLD_ISIN:
        raise ValueError('Quote is not the old equity security')
    if datetime.strptime(row['TIMESTAMP'], '%d-%b-%Y').date() != date.fromisoformat(session):
        return None
    value = Decimal(row['CLOSE'])
    if not value.is_finite() or value <= 0:
        raise ValueError('Invalid observed close')
    return str(value)


def confirmed_terminal_cash(event: dict) -> str | None:
    """A proposal, debt settlement or successor payment is not old-equity cash."""
    if event['isin'] != OLD_ISIN or event['instrument_kind'] != 'equity':
        raise ValueError('Terminal event belongs to another security')
    if event['event_type'] != 'equity_extinguishment' or event['stage'] != 'completed':
        return None
    cash = event.get('confirmed_cash_per_old_share_inr')
    if cash is None:
        return None
    value = Decimal(cash)
    if not value.is_finite() or value < 0:
        raise ValueError('Invalid terminal consideration')
    return str(value)


def verify_document_identity(text: str, kind: str) -> None:
    flat = ' '.join(text.split())
    required = {
        'issuer-shareholder-clarification': ['DHFL/CSD/2021-22/1960', 'proposes to extinguish',
            'without payment of any price', 'written order of the NCLT', 'still awaited'],
        'equity-trading-suspension': ['NSE/CML/48571', 'June 11, 2021', 'June 14, 2021', 'DHFL'],
        'post-transaction-results': ['Piramal', 'November', '2021', 'Implementation Date'],
    }
    if kind not in required or any(s not in flat for s in required[kind]):
        raise ValueError('Exported PDF does not match requested document identity')


def main():
    directory = ROOT / 'research/dvmg/reports/pilot-dhfl-terminal'
    documents = json.loads((directory / 'browser-artifact-manifest.json').read_text())
    for source in documents['artifacts']:
        verified_bytes(ROOT, source)
        text = subprocess.check_output(['pdftotext', '-layout', str(ROOT / source['local_path']), '-'], text=True)
        verify_document_identity(text, source['document_kind'])
    for source in documents['quarantined_exports']:
        verified_bytes(ROOT, source)  # Retain bytes, but never admit them under the requested URL.
    snapshots = []
    for source in json.loads((directory / 'bhavcopy-manifest.json').read_text())['artifacts']:
        raw = verified_bytes(ROOT, source)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = archive.infolist()
            if len(members) != 1 or members[0].file_size > 10_000_000:
                raise ValueError('Unexpected bhavcopy archive')
            rows = list(csv.DictReader(io.StringIO(archive.read(members[0]).decode())))
        row = select_equity_row(rows, source['requested_date'])
        snapshots.append({'source': source, 'equity_row': row,
                          'same_ticker_non_equity_rows': sum(r['SYMBOL'] == 'DHFL' and r['SERIES'] != 'EQ' for r in rows),
                          'observed_equity_close_inr': observed_equity_close(row, source['requested_date'], '2021-06-14'),
                          'assumed_executable_exit_allowed': False})
    if {s['source']['requested_date'] for s in snapshots} != {'2021-06-11', '2021-06-14'}:
        raise ValueError('Both requested session observations are required')
    earlier = json.loads((ROOT / 'research/dvmg/reports/pilot-followup/terminal-outcome-review.json').read_text())
    verified_bytes(ROOT, earlier['source'])
    proposal = {'isin': OLD_ISIN, 'instrument_kind': 'equity', 'event_type': 'equity_extinguishment',
                'stage': 'proposed', 'proposed_cash_per_old_share_inr': '0',
                'confirmed_cash_per_old_share_inr': None, 'document_date': '2021-06-08',
                'signature_displayed_date': '2021-06-09',
                'source_id': 'dhfl-no-equity-consideration', 'public_available_at': None}
    result = {'scope': 'Selected terminal-event evidence only; no execution simulation or successor history',
              'symbol': 'DHFL', 'legacy_isin': OLD_ISIN, 'legacy_bse_code': '511072',
              'documents': documents, 'proposal': proposal,
              'suspension': {'effective_from': '2021-06-14', 'after_close_of': '2021-06-11',
                             'source_id': 'dhfl-nse-suspension', 'public_available_at': None},
              'bhavcopy_observations': snapshots,
              'delisting': {'reported_date': '2021-09-29',
                            'source_url': 'https://nsearchives.nseindia.com/content/circulars/CML49771.pdf',
                            'evidence_access': 'Official web reader; local bytes under this URL not certified',
                            'source_sha256': None, 'public_available_at': None},
              'resolution_implementation': {'issuer_reported_date': '2021-09-30',
                  'disclosure_document_date': '2021-11-11',
                  'source_url': 'https://nsearchives.nseindia.com/corporate/PEL_SE_BM_Outcome_11112021_signed_11112021151854.pdf',
                  'evidence_access': 'Official web reader, page 7 / note 7; requested export mismatched and quarantined',
                  'source_sha256': None, 'public_available_at': None,
                  'distinct_from_exact_share_cancellation_date': True},
              'later_extinguishment_finding': earlier,
              'exact_share_extinguishment_date': None,
              'confirmed_terminal_cash_per_old_share_inr': confirmed_terminal_cash(proposal),
              'proposed_plan_equity_consideration_inr': '0',
              'complete_equity_settlement_reconciliation': False,
              'successor_price_link_allowed': False, 'point_in_time_ready': False}
    (directory / 'terminal-reconciliation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'bhavcopy_observations': [{k:v for k,v in s.items() if k != 'source'} for s in snapshots],
                      'point_in_time_ready': False}, indent=2))


if __name__ == '__main__':
    main()
