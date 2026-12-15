"""Independent, causal weekly discovery. Local cache only; no provider requests."""
from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfo
from functools import lru_cache
from threading import Lock
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rrg_math import compute_rrg_style_series, classify_quadrant
from stage_rotation import SECTORS
from basket_history import build_group_baskets, aligned_basket_periods
from industry_classification import current_industry_metadata
from nse_industry_rrg import signature as nse_signature, load_inputs as nse_inputs, columns as nse_columns
from generate_rrg_data import parse_markets_yaml, slug_ticker, resample_for_timeframe, compute_timeframe_series

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'rrg-indian-indices/data/processed'
CONFIG = ROOT / 'config/top_down.json'
ENGINE_FILES = [Path(__file__), ROOT/'scripts/nse_data_flow.py', ROOT/'scripts/basket_history.py', ROOT/'scripts/nse_industry_rrg.py', ROOT/'scripts/industry_classification.py', ROOT/'scripts/rrg_math.py', ROOT/'scripts/stage_rotation.py', ROOT/'scripts/generate_rrg_data.py']
LOADED_CODE_HASHES = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in ENGINE_FILES}
_BUILD_LOCK = Lock()
PRIORITIES = {('Improving', 'Improving'): 'P1', ('Improving', 'Leading'): 'P2',
              ('Leading', 'Improving'): 'P3', ('Leading', 'Leading'): 'P4'}


def num(value):
    return float(value) if pd.notna(value) and np.isfinite(value) else None


def pct(a, b):
    return num((a / b - 1) * 100) if pd.notna(a) and pd.notna(b) and b > 0 else None


def completed(series, freq, as_of):
    """No forward filling. Period must end before the as-of day (settled period)."""
    cutoff = pd.Timestamp(as_of).normalize()
    s = series.loc[series.index < cutoff].sort_index()
    return s.resample(freq).last().loc[lambda x: x.index < cutoff]


def heading(dx, dy):
    x = 'East' if dx > 1e-9 else 'West' if dx < -1e-9 else ''
    y = 'North' if dy > 1e-9 else 'South' if dy < -1e-9 else ''
    return y + x.lower() if x and y else x or y or 'Stationary'


def sector_signal(prices, benchmark, freq, as_of):
    cutoff=pd.Timestamp(as_of).normalize()
    a,b=aligned_basket_periods(prices.loc[prices.index<cutoff],benchmark.loc[benchmark.index<cutoff],freq)
    a,b=a.loc[a.index<cutoff],b.loc[b.index<cutoff]
    r, m, short = compute_rrg_style_series(a, b)
    valid = pd.DataFrame({'r': r, 'm': m}).dropna()
    if short or len(valid) < 2:
        return {'quadrant': None, 'reason': 'Insufficient full 10/30/9 history'}
    q = [classify_quadrant(row.r, row.m) for row in valid.itertuples()]
    duration = 0
    for v in reversed(q):
        if v != q[-1]: break
        duration += 1
    last, prev = valid.iloc[-1], valid.iloc[-2]
    return dict(quadrant=q[-1], previous=q[-2], duration=duration,
                durationLowerBound=duration == len(q), heading=heading(last.r-prev.r, last.m-prev.m),
                asOf=str(valid.index[-1].date()),isStale=bool(valid.index[-1]<b.dropna().index[-1]), rsRatio=float(last.r), rsMomentum=float(last.m))


