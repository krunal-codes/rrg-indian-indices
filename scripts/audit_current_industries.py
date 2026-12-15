"""Verify current-stock basket coordinates using the existing dashboard generator."""
import json
import pandas as pd
from top_down import ROOT
from nse_industry_rrg import signature, load_inputs
from basket_history import build_group_baskets
from generate_rrg_data import compute_timeframe_series, resample_for_timeframe, format_sharpely_date

payload=json.loads((ROOT/'src/data/topDown.json').read_text())
files,_=signature()
source,metadata,prices,indices,_=load_inputs(files,payload['asOf'])
benchmark=indices['NIFTY_50_TRI'].dropna()
baskets=build_group_baskets(prices,metadata)
checks=[]
for group in payload['subIndustries']:
    for tf in ['monthly','weekly']:
        signal=group[tf]
        if not signal['quadrant']:
            continue
        frame=pd.DataFrame({group['id']:baskets[group['name']]['series'],'NIFTY_50_TRI':benchmark})
        series,_=compute_timeframe_series(resample_for_timeframe(frame,tf),'NIFTY_50_TRI',[group['id']],tf,pd.Timestamp(payload['asOf'])-pd.Timedelta(days=1))
        point=[p for p in series[group['id']] if not p.get('isPartial')][-1]
        match=(point['rsRatio']==round(signal['rsRatio'],2) and point['rsMomentum']==round(signal['rsMomentum'],2)
               and point['date']==format_sharpely_date(pd.Timestamp(signal['asOf'])))
        checks.append({'industry':group['name'],'timeframe':tf,'match':match})
assert checks and all(c['match'] for c in checks),[c for c in checks if not c['match']]
output={'asOf':payload['asOf'],'snapshot':payload['fingerprint'],'checks':checks}
(ROOT/'research/top-down/current-industry-formula-check.json').write_text(json.dumps(output,indent=2))
print(f'{len(checks)} full-window industry/timeframe coordinates and dates match the dashboard generator')
