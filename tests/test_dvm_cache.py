import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dvm_cache as dvm
import api_server as api


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setattr(dvm, 'CACHE_PATH', tmp_path / 'dvm.json')
    return {'symbol': 'DLF', 'durability': 70, 'valuation': 27.8, 'momentum': 61.1,
            'fetchedAt': '2026-12-08T16:00:00Z', 'status': 'available',
            'sourceUrl': 'https://trendlyne.com/equity/337/DLF/dlf-ltd/'}


def test_missing_cache_is_empty_and_failed_refresh_preserves_old_scores_and_date(cache):
    assert dvm.get_dvm_cache()['stocks'] == {}
    dvm.merge_dvm_rows([cache])
    failed = {**cache, 'durability': None, 'valuation': None, 'momentum': None,
              'fetchedAt': '2026-12-08T16:05:00Z', 'status': 'blocked', 'error': 'HTTP 429'}
    dvm.merge_dvm_rows([failed])
    row = dvm.get_dvm_cache()['stocks']['DLF']
    assert row['durability'] == 70
    assert row['fetchedAt'] == cache['fetchedAt']
    assert row['lastAttemptStatus'] == 'blocked'
    assert row['lastAttemptAt'] == failed['fetchedAt']
    assert row['scoreAsOf'] is None
    dvm.merge_dvm_rows([cache])  # Older observation must not erase the failed refresh marker.
    assert dvm.get_dvm_cache()['stocks']['DLF']['lastAttemptStatus'] == 'blocked'


@pytest.mark.parametrize('change', [
    {'durability': True}, {'momentum': 101}, {'valuation': float('nan')},
    {'sourceUrl': 'https://example.com/'}, {'symbol': 'INFY'}, {'fetchedAt': '2026-12-08'},
    {'status': 'available', 'durability': None},
])
def test_invalid_rows_do_not_replace_existing_cache(cache, change):
    dvm.merge_dvm_rows([cache])
    before = dvm.CACHE_PATH.read_bytes()
    with pytest.raises(ValueError):
        dvm.merge_dvm_rows([{**cache, **change}])
    assert dvm.CACHE_PATH.read_bytes() == before


def test_corrupt_cache_preserved_and_endpoint_reports_error(cache):
    dvm.CACHE_PATH.write_text('{broken')
    with pytest.raises(ValueError):
        dvm.merge_dvm_rows([cache])
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/india/dvm'
    responses = []
    handler._send_json = lambda status, body: responses.append((status, body))
    handler.do_GET()
    assert responses[0][0] == 500
    assert dvm.CACHE_PATH.read_text() == '{broken'


def test_endpoint_returns_observed_data(cache):
    dvm.merge_dvm_rows([cache])
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/india/dvm'
    responses = []
    handler._send_json = lambda status, body: responses.append((status, body))
    handler.do_GET()
    assert responses[0][0] == 200
    assert responses[0][1]['stocks']['DLF']['valuation'] == 27.8
