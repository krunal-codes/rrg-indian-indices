from datetime import datetime,timezone
import json
from unittest.mock import patch
from scripts import business_fundamentals as bf


def section(id,periods,rows):
    return f'<section id="{id}"><table class="data-table"><thead><tr><th></th>'+''.join(f'<th>{p}</th>' for p in periods)+'</tr></thead><tbody>'+''.join('<tr><td>'+name+'</td>'+''.join('<td>'+str(v)+'</td>' for v in values)+'</tr>' for name,values in rows.items())+'</tbody></table></section>'


def source(financial=False):
    q=['Sep 2025','Dec 2025','Mar 2026','Jun 2026','Sep 2026']
    rows={'Revenue' if financial else 'Sales':[100]*5,'Financing Margin %' if financial else 'OPM %':['10%','11%','11%','11%','12%']}
    if financial:rows.update({'Interest':[10]*5,'Gross NPA %':['2%','2%','2%','1%','1%']})
    else:rows['Operating Profit']=[10]*5
    html='<div id="company-info" data-consolidated="true"></div><a href="https://www.nseindia.com/get-quotes/equity?symbol=TEST">NSE</a>'
    html+=section('quarters',q,rows)
    growth=''.join(f'<table class="ranges-table"><tr><th>Compounded {name} Growth</th></tr><tr><td>TTM:</td><td>{v}</td></tr></table>' for name,v in [('Sales','16.4%'),('Profit','27.2%')])
    html+='<section id="profit-loss">'+growth+'</section>'
    html+=section('ratios',['Mar 2025','Mar 2026'],{'ROCE %':['20%','25%']})
    html+=section('balance-sheet',['Mar 2025','Mar 2026'],{'Borrowings':[100,0]})
    return html


def parse(html):return bf.parse_company(html,'TEST','https://www.screener.in/company/TEST/consolidated/','2026-12-13')


def test_reported_ttm_not_reconstructed_and_source_periods_preserved():
    row=parse(source());h=row['highlights']
    assert [x['comparison'] for x in h[:2]]==['16.4%','27.2%']
    assert h[0]['label']=='Sales growth · TTM'
    assert h[2]['comparison']=='10% → 12%'
    assert 'Sep 2025 → Sep 2026' in h[2]['label']
    assert 'Mar 2025 → Mar 2026' in h[3]['label']
    assert row['financialType']=='consolidated'
    assert len(h)==4


def test_lender_skips_industrial_roce_and_borrowings():
    h=parse(source(True))['highlights']
    assert [x['id'] for x in h]==['sales','profit','margin','quality']
    assert 'not NIM' in h[2]['detail']


def test_no_fallback_for_negative_missing_growth_or_mixed_basis():
    import pytest
    html=source().replace('27.2%','-27.2%').replace('16.4%','—')
    assert not any(x['id'] in ('sales','profit') for x in parse(html)['highlights'])
    with pytest.raises(ValueError):parse(source().replace('symbol=TEST','symbol=OTHER'))
    with pytest.raises(ValueError):parse(source().replace('Sep 2026','Sep 2026 (S)'))
    with pytest.raises(ValueError,match='consolidated fundamentals unavailable'):
        parse(source().replace('data-consolidated="true"','data-consolidated="false"'))


def test_cooldown_does_not_start_or_repeat_provider_calls(tmp_path,monkeypatch):
    monkeypatch.setattr(bf,'BASE',tmp_path);monkeypatch.setattr(bf,'STATUS',tmp_path/'status.json')
    state={'state':'blocked','finishedAt':datetime.now(timezone.utc).isoformat(),'message':'Rate limited'}
    bf.write(bf.STATUS,state)
    with patch.object(bf.subprocess,'Popen') as spawn:
        assert bf.start_collection(['TEST'])['state']=='blocked'
        spawn.assert_not_called()


def test_stale_source_dates_are_not_advanced(tmp_path,monkeypatch):
    monkeypatch.setattr(bf,'CACHE',tmp_path/'cache.json');monkeypatch.setattr(bf,'STATUS',tmp_path/'status.json')
    bf.write(bf.CACHE,{'TEST':{'state':'available','financialType':'consolidated','retrievedOn':'2020-01-01','highlights':[]}})
    row=bf.payload()['stocks']['TEST']
    assert row['state']=='stale' and row['retrievedOn']=='2020-01-01'


def test_screenshot_precision_is_never_carried_into_a_new_period(monkeypatch):
    def pilot(path,default):return {'FORCEMOT':{'highlights':[{'id':'profit','comparison':'27.2%','detail':'Observed screenshot','evidence':'User screenshot'}]}}
    monkeypatch.setattr(bf,'read',pilot)
    row={'financialType':'consolidated','financialPeriod':'Sep 2026','highlights':[{'id':'profit','comparison':'27%'}]}
    assert bf.preserve_source_precision(row,'FORCEMOT')['highlights'][0]['comparison']=='27.2%'
    row={'financialType':'consolidated','financialPeriod':'Dec 2026','highlights':[{'id':'profit','comparison':'27%'}]}
    assert bf.preserve_source_precision(row,'FORCEMOT')['highlights'][0]['comparison']=='27%'


def test_persistent_internal_quota_spaces_every_provider_attempt():
    assert bf.MAX_REQUESTS_PER_MINUTE==10
    assert bf.MIN_REQUEST_INTERVAL==6
    assert bf.request_wait([],100)==0
    assert bf.request_wait([99],100)==5
    assert bf.request_wait(list(range(50,100,5)),100)==10
    assert bf.request_wait([0],100)==0


def test_request_quota_persists_across_calls_and_counts_redirects(tmp_path,monkeypatch):
    from types import SimpleNamespace
    import time
    monkeypatch.setattr(bf,'BASE',tmp_path)
    clock=[100.0]
    monkeypatch.setattr(time,'time',lambda:clock[0])
    monkeypatch.setattr(time,'sleep',lambda seconds:clock.__setitem__(0,clock[0]+seconds))
    responses=iter([SimpleNamespace(is_redirect=True,headers={'Location':'/company/TEST/'}),SimpleNamespace(is_redirect=False)])
    seen=[]
    class Session:
        def get(self,url,**kwargs):
            seen.append((url,clock[0],kwargs));return next(responses)
    bf.provider_get(Session(),'https://www.screener.in/company/TEST/consolidated/')
    assert [row[1] for row in seen]==[100.0,106.0]
    assert bf.read(tmp_path/'request-slots.json',[])==[100.0,106.0]
    assert all(row[2]['allow_redirects'] is False for row in seen)


def test_provider_retry_after_is_honored_when_longer_than_default():
    from types import SimpleNamespace
    assert bf.retry_after_seconds(SimpleNamespace(headers={'Retry-After':'7200'}))==7200
    assert bf.retry_after_seconds(SimpleNamespace(headers={'Retry-After':'30'}))==3600


def test_existing_standalone_cache_is_withheld_without_changing_evidence(tmp_path,monkeypatch):
    monkeypatch.setattr(bf,'CACHE',tmp_path/'cache.json');monkeypatch.setattr(bf,'STATUS',tmp_path/'status.json')
    original={'TEST':{'state':'available','financialType':'standalone','retrievedOn':'2026-12-13','highlights':[{'id':'profit','comparison':'69%'}]}}
    bf.write(bf.CACHE,original)
    row=bf.payload()['stocks']['TEST']
    assert row['state']=='unavailable' and row['highlights']==[]
    assert bf.read(bf.CACHE,{})==original
