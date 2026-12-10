"""Cash-equity history: source schema, date coverage, sums and offline fallback."""
from pathlib import Path
import sys
import shutil
import pytest
import requests
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cash_flow_history as history
ROOT = Path(__file__).resolve().parents[1]


def test_source_rows_use_net_cash_columns_and_label_mtd():
    rows = history.parse_monthly_cash_history((ROOT / 'tests/fixtures/moneycontrol_cash_history.html').read_text())
    by_month = {row['monthIso']: row for row in rows}
    assert list(by_month) == ['2016-12', '2020-03', '2026-11', '2026-12']
    assert by_month['2016-12']['fiiNetCr'] == -11325.28
    assert by_month['2016-12']['diiNetCr'] == 9136.09
    assert by_month['2020-03']['combinedNetCr'] == -10221.52
    assert by_month['2026-12']['combinedNetCr'] == 3249.96
    assert by_month['2026-12']['isPartial']
    assert by_month['2026-12']['observedThrough'] == '2026-12-04'
    assert not by_month['2026-11']['isPartial']


def test_misaligned_gross_net_columns_are_rejected():
    html = '<table><tr><th>FII Rs Crores DII Rs Crores</th></tr><tr><td>December 2016</td><td>74545.48</td><td>85870.76</td><td>100</td><td>42473.11</td><td>33337.02</td><td>9136.09</td></tr></table>'
    assert history.parse_monthly_cash_history(html) == []


def test_committed_ten_year_snapshot_has_no_gaps_or_duplicate_months():
    import json
    rows = json.loads((ROOT / 'src/data/terminalIntelligence.json').read_text())['institutionalFlows']['monthlyCashComparison']
    keys = [row['monthIso'] for row in rows]
    first_year, first_month = map(int, keys[0].split('-'))
    last_year, last_month = map(int, keys[-1].split('-'))
    assert (last_year * 12 + last_month) - (first_year * 12 + first_month) == 120
    assert len(keys) == len(set(keys)) == 121
    for previous, current in zip(keys, keys[1:]):
        py, pm = map(int, previous.split('-')); cy, cm = map(int, current.split('-'))
        assert cy * 12 + cm == py * 12 + pm + 1
    for row in rows:
        assert row['combinedNetCr'] == pytest.approx(row['fiiNetCr'] + row['diiNetCr'], abs=.01)
        assert row['sourceUrl'] == history.SOURCE_URL
    assert all(not row['isPartial'] for row in rows[:-1])


def test_network_failure_preserves_verified_history(monkeypatch, tmp_path):
    cache = tmp_path / 'history.csv'
    shutil.copy(history.CACHE_PATH, cache)
    def fail(*_, **__):
        raise requests.ConnectionError('offline')
    monkeypatch.setattr(history.requests, 'get', fail)
    rows = history.fetch_monthly_cash_history(cache)
    assert len(rows) == 121
    assert rows[0]['monthIso'] == '2016-12'
    assert rows[-1]['monthIso'] == '2026-12'
    assert cache.read_bytes() == history.CACHE_PATH.read_bytes()


def test_short_source_response_does_not_truncate_cached_history(monkeypatch, tmp_path):
    cache = tmp_path / 'history.csv'
    shutil.copy(history.CACHE_PATH, cache)
    class Response:
        text = (ROOT / 'tests/fixtures/moneycontrol_cash_history.html').read_text()
        def raise_for_status(self):
            pass
    monkeypatch.setattr(history.requests, 'get', lambda *_, **__: Response())
    rows = history.fetch_monthly_cash_history(cache)
    assert len(rows) == 121
    assert len(history.load_cached_history(cache)) == len(history.load_cached_history())
    assert not cache.with_suffix('.csv.tmp').exists()