def sector_catalog(indices, benchmark, as_of):
    """Classify the complete configured dashboard Sectoral universe, not industry mappings."""
    configured = parse_markets_yaml(ROOT/'rrg-indian-indices/config/markets.yaml')['groups']['Sectoral']
    sectors = []
    for name in configured:
        index = slug_ticker(name)
        periods = {}
        for tf, freq in [('monthly','ME'), ('weekly','W-FRI')]:
            if index not in indices:
                periods[tf] = {'quadrant':None,'reason':'Official sector price history unavailable'}
                continue
            periods[tf] = sector_signal(indices[index], benchmark, freq, as_of)
            if 'NIFTY_50' in indices:
                pr = sector_signal(indices[index],indices['NIFTY_50'],freq,as_of)
                periods[tf]['dashboardPrQuadrant'] = pr['quadrant']
                periods[tf]['dashboardPrRatio'] = pr.get('rsRatio')
                periods[tf]['dashboardPrMomentum'] = pr.get('rsMomentum')
            # Exercise the existing dashboard generator with identical TRI inputs.
            frame = pd.DataFrame({index:indices[index], 'NIFTY_50_TRI':benchmark})
            points,_ = compute_timeframe_series(resample_for_timeframe(frame,tf),'NIFTY_50_TRI',[index],tf,
                                              pd.Timestamp(as_of)-pd.Timedelta(days=1))
            confirmed = [p for p in points.get(index,[]) if not p.get('isPartial')]
            point = confirmed[-1] if confirmed else None
            periods[tf]['dashboardFormulaMatch'] = bool(point and periods[tf].get('rsRatio') is not None and
                round(periods[tf]['rsRatio'],2)==point['rsRatio'] and round(periods[tf]['rsMomentum'],2)==point['rsMomentum'])
        sectors.append(dict(id=index,index=index,name=name,monthly=periods['monthly'],weekly=periods['weekly'],
                            priority=None if any(periods[tf].get('isStale') for tf in ('monthly','weekly')) else PRIORITIES.get((periods['monthly']['quadrant'],periods['weekly']['quadrant']))))
    return sectors


def sector_memberships(sectors, metadata, as_of):
    """Keep official memberships and broad industry mappings explicitly distinct."""
    membership = {symbol:[] for symbol in metadata}
    inverse = {index:industry for industry,index in SECTORS.items()}
    for sector in sectors:
        path = ROOT/'data/top-down/memberships'/f"{sector['index']}.json"
        source = None
        if path.exists():
            candidate = json.loads(path.read_text())
            if candidate.get('index')==sector['index'] and candidate.get('source') in ('NSE Indices official constituent CSV','NSE Indices membership via DalalOS') and candidate.get('retrievedOn','9999') <= as_of:
                source = candidate
        if source:
            symbols = set(source['symbols'])
            sector.update(membershipStatus='official',membershipBasis='Official current index constituents',
                          membershipSource=source['source'],membershipSourceUrl=source['sourceUrl'],membershipAsOf=source.get('membershipAsOf',source['retrievedOn']),membershipRetrievedOn=source['retrievedOn'],
                          fullIndexMembers=len(symbols),membersOutsideUniverse=len(symbols-set(metadata)))
        elif sector['index'] in inverse:
            symbols = {symbol for symbol,info in metadata.items() if info['Industry']==inverse[sector['index']]}
            sector.update(membershipStatus='industry',membershipBasis='Saved broad industry universe; not official index constituents',fullIndexMembers=None)
        else:
            symbols = set()
            sector.update(membershipStatus='unavailable',membershipBasis='Verified index membership unavailable; stock counts withheld',fullIndexMembers=None)
        for symbol in symbols & set(metadata): membership[symbol].append(sector['id'])
    return membership


def subindustry_catalog(prices, metadata, benchmark, as_of, cfg):
    prices=prices.loc[prices.index < pd.Timestamp(as_of)]
    baskets=build_group_baskets(prices,metadata,min_members=2,min_coverage=cfg['basket_min_coverage'])
    groups=[];memberships={str(s):[] for s in metadata['Symbol']};excluded=[]
    for name,basket in baskets.items():
        if basket['memberCount']<2:
            excluded.append({'name':name,'members':basket['memberCount'],'reason':'Single-stock sub-industry excluded'})
            continue
        identity='SUB_'+slug_ticker(name)
        periods={}
        for tf,freq in [('monthly','ME'),('weekly','W-FRI')]:
            periods[tf]=sector_signal(basket['series'],benchmark,freq,as_of) if not basket['series'].empty else {'quadrant':None,'reason':basket['reason'] or 'Observed basket history unavailable'}
        groups.append(dict(id=identity,index=identity,name=name,monthly=periods['monthly'],weekly=periods['weekly'],
            priority=None if any(periods[tf].get('isStale') for tf in ('monthly','weekly')) else PRIORITIES.get((periods['monthly']['quadrant'],periods['weekly']['quadrant'])),
            membershipStatus='basket',membershipBasis='Saved Nifty 500 sub-industry · observed equal-weight basket',
            fullIndexMembers=basket['memberCount'],basketHistoryStart=basket['historyStart'],
            basketAsOf=basket['asOf'],basketCoverage=basket['coverage'],basketObservedReturns=basket['observedReturns'],
            basketActiveMembers=basket['activeMembers'],basketReason=basket['reason']))
        for symbol in basket['symbols']: memberships[symbol].append(identity)
    return groups,memberships,{'totalGroups':len(baskets),'eligibleGroups':len(groups),'excludedSingleStockGroups':len(excluded),
        'excluded':excluded,'groupsWithBothPeriods':sum(g['monthly']['quadrant'] is not None and g['weekly']['quadrant'] is not None for g in groups),
        'minimumMembers':2,'minimumReturnCoverage':cfg['basket_min_coverage'],
        'universe':'Saved Nifty 500 classifications; not expanded-universe or point-in-time membership'}


