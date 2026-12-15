"""Audit expanded India RRG membership and independently reconstruct confirmed coordinates."""
import json
from pathlib import Path
import pandas as pd
from nse_industry_rrg import build_nse_rrg,signature,load_inputs,columns
from basket_history import build_group_baskets
from generate_rrg_data import format_sharpely_date

ROOT=Path(__file__).resolve().parents[1]
files,asof=signature()
source,metadata,prices,indices,total=load_inputs(files,asof)
assert len(source['stocks'])+len(source['pending'])==total
assert metadata['Symbol'].is_unique
checks=[];coverage={}
for level in ('sector','industry','basic'):
    group_col,code_col,_=columns(level)
    payload=build_nse_rrg(level)
    baskets=build_group_baskets(prices,metadata,group_col=group_col,min_members=2,min_coverage=.8)
    assert sum(item['memberCount'] for item in baskets.values())==len(metadata)
    coverage[level]={key:payload[key] for key in ('catalogCount','mappedStocks','totalStocks','unmappedStocks','priceCoveredStocks','singleStockGroups','groupsAwaitingHistory')}
    coverage[level].update(representedGroups=len(baskets),weeklyReady=len(payload['instruments']))
    for instrument in payload['instruments']:
        basket=baskets[instrument['name']]
        assert instrument['constituentCount']==basket['memberCount']
        for tf,freq in [('weekly','W-FRI'),('monthly','ME')]:
            points=[p for p in instrument['series'][tf] if not p.get('isPartial')]
            if not points:continue
            a=basket['series'].resample(freq).last().loc[lambda s:s.index<pd.Timestamp(asof)]
            b=indices['NIFTY_50_TRI'].resample(freq).last().loc[lambda s:s.index<pd.Timestamp(asof)]
            paired=pd.concat([a.rename('stock'),b.rename('benchmark')],axis=1,sort=True).dropna()
            rs=paired['stock']/paired['benchmark']
            ratio=rs.rolling(10).mean()/rs.rolling(30).mean()*100
            momentum=ratio/ratio.rolling(9).mean()*100
            valid=pd.DataFrame({'ratio':ratio,'momentum':momentum}).dropna()
            point=points[-1]
            match=point['rsRatio']==round(valid['ratio'].iloc[-1],2) and point['rsMomentum']==round(valid['momentum'].iloc[-1],2) and point['date']==format_sharpely_date(valid.index[-1])
            checks.append({'level':level,'code':instrument['classificationCode'],'timeframe':tf,'match':bool(match)})
assert checks and all(row['match'] for row in checks)
report={'asOf':asof,'universe':total,'admitted':len(metadata),'pending':source['pending'],'coverage':coverage,'checks':checks}
out=ROOT/'research/india-rrg/nse-universe-audit-2026-12-14.json'
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'universe':total,'mapped':len(metadata),'coordinateChecks':len(checks),'coverage':coverage}))
