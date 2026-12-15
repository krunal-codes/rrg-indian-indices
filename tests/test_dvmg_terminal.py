"""Synthetic fixtures exercise security identity, stale quotes and proposal status."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_dvmg_terminal import OLD_ISIN, confirmed_terminal_cash, observed_equity_close, select_equity_row, verify_document_identity


def row(**changes):
    return dict(dict(SYMBOL='DHFL', SERIES='EQ', ISIN=OLD_ISIN, TIMESTAMP='11-JUN-2021', CLOSE='16.7'), **changes)


def test_debt_with_same_ticker_never_replaces_missing_equity_or_wrong_isin():
    debt = row(SERIES='N4', ISIN='INE202B07HN7')
    assert select_equity_row([debt], '2021-06-11') is None
    assert select_equity_row([debt, row()], '2021-06-11') == row()
    with pytest.raises(ValueError): select_equity_row([row(ISIN='INE000000000')], '2021-06-11')
    with pytest.raises(ValueError): select_equity_row([row(),row()], '2021-06-11')


def test_suspension_or_stale_row_cannot_create_exit_price():
    assert observed_equity_close(row(), '2021-06-11', '2021-06-14') == '16.7'
    assert observed_equity_close(row(), '2021-06-14', '2021-06-14') is None
    assert observed_equity_close(row(), '2021-06-13', '2021-06-14') is None
    with pytest.raises(ValueError): select_equity_row([row()], '2021-06-14')


def test_proposed_zero_is_not_confirmed_cash_and_wrong_document_is_rejected():
    event = dict(isin=OLD_ISIN, instrument_kind='equity', event_type='equity_extinguishment',
                 stage='proposed', proposed_cash_per_old_share_inr='0', confirmed_cash_per_old_share_inr=None)
    assert confirmed_terminal_cash(event) is None
    event.update(stage='completed', confirmed_cash_per_old_share_inr='0')
    assert confirmed_terminal_cash(event) == '0'
    with pytest.raises(ValueError): confirmed_terminal_cash(dict(event, instrument_kind='debt'))
    with pytest.raises(ValueError): verify_document_identity('Voluntary Delisting - DHFL', 'post-transaction-results')
