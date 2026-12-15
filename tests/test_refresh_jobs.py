"""Durable job admission, source failures and market-first sequencing."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import refresh_jobs as jobs


def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, 'RUNTIME', tmp_path / '.runtime')
    monkeypatch.setattr(jobs, 'ROOT', tmp_path)
    monkeypatch.setattr(jobs, 'statuses', lambda: {'ok': True})


def test_everything_reserves_both_jobs_and_rejects_duplicate_across_reload(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(jobs.subprocess, 'Popen', lambda *a, **k: calls.append(a) or SimpleNamespace(pid=os.getpid()))
    assert jobs.start('everything')['ok']
    assert jobs.status('market')['state'] == 'starting'
    assert jobs.status('slow')['state'] == 'waiting'
    assert not jobs.start('market')['ok']
    assert not jobs.start('slow')['ok']
    assert len(calls) == 1


def test_dead_worker_is_interrupted_without_advancing_success_time(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    jobs.write(jobs.RUNTIME / 'refresh-market-status.json', {'state':'running', 'pid':99999999, 'lastSuccessfulAt':'2026-12-12T10:00:00Z'})
    result = jobs.status('market')
    assert result['state'] == 'interrupted'
    assert result['lastSuccessfulAt'] == '2026-12-12T10:00:00Z'


def test_everything_runs_market_before_slow_even_if_market_partial(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    for kind in ('market','slow'):
        jobs.write(jobs.RUNTIME / f'refresh-{kind}-status.json', {'id':'test', 'state':'starting', 'pid':os.getpid()})
    order = []
    monkeypatch.setattr(jobs, 'run_market', lambda _: order.append('market'))
    monkeypatch.setattr(jobs, 'run_slow', lambda _: order.append('slow'))
    jobs.run('everything', 'test')
    assert order == ['market', 'slow']


def test_partial_market_retains_last_success_and_continues_later_steps(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    import refresh_step
    calls = []
    def step(name):
        calls.append(name)
        if name == 'india':
            raise RuntimeError('Provider unavailable')
        return {'payload': {'asOfDate':'2026-12-14'}, 'warnings': []}
    monkeypatch.setattr(refresh_step, 'run_refresh_step', step)
    monkeypatch.setattr(jobs.subprocess, 'run', lambda *a, **k: None)
    jobs.RUNTIME.mkdir()
    state = {'id':'test', 'lastSuccessfulAt':'2026-12-12T10:00:00Z'}
    jobs.run_market(state)
    assert state['state'] == 'partial'
    assert state['lastSuccessfulAt'] == '2026-12-12T10:00:00Z'
    assert calls[-1] == 'athBreakouts' and state['completed'] == 7
    assert 'india' not in jobs.read(jobs.RUNTIME / 'refresh-market-result.json')['datasets']


def test_slow_does_not_claim_success_for_blocked_login_or_failed_fundamentals(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    import business_fundamentals as fundamentals
    import dvm_worker
    monkeypatch.setattr(fundamentals, 'start_collection', lambda: {'state':'complete', 'completed':47, 'total':47, 'failures':47})
    monkeypatch.setattr(dvm_worker, 'start_collector', lambda: {'state':'needs_login'})
    monkeypatch.setattr(jobs, 'source_updated_at', lambda: {'screener':'2026-12-12', 'dvm':None})
    state = {'id':'test', 'lastSuccessfulAt':'2026-12-12T10:00:00Z'}
    jobs.run_slow(state)
    assert state['state'] == 'partial' and state['completed'] == 2
    assert state['lastSuccessfulAt'] == '2026-12-12T10:00:00Z'
    assert state['sourceUpdatedAt']['screener'] == '2026-12-12'


def test_legacy_route_and_new_jobs_cannot_overlap(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    assert jobs.reserve_legacy()
    assert not jobs.start('everything')['ok']
    jobs.release_legacy()
    assert not jobs.legacy_running()


def test_job_start_endpoint_returns_accepted_or_conflict_without_waiting(monkeypatch):
    import api_server as api
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/refresh-jobs/start'
    handler.headers = {}
    handler._read_json_body = lambda: {'mode':'market'}
    result = []
    handler._send_json = lambda code, body: result.append((code, body))
    monkeypatch.setattr(jobs, 'start', lambda mode: {'ok':True, 'market':{'state':'starting'}})
    handler.do_POST()
    assert result[0][0] == 202
    monkeypatch.setattr(jobs, 'start', lambda mode: {'ok':False, 'error':'Already running'})
    handler.do_POST()
    assert result[1][0] == 409


def test_source_update_times_use_successful_observations_never_failed_attempts(monkeypatch, tmp_path):
    import business_fundamentals as fundamentals
    import dvm_cache
    path = tmp_path / 'fundamentals.json'
    monkeypatch.setattr(fundamentals, 'CACHE', path)
    jobs.write(path, {
        'A':{'state':'available','retrievedOn':'2026-12-13','retrievedAt':'2026-12-13T12:00:00Z'},
        'B':{'state':'stale','retrievedOn':'2026-12-12','lastAttemptOn':'2026-12-14'},
        'C':{'state':'unavailable','lastAttemptOn':'2026-12-14'},
    })
    monkeypatch.setattr(dvm_cache, 'get_dvm_cache', lambda:{'stocks':{
        'A':{'status':'available','fetchedAt':'2026-12-12T12:25:00Z','lastAttemptAt':'2026-12-14T12:00:00Z'},
        'B':{'status':'blocked','fetchedAt':'2026-12-14T12:00:00Z'},
    }})
    assert jobs.source_updated_at() == {'screener':'2026-12-13T12:00:00Z','dvm':'2026-12-12T12:25:00Z'}


def test_everything_waits_for_an_existing_source_collector_without_spawning(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    monkeypatch.setattr(jobs, 'statuses', lambda:{'ok':True,'sources':{'screener':{'state':'running'}}})
    monkeypatch.setattr(jobs.subprocess, 'Popen', lambda *a, **k: (_ for _ in ()).throw(AssertionError('Duplicate collection started')))
    result = jobs.start('everything')
    assert not result['ok'] and 'already running' in result['error']
