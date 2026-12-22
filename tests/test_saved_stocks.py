"""Saved membership must survive screens, refresh failures and process restarts."""
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import saved_stocks as saved

@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(saved,'SAVED_PATH',tmp_path/'saved.json')
    monkeypatch.setattr(saved,'STAGE_PATH',tmp_path/'stage.json')
    monkeypatch.setattr(saved,'ENV_PATH',tmp_path/'.env.local')
    monkeypatch.delenv('SAVED_STOCKS_GIST_ID', raising=False)
    saved._CUSTOM.clear()
    saved._CLOUD_STATE.update({'token': None, 'etag': None, 'lastPull': 0.0, 'lastSync': None})
    row = {'symbol':'DLF','name':'DLF Ltd','stage':'Stage 2','price':100,'above200Sma':True}
    saved.STAGE_PATH.write_text(json.dumps({'asOfDate':'2026-12-04','stocks':[row]}))
    yield row
    saved._CUSTOM.clear()

def test_save_normalization_duplicates_and_restart(store):
    first = saved.change_saved_stock('save',' dlf.ns ')
    saved.change_saved_stock('save','DLF')
    saved._CUSTOM.clear()  # No browser or in-memory membership needed.
    result = saved.get_saved_stocks()
    assert result['totalStocks'] == 1
    assert result['stocks'][0]['savedAt'] == first['stocks'][0]['savedAt']
    assert json.loads(saved.SAVED_PATH.read_text())['entries'][0]['symbol'] == 'DLF'

def test_leaving_stage_and_sma_does_not_remove_saved_stock(store):
    saved.change_saved_stock('save','DLF')
    updated = {**store,'stage':'Stage 4','above200Sma':False,'price':80}
    saved.STAGE_PATH.write_text(json.dumps({'asOfDate':'2026-12-08','stocks':[updated]}))
    result = saved.get_saved_stocks()['stocks'][0]
    assert result['stage'] == 'Stage 4'
    assert result['above200Sma'] is False
    assert result['savedDataAsOf'] == '2026-12-08'

def test_imported_stock_survives_list_replacement_and_remove_is_persistent(store):
    saved.remember_custom_stocks({'asOfDate':'2026-12-07','stocks':[{**store,'symbol':'CUSTOM'}]})
    saved.change_saved_stock('save','CUSTOM')
    saved._CUSTOM.clear()
    assert saved.get_saved_stocks()['stocks'][0]['symbol'] == 'CUSTOM'
    assert saved.change_saved_stock('remove','CUSTOM')['totalStocks'] == 0
    assert saved.get_saved_stocks()['totalStocks'] == 0

def test_refresh_keeps_membership_and_dates_on_missing_or_failure(store, monkeypatch):
    import generate_stage2_stocks
    saved.change_saved_stock('save','DLF')
    saved.STAGE_PATH.write_text(json.dumps({'stocks':[]}))
    monkeypatch.setattr(generate_stage2_stocks,'analyze_custom_symbols',lambda symbols:{'stocks':[]})
    assert saved.refresh_saved_stocks()
    assert saved.get_saved_stocks()['stocks'][0]['savedDataAsOf'] == '2026-12-04'
    def fail(symbols): raise RuntimeError('Provider unavailable')
    monkeypatch.setattr(generate_stage2_stocks,'analyze_custom_symbols',fail)
    assert saved.refresh_saved_stocks()
    assert saved.get_saved_stocks()['totalStocks'] == 1

def test_refresh_persists_new_snapshot_without_browser(store,monkeypatch):
    import generate_stage2_stocks
    saved.change_saved_stock('save','DLF')
    monkeypatch.setattr(generate_stage2_stocks,'analyze_custom_symbols',lambda symbols:{'asOfDate':'2026-12-08','stocks':[{**store,'price':120}]})
    assert saved.refresh_saved_stocks() == []
    saved._CUSTOM.clear()
    assert saved.get_saved_stocks()['stocks'][0]['price'] == 120

@pytest.mark.parametrize('action,symbol',[('save','../x'),('save','UNKNOWN'),('other','DLF')])
def test_reject_invalid_or_unverified_stock(store,action,symbol):
    with pytest.raises(ValueError): saved.change_saved_stock(action,symbol)
    assert not saved.SAVED_PATH.exists()

def test_corrupt_file_is_preserved(store):
    saved.SAVED_PATH.write_text('broken')
    with pytest.raises(ValueError): saved.change_saved_stock('save','DLF')
    assert saved.SAVED_PATH.read_text() == 'broken'