def current_stock_industry_catalog(prices, metadata, benchmark, as_of, cfg, source):
    """Our current-stock baskets, not full provider industry indices."""
    admitted = current_industry_metadata(source, metadata, as_of)
    frame = pd.DataFrame([{'Symbol':symbol,'SubIndustry':row['industry']} for symbol,row in admitted.items()], columns=['Symbol','SubIndustry'])
    groups, memberships, coverage = subindustry_catalog(prices, frame, benchmark, as_of, cfg)
    for group in groups:
        group.update(membershipBasis='Verified industry classification · mapped current-stock equal-weight basket',
                     membershipSource=source['sourceUrl'], membershipAsOf=source['observedOn'])
    if source.get('classificationLevel') == 'Basic Industry':
        catalog = {row['name']:row for row in source['catalog']}
        replacement = {}
        for group in groups:
            entry = catalog[group['name']]
            identity = 'BASIC_'+entry['code']
            replacement[group['id']] = identity
            group.update(id=identity,index=identity,
                         membershipBasis='NSE Basic Industry · current saved-stock equal-weight basket',
                         classificationCode=entry['code'],parentIndustry=entry['industry'],parentSector=entry['sector'])
        memberships = {symbol:[replacement[key] for key in ids] for symbol,ids in memberships.items()}
    represented = {row['industry'] for row in admitted.values()}
    coverage.update(totalGroups=len(source['catalog']), mappedStocks=len(admitted), totalStocks=len(metadata),
                    unmappedStocks=len(metadata)-len(admitted), classificationAsOf=source['observedOn'],
                    groupsWithoutCurrentStocks=len(source['catalog'])-len(represented),
                    universe='Verified classifications for mapped current saved stocks; not full industry constituents')
    coverage.update(classificationSource=source.get('source'),classificationLevel=source.get('classificationLevel'))
    return groups, memberships, coverage, admitted


def nse_opportunity_catalog(level, source, frame, prices, benchmark, as_of):
    """Same canonical inputs, stable codes and basket policy as India RRG."""
    group_col,code_col,prefix=nse_columns(level)
    baskets=build_group_baskets(prices,frame,group_col=group_col,min_members=2,min_coverage=.8)
    groups=[]; memberships={symbol:[] for symbol in frame['Symbol']}
    for name,basket in sorted(baskets.items()):
        members=frame[frame[group_col]==name]
        identity=prefix+members[code_col].iloc[0]
        periods={tf:sector_signal(basket['series'],benchmark,freq,as_of)
                 if not basket['series'].empty else {'quadrant':None,'reason':basket['reason'] or 'Observed history unavailable'}
                 for tf,freq in [('monthly','ME'),('weekly','W-FRI')]}
        groups.append(dict(id=identity,index=identity,name=name,classificationCode=members[code_col].iloc[0],
            **periods,priority=None if any(periods[tf].get('isStale') for tf in ('monthly','weekly')) else PRIORITIES.get((periods['monthly']['quadrant'],periods['weekly']['quadrant'])),
            membershipStatus='basket',membershipBasis='Official NSE classification · observed equal-weight basket · shared with India RRG',
            membershipSource=source.get('sourceUrl'),membershipAsOf=source['observedOn'],
            fullIndexMembers=basket['memberCount'],basketHistoryStart=basket['historyStart'],basketAsOf=basket['asOf'],
            basketCoverage=basket['coverage'],basketObservedReturns=basket['observedReturns'],
            basketActiveMembers=basket['activeMembers'],basketReason=basket['reason']))
        for symbol in basket['symbols']:memberships[symbol]=[identity]
    # The official catalog includes categories with no verified current members.
    # Retain those identities in the selector without inventing a basket/priority.
    source_code={'sector':'sectorCode','industry':'industryCode','basic':'basicIndustryCode'}[level]
    source_name={'sector':'sector','industry':'industry','basic':'basicIndustry'}[level]
    represented={group['classificationCode'] for group in groups}
    for row in source['catalog']:
        code=row[source_code]
        if code in represented:continue
        represented.add(code)
        identity=prefix+code
        reason='No verified current members'
        groups.append(dict(id=identity,index=identity,name=row[source_name],classificationCode=code,
            monthly={'quadrant':None,'reason':reason},weekly={'quadrant':None,'reason':reason},priority=None,
            membershipStatus='unavailable',membershipBasis='Official NSE classification · no verified current members',
            membershipSource=source.get('sourceUrl'),membershipAsOf=source['observedOn'],
            fullIndexMembers=0,basketReason=reason))
    groups.sort(key=lambda group:group['name'])
    return groups,memberships


