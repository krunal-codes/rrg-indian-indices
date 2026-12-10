from pathlib import Path
import json
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dvm_worker as worker
import api_server as api


def test_worker_starts_once_and_login_uses_separate_explicit_mode(tmp_path, monkeypatch):
    monkeypatch.setattr(worker, 'STATUS_PATH', tmp_path / 'runtime' / 'dvm-status.json')
    monkeypatch.setattr(worker.shutil, 'which', lambda _: '/usr/bin/node')
    monkeypatch.setattr(worker.os, 'kill', lambda *_: None)
    calls = []
    def spawn(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(pid=123)
    monkeypatch.setattr(worker.subprocess, 'Popen', spawn)
    assert worker.start_collector(login=True)['state'] == 'starting'
    worker.start_collector()
    assert len(calls) == 1
    assert calls[0][-1] == '--login'


def test_dead_worker_reports_interruption_without_erasing_status(tmp_path, monkeypatch):
    status = tmp_path / 'dvm-status.json'
    monkeypatch.setattr(worker, 'STATUS_PATH', status)
    status.write_text(json.dumps({'state':'running','pid':123,'completed':4}))
    def missing(*_):
        raise ProcessLookupError()
    monkeypatch.setattr(worker.os, 'kill', missing)
    assert worker.collector_status()['state'] == 'interrupted'
    assert worker.collector_status()['completed'] == 4
    assert json.loads(status.read_text())['state'] == 'running'


def test_collector_endpoint_rejects_remote_origin_before_launch():
    handler = object.__new__(api.RrgApiHandler)
    handler.path = '/api/india/dvm/collect'
    handler.headers = {'Origin':'https://example.com'}
    responses = []
    handler._send_json = lambda status, body: responses.append((status,body))
    handler.do_POST()
    assert responses[0][0] == 403
