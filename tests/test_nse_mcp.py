import json
import pytest
from scripts import nse_mcp


def test_nse_mcp_pacing_survives_process_state_and_rolling_window():
    assert nse_mcp.request_delay({'lastStarted':100},103)==3
    assert nse_mcp.request_delay({'attempts':[100]*10},110)>50
    assert nse_mcp.request_delay({'blockedUntil':500},110)==390
    assert nse_mcp.request_delay({'attempts':[1]*10,'lastStarted':1},100)==0


def test_nse_mcp_excludes_mutations_and_checks_advertised_arguments():
    with pytest.raises(ValueError):nse_mcp.validate('bhavcopy','force_gc',{})
    with pytest.raises(ValueError):nse_mcp.validate('cm-market','cm_get_stock_quote',{'symbol':'A','unexpected':True})
    with pytest.raises(ValueError):nse_mcp.validate('bhavcopy','get_bulk_quote',{'symbols':['A']*51})


def test_nse_mcp_cache_preserves_provider_clock_basis_and_avoids_network(tmp_path,monkeypatch):
    for key,name in [('CACHE','cache'),('STATE','state.json'),('LOCK','lock')]:monkeypatch.setattr(nse_mcp,key,tmp_path/name)
    calls=[]
    async def remote(*args):calls.append(args);return {'updatedAt':'2026-12-11T10:00:00Z','stock':{'symbol':'A','lastTradedPrice':100}}
    monkeypatch.setattr(nse_mcp,'_remote',remote)
    one=nse_mcp.fetch('cm-market','cm_get_stock_quote',{'symbol':'A'})
    two=nse_mcp.fetch('cm-market','cm_get_stock_quote',{'symbol':'A'})
    assert one==two and len(calls)==1 and one['data']['updatedAt']=='2026-12-11T10:00:00Z'
    assert 'unadjusted' in one['priceBasis'] and len(list((tmp_path/'cache/observations').rglob('*.json')))==1
    assert len(json.loads((tmp_path/'state.json').read_text())['attempts'])==1