def detect_base(history, cfg):
    """Longest bounded close range with separated, confirmed local swing-high tests.

    Receives preceding weeks only. Swing highs require one following observed week.
    Close-only levels are explicit; highs/lows must never be invented from closes.
    """
    values = history.to_numpy(dtype=float)
    if not np.isfinite(values[-cfg['base_min_weeks']:]).all(): return None
    ext_max = int(cfg.get('base_extended_max_weeks') or cfg['base_max_weeks'])
    windows = list(range(min(cfg['base_max_weeks'], len(history)), cfg['base_min_weeks']-1, -1))
    if ext_max > cfg['base_max_weeks'] and len(history) > cfg['base_max_weeks']:
        windows += list(range(min(ext_max, len(history)), cfg['base_max_weeks'], -1))
    for n in windows:
        a = values[-n:]
        if not np.isfinite(a).all(): continue
        resistance, support = float(a.max()), float(a.min())
        if support <= 0 or pct(resistance, support) > cfg['base_max_depth_pct']: continue
        tests = (np.flatnonzero((a[1:-1] >= a[:-2]) & (a[1:-1] > a[2:]) &
                  (a[1:-1] >= resistance*(1-cfg['resistance_test_tolerance_pct']/100)))+1).tolist()
        separated = []
        for i in tests:
            if not separated or i-separated[-1] >= 2: separated.append(i)
        if len(separated) < cfg['resistance_min_tests']: continue
        return dict(resistance=resistance, support=support, baseStart=str(history.index[-n].date()),
                    baseWeeks=n, tests=len(separated), baseEnd=str(history.index[-1].date()))
    return None


