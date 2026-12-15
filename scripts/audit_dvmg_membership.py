"""Offline validation of a dated constituent table; never reconstruct missing dates.

Requires a preserved PDF and Poppler's pdftotext. Present-day symbol mappings are
labelled as such and cannot establish historical security continuity.
"""
from __future__ import annotations

import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess

from dvmg_pilot import ROOT

HEADING = "Constituents of Nifty 500 Index as on September 30, 2026"
END = "Index Service Provider"
ROW = re.compile(r"^(IN[A-Z0-9]{10})\s+(.+?)\s+([0-9]+\.[0-9]{2})\s+([0-9]+\.[0-9]{1,2})$")


def parse_anchor(text: str, expected_count: int = 500) -> list[dict]:
    if text.count(HEADING) != 1 or END not in text.split(HEADING)[1]:
        raise ValueError("Dated table boundaries missing or ambiguous")
    active = False
    rows = []
    for page, page_text in enumerate(text.split("\f"), 1):
        for line in page_text.splitlines():
            if HEADING in line:
                active = True
                continue
            if active and END in line:
                active = False
                break
            if not active:
                continue
            raw = line.strip()
            if not re.match(r"^IN[A-Z0-9]{10}\b", raw):
                continue
            match = ROW.fullmatch(raw)
            if not match:
                raise ValueError("Malformed constituent row; no partial table accepted")
            isin, name_fragment, weight, impact = match.groups()
            rows.append({"isin": isin, "pdf_page_1_based": page,
                         "name_fragment_raw": name_fragment, "raw_row": raw,
                         "reported_weight_percent": weight, "reported_impact_cost": impact})
    if len(rows) != expected_count or len({r['isin'] for r in rows}) != expected_count:
        raise ValueError("Incomplete or duplicate constituent identifiers")
    return rows


def current_mapping(rows: list[dict]) -> dict[str, dict]:
    result = {}
    for row in rows:
        isin = row['ISIN Code'].strip()
        if isin in result:
            raise ValueError("Ambiguous present-day ISIN; refuse a first-match mapping")
        result[isin] = row
    return result


def verified_bytes(root: Path, entry: dict) -> bytes:
    data = (root / entry['local_path']).read_bytes()
    if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise ValueError("Evidence bytes differ from the preserved manifest")
    return data


def main() -> None:
    directory = ROOT / 'research/dvmg/reports/pilot-followup'
    entry = json.loads((directory / 'artifact-manifest.json').read_text())['artifacts'][0]
    verified_bytes(ROOT, entry)
    pdf = ROOT / entry['local_path']
    text = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-'], text=True)
    rows = parse_anchor(text)
    mapping_path = ROOT / 'data/nifty500_constituents.csv'
    with mapping_path.open() as handle:
        mapping = current_mapping(list(csv.DictReader(handle)))
    for row in rows:
        current = mapping.get(row['isin'])
        row.update(current_symbol=current['Symbol'] if current else None,
                   current_name=current['Company Name'] if current else None,
                   mapping_kind='exact ISIN to current local file; not dated identity proof')
    anchor_isins = {r['isin'] for r in rows}
    weight = sum(Decimal(r['reported_weight_percent']) for r in rows)
    # A displayed two-decimal weight can round by at most .005 percentage points.
    rounding_bound = Decimal(len(rows)) * Decimal('.005')
    if abs(weight - 100) > rounding_bound:
        raise ValueError('Weight total exceeds maximum displayed rounding error')
    out = {'scope': 'Dated fund-published index table, not fund holdings; no pre-anchor reconstruction',
           'as_of_date': '2026-09-30', 'public_available_at': None,
           'point_in_time_ready': False, 'source': entry,
           'extraction': 'pdftotext -layout; identifier/weight rows only; wrapped names retained as fragments',
           'current_mapping_sha256': hashlib.sha256(mapping_path.read_bytes()).hexdigest(),
           'unique_constituents': len(rows), 'reported_weight_sum_percent': str(weight),
           'maximum_rounding_error_percentage_points': str(rounding_bound),
           'current_isin_matches': sum(r['current_symbol'] is not None for r in rows),
           'current_only_not_in_anchor': [
               {'isin': isin, 'current_symbol': row['Symbol']} for isin, row in mapping.items()
               if isin not in anchor_isins],
           'rows': rows}
    (directory / 'membership-anchor.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({key: value for key, value in out.items() if key not in ('rows', 'source')}, indent=2))


if __name__ == '__main__':
    main()
