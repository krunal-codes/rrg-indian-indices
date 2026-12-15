#!/usr/bin/env python3
"""Free yfinance adjusted closes/volumes, explicitly current vintage. No backtest."""
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
import math
import hashlib
import yfinance as yf
BASE=Path(__file__).resolve().parents[1]/'data/dvmg/current'

def preserve(path, payload):
    if path.exists():
        old=path.read_bytes();digest=hashlib.sha256(old).hexdigest();archive=path.parent/'price-source-history'/f'{path.stem}-{digest}.json'
        if not archive.exists():archive.parent.mkdir(parents=True,exist_ok=True);archive.write_bytes(old)
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(payload,allow_nan=False));temporary.replace(path)


def main():
    global BASE
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,default=BASE);args=parser.parse_args();BASE=args.directory
    universe=json.loads((BASE/'raw/universe.json').read_text())
    symbols=[q['nse_symbol'] for q in universe['data']['results']]
    tickers=[s+'.NS' for s in symbols]+['^NSEI']
    # No filling/repair, no mixing raw and adjusted price paths. Missing rows stay missing.
    downloaded=yf.download(tickers,period='2y',auto_adjust=True,actions=False,threads=3,progress=False,timeout=15,group_by='ticker')
    stocks={};benchmark=[]
    for ticker in tickers:
        try:frame=downloaded[ticker]
        except KeyError:continue
        rows=[]
        for d,r in frame.iterrows():
            close=r.get('Close');volume=r.get('Volume')
            if not isinstance(close,(float,int)) or not math.isfinite(close) or close<=0:continue
            rows.append({'date':d.date().isoformat(),'close':float(close),'volume':float(volume) if isinstance(volume,(float,int)) and math.isfinite(volume) else None})
        if ticker=='^NSEI':benchmark=rows
        else:stocks[ticker[:-3]]=rows
    if not benchmark or not stocks:raise RuntimeError('No usable prices; existing snapshot preserved')
    payload={'source':'yfinance, current-vintage adjusted closes; raw reported volume','retrieved_at':datetime.now(timezone.utc).isoformat(),'stocks':stocks,'benchmark':benchmark,'failures':[s for s in symbols if not stocks.get(s)]}
    preserve(BASE/'prices.json',payload)
    tri_status='unavailable; existing benchmark retained'
    try:
        from risk_regime_engine import fetch_official_tri_series, NSE_TRI_URL
        import pandas as pd
        series=fetch_official_tri_series('NIFTY 50',pd.Timestamp(datetime.now(timezone.utc).date())-pd.DateOffset(years=2))
        if not series.empty:
            preserve(BASE/'benchmark-tri.json',{'source':'NSE Indices official Nifty50 Total Return Index','source_url':NSE_TRI_URL,'basis':'total_return','retrieved_at':datetime.now(timezone.utc).isoformat(),'records':[{'date':d.date().isoformat(),'close':float(v)} for d,v in series.items() if pd.notna(v)]})
            tri_status='retrieved'
    except Exception:
        pass
    payload['benchmark_status']=tri_status
    print(json.dumps({'requested':len(symbols),'stocks_with_prices':sum(bool(rows) for rows in stocks.values()),'failures':payload['failures'],'benchmark_end':benchmark[-1]['date']}))

if __name__=='__main__':main()
