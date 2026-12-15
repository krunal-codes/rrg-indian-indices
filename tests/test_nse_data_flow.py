from copy import deepcopy
import pytest
from scripts.nse_data_flow import reconcile,LEVELS
from scripts.generate_rrg_data import format_sharpely_date
import pandas as pd


def fixture():
    rows=[dict(macroCode='M',sectorCode=s,sector=s,industryCode=i,industry=i,basicIndustryCode=b,basicIndustry=b)
          for s,i,b in [('S','I','B'),('EMPTY','EMPTY','EMPTY')]]
    source=dict(observedOn='2026-12-14',universe=[{'Symbol':s} for s in ('A','B')],
                stocks=[dict(symbol=s,**rows[0]) for s in ('A','B')],pending=[],catalog=rows,taxonomy={'rows':deepcopy(rows)})
    payload=dict(fingerprint='test',benchmark='Nifty 50 TRI',stocks=[{'symbol':s} for s in ('A','B')]);india={}
    for level,key,member_key,code_key,name_key,prefix in LEVELS:
        identity=prefix+rows[0][code_key];periods={}
        series={}
        for tf,date in [('weekly','2026-12-11'),('monthly','2026-11-30')]:
            periods[tf]=dict(quadrant='Leading',asOf=date,rsRatio=101.123,rsMomentum=102.234)
            series[tf]=[dict(date=format_sharpely_date(pd.Timestamp(date)),rsRatio=101.12,rsMomentum=102.23)]
        payload[key]=[dict(id=identity,name=rows[0][name_key],fullIndexMembers=2,priority='P4',**periods),
                      dict(id=prefix+'EMPTY',name='EMPTY',fullIndexMembers=0,priority=None,weekly={'quadrant':None},monthly={'quadrant':None})]
        for stock in payload['stocks']:stock[member_key]=[identity]
        india[level]=dict(benchmark='NIFTY_50_TRI',instruments=[dict(id=identity,series=series)])
    return payload,source,india


def test_reconciles_actual_members_every_level_and_exposes_price_gaps():
    payload,source,india=fixture();report=reconcile(payload,source,india,{'A'})
    assert report['status']=='matched' and report['confirmedChecks']==6
    assert report['stocksWithoutPrices']==['B'] and report['priceCoveredStocks']==1
    assert [(r['catalog'],r['represented'],r['mappedStocks']) for r in report['levels']]==[(2,1,2)]*3


@pytest.mark.parametrize('change',[
    lambda p,s,i:p['stocks'].pop(),
    lambda p,s,i:p['stocks'].append(deepcopy(p['stocks'][0])),
    lambda p,s,i:p['stocks'][0].update(industryIds=['IND_NSE_EMPTY']),
    lambda p,s,i:p['subIndustries'].pop(),
    lambda p,s,i:p['sectors'][0].update(fullIndexMembers=1),
    lambda p,s,i:p['industries'][0]['monthly'].update(rsRatio=110),
    lambda p,s,i:p['industries'][0]['monthly'].update(quadrant='Improving'),
    lambda p,s,i:p.update(benchmark='Nifty 50'),
    lambda p,s,i:i['basic'].update(benchmark='NIFTY_50'),
    lambda p,s,i:s['catalog'].pop(),
])
def test_missing_or_mismatched_inputs_block_snapshot_publication(change):
    payload,source,india=fixture();change(payload,source,india)
    with pytest.raises(ValueError,match='reconciliation failed'):
        reconcile(payload,source,india,{'A','B'})
