"""Refresh orchestration: full payload delivery, partial failures and duplicate jobs."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import api_server as api


def test_paced_refresh_status_tracks_live_collector_instead_of_launch_snapshot(monkeypatch):
    monkeypatch.setattr(api,'_REFRESH_ALL_STATUS',{'state':'complete','phase':'paced','completed':6,'total':6,'pacedSources':{'state':'running','completed':0,'total':0}})
    monkeypatch.setattr(api,'business_collection_status',lambda:{'state':'running','completed':20,'total':47})
    result=api.refresh_all_status()
    assert result['running'] and result['pacedRunning'] and not result['marketRunning']
    assert result['pacedSources']['completed']==20 and result['marketState']=='complete'
    monkeypatch.setattr(api,'business_collection_status',lambda:{'state':'complete','completed':47,'total':47,'failures':7})
    result=api.refresh_all_status()
    assert not result['running'] and result['state']=='partial'
    assert result['pacedSources']['completed']==47


def test_completed_market_refresh_status_survives_server_restart(monkeypatch,tmp_path):
    monkeypatch.setattr(api,'ROOT',tmp_path)
    monkeypatch.setattr(api,'_REFRESH_ALL_STATUS',{'state':'complete','phase':'market','completed':6,'total':6,'elapsedSeconds':378})
    api.persist_refresh_status()
    monkeypatch.setattr(api,'_REFRESH_ALL_STATUS',{})
    result=api.refresh_all_status()
    assert result['completed']==6 and result['total']==6 and not result['running'] and result['elapsedSeconds']==378


def setup_refresh(monkeypatch, tmp_path):
    import refresh_jobs
    monkeypatch.setattr(refresh_jobs, "RUNTIME", tmp_path / ".runtime")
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
    monkeypatch.setattr(api, 'run_refresh_step', api.perform_refresh_step)
    monkeypatch.setattr(api, 'refresh_saved_stocks', lambda: [])
    monkeypatch.setattr(api, 'refresh_stock_prices', lambda: [])
    monkeypatch.setattr(api, 'freshness_warnings', lambda *a: [])
    monkeypatch.setattr(api, 'start_business_collection', lambda: {'state':'idle'})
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


def test_timed_out_provider_does_not_block_later_steps_or_retry(monkeypatch, tmp_path):
    handler, result = setup_refresh(monkeypatch, tmp_path)
    original = api.run_refresh_step
    def bounded(step):
        if step == 'india': raise RuntimeError('india exceeded 90s; its worker was stopped')
        return original(step)
    monkeypatch.setattr(api, 'run_refresh_step', bounded)
    handler.do_POST()
    assert result[0][1]['refreshedCount'] == 5
    assert 'exceeded 90s' in result[0][1]['steps'][0]['error']
    assert not api._REFRESH_ALL_LOCK.locked()
    handler.do_POST()
    assert result[1][0] == 200


def test_worker_timeout_kills_and_reaps_owned_job(monkeypatch, tmp_path):
    import refresh_step
    import subprocess
    import signal
    monkeypatch.setattr(refresh_step, 'ROOT', tmp_path)
    class Hung:
        pid = 12345
        waits = []
        def wait(self, timeout=None):
            self.waits.append(timeout)
            if timeout is not None: raise subprocess.TimeoutExpired('worker', timeout)
            return -9
    process = Hung()
    monkeypatch.setattr(refresh_step.subprocess, 'Popen', lambda *a, **k: process)
    kills = []
    monkeypatch.setattr(refresh_step.os, 'killpg', lambda pid, sig: kills.append((pid, sig)))
    import pytest
    with pytest.raises(RuntimeError, match='exceeded 0.01s'):
        refresh_step.run_refresh_step('india', timeout=.01)
    assert kills == [(12345, signal.SIGKILL)]
    assert process.waits == [.01, None]
    assert not list((tmp_path / '.runtime').glob('refresh-*/*'))


def test_refresh_progress_reports_active_dataset_without_starting_work(monkeypatch):
    import time
    monkeypatch.setattr(api, '_REFRESH_ALL_STATUS', {'started':time.monotonic()-4, 'completed':2, 'total':6, 'label':'Risk Regime'})
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/refresh-all/status'
    results=[]
    handler._send_json=lambda status, body: results.append((status,body))
    api._REFRESH_ALL_LOCK.acquire()
    try:
        handler.do_GET()
        assert results[0][0]==200
        assert results[0][1]['running'] is True
        assert results[0][1]['label']=='Risk Regime'
        assert results[0][1]['completed']==2
        assert results[0][1]['elapsedSeconds']>=4
        assert 'started' not in results[0][1]
    finally: api._REFRESH_ALL_LOCK.release()


def test_stock_download_precedes_classification_and_breadth(monkeypatch,tmp_path):
    handler,result=setup_refresh(monkeypatch,tmp_path)
    events=[]
    monkeypatch.setattr(api,'refresh_stock_prices',lambda:events.append('download') or [])
    monkeypatch.setattr(api,'refresh_stage2',lambda:events.append('stage2'))
    monkeypatch.setattr(api,'refresh_terminal',lambda:events.append('breadth'))
    handler.do_POST()
    assert events==['download','stage2','breadth']


def test_response_delivery_cannot_hold_or_release_a_later_refresh_lock(monkeypatch,tmp_path):
    handler,_=setup_refresh(monkeypatch,tmp_path)
    def slow_send(status,body):
        assert not api._REFRESH_ALL_LOCK.locked()
        # A second refresh may start while this completed response is delivered.
        api._REFRESH_ALL_LOCK.acquire()
    handler._send_json=slow_send
    try:
        handler.do_POST()
        assert api._REFRESH_ALL_LOCK.locked()  # first response must not unlock the new owner
    finally:
        if api._REFRESH_ALL_LOCK.locked():api._REFRESH_ALL_LOCK.release()


def test_disconnected_client_does_not_leave_refresh_running(monkeypatch,tmp_path):
    import pytest
    handler,_=setup_refresh(monkeypatch,tmp_path)
    def disconnected(*args):raise BrokenPipeError('client disconnected')
    handler._send_json=disconnected
    with pytest.raises(BrokenPipeError):handler.do_POST()
    assert not api._REFRESH_ALL_LOCK.locked()
    assert api._REFRESH_ALL_STATUS['completed']==6
    assert api._REFRESH_ALL_STATUS['state']=='complete'
    assert api._REFRESH_ALL_STATUS['finished']>=api._REFRESH_ALL_STATUS['started']


def test_completed_progress_duration_stops_advancing(monkeypatch):
    monkeypatch.setattr(api,'_REFRESH_ALL_STATUS',{'started':10,'finished':20,'completed':6,'total':6,'state':'complete'})
    handler=object.__new__(api.RrgApiHandler);handler.path='/api/refresh-all/status';result=[]
    handler._send_json=lambda status,body:result.append(body)
    handler.do_GET()
    assert result[0]['elapsedSeconds']==10 and not result[0]['running']


def test_market_phase_always_finishes_before_paced_sources_start(monkeypatch,tmp_path):
    handler,result=setup_refresh(monkeypatch,tmp_path)
    calls=[]
    def run(step):
        assert api._REFRESH_ALL_STATUS['phase']=='market'
        calls.append(step)
        if step=='world':raise RuntimeError('Market feed unavailable')
        return {'payload':{'asOfDate':'2026-12-11'},'warnings':[]}
    def paced():
        assert api._REFRESH_ALL_STATUS['completed']==6
        assert api._REFRESH_ALL_STATUS['phase']=='paced'
        calls.append('screener')
        return {'state':'running'}
    monkeypatch.setattr(api,'run_refresh_step',run)
    monkeypatch.setattr(api,'start_business_collection',paced)
    handler.do_POST()
    assert calls==['india','world','riskRegime','stage2','terminal','athBreakouts','screener']
    assert result[0][1]['refreshOrder']==['market','paced']
    assert result[0][1]['marketPhaseComplete'] is True
    assert result[0][1]['refreshedCount']==5
    assert api._REFRESH_ALL_STATUS['pacedSources']['state']=='running'


def test_paced_provider_cooldown_is_returned_without_retrying_or_failing_market_phase(monkeypatch,tmp_path):
    handler,result=setup_refresh(monkeypatch,tmp_path)
    calls=[]
    def blocked():calls.append('screener');return {'state':'blocked','retryAfterSeconds':3600}
    monkeypatch.setattr(api,'start_business_collection',blocked)
    handler.do_POST()
    body=result[0][1]
    assert calls==['screener'] and body['refreshedCount']==6
    assert body['fundamentals']['state']=='blocked'
    assert api._REFRESH_ALL_STATUS['pacedSources']['retryAfterSeconds']==3600


def test_visible_stock_requests_queue_without_starting_paced_work_during_market_refresh(monkeypatch):
    handler=object.__new__(api.RrgApiHandler);handler.path='/api/india/business-fundamentals/collect'
    handler.headers={};handler._read_json_body=lambda:{'symbols':['TCS']}
    result=[];calls=[]
    handler._send_json=lambda status,body:result.append((status,body))
    monkeypatch.setattr(api,'_REFRESH_ALL_STATUS',{'phase':'market'})
    monkeypatch.setattr(api,'queue_business_collection',lambda symbols:calls.append(('queue',symbols)) or {'state':'queued'})
    monkeypatch.setattr(api,'start_business_collection',lambda *_: (_ for _ in ()).throw(AssertionError('paced source started too early')))
    api._REFRESH_ALL_LOCK.acquire()
    try:handler.do_POST()
    finally:api._REFRESH_ALL_LOCK.release()
    assert calls==[('queue',['TCS'])] and result[0][1]['collector']['state']=='queued'


def test_visible_stock_requests_queue_during_async_market_refresh(monkeypatch):
    import refresh_jobs
    handler=object.__new__(api.RrgApiHandler)
    handler.path='/api/india/business-fundamentals/collect'
    handler.headers={}
    handler._read_json_body=lambda:{'symbols':['TCS']}
    result=[];calls=[]
    handler._send_json=lambda code,body:result.append((code,body))
    monkeypatch.setattr(refresh_jobs,'status',lambda kind:{'state':'running'})
    monkeypatch.setattr(api,'queue_business_collection',lambda symbols:calls.append(symbols) or {'state':'queued'})
    monkeypatch.setattr(api,'start_business_collection',lambda *_:(_ for _ in ()).throw(AssertionError('Paced source started during market phase')))
    handler.do_POST()
    assert result[0][1]['collector']['state']=='queued' and calls==[['TCS']]
