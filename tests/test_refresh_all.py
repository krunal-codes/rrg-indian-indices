"""Refresh orchestration: full payload delivery, partial failures and duplicate jobs."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import api_server as api


def setup_refresh(monkeypatch, tmp_path):
    (tmp_path / 'src/data').mkdir(parents=True)
    payload = {'asOfDate': 'test-observation'}
    for filename in ['terminalIntelligence', 'stage2Stocks', 'athBreakouts']:
        (tmp_path / f'src/data/{filename}.json').write_text(json.dumps(payload))
    monkeypatch.setattr(api, 'ROOT', tmp_path)
    monkeypatch.setattr(api, 'TERMINAL_PATH', tmp_path / 'src/data/terminalIntelligence.json')
    monkeypatch.setattr(api, 'refresh_official_prices', lambda: (None, ['India partial source']))
    monkeypatch.setattr(api, 'build_bootstrap_payload', lambda _: payload)
    monkeypatch.setattr(api, 'refresh_world_prices', lambda: (None, []))
    monkeypatch.setattr(api, 'build_world_bootstrap_payload', lambda _: payload)
    monkeypatch.setattr(api, 'generate_risk_regime_payload', lambda **_: payload)
    for name in ['refresh_terminal', 'refresh_stage2', 'refresh_ath_breakouts']:
        monkeypatch.setattr(api, name, lambda: None)
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/refresh-all'
    result = []
    handler._send_json = lambda status, body: result.append((status, body))
    return handler, result


def test_refresh_all_delivers_all_six_and_invalidates_drilldowns(monkeypatch, tmp_path):
    handler, result = setup_refresh(monkeypatch, tmp_path)
    api._SECTOR_STOCKS_CACHE['old'] = {}
    handler.do_POST()
    status, body = result[0]
    assert status == 200
    assert body['refreshedCount'] == body['totalSteps'] == 6
    assert set(body['payloads']) == {'india', 'world', 'terminal', 'riskRegime', 'stage2', 'athBreakouts'}
    assert body['warnings'] == ['India partial source']
    assert not api._SECTOR_STOCKS_CACHE
    assert not api._REFRESH_ALL_LOCK.locked()


def test_partial_failure_returns_successful_payloads_and_continues(monkeypatch, tmp_path):
    handler, result = setup_refresh(monkeypatch, tmp_path)
    def fail(**_):
        raise RuntimeError('provider unavailable')
    monkeypatch.setattr(api, 'generate_risk_regime_payload', fail)
    handler.do_POST()
    status, body = result[0]
    assert status == 200 and body['refreshedCount'] == 5
    assert 'riskRegime' not in body['payloads']
    assert body['payloads']['athBreakouts']
    assert next(step for step in body['steps'] if step['id'] == 'riskRegime')['error'] == 'provider unavailable'
    assert not api._REFRESH_ALL_LOCK.locked()


def test_duplicate_refresh_is_rejected(monkeypatch, tmp_path):
    handler, result = setup_refresh(monkeypatch, tmp_path)
    api._REFRESH_ALL_LOCK.acquire()
    try:
        handler.do_POST()
        assert result[0][0] == 409
    finally:
        api._REFRESH_ALL_LOCK.release()


def test_all_failures_are_reported_without_replacing_cached_data(monkeypatch, tmp_path):
    handler, result = setup_refresh(monkeypatch, tmp_path)
    def fail(*_, **__):
        raise RuntimeError('provider unavailable')
    for name in ['refresh_official_prices', 'refresh_world_prices', 'generate_risk_regime_payload', 'refresh_terminal', 'refresh_stage2', 'refresh_ath_breakouts']:
        monkeypatch.setattr(api, name, fail)
    handler.do_POST()
    status, body = result[0]
    assert status == 500 and not body['ok']
    assert body['refreshedCount'] == 0 and body['payloads'] == {}
    assert len(body['steps']) == 6
    assert not api._REFRESH_ALL_LOCK.locked()
