"""Separate adjusted-close overlay for the expanded India RRG stock universe."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import json
import logging
import time
import pandas as pd
from nse_universe import ROOT,UNIVERSE

DIRECTORY=ROOT/'data/india-rrg/prices'


def consolidate():
    frames=[pd.read_csv(path,index_col=0,parse_dates=True) for path in sorted(DIRECTORY.glob('*.csv.gz'))]
    if not frames:raise ValueError('No observed price histories to consolidate')
    combined=pd.concat(frames,axis=1).sort_index().rename_axis('Date')
    target=ROOT/'data/india-rrg/adjusted-daily.csv.gz'
    from incremental_cache import read_frame, save_frame
    # The daily updater may have newer observations/revisions than the original per-stock archives.
    existing=read_frame(target)
    combined=existing.combine_first(combined).sort_index() if not existing.empty else combined
    save_frame(target,combined)
    return len(combined.columns)


def collect(symbols=None):
    import yfinance as yf
    universe=json.loads(UNIVERSE.read_text())['stocks']
    base=pd.read_csv(ROOT/'rrg-indian-indices/data/processed/nse_expanded_adj_daily.csv.gz',index_col=0,nrows=0)
    existing=set(base.columns)
    DIRECTORY.mkdir(parents=True,exist_ok=True)
    requested=[row['Symbol'] for row in universe if row['Symbol']+'.NS' not in existing and row['Symbol'] not in existing]
    if symbols is not None:requested=[symbol for symbol in requested if symbol in set(symbols)]
    requested=[s for s in requested if not (DIRECTORY/f'{s}.csv.gz').exists()]
    messages=[]
    class Capture(logging.Handler):
        def emit(self,record):messages.append(record.getMessage())
    handler=Capture();logging.getLogger('yfinance').addHandler(handler)
    cutoff=pd.Timestamp(datetime.now(ZoneInfo('Asia/Kolkata')).date())-pd.Timedelta(days=1)
    report={'requested':len(requested),'collected':0,'unavailable':[],'through':str(cutoff.date()),'running':True}
    status=DIRECTORY/'collection-status.json'
    for start in range(0,len(requested),25):
        symbols=requested[start:start+25];tickers=[s+'.NS' for s in symbols]
        messages.clear()
        raw=yf.download(tickers,start='2020-01-01',auto_adjust=False,threads=4,progress=False,timeout=20)
        if any(any(term in m.lower() for term in ['too many requests','rate limit','429','403','unauthorized']) for m in messages):
            report.update(running=False,blocked=True,reason='Provider access/rate response; collection paused')
            status.write_text(json.dumps(report,indent=2));print(report['reason'],flush=True);return
        frame=raw['Adj Close'] if isinstance(raw.columns,pd.MultiIndex) and 'Adj Close' in raw.columns.get_level_values(0) else pd.DataFrame()
        for symbol in symbols:
            ticker=symbol+'.NS'
            series=frame[ticker].dropna().loc[:cutoff] if ticker in frame else pd.Series(dtype=float)
            series=series.where(series>0).dropna()
            if series.empty:report['unavailable'].append(symbol);continue
            series.rename(ticker).to_frame().rename_axis('Date').to_csv(DIRECTORY/f'{symbol}.csv.gz',compression='gzip')
            report['collected']+=1
        report['completed']=min(start+25,len(requested));status.write_text(json.dumps(report,indent=2))
        print(f"India RRG prices: {report['completed']}/{len(requested)}, saved {report['collected']}",flush=True)
        time.sleep(1)
    report['running']=False;status.write_text(json.dumps(report,indent=2))


if __name__=='__main__':collect()