def stock_signal(daily, benchmark, volumes, as_of, cfg):
    cutoff = pd.Timestamp(as_of)
    daily = pd.to_numeric(daily, errors='coerce').where(lambda x: x > 0).dropna().sort_index().loc[lambda x: x.index < cutoff]
    weekly = completed(daily, 'W-FRI', as_of)
    # Keep gaps: missing observations cannot compress moving-average clocks.
    ma = weekly.rolling(30).mean()
    slope = (ma / ma.shift(4)-1)*100
    benchmark_weekly = completed(benchmark, 'W-FRI', as_of)
    rs = weekly / benchmark_weekly.reindex(weekly.index)
    mrs = (rs / rs.rolling(52).mean()-1)*100
    dma = daily.rolling(200).mean()
    weekly_dma = completed(dma, 'W-FRI', as_of).reindex(weekly.index)
    volume_daily = pd.to_numeric(volumes, errors='coerce').where(lambda x: x >= 0).reindex(daily.index)
    volume = volume_daily.resample('W-FRI').sum(min_count=1)
    counts = volume_daily.resample('W-FRI').count()
    needed = daily.resample('W-FRI').count()
    volume = volume.where(counts == needed).reindex(weekly.index)
    rv = volume / volume.shift(1).rolling(10).mean().where(lambda x: x > 0)
    empty = dict(stage='Insufficient data', reason='At least 34 completed contiguous weekly closes required', chart=[])
    if len(weekly) < 34 or pd.isna(slope.iloc[-1]): return empty
    active = None
    cycle = False
    below = 0
    base = None
    # Replay from left to right. Established trends cannot reset from a new upper base.
    for i in range(33, len(weekly)):
        c, avg, sl = weekly.iloc[i], ma.iloc[i], slope.iloc[i]
        if pd.isna(c) or pd.isna(avg) or pd.isna(sl): continue
        below = below + 1 if c < avg and sl < -cfg['flat_slope_tolerance_pct'] else 0
        if below >= cfg['trend_reset_weeks']:
            cycle, active = False, None
        base = detect_base(weekly.iloc[:i], cfg) if not cycle else None
        if active:
            if c < active['support']: active['failed'] = True
        elif base and not cycle and c > base['resistance'] and sl > 0 and c > avg:
            active = {**base, 'breakoutDate': str(weekly.index[i].date()), 'index': i,
                      'breakoutVolume': num(rv.iloc[i]), 'failed': False}
            cycle = True
        # Mark a clearly established uptrend without an observed initial base as established.
        if not cycle and not base and i >= 41:
            if bool((weekly.iloc[i-7:i+1] > ma.iloc[i-7:i+1]).all()) and sl > cfg['flat_slope_tolerance_pct']:
                cycle = True
    c, avg, sl = float(weekly.iloc[-1]), float(ma.iloc[-1]), float(slope.iloc[-1])
    level = active or base
    distance = pct(c, level['resistance']) if level else None
    age = len(weekly)-1-active['index'] if active else None
    stage, reason = 'No setup', 'No reliable close-based consolidation near resistance'
    if active:
        if active['failed'] or c < active['support']:
            stage, reason = 'Failed breakout', 'Completed close lost the frozen base support'
        elif age <= cfg['early_max_weeks'] and 0 <= distance <= cfg['early_max_distance_pct'] and sl > 0 and c > avg:
            stage, reason = 'Early Stage 2', 'Recent confirmed close above frozen resistance; rising 30W SMA'
        else:
            stage, reason = 'Established Stage 2', 'Original breakout is older, extended or no longer meets early entry conditions'
    elif cycle:
        stage, reason = 'Established Stage 2', 'Advancing trend already established in available history; no new initial breakout inferred'
    elif base and cfg['pre_min_distance_pct'] <= distance <= 0 and sl >= -cfg['flat_slope_tolerance_pct']:
        stage, reason = 'Pre-Stage 2', 'Repeated resistance tests; near base ceiling with flat or rising 30W SMA; awaiting breakout'
    points = []
    for i in range(max(0, len(weekly)-104), len(weekly)):
        points.append(dict(date=str(weekly.index[i].date()), close=num(weekly.iloc[i]), sma30=num(ma.iloc[i]),
                           sma200=num(weekly_dma.iloc[i]), mrs=num(mrs.iloc[i]), volume=num(volume.iloc[i])))
    m, old = num(mrs.iloc[-1]), num(mrs.iloc[-5]) if len(mrs)>=5 else None
    change = m-old if m is not None and old is not None else None
    result = dict(stage=stage, reason=reason, price=c, asOf=str(weekly.index[-1].date()),
        sourceAsOf=str(daily.index[-1].date()), sma30=avg, slope=sl,
        slopeLabel='Flat' if abs(sl)<=cfg['flat_slope_tolerance_pct'] else 'Rising' if sl>0 else 'Falling',
        sma200=num(weekly_dma.iloc[-1]), dist200=pct(c, weekly_dma.iloc[-1]), dist30=pct(c, avg),
        historyHigh=float(daily.loc[:weekly.index[-1]].max()),
        distHigh=pct(c, daily.loc[:weekly.index[-1]].max()), highLabel='Available-history closing high',
        resistance=level['resistance'] if level else None, support=level['support'] if level else None,
        baseStart=level['baseStart'] if level else None, baseEnd=level['baseEnd'] if level else None,
        baseWeeks=level['baseWeeks'] if level else None, distance=distance,
        breakoutDate=active['breakoutDate'] if active else None, breakoutAge=age,
        breakoutVolume=active['breakoutVolume'] if active else None, relativeVolume=num(rv.iloc[-1]),
        volumeDirection='Expansion' if pd.notna(rv.iloc[-1]) and rv.iloc[-1]>1 else 'Contraction' if pd.notna(rv.iloc[-1]) and rv.iloc[-1]<1 else 'Stable' if pd.notna(rv.iloc[-1]) else 'Unavailable',
        mrs=m, mrs4=old, mrsChange=change,
        mrsState='Flat' if change == 0 else ('Strengthening' if m>=0 else 'Recovering') if change is not None and change>0 else ('Deteriorating' if m>=0 else 'Weakening') if change is not None else 'Unavailable',
        zeroCross='Up' if m is not None and old is not None and old<=0<m else 'Down' if m is not None and old is not None and old>=0>m else None,
        missing=[label for label,v in [('52W Mansfield history',m),('Four-week Mansfield comparison',old),('Weekly volume',num(rv.iloc[-1])),('200 DMA',num(weekly_dma.iloc[-1]))] if v is None], chart=points)
    reference = completed(benchmark, 'W-FRI', as_of).dropna()
    if len(reference):
        market = benchmark.loc[benchmark.index <= reference.index[-1]].dropna()
        observed = daily.loc[daily.index <= reference.index[-1]]
        if len(market) and len(observed) and observed.index[-1] < market.index[-1]:
            result.update(stage='Insufficient data', reason=f'Stale quote: {observed.index[-1].date()} predates completed benchmark session {market.index[-1].date()}', dist200=None)
    return result


