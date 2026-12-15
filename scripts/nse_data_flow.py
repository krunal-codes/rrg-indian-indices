"""Gate Top-Down publication on complete canonical membership and India RRG parity."""
from collections import Counter, defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from industry_classification import classification_key
from rrg_math import classify_quadrant
from generate_rrg_data import format_sharpely_date

LEVELS=(('sector','sectors','sectorIds','sectorCode','sector','SEC_NSE_'),
        ('industry','industries','industryIds','industryCode','industry','IND_NSE_'),
        ('basic','subIndustries','subIndustryIds','basicIndustryCode','basicIndustry','SUB_NSE_'))
PRIORITIES={('Improving','Improving'):'P1',('Improving','Leading'):'P2',
            ('Leading','Improving'):'P3',('Leading','Leading'):'P4'}


def reconcile(payload,source,india,priced_symbols):
    """Compare actual records, not just coincidentally equal totals. No provider IO."""
    errors=[]
    def check(condition,message):
        if not condition:errors.append(message)
    universe={r['Symbol'] for r in source['universe']}
    assignments={r['symbol']:r for r in source['stocks']}
    pending={r['symbol'] for r in source['pending']}
    stocks={r['symbol']:r for r in payload['stocks']}
    check(len(universe)==len(source['universe']),'Duplicate canonical stock identities')
    check(len(assignments)==len(source['stocks']),'Duplicate classification assignments')
    check(len(stocks)==len(payload['stocks']),'Duplicate Top-Down stock identities')
    check(set(stocks)==universe,'Top-Down stock universe differs from India RRG')
    check(set(assignments).isdisjoint(pending) and set(assignments)|pending==universe,'Classification admission does not account for every stock')
    check(payload['benchmark']=='Nifty 50 TRI','Top-Down benchmark is not Nifty 50 TRI')
    coverage=[];confirmed=0
    for level,key,member_key,code_key,name_key,prefix in LEVELS:
        groups={g['id']:g for g in payload[key]}
        catalog={prefix+r[code_key]:r[name_key] for r in source['catalog']}
        check(set(catalog)=={prefix+r[code_key] for r in source['taxonomy']['rows']},f'{level}: canonical catalog omits official taxonomy codes')
        expected=defaultdict(set);actual=defaultdict(set)
        check(len(groups)==len(payload[key]),f'{level}: duplicate group identities')
        check(set(groups)==set(catalog),f'{level}: catalog codes differ from India RRG')
        for symbol,row in assignments.items():
            identity=prefix+row[code_key];expected[identity].add(symbol)
        check(set(expected)<=set(catalog),f'{level}: assigned stocks have unknown category codes')
        for symbol,stock in stocks.items():
            ids=stock.get(member_key,[])
            wanted=[prefix+assignments[symbol][code_key]] if symbol in assignments else []
            check(ids==wanted,f'{level}: stock membership mismatch for {symbol}')
            for identity in ids:actual[identity].add(symbol)
        for identity,group in groups.items():
            check(actual[identity]==expected[identity],f'{level}: member set differs for {identity}')
            check(group['fullIndexMembers']==len(expected[identity]),f'{level}: member count differs for {identity}')
            check(classification_key(group['name'])==classification_key(catalog.get(identity)),f'{level}: group label differs for {identity}')
            check(group['priority']==(None if any(group[tf].get('isStale') for tf in ('monthly','weekly')) else PRIORITIES.get((group['monthly']['quadrant'],group['weekly']['quadrant']))),f'{level}: priority mismatch for {identity}')
        reference=india[level]
        check(reference['benchmark']=='NIFTY_50_TRI',f'{level}: India benchmark differs')
        by_id={g['id']:g for g in reference['instruments']}
        for identity,group in groups.items():
            instrument=by_id.get(identity)
            for tf in ('weekly','monthly'):
                points=[p for p in instrument['series'][tf] if not p.get('isPartial')] if instrument else []
                period=group[tf]
                if not points:
                    check(period['quadrant'] is None,f'{level}: unsupported {tf} signal for {identity}')
                    continue
                if period['quadrant'] is None:
                    check(False,f'{level}: missing {tf} signal for {identity}');continue
                point=points[-1]
                matches=(point['date']==format_sharpely_date(pd.Timestamp(period['asOf'])) and
                         point['rsRatio']==round(period['rsRatio'],2) and
                         point['rsMomentum']==round(period['rsMomentum'],2) and
                         classify_quadrant(point['rsRatio'],point['rsMomentum'])==period['quadrant'])
                check(matches,f'{level}: {tf} date/coordinates/quadrant mismatch for {identity}')
                confirmed+=int(matches)
        check(set(by_id)<=set(groups),f'{level}: India RRG groups absent from Top-Down')
        counts=Counter(g['priority'] for g in groups.values() if g['priority'])
        coverage.append(dict(level=level,catalog=len(catalog),represented=sum(bool(expected[i]) for i in catalog),
            mappedStocks=sum(len(expected[i]) for i in catalog),
            weeklyReady=sum(bool(g['weekly']['quadrant']) for g in groups.values()),
            monthlyReady=sum(bool(g['monthly']['quadrant']) for g in groups.values()),
            priorityGroups=sum(counts.values()),priorities=dict(counts),
            noMembers=[g['name'] for i,g in groups.items() if not expected[i]],
            awaitingHistory=[dict(name=g['name'],reason=g['monthly'].get('reason') or g.get('basketReason') or 'Insufficient confirmed monthly history')
                             for i,g in groups.items() if expected[i] and not g['monthly']['quadrant']]))
    if errors:raise ValueError('India RRG / Top-Down reconciliation failed: '+'; '.join(errors[:12]))
    return dict(status='matched',checkedAt=datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),
        fingerprint=payload['fingerprint'],benchmark='Nifty 50 TRI',classificationAsOf=source['observedOn'],
        totalStocks=len(universe),mappedStocks=len(assignments),unmappedStocks=len(pending),
        priceCoveredStocks=len(set(priced_symbols)&universe),
        stocksWithoutPrices=sorted(universe-set(priced_symbols)),
        mappingSources=source.get('mappingSources',{}),confirmedChecks=confirmed,levels=coverage)


def verify_live_inputs(payload):
    from nse_industry_rrg import signature,load_inputs,build_nse_rrg
    import json
    td_cfg=Path(__file__).resolve().parents[1]/'config/top_down.json'
    cfg_path=td_cfg if td_cfg.exists() and json.loads(td_cfg.read_text()).get('classification_file') else None
    files,_=signature(cfg_path);source,_,prices,_,_=load_inputs(files,payload['asOf'],cfg_path)
    priced={r['Symbol'] for r in source['universe'] if any(c in prices and prices[c].notna().any() for c in (r['Symbol']+'.NS',r['Symbol']))}
    return reconcile(payload,source,{level:build_nse_rrg(level,cfg_path) for level,*_ in LEVELS},priced)
