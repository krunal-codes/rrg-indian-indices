"""Observed equal-weight return baskets; no prehistory, stale fills or unknown-gap chaining."""
from __future__ import annotations
import numpy as np
import pandas as pd


def build_group_baskets(prices: pd.DataFrame, metadata: pd.DataFrame,
                        group_col='SubIndustry', min_members=2, min_coverage=.8):
    if min_members < 1 or not 0 < min_coverage <= 1:
        raise ValueError('Require positive member count and coverage in (0, 1]')
    if group_col not in metadata:
        return {}
    frame=prices.sort_index().loc[lambda x:~x.index.duplicated(keep='last')].dropna(how='all')
    result={}
    for name, group in metadata.groupby(group_col):
        name=str(name).strip()
        if not name: continue
        symbols=list(dict.fromkeys(str(s).strip() for s in group['Symbol'].dropna()))
        cols=[next((c for c in (symbol+'.NS',symbol) if c in frame),None) for symbol in symbols]
        cols=[c for c in cols if c is not None]
        record={'name':name,'symbols':symbols,'memberCount':len(symbols),'series':pd.Series(dtype=float),
                'observedReturns':0,'activeMembers':0,'coverage':None,'historyStart':None,'asOf':None,'latestSession':None,'reason':None}
        result[name]=record
        if len(symbols)<min_members:
            record['reason']='Single-stock sub-industry excluded' if min_members==2 else 'Too few members'
            continue
        if not cols or frame.empty:
            record['reason']='Member price history unavailable'
            continue
        sub=frame[cols].apply(pd.to_numeric,errors='coerce').where(lambda x:np.isfinite(x)&(x>0))
        returns=sub.pct_change(fill_method=None)
        observed=returns.notna().sum(axis=1)
        active=sub.notna().cummax().sum(axis=1)
        required=np.maximum(min_members,np.ceil(active*min_coverage)).astype(int)
        valid=observed>=required
        record.update(observedReturns=int(observed.iloc[-1]),activeMembers=int(active.iloc[-1]),
                      coverage=float(observed.iloc[-1]/active.iloc[-1]) if active.iloc[-1] else None,
                      latestSession=str(frame.index[-1].date()))
        good=np.flatnonzero(valid.to_numpy())
        if not len(good):
            record['reason']=f'No session has enough valid member returns; {required.iloc[-1]} required on latest session'
            continue
        end=int(good[-1])
        if end<len(frame)-1:
            record['reason']=f'Latest session has {observed.iloc[-1]} valid member returns; {required.iloc[-1]} required. Retained observed history through {frame.index[end].date()}'
        # A trailing partial refresh cannot erase older confirmed observations.
        # Keep the last contiguous valid run, never bridge an unknown return.
        bad=np.flatnonzero(~valid.iloc[:end+1].to_numpy())
        start=int(bad[-1])+1 if len(bad) else 1
        mean=returns.mean(axis=1,skipna=True).iloc[start:end+1]
        levels=(1+mean).cumprod()*100
        seed=pd.Series([100.],index=[frame.index[start-1]])
        series=pd.concat([seed,levels])
        record.update(series=series,historyStart=str(series.index[0].date()),asOf=str(series.index[-1].date()))
    return result


def aligned_basket_periods(series, benchmark, freq):
    """Pair actual period endpoints; a truncated basket cannot borrow a later benchmark close."""
    a=series.dropna().resample(freq).last()
    b=benchmark.dropna().resample(freq).last()
    a_dates=pd.Series(series.dropna().index,index=series.dropna().index).resample(freq).last()
    b_dates=pd.Series(benchmark.dropna().index,index=benchmark.dropna().index).resample(freq).last()
    endpoints=a_dates.reindex(b.index).eq(b_dates)
    return a.reindex(b.index).where(endpoints),b