def screener_caps(as_of=None):
    """Read source bytes only; do not modify DVMG evidence or trust derived historical ratios."""
    base = ROOT/'data/dvmg/current'
    try:
        pointer=json.loads((base/'active.json').read_text())
        snapshot=(base/pointer['snapshot']).resolve()
        if not snapshot.is_relative_to(base.resolve()) or hashlib.sha256(snapshot.read_bytes()).hexdigest()!=pointer['sha256']: return {}
        result={}
        for path in (snapshot.parent/'overviews').glob('*.json'):
            source=json.loads(path.read_text()); data=source.get('data') or {}; sym=path.stem
            if source.get('status') not in ('ok','partial') or data.get('financial_type')!='consolidated' or data.get('symbol')!=sym or data.get('nse_code')!=sym: continue
            observed = source.get('_retrieved_at')
            cap_date = (data.get('price_freshness') or {}).get('price_as_of')
            if as_of and (not observed or str(observed)[:10] >= as_of or not cap_date or cap_date >= as_of): continue
            cap=(data.get('key_ratios') or {}).get('Market Cap')
            if isinstance(cap,(int,float)) and not isinstance(cap,bool) and np.isfinite(cap) and cap>0:
                result[sym]={'marketCapCr':cap,'marketCapAsOf':(data.get('price_freshness') or {}).get('price_as_of'), 'marketCapSource':'Screener.in consolidated overview','marketCapKnownAt':observed}
        return result
    except (OSError, ValueError, KeyError): return {}


def input_paths():
    base=ROOT/'data/dvmg/current'
    paths=[*ENGINE_FILES, CONFIG, CACHE/'official_daily_prices.csv.gz', CACHE/'risk_regime_tri_daily.csv.gz',
           CACHE/'nse_expanded_adj_daily.csv.gz', CACHE/'nse_expanded_vol_daily.csv.gz', CACHE/'nifty500_stocks_daily.csv.gz',
           ROOT/'data/nse_expanded_constituents.csv', ROOT/'data/nifty500_constituents.csv', ROOT/'rrg-indian-indices/config/markets.yaml', base/'active.json']
    paths += list((ROOT/'data/top-down/memberships').glob('*.json'))
    files,_=nse_signature(CONFIG)
    paths += [*(Path(path) for path,_ in files)]
    try:
        snapshot=base/json.loads((base/'active.json').read_text())['snapshot']
        paths += list((snapshot.parent/'overviews').glob('*.json'))
    except (OSError,ValueError,KeyError): pass
    return paths


