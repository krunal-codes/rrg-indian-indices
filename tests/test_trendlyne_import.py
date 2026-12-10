"""Trendlyne imports must use verified list membership and retain source/missing metadata."""
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import trendlyne_import as importer
SOURCE='https://trendlyne.com/fundamentals/stock-screener/656976/high-dvm-2k-1-1-mcap-under-radar/'

@pytest.mark.parametrize('url',[SOURCE.replace('https:','http:'),SOURCE.replace('trendlyne.com','evil.test'),SOURCE.replace('656976/','bad/'),'https://trendlyne.com/equity/337/DLF/dlf-ltd/'])
def test_invalid_links_never_launch_reader(url,monkeypatch):
    monkeypatch.setattr(importer.subprocess,'Popen',lambda *a,**k:pytest.fail('Reader should not start'))
    with pytest.raises(ValueError):importer.import_trendlyne_screen(url)

def test_import_uses_returned_symbols_and_preserves_unavailable_analysis(monkeypatch):
    import generate_stage2_stocks as engine
    monkeypatch.setattr(importer,'import_trendlyne_screen',lambda url:{'symbols':['DLF','NEW'],'title':'Filtered list','total':2,'sourceUrl':SOURCE,'importedAt':'2026-12-09T02:00:00Z'})
    def analyze(symbols):
        assert symbols==['DLF','NEW']
        return {'stocks':[{'symbol':'DLF'}],'missingSymbols':['NEW'],'totalStocks':1,'asOfDate':'2026-12-08'}
    monkeypatch.setattr(engine,'analyze_custom_symbols',analyze)
    result=importer.analyze_imported_screen([],SOURCE)
    assert result['listSource']=='Trendlyne'
    assert result['listImportedCount']==2
    assert result['missingSymbols']==['NEW']
    assert result['asOfDate']=='2026-12-08'

def test_legacy_screener_link_and_manual_symbols_still_work(monkeypatch):
    import generate_stage2_stocks as engine
    monkeypatch.setattr(engine,'analyze_custom_symbols',lambda **kwargs:{'stocks':[],'input':kwargs})
    assert importer.analyze_imported_screen(['DLF'])['input']['symbols']==['DLF']
    assert importer.analyze_imported_screen([],'https://www.screener.in/screens/1/test/')['listSource']=='Screener.in'

def test_no_silent_truncation_beyond_existing_analysis_limit(monkeypatch):
    monkeypatch.setattr(importer,'import_trendlyne_screen',lambda url:{'symbols':[f'S{i}' for i in range(501)]})
    with pytest.raises(ValueError,match='500-stock'): importer.analyze_imported_screen([],SOURCE)

def test_browser_failures_are_not_treated_as_empty_results(monkeypatch):
    monkeypatch.setattr(importer.shutil,'which',lambda name:'node')
    monkeypatch.setattr(importer.subprocess,'Popen',lambda *a,**k:SimpleNamespace(returncode=1,communicate=lambda **kw:('{"ok":false,"error":"Trendlyne returned HTTP 403"}','')))
    with pytest.raises(RuntimeError,match='403'): importer.import_trendlyne_screen(SOURCE)

def test_login_uses_a_separate_reader_process(monkeypatch,tmp_path):
    calls=[]
    monkeypatch.setattr(importer,'_wait_reader_window',lambda *args:None)
    monkeypatch.setattr(importer,'ROOT',tmp_path)
    monkeypatch.setattr(importer.shutil,'which',lambda name:'node')
    monkeypatch.setattr(importer.subprocess,'Popen',lambda args,**kwargs:(calls.append((args,kwargs)) or SimpleNamespace(pid=123)))
    assert importer.start_trendlyne_login(SOURCE)['started'] is True
    assert calls[0][0][-1]=='--login'
    assert 'import_trendlyne_screen.mjs' in calls[0][0][1]
    assert calls[0][1]['start_new_session'] is True

def test_existing_custom_endpoint_routes_generic_screen_links(monkeypatch):
    import api_server
    monkeypatch.setattr(importer,'analyze_imported_screen',lambda symbols,screen_url:{'stocks':[],'listSourceUrl':screen_url})
    handler=object.__new__(api_server.RrgApiHandler)
    handler.path='/api/india/check-custom-stocks'
    handler._read_json_body=lambda:{'symbols':[],'screenUrl':SOURCE}
    responses=[];handler._send_json=lambda status,body:responses.append((status,body))
    handler.do_POST()
    assert responses[0][0]==200
    assert responses[0][1]['payload']['listSourceUrl']==SOURCE


def test_reader_window_is_not_reported_open_when_worker_exits(tmp_path):
    process=SimpleNamespace(pid=123,poll=lambda:1)
    with pytest.raises(RuntimeError,match='did not open'):
        importer._wait_reader_window(process,tmp_path/'window.json')

def test_reader_window_ready_marker_must_belong_to_worker(tmp_path):
    marker=tmp_path/'window.json'
    marker.write_text('{"pid":123,"state":"open"}')
    importer._wait_reader_window(SimpleNamespace(pid=123,poll=lambda:None),marker)


def test_dvm_observations_are_merged_before_analysis(monkeypatch):
    import generate_stage2_stocks as engine
    import dvm_cache
    observed=[{'symbol':'DLF','durability':70,'valuation':None,'momentum':65,'status':'partial'},
              {'symbol':'ITC','durability':60,'valuation':40,'momentum':70,'status':'available'}]
    monkeypatch.setattr(importer,'import_trendlyne_screen',lambda url:{'symbols':['DLF','ITC'],'scores':observed,'title':'List','total':2,'sourceUrl':SOURCE,'importedAt':'2026-12-09T02:00:00Z'})
    calls=[]
    monkeypatch.setattr(dvm_cache,'merge_dvm_rows',lambda rows:calls.append(rows))
    def analyze(**kwargs):
        assert calls==[observed]
        return {'stocks':[]}
    monkeypatch.setattr(engine,'analyze_custom_symbols',analyze)
    result=importer.analyze_imported_screen([],SOURCE)
    assert result['listDvmCount']==1
    assert result['listImportedCount']==2
