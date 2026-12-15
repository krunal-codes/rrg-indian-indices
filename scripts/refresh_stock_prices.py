"""Incrementally refresh observed OHLCV caches; re-download revised histories, never rescale them."""
from __future__ import annotations
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import json
import os
from pathlib import Path
import tempfile
import pandas as pd
from incremental_cache import serialize_cache

ROOT=Path(__file__).resolve().parents[1]
PROC=ROOT/'rrg-indian-indices/data/processed'
FILES={'nse_expanded_adj_daily.csv.gz':'Adj Close','nse_expanded_vol_daily.csv.gz':'Volume',
       'nse_expanded_unadj_daily.csv.gz':'Close','nifty500_stocks_daily.csv.gz':'Adj Close',
       'nifty500_stocks_unadj_daily.csv.gz':'Close','nifty500_stocks_volume_daily.csv.gz':'Volume'}


def provider_symbol(symbol):
    """Cache keys may omit the exchange; Yahoo requests must identify NSE stocks."""
    symbol=str(symbol).strip().upper()
    return symbol if symbol.endswith(('.NS','.BO')) or symbol.startswith('^') else symbol+'.NS'


def for_cache(frame,columns):
    """One verified Yahoo observation may feed equivalent legacy cache aliases."""
    mapped=frame.reindex(columns=[provider_symbol(c) for c in columns]).copy()
    mapped.columns=columns
    return mapped


def clean_frame(frame):
    frame=frame.copy()
    frame.index=pd.DatetimeIndex(pd.to_datetime(frame.index)).tz_localize(None).normalize()
    frame=frame[~frame.index.duplicated(keep='last')].sort_index()
    frame.index.name='Date'
    return frame.apply(pd.to_numeric,errors='coerce')


def split_download(raw, symbols):
    if raw.empty:return {}
    result={}
    for field in ['Adj Close','Close','Volume']:
        if isinstance(raw.columns,pd.MultiIndex):
            if field not in raw.columns.get_level_values(0):continue
            frame=raw[field]
        elif len(symbols)==1 and field in raw:
            frame=raw[[field]].rename(columns={field:symbols[0]})
        else:continue
        frame=clean_frame(frame)
        result[field]=frame.where(frame>=0) if field=='Volume' else frame.where(frame>0)
    return result


def revised_symbols(old, fresh):
    changed=set()
    common=old.index.intersection(fresh.index)
    for symbol in old.columns.intersection(fresh.columns):
        a,b=old.loc[common,symbol],fresh.loc[common,symbol]
        valid=a.notna()&b.notna()
        if ((a[valid]-b[valid]).abs()>a[valid].abs().clip(lower=1)*.00001).any():changed.add(symbol)
    return changed


def merge_observations(old, fresh, replaced=frozenset()):
    result=old.copy()
    for symbol in replaced.intersection(result.columns):result[symbol]=float('nan')
    return fresh.combine_first(result).sort_index().rename_axis('Date')


def atomic_frame(path, frame):
    from incremental_cache import save_frame
    save_frame(path,frame)