def build_payload(as_of=None):
    as_of=as_of or datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
    if any(hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected for path,expected in LOADED_CODE_HASHES.items()):
        raise RuntimeError('Screening engine updated; restart the local API before recalculating')
    paths=input_paths()
    manifest = source_manifest(tuple((str(p),p.stat().st_mtime_ns,p.stat().st_size) for p in paths if p.exists()))
    fingerprint=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    snapshot=ROOT/'data/top-down/snapshots'/f'{as_of}-{fingerprint}.json'
    with _BUILD_LOCK:
        if snapshot.exists(): return _saved_snapshot(str(snapshot),snapshot.stat().st_mtime_ns)
        payload=_build(as_of, fingerprint)
        after_paths=input_paths()
        after=source_manifest(tuple((str(p),p.stat().st_mtime_ns,p.stat().st_size) for p in after_paths if p.exists()))
        if manifest!=after:raise RuntimeError('India RRG inputs changed during calculation; retry using settled inputs')
        payload['inputManifest']=manifest
        payload['membershipBasis']='Current saved industry mapping; historical point-in-time membership is not available'
        snapshot.parent.mkdir(parents=True,exist_ok=True)
        temp=snapshot.with_suffix('.tmp');temp.write_text(json.dumps(payload,allow_nan=False,separators=(',',':')));temp.replace(snapshot)
        return payload


@lru_cache(maxsize=2)
def source_manifest(signatures):
    return [{'path':str(Path(path).relative_to(ROOT)), 'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()} for path,_,_ in signatures]


@lru_cache(maxsize=2)
def _saved_snapshot(path, mtime):
    return json.loads(Path(path).read_text())


@lru_cache(maxsize=2)
def _build(as_of, fingerprint):
    cfg=json.loads(CONFIG.read_text())
    files,_=nse_signature(CONFIG)
    classification,frame,prices,indices,_=nse_inputs(files,as_of,CONFIG)
    tri=indices['NIFTY_50_TRI'].dropna()
    volumes=pd.read_csv(CACHE/'nse_expanded_vol_daily.csv.gz',parse_dates=['Date'],index_col='Date')
    meta={row['Symbol']:row for row in classification['universe']}
    industry_mapping=current_industry_metadata(classification,meta,as_of)
    sectors,memberships=nse_opportunity_catalog('sector',classification,frame,prices,tri,as_of)
    industries,industry_memberships=nse_opportunity_catalog('industry',classification,frame,prices,tri,as_of)
    subindustries,sub_memberships=nse_opportunity_catalog('basic',classification,frame,prices,tri,as_of)
    sub_coverage=dict(totalGroups=len(classification['catalog']),eligibleGroups=sum(g['fullIndexMembers']>=2 for g in subindustries),
        excludedSingleStockGroups=sum(g['fullIndexMembers']==1 for g in subindustries),
        groupsWithBothPeriods=sum(bool(g['monthly']['quadrant'] and g['weekly']['quadrant']) for g in subindustries),
        minimumMembers=2,minimumReturnCoverage=.8,universe='Current official NSE universe shared with India RRG',
        mappedStocks=len(frame),totalStocks=len(meta),unmappedStocks=len(meta)-len(frame),
        classificationAsOf=classification['observedOn'],classificationSource='NSE official company classifications',classificationLevel='Basic Industry')
    caps=screener_caps(as_of)
    stocks=[]
    for symbol,info in meta.items():
        col=next((s for s in (symbol+'.NS',symbol) if s in prices),None)
        vcol=next((s for s in (symbol+'.NS',symbol) if s in volumes),None)
        # Calculate mapped and unmapped names so missing mapping is visible, never silently dropped.
        signal=stock_signal(prices[col],tri,volumes[vcol] if vcol else pd.Series(dtype=float),as_of,cfg) if col else dict(stage='Insufficient data',reason='Adjusted close history unavailable',chart=[])
        if signal['stage'] not in ('Pre-Stage 2','Early Stage 2'): signal['chart']=[]
        if not memberships.get(symbol):
            signal['mappingIssue']='NSE classification pending'
        mapping=industry_mapping.get(symbol,{})
        stocks.append(dict(symbol=symbol,name=info['Company Name'],aliases=info.get('aliases',[]),sector=mapping.get('sector','Classification pending'),sectorIds=memberships.get(symbol,[]),industry=mapping.get('nseIndustry'),industryIds=industry_memberships.get(symbol,[]),subIndustry=mapping.get('industry'),subIndustryIds=sub_memberships.get(symbol,[]),
                           classification={key:mapping[key] for key in ('macro','sector','nseIndustry','industry','basicIndustryCode','sourceUrl','classificationProvider','classificationBasis') if key in mapping} or None,
                           universe=info.get('segment') or 'NSE', **caps.get(symbol,{'marketCapCr':None,'marketCapAsOf':None,'marketCapSource':None}),**signal))
    from market_cap import enrich_market_caps
    enrich_market_caps(stocks)
    payload=dict(version=cfg['version'],generatedAt=datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),asOf=as_of,
                fingerprint=fingerprint,benchmark='Nifty 50 TRI',sectorBasis='Official NSE classification · India RRG shared observed equal-weight baskets / Nifty 50 TRI',
                priceBasis='Yahoo adjusted daily closes (provider corporate-action/dividend adjustments); weekly completed closes. Not a certified total-return stock series.',
                config=cfg,sectors=sectors,industries=industries,subIndustries=subindustries,subIndustryCoverage=sub_coverage,stocks=stocks,
                limitations=['Close-based bases/resistance and available-history closing highs; true intraday ATH unavailable. Adjusted OHLC candles fetched separately on demand; withheld if close/date mismatches.',
                'Sector, Industry and Basic Industry use the same current official NSE memberships, observed prices and Nifty 50 TRI as India RRG. Unclassified securities remain explicit. Not historical point-in-time membership.',
                'Market caps only from verified consolidated Screener overviews; missing and source dates shown. No alternate-provider fallback.',
                'All three levels use P1–P4 confirmed monthly/weekly rotation. Baskets require two observed returns and 80% coverage; missing returns restart warmup. Singleton or short-history groups cannot receive a confirmed priority. Volume and market cap remain unavailable where not observed.',
                'All thresholds are research assumptions, not historically validated multibagger predictors.'])
    from nse_data_flow import verify_live_inputs
    payload['dataFlow']=verify_live_inputs(payload)
    return payload


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--as-of');parser.add_argument('--output',default='src/data/topDown.json');args=parser.parse_args()
    payload=build_payload(args.as_of)
    out=ROOT/args.output;out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(payload,allow_nan=False,separators=(',',':')));tmp.replace(out)
    print(json.dumps({'stocks':len(payload['stocks']),'sectors':[(s['name'],s['priority']) for s in payload['sectors']]}))


