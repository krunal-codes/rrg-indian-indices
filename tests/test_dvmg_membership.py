"""A truncated PDF table or ambiguous identifier must never become a universe."""
import hashlib
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_dvmg_membership import HEADING, current_mapping, parse_anchor, verified_bytes


def test_page_breaks_preserve_rows_and_reported_weights_without_equal_weighting():
    text = HEADING + '\nINE466L01038  360 ONE WAM LTD.  0.14  0.04\n\fINE372A01015 APAR INDUSTRIES LTD. 0.17 0.04\nIndex Service Provider'
    rows = parse_anchor(text, expected_count=2)
    assert [r['pdf_page_1_based'] for r in rows] == [1, 2]
    assert [r['reported_weight_percent'] for r in rows] == ['0.14', '0.17']
    with pytest.raises(ValueError):
        parse_anchor(text, expected_count=500)
    with pytest.raises(ValueError):
        parse_anchor(text.replace('INE372A01015', 'INE466L01038'), expected_count=2)
    with pytest.raises(ValueError):
        parse_anchor(text.replace('0.17 0.04', 'unavailable'), expected_count=2)


def test_ambiguous_identifier_or_changed_original_stops_reconciliation(tmp_path):
    with pytest.raises(ValueError):
        current_mapping([{'ISIN Code': 'INE372A01015', 'Symbol': s} for s in ['APARINDS', 'OTHER']])
    path = tmp_path / 'evidence'; path.write_bytes(b'original evidence')
    entry = {'local_path': 'evidence', 'bytes': path.stat().st_size,
             'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    assert verified_bytes(tmp_path, entry) == b'original evidence'
    path.write_bytes(b'changed evidence!')
    with pytest.raises(ValueError):
        verified_bytes(tmp_path, entry)


def test_split_basis_prevents_a_second_adjustment_on_already_adjusted_closes():
    from decimal import Decimal
    from audit_dvmg_corporate_action import split_price_return
    # Values from the preserved 27/28 July 2022 NSE bhavcopies and 10:1 circular.
    as_traded = split_price_return('959.4', '100.35', '10', basis='as_traded')
    adjusted = split_price_return('95.94', '100.35', '10', basis='split_adjusted')
    assert as_traded == adjusted
    assert Decimal('.04') < as_traded < Decimal('.05')
    for bad in ['0', 'NaN', '-1']:
        with pytest.raises(ValueError):
            split_price_return(bad, '100.35', '10', basis='as_traded')
    with pytest.raises(ValueError):
        split_price_return('95.94', '100.35', '10', basis='unknown')
