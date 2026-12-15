"""India RRG's independently configured official NSE classification baskets."""
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from basket_history import build_group_baskets, aligned_basket_periods
from generate_rrg_data import PALETTE, compute_timeframe_series, resample_for_timeframe, format_sharpely_date
from rrg_math import distinct_pct_1d
from industry_classification import current_industry_metadata

CACHE=ROOT/'rrg-indian-indices/data/processed'
CONFIG=ROOT/'config/india_rrg.json'


def align_price_sessions(prices, indices):
    """Use NSE equity calendars; ETF-only quotes cannot turn a holiday into a gap.

    A recorded domestic price-index date also retains genuine TRI/member gaps.
    TRI remains the sole relative-strength benchmark; no price-index substitution.
    """
    keys=[key for key in ('NIFTY_50_TRI','NIFTY_50','NIFTY_500') if key in indices]
    if not keys:raise ValueError('Observed NSE equity-session calendar unavailable')
    calendar=indices[keys].apply(pd.to_numeric,errors='coerce')
    calendar=calendar.where((calendar>0)&(calendar<float('inf')))
    sessions=calendar.dropna(how='all').index
    if sessions.empty:raise ValueError('Observed NSE equity-session calendar unavailable')
    return prices.loc[prices.index.intersection(sessions)].sort_index()


def signature(config_path=None):
    cfg_path=Path(config_path) if config_path else CONFIG
    cfg=json.loads(cfg_path.read_text())
    source=ROOT/cfg['classification_file']
    paths=[source,CACHE/'nse_expanded_adj_daily.csv.gz',CACHE/'official_daily_prices.csv.gz',CACHE/'risk_regime_tri_daily.csv.gz',ROOT/'data/nse_expanded_constituents.csv',ROOT/'data/nifty500_constituents.csv']
    if cfg.get('price_overlay'):paths.append(ROOT/cfg['price_overlay'])
    return tuple((str(p),p.stat().st_mtime_ns) for p in paths),datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()


@lru_cache(maxsize=2)
def load_inputs(files,as_of,config_path=None):
    source=json.loads(Path(files[0][0]).read_text())
    if source.get('classificationLevel')!='Basic Industry':
        raise ValueError('Verified official NSE classification source unavailable')
    metadata={row['Symbol']:row for row in source.get('universe',[])}
    if not metadata:
        for name in ('nse_expanded_constituents.csv','nifty500_constituents.csv'):
            for row in pd.read_csv(ROOT/'data'/name).fillna('').to_dict('records'):
                metadata[row['Symbol']]=row
    admitted=current_industry_metadata(source,metadata,as_of)
    frame=pd.DataFrame([{'Symbol':symbol,'Company Name':metadata[symbol]['Company Name'],'aliases':metadata[symbol].get('aliases',[]),
                         'classificationProvider':row.get('classificationProvider','NSE'),'classificationSourceUrl':row['sourceUrl'],
                         'Sector':row['sector'],'SectorCode':row['sectorCode'],
                         'Industry':row['nseIndustry'],'SubIndustry':row['industry'],
                         'IndustryCode':row['industryCode'],'BasicIndustryCode':row['basicIndustryCode']}
                        for symbol,row in admitted.items()])
    prices=pd.read_csv(CACHE/'nse_expanded_adj_daily.csv.gz',parse_dates=['Date'],index_col='Date')
    cfg_path=Path(config_path) if config_path else CONFIG
    overlay=json.loads(cfg_path.read_text()).get('price_overlay')
    if overlay:
        extra=pd.read_csv(ROOT/overlay,parse_dates=['Date'],index_col='Date')
        prices=prices.combine_first(extra).sort_index()
    indices=pd.read_csv(CACHE/'official_daily_prices.csv.gz',parse_dates=['date'],index_col='date')
    tri=pd.read_csv(CACHE/'risk_regime_tri_daily.csv.gz',parse_dates=['date'],index_col='date')['NIFTY_50_TRI']
    indices=indices.drop(columns=['NIFTY_50_TRI'],errors='ignore').join(tri,how='outer')
    prices=align_price_sessions(prices,indices)
    cutoff=pd.Timestamp(as_of)
    return source,frame,prices.loc[prices.index<cutoff],indices.loc[indices.index<cutoff],len(metadata)


def columns(level):
    if level=='sector':return 'Sector','SectorCode','SEC_NSE_'
    if level=='basic':return 'SubIndustry','BasicIndustryCode','SUB_NSE_'
    if level=='industry':return 'Industry','IndustryCode','IND_NSE_'
    raise ValueError('Classification level must be sector, industry or basic')


def tri_benchmark(indices):
    daily=indices['NIFTY_50_TRI'].dropna()
    series={}
    for tf,freq in [('weekly','W-FRI'),('monthly','ME')]:
        sampled=daily.resample(freq).last().dropna().tail(100 if tf=='weekly' else 60)
        series[tf]=[dict(date=format_sharpely_date(dt),price=float(value),**({'isPartial':True} if dt>daily.index[-1] else {})) for dt,value in sampled.items()]
    return dict(id='NIFTY_50_TRI',name='Nifty 50 TRI',yfTicker='NIFTY_50_TRI',currency='INR',returnBasis='TR',
                provider='NSE Indices',price=float(daily.iloc[-1]),changePct=distinct_pct_1d(daily),series=series)


def build_nse_rrg(level='basic',config_path=None):
    files,as_of=signature(config_path)
    return _build_nse_rrg(level,files,as_of,config_path)