def test_api_saves_and_reads_same_shortlist(store):
    import api_server
    handler = object.__new__(api_server.RrgApiHandler)
    handler.path='/api/saved-stocks'
    handler._read_json_body=lambda:{'action':'save','symbol':'DLF'}
    responses=[]
    handler._send_json=lambda status,body:responses.append((status,body))
    handler.do_POST()
    handler.do_GET()
    assert [s for s,_ in responses] == [200,200]
    assert responses[1][1]['payload']['stocks'][0]['symbol'] == 'DLF'

def test_bulk_save_is_atomic_and_idempotent(store, monkeypatch):
    import api_server

    saved.remember_custom_stocks({'asOfDate': '2026-12-07', 'stocks': [{**store, 'symbol': 'CUSTOM'}]})
    monkeypatch.setattr(saved, '_resolve_cached_stock', lambda symbol: None)
    handler = object.__new__(api_server.RrgApiHandler)
    handler.path = '/api/saved-stocks'
    request = {'action': 'save', 'symbols': ['DLF', 'MISSING']}
    handler._read_json_body = lambda: request
    responses = []
    handler._send_json = lambda status, body: responses.append((status, body))

    handler.do_POST()
    assert responses[-1][0] == 400
    assert not saved.SAVED_PATH.exists()

    request['symbols'] = [' dlf.ns ', 'DLF', 'CUSTOM']
    handler.do_POST()
    status, body = responses[-1]
    assert status == 200
    assert [row['symbol'] for row in body['payload']['stocks']] == ['DLF', 'CUSTOM']

    handler.do_POST()
    assert responses[-1][1]['payload']['stocks'] == body['payload']['stocks']


def test_rrg_short_history_stock_can_be_saved_without_fabricated_stage(store,tmp_path,monkeypatch):
    import pandas as pd
    import stock_mini_charts
    import generate_stage2_stocks
    import volume_spikes
    prices = tmp_path/'rrg.csv.gz'
    indices = tmp_path/'indices.csv.gz'
    dates = pd.bdate_range('2026-01-01',periods=100)
    pd.DataFrame({'NEW.NS':range(100,200)},index=dates).rename_axis('Date').to_csv(prices)
    pd.DataFrame({'NIFTY_50':range(100,200)},index=dates).rename_axis('date').to_csv(indices)
    monkeypatch.setattr(stock_mini_charts,'PRICE_PATHS',(prices,))
    monkeypatch.setattr(generate_stage2_stocks,'INDIA_INDICES_CACHE',indices)
    monkeypatch.setattr(volume_spikes,'VOLUME_CACHE',tmp_path/'missing-volume.csv.gz')
    monkeypatch.setattr(saved,'ROOT',tmp_path)
    result = saved.change_saved_stock('save','NEW.NS')['stocks'][0]
    assert result['symbol'] == 'NEW'
    assert result['stage'] == 'Unavailable'
    assert result['above200Sma'] is None
    assert result['price'] == 199
    assert result['trend1y']['points'][-1]['sma200'] is None


def test_cloud_gist_sync_pushes_on_save_and_pulls_when_local_empty(store, tmp_path, monkeypatch):
    (tmp_path / '.env.local').write_text('SAVED_STOCKS_GIST_ID=gist123\nGITHUB_TOKEN=tok123\n')
    remote = {'content': json.dumps({'version': 1, 'updatedAt': '', 'items': []})}
    def fake_request(method, gist_id, token, body=None, etag=None):
        assert gist_id == 'gist123' and token == 'tok123'
        if method == 'PATCH':
            remote['content'] = body['files']['saved_stocks.json']['content']
            return 200, {'ETag': '"v2"'}, {}
        return 200, {'ETag': '"v2"'}, {'files': {'saved_stocks.json': {'content': remote['content']}}}
    monkeypatch.setattr(saved, '_gist_request', fake_request)
    res = saved.change_saved_stock('save', 'DLF')
    assert res['cloudSync']['ok'] is True
    assert json.loads(remote['content'])['items'][0]['symbol'] == 'DLF'
    # Simulate fresh machine with empty local saved_stocks.json
    saved.SAVED_PATH.unlink()
    saved._CLOUD_STATE['lastPull'] = 0.0
    pulled = saved.get_saved_stocks()
    assert pulled['cloudSync']['ok'] is True
    assert [s['symbol'] for s in pulled['stocks']] == ['DLF']
