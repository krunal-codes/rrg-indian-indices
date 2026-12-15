"""New lazy routes must not shadow parsing used by existing India RRG GET routes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import api_server as api
import top_down


def response_for(path):
    handler=object.__new__(api.RrgApiHandler)
    handler.path=path
    result=[]
    handler._send_json=lambda status,body:result.append((status,body))
    handler.do_GET()
    return result


def test_subindustry_route_parses_existing_query_without_candle_import(monkeypatch):
    calls=[]
    monkeypatch.setattr(api,'_SUB_INDUSTRIES_RRG_CACHE',{})
    def build(**kwargs):
        calls.append(kwargs)
        return {'subIndustriesCount':0,'instruments':[]}
    monkeypatch.setattr(api,'build_sub_industries_index_rrg_payload',build)
    result=response_for('/api/india/sub-industries-rrg?benchmark=NIFTY_50&minStocks=1')
    assert result==[(200,{'ok':True,'subIndustriesCount':0,'instruments':[]})]
    assert calls==[{'benchmark':'NIFTY_50','quadrants':None,'min_stocks':1}]


def test_candle_route_still_uses_module_query_parser(monkeypatch):
    calls=[]
    def candles(symbol,asof):
        calls.append((symbol,asof))
        return {'points':[]}
    monkeypatch.setattr(top_down,'load_candles',candles)
    assert response_for('/api/india/top-down/candles?symbol=M%26M&asOf=2026-12-11')==[(200,{'ok':True,'payload':{'points':[]}})]
    assert calls==[('M&M','2026-12-11')]


def test_unrecognized_get_returns_json_instead_of_disconnect():
    assert response_for('/api/not-a-route?x=1')==[(404,{'ok':False,'error':'Not found'})]


def test_official_nse_routes_preserve_level_and_code(monkeypatch):
    import nse_industry_rrg
    calls=[]
    monkeypatch.setattr(nse_industry_rrg,'build_nse_rrg',lambda level: calls.append(level) or {'instruments':[]})
    monkeypatch.setattr(nse_industry_rrg,'build_nse_group_stocks',lambda level,code: calls.append((level,code)) or {'instruments':[]})
    assert response_for('/api/india/nse-classification-rrg?level=industry')==[(200,{'ok':True,'instruments':[]})]
    assert response_for('/api/india/nse-classification-stocks?level=basic&code=IN080101001')==[(200,{'ok':True,'instruments':[]})]
    assert calls==['industry',('basic','IN080101001')]


def test_refresh_result_serves_current_files_instead_of_previous_job_payload(monkeypatch, tmp_path):
    import json
    import refresh_jobs
    monkeypatch.setattr(api, 'ROOT', tmp_path)
    monkeypatch.setattr(refresh_jobs, 'RUNTIME', tmp_path / '.runtime')
    refresh_jobs.write(refresh_jobs.RUNTIME / 'refresh-market-result.json', {'id':'finished', 'payloads':{'india':{'asOfDate':'old'}}})
    path = tmp_path / 'src/data/indianIndicesBootstrap.json'
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({'asOfDate':'latest individual refresh'}))
    result = response_for('/api/refresh-jobs/result')
    assert result == [(200, {'ok':True, 'id':'finished', 'payloads':{'india':{'asOfDate':'latest individual refresh'}}})]


def test_refresh_status_failure_returns_json_and_preserves_saved_data(monkeypatch):
    import refresh_jobs
    def unavailable():
        raise ValueError('Invalid source status')
    monkeypatch.setattr(refresh_jobs, 'statuses', unavailable)
    result = response_for('/api/refresh-jobs/status')
    assert result[0][0] == 503 and not result[0][1]['ok']