@lru_cache(maxsize=4)
def _build_nse_rrg(level,files,as_of,config_path=None):
    group_col,code_col,prefix=columns(level)
    source,metadata,prices,indices,total=load_inputs(files,as_of,config_path)
    baskets=build_group_baskets(prices,metadata,group_col=group_col,min_members=2,min_coverage=.8)
    series={name:item['series'] for name,item in baskets.items() if not item['series'].empty}
    frame=pd.DataFrame(series).join(indices[['NIFTY_50_TRI']],how='outer')
    points={}
    for tf in ('weekly','monthly'):
        freq='W-FRI' if tf=='weekly' else 'ME'
        sampled=resample_for_timeframe(frame,tf)
        for name in series:
            aligned,_=aligned_basket_periods(series[name],indices['NIFTY_50_TRI'],freq)
            sampled[name]=aligned.reindex(sampled.index)
        generated,_=compute_timeframe_series(sampled,'NIFTY_50_TRI',list(series),tf,pd.Timestamp(as_of)-pd.Timedelta(days=1))
        for name in series:
            completed=sampled[[name,'NIFTY_50_TRI']].loc[lambda x:x.index<pd.Timestamp(as_of)].dropna()
            points[name,tf]=generated.get(name,[]) if len(completed)>=39 else []
    instruments=[]
    for name in sorted(series):
        if not points[name,'weekly']:continue
        members=metadata[metadata[group_col]==name]
        code=members[code_col].iloc[0]
        instrument_id=prefix+code
        period_series={tf:points[name,tf] for tf in ('weekly','monthly')}
        instruments.append(dict(id=instrument_id,name=name,shortCode=f'{name} ({len(members)})',yfTicker=instrument_id,
            assetType='Index',watchlist={'sector':'NSE Sector','industry':'NSE Industry','basic':'NSE Basic Industry'}[level],currency='INR',returnBasis='ADJ',
            provider='NSE classification · observed saved-stock equal-weight basket',dataStatus='stale' if baskets[name]['reason'] else 'ok' if period_series['monthly'] else 'short_window',
            observationAsOf=baskets[name]['asOf'],coverageNote=baskets[name]['reason'],
            color=PALETTE[len(instruments)%len(PALETTE)],changePct=distinct_pct_1d(series[name]),
            series=period_series,seriesByBenchmark={'NIFTY_50_TRI':period_series},
            classificationCode=code,constituentCount=len(members),
            pricedMembers=sum(any(c in prices and prices[c].notna().any() for c in (symbol+'.NS',symbol)) for symbol in members['Symbol'])))
    return dict(benchmark='NIFTY_50_TRI',defaultBenchmarkId='NIFTY_50_TRI',benchmarks=[tri_benchmark(indices)],timeframes=['weekly','monthly'],instruments=instruments,
                level=level,classificationSource=source['source'],classificationAsOf=source['observedOn'],
                mappedStocks=len(metadata),totalStocks=total,unmappedStocks=total-len(metadata),
                priceCoveredStocks=sum(any(c in prices and prices[c].notna().any() for c in (symbol+'.NS',symbol)) for symbol in metadata['Symbol']),
                catalogCount=len({r[{'basic':'basicIndustryCode','industry':'industryCode','sector':'sectorCode'}[level]] for r in source['catalog']}),
                singleStockGroups=sum(b['memberCount']<2 for b in baskets.values()),
                groupsAwaitingHistory=sum(b['memberCount']>=2 for b in baskets.values())-len(instruments))


def build_nse_group_stocks(level,code):
    files,as_of=signature()
    source,metadata,prices,indices,_=load_inputs(files,as_of)
    if level=='unclassified':
        pending={row['symbol'] for row in source['pending']}
        members=pd.DataFrame([row for row in source['universe'] if row['Symbol'] in pending])
        label='Classification pending'
    else:
        group_col,code_col,_=columns(level)
        members=metadata[metadata[code_col]==code]
        label=members[group_col].iloc[0] if not members.empty else ''
    if members.empty:raise ValueError('No verified saved stocks in this NSE classification')
    from nifty500_screener import _build_group_stocks_rrg_payload
    payload=_build_group_stocks_rrg_payload(members,label,level,benchmark='NIFTY_50_TRI',caches=(prices,indices,metadata))
    payload['benchmarks']=[tri_benchmark(indices)]
    payload['membershipName']=label
    payload['members']=[]
    reasons={row['symbol']:row['reason'] for row in source.get('pending',[])}
    latest=indices['NIFTY_50_TRI'].dropna().index[-1]
    for row in members.to_dict('records'):
        symbol=row['Symbol']
        series=next((prices[c].dropna() for c in (symbol+'.NS',symbol) if c in prices and prices[c].notna().any()),pd.Series(dtype=float))
        payload['members'].append(dict(symbol=symbol,name=row['Company Name'],aliases=row.get('aliases',[]),sector=row.get('Sector'),
            classificationProvider=row.get('classificationProvider'),classificationSourceUrl=row.get('classificationSourceUrl'),
            industry=row.get('Industry'),basicIndustry=row.get('SubIndustry'),
            priceAsOf=str(series.index[-1].date()) if not series.empty else None,
            priceStatus='unavailable' if series.empty else 'stale' if series.index[-1]<latest else 'available',
            classificationReason=reasons.get(symbol)))
    members_by_symbol={row['symbol']:row for row in payload['members']}
    for instrument in payload['instruments']:
        instrument['returnBasis']='ADJ'
        member=members_by_symbol.get(instrument.get('shortCode'),{})
        instrument['observationAsOf']=member.get('priceAsOf')
        if member.get('priceStatus')=='stale':
            instrument['coverageNote']=f"Latest saved price is {member['priceAsOf']}; benchmark observations extend through {latest.date()}. No later stock close is assumed."
            if instrument.get('dataStatus')!='short_window':instrument['dataStatus']='stale'
    return payload