def load_candles(symbol, as_of):
    """On-demand Yahoo adjusted OHLC; separate from close-based signal calculation."""
    import re
    if not isinstance(symbol,str) or not re.fullmatch(r'[A-Z0-9&_-]{1,30}',symbol):
        raise ValueError('Invalid NSE symbol')
    if not isinstance(as_of,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',as_of):
        raise ValueError('Invalid completed-week date')
    end=pd.Timestamp(as_of)
    if end > pd.Timestamp(datetime.now(ZoneInfo('Asia/Kolkata')).date()):
        raise ValueError('Future chart date is not allowed')
    path=ROOT/'data/top-down/candles'/f'{symbol}-{as_of}.json'
    with _BUILD_LOCK:
        if path.exists():return json.loads(path.read_text())
        import yfinance as yf
        frame=yf.download(symbol+'.NS',start=str((end-pd.DateOffset(years=2,months=1)).date()),
                          end=str((end+pd.Timedelta(days=1)).date()),auto_adjust=True,threads=False,progress=False,timeout=15)
        if frame.empty:raise ValueError('Adjusted OHLC unavailable from Yahoo Finance')
        if isinstance(frame.columns,pd.MultiIndex):frame.columns=frame.columns.get_level_values(0)
        frame=frame.loc[:end]
        weeks=frame.resample('W-FRI').agg({'Open':'first','High':'max','Low':'min','Close':'last'}).dropna()
        weeks=weeks.loc[weeks.index<=end]
        result={'source':'Yahoo Finance adjusted daily OHLC resampled to completed weeks',
                'retrievedAt':datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),'symbol':symbol,
                'asOf':as_of,'points':[{'date':str(dt.date()),'open':float(row.Open),'high':float(row.High),'low':float(row.Low),'close':float(row.Close)} for dt,row in weeks.iterrows()]}
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,allow_nan=False));tmp.replace(path)
        return result
