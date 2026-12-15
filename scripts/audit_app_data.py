"""Reproducible saved-payload integrity checks; no provider calls or data mutations."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json,math,re
ROOT=Path(__file__).resolve().parents[1]
TODAY=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()


def finite(value,path='root'):
    if isinstance(value,float):assert math.isfinite(value),path
    elif isinstance(value,dict):
        for key,item in value.items():finite(item,path+'.'+key)
    elif isinstance(value,list):
        for i,item in enumerate(value):finite(item,path+f'[{i}]')


def audit():
    reports=[]
    for name in ('indianIndicesBootstrap','worldIndicesBootstrap','riskRegimeData','terminalIntelligence','stage2Stocks','athBreakouts','topDown'):
        data=json.loads((ROOT/'src/data'/f'{name}.json').read_text());finite(data)
        result={'dataset':name,'finiteValues':True}
        stocks=data.get('stocks',[])
        if stocks:
            symbols=[s['symbol'] for s in stocks]
            assert len(symbols)==len(set(symbols)),name
            result.update(stocks=len(stocks),uniqueSymbols=True)
        instruments=data.get('instruments',[])
        if instruments:
            ids=[i['id'] for i in instruments];assert len(ids)==len(set(ids)),name
            points_count=0
            for instrument in instruments:
                for tf,points in instrument.get('series',{}).items():
                    dates=[p['date'] for p in points]
                    assert len(dates)==len(set(dates)),(name,instrument['id'],tf)
                    points_count+=len(points)
            result.update(instruments=len(instruments),uniqueIds=True,uniqueSeriesDates=True,points=points_count)
        if name=='stage2Stocks':
            assert sum(data['stageCounts'].values())==len(stocks)
            assert all(s.get('marketCapSource') in (None,'Screener.in consolidated overview') for s in stocks)
            result['verifiedScreenerCaps']=sum(s.get('marketCapCr') is not None for s in stocks)
        if name=='topDown':
            assert all(s.get('marketCapSource') in (None,'Screener.in consolidated overview') for s in stocks)
            assert data['benchmark']=='Nifty 50 TRI'
        reports.append(result)
    return {'observedOn':TODAY,'checks':reports,'note':'Integrity checks do not certify provider accuracy, data licensing or future returns.'}


if __name__=='__main__':
    report=audit();out=ROOT/'research/app-audit/data-integrity-2026-12-14.json'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
