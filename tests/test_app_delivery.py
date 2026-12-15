"""Delivery safety and nonblocking observed-snapshot behavior."""
import gzip
from io import BytesIO
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer
import json
import urllib.request
import pytest
import scripts.api_server as api
import scripts.top_down_service as service
from scripts.serve_dashboard import public_file


def test_compiled_asset_paths_cannot_read_private_files(tmp_path):
    (tmp_path/'index.html').write_text('built app')
    (tmp_path/'assets').mkdir();(tmp_path/'assets/data.json').write_text('{}')
    assert public_file('/?module=world',tmp_path)==tmp_path/'index.html'
    assert public_file('/assets/data.json?v=1',tmp_path)==tmp_path/'assets/data.json'
    for path in ['/../AGENTS.md','/%2e%2e/AGENTS.md','/.env','/assets/../../private','/src/App.tsx','/assets\\..\\.env']:
        assert public_file(path,tmp_path) is None


def test_request_json_is_bounded_and_requires_an_object():
    handler=object.__new__(api.RrgApiHandler)
    for value in ['[]','null','broken']:
        handler.headers={'Content-Length':str(len(value))};handler.rfile=BytesIO(value.encode())
        with pytest.raises(ValueError):handler._read_json_body()
    handler.headers={'Content-Length':'1048577'}
    with pytest.raises(ValueError,match='limit'):handler._read_json_body()
    handler.headers={'Content-Length':'-1'}
    with pytest.raises(ValueError):handler._read_json_body()


def test_api_gzip_roundtrip_etag_and_cross_site_mutation_rejection(monkeypatch):
    class Handler(api.RrgApiHandler):
        def do_GET(self):self._send_json(200,{'ok':True,'data':'observed '*500})
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f'http://127.0.0.1:{server.server_port}'
        with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'gzip'})) as response:
            assert response.headers['Content-Encoding']=='gzip'
            assert json.loads(gzip.decompress(response.read()))['ok']
            etag=response.headers['ETag']
            assert response.headers.get('Access-Control-Allow-Origin') is None
        with pytest.raises(urllib.error.HTTPError) as cached:
            urllib.request.urlopen(urllib.request.Request(url,headers={'If-None-Match':etag}))
        assert cached.value.code==304
        with pytest.raises(urllib.error.HTTPError) as denied:
            urllib.request.urlopen(urllib.request.Request(url+'/api/saved-stocks',data=b'{}',headers={'Origin':'https://untrusted.example','Content-Type':'application/json'}))
        assert denied.value.code==403
    finally:server.shutdown();server.server_close()


def test_top_down_serves_last_snapshot_without_waiting_or_duplicate_workers(monkeypatch):
    class Worker:
        count=0
        def __init__(self,**kwargs):Worker.count+=1
        def start(self):pass
    monkeypatch.setattr(service,'Thread',Worker)
    monkeypatch.setattr(service,'_payload',{'asOf':'2026-12-14','stocks':[]})
    monkeypatch.setattr(service,'_running',False);monkeypatch.setattr(service,'_last_attempt',0.)
    one=service.current_payload();two=service.current_payload()
    assert one['recalculating'] and two['recalculating']
    assert one['payload']['asOf']=='2026-12-14' and Worker.count==1


def test_failed_top_down_recalculation_preserves_observed_snapshot(monkeypatch):
    observed={'stocks':[{'symbol':'REAL'}]}
    monkeypatch.setattr(service,'_payload',observed);monkeypatch.setattr(service,'_running',True)
    def fail():raise RuntimeError('provider/internal failure')
    monkeypatch.setattr(service,'build_payload',fail)
    service._recalculate()
    assert service._payload is observed and not service._running and 'retained' in service._error


def test_market_freshness_uses_confirmed_observations_not_generation_day():
    from scripts.data_freshness import payload_freshness
    payload={'asOfDate':'14th Dec 2026','instruments':[{'series':{'weekly':[{'date':'11th Dec 2026'},{'date':'18th Dec 2026','isPartial':True}]}}]}
    rows=payload_freshness('india',payload,target='2026-12-11')
    assert rows[0]=={'label':'India RRG','date':'2026-12-11','status':'Current'}


def test_top_down_polling_unchanged_inputs_stays_current_without_restarting(monkeypatch):
    monkeypatch.setattr(service,'_payload',{'stocks':[]})
    monkeypatch.setattr(service,'_running',False);monkeypatch.setattr(service,'_last_attempt',0.)
    monkeypatch.setattr(service,'_last_signature',('same',))
    monkeypatch.setattr(service,'_input_signature',lambda:('same',))
    monkeypatch.setattr(service,'Thread',lambda **_: (_ for _ in ()).throw(AssertionError('Unchanged data must not replay')))
    assert service.current_payload()['recalculating'] is False
    assert service.current_payload()['recalculating'] is False


def test_top_down_completes_current_signature_but_rechecks_changes_during_calculation(monkeypatch):
    monkeypatch.setattr(service,'build_payload',lambda:{'stocks':[]})
    monkeypatch.setattr(service,'_input_signature',lambda:('stable',))
    monkeypatch.setattr(service,'_last_signature',None)
    service._recalculate()
    assert service._last_signature==('stable',) and service._running is False
    inputs=iter([('old',),('new',)])
    monkeypatch.setattr(service,'_input_signature',lambda:next(inputs))
    service._recalculate()
    assert service._last_signature is None