@serialize_cache(lambda download=None,proc=None:(proc or PROC)/'stock-batch.csv.gz')
def refresh_stock_prices(download=None, proc=None):
    if download is None:
        import yfinance as yf
        download=yf.download
    proc=proc or PROC
    fields=dict(FILES)
    paths={name:proc/name for name in fields}
    if proc==PROC:
        config=json.loads((ROOT/'config/india_rrg.json').read_text())
        if config.get('price_overlay'):
            paths['india_rrg_overlay']=ROOT/config['price_overlay'];fields['india_rrg_overlay']='Adj Close'
    frames={name:clean_frame(pd.read_csv(path,index_col=0,parse_dates=True)) for name,path in paths.items() if path.exists()}
    if not frames:raise RuntimeError('Stock-price caches are missing; initialize the stock universe first.')
    cache_keys=set().union(*(set(frame.columns) for frame in frames.values()))
    symbols=sorted({provider_symbol(symbol) for symbol in cache_keys})
    from incremental_cache import settled_session, update_start
    cutoff=settled_session(india=True)
    state_path=proc/'stock-fetch-status.json'
    try:attempts=json.loads(state_path.read_text())
    except (OSError,ValueError):attempts={}
    groups={}
    columns_by_symbol={}
    for old in frames.values():
        for column in old.columns:columns_by_symbol.setdefault(provider_symbol(column),[]).append((old,column))
    for symbol in symbols:
        starts=[]
        for old,column in columns_by_symbol[symbol]:
            start=update_start(old[column],old.index.min() if len(old.index) else pd.Timestamp('2015-12-01'),cutoff)
            if start is not None:starts.append(start)
        if starts and attempts.get(symbol)!=str(cutoff.date()):groups.setdefault(str(min(starts).date()),[]).append(symbol)
    if not groups:
        return []  # Saved observations already cover this settled session or were checked today.
    fetched={field:[] for field in ['Adj Close','Close','Volume']}
    planned=sum(len(values) for values in groups.values())
    completed=0
    for start,group in sorted(groups.items()):
        for offset in range(0,len(group),100):
            batch=group[offset:offset+100]
            print(f'Stock prices: incremental {completed+1}–{completed+len(batch)}/{planned} from {start}',flush=True)
            try:
                raw=download(batch,start=start,end=str((cutoff+pd.Timedelta(days=1)).date()),auto_adjust=False,progress=False,threads=8,timeout=20)
                for field,frame in split_download(raw,batch).items():fetched[field].append(frame.loc[:cutoff])
            except Exception as exc:print(f'Batch failed: {exc}',flush=True)
            for symbol in batch:attempts[symbol]=str(cutoff.date())
            completed+=len(batch)
    state_path.write_text(json.dumps(attempts))
    fresh={field:pd.concat(parts,axis=1).loc[:,lambda frame:~frame.columns.duplicated()] for field,parts in fetched.items() if parts}
    if not fresh.get('Adj Close',pd.DataFrame()).notna().any().any():raise RuntimeError('No newer stock observations downloaded; existing caches preserved.')
    changed=set()
    for name,old in frames.items():
        if fields[name]!='Volume' and fields[name] in fresh:
            changed.update(provider_symbol(s) for s in revised_symbols(old,for_cache(fresh[fields[name]],old.columns)))
    replacement={field:[] for field in fresh}; verified=set()
    # Provider revisions/splits/dividends require provider history, not an inferred multiplier.
    for offset in range(0,len(changed),50):
        batch=sorted(changed)[offset:offset+50]
        print(f'Reloading revised histories: {offset+1}–{min(offset+50,len(changed))}/{len(changed)}',flush=True)
        try:parts=split_download(download(batch,start=str(min(frame.index.min() for frame in frames.values()).date()),auto_adjust=False,progress=False,threads=8,timeout=20),batch)
        except Exception:continue
        for symbol in batch:
            needed={fields[name] for name,old in frames.items() if any(provider_symbol(c)==symbol for c in old.columns)}
            if all(field in parts and symbol in parts[field] and parts[field][symbol].notna().sum()>=200 for field in needed):verified.add(symbol)
        for field,frame in parts.items():
            if field in replacement:replacement[field].append(frame.loc[:cutoff])
    rejected=changed-verified
    for field,frame in fresh.items():
        fresh[field]=frame.drop(columns=list(changed),errors='ignore')
        if replacement[field]:
            full=pd.concat(replacement[field],axis=1)
            full=full.loc[:,~full.columns.duplicated()]
            fresh[field]=pd.concat([fresh[field],full.loc[:,full.columns.isin(verified)]],axis=1)
    for name,old in frames.items():
        field=fields[name]
        if field not in fresh:continue
        updates=for_cache(fresh[field],old.columns)
        replaced={c for c in old.columns if provider_symbol(c) in verified}
        frames[name]=merge_observations(old,updates,replaced)
        atomic_frame(paths[name],frames[name])
    observed_dates={}
    for name,frame in frames.items():
        if fields[name]!='Adj Close':continue
        for column in frame:
            values=frame[column].dropna()
            if not values.empty:
                symbol=provider_symbol(column)
                date=values.index.max()
                observed_dates[symbol]=max(date,observed_dates.get(symbol,date))
    latest=str(max(observed_dates.values()).date()) if observed_dates else None
    missing=[s for s in symbols if s not in observed_dates or str(observed_dates[s].date())!=latest]
    report={'observedThrough':latest,'requested':planned,'universeSymbols':len(symbols),'reusedOrChecked':len(symbols)-planned,'cacheKeys':len(cache_keys),
            'revisedHistories':len(verified),'unresolvedRevisions':sorted(rejected),'missingOrOlderSymbols':missing}
    if proc==PROC:
        path=ROOT/'.runtime/stock-refresh-report.json';path.parent.mkdir(exist_ok=True);path.write_text(json.dumps(report))
    warnings=[]
    if missing:warnings.append(f'{len(missing)}/{len(symbols)} stocks have no quote on the latest observed session {latest}; older dates are retained.')
    if rejected:warnings.append(f'{len(rejected)} revised price histories could not be verified; original histories retained.')
    return warnings
