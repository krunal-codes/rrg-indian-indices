"""Reject look-ahead and false reconciliations across reporting scopes."""
from pathlib import Path
import hashlib
import io
import sys
import zipfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_dvmg_financials import observed_available_at, validate_identity, verify_archive_member


def test_reviewed_observations_cannot_be_backdated_to_claimed_filing_time():
    source = {'retrieved_at': '2026-12-10T17:00:00+00:00', 'filing_date': '2026-04-29'}
    review = {'reviewed_at': '2026-12-10T23:00:00+05:30'}
    assert observed_available_at(source, review) == '2026-12-10T23:00:00+05:30'
    with pytest.raises(ValueError):
        observed_available_at(source, {'reviewed_at': '2026-04-29'})


def test_reconciliation_cannot_mix_parent_profit_with_other_periods_or_bases():
    common = dict(symbol='BAJFINANCE', period_start='2025-04-01', period_end='2026-03-31',
                  statement_basis='consolidated', accounting_regime='Ind AS', period_kind='annual')
    # Preserved annual statement: total PAT = parent PAT + non-controlling PAT.
    total = dict(common, value_inr_crore='19332.36')
    parent = dict(common, value_inr_crore='19017.39')
    minority = dict(common, value_inr_crore='314.97')
    assert validate_identity([(total, 1), (parent, -1), (minority, -1)]) == '0.00'
    for changes in [dict(statement_basis='standalone'), dict(period_kind='quarter'),
                    dict(period_end='2025-03-31'), dict(accounting_regime='IFRS'),
                    dict(statement_basis=None)]:
        with pytest.raises(ValueError):
            validate_identity([(total, 1), (dict(parent, **changes), -1)])


def test_negative_equity_and_tax_credit_are_not_flipped_or_clamped():
    common = dict(symbol='DHFL', period_start=None, period_end='2020-03-31',
                  statement_basis='consolidated', accounting_regime='Ind AS', period_kind='instant')
    def fact(value):
        return dict(common, value_inr_crore=value)
    assert validate_identity([(fact('85829.67'), 1), (fact('91375.81'), -1),
                              (fact('-5546.14'), -1)]) == '0.00'
    common.update(period_start='2019-04-01', period_kind='annual')
    assert validate_identity([(fact('-18062.52'), 1), (fact('-4635.67'), -1),
                              (fact('-13426.85'), -1)]) == '0.00'


def test_archive_provenance_rejects_valid_hash_pdf_from_wrong_member(tmp_path):
    # Synthetic bytes test provenance only; they never enter the production facts.
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        archive.writestr('report.pdf', b'%PDF-original')
    def preserve(name, data):
        (tmp_path / name).write_bytes(data)
        return dict(local_path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    container = preserve('report.zip', buf.getvalue())
    source = dict(preserve('original.pdf', b'%PDF-original'), container=container, archive_member='report.pdf')
    verify_archive_member(tmp_path, source)
    source.update(preserve('other.pdf', b'%PDF-replaced'))
    with pytest.raises(ValueError, match='differs'):
        verify_archive_member(tmp_path, source)
