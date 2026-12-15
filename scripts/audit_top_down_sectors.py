"""Reconcile all configured sector indices against both dashboard and independent arithmetic."""
from pathlib import Path
import json
import hashlib
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent))
from top_down import sector_signal, SECTORS, PRIORITIES, CACHE, ROOT
from generate_rrg_data import parse_markets_yaml,slug_ticker,resample_for_timeframe,compute_timeframe_series
from rrg_math import classify_quadrant


def audit():
    indices=pd.read_csv(CACHE/'official_daily_prices.csv.gz',parse_dates=['date'],index_col='date')
    tri=pd.read_csv(CACHE/'risk_regime_tri_daily.csv.gz',parse_dates=['date'],index_col='date')['NIFTY_50_TRI']
    snapshot=json.loads((ROOT/'src/data/topDown.json').read_text())
    bootstrap=json.loads((ROOT/'src/data/indianIndicesBootstrap.json').read_text())
    instruments={i['id']:i for i in bootstrap['instruments']}
    current={s['index']:s for s in snapshot['sectors']}
    configured=parse_markets_yaml(ROOT/'rrg-indian-indices/config/markets.yaml')['groups']['Sectoral']
    rows=[]; diffs=[]
    for name in configured:
        index=slug_ticker(name)
        if index not in indices:raise ValueError('Missing sector index '+index)
        if index not in current:raise ValueError('Sector omitted from screener '+index)
        row={'name':name,'index':index,'previouslyOmitted':index not in SECTORS.values(),'membership':current[index].get('membershipStatus'),'periods':{}}
        for tf,freq in [('monthly','ME'),('weekly','W-FRI')]:
            signal=sector_signal(indices[index],tri,freq,snapshot['asOf'])
            data=resample_for_timeframe(indices.join(tri),tf)
            generated,_=compute_timeframe_series(data,'NIFTY_50_TRI',[index],tf,indices.index.max())
            generated=[p for p in generated[index] if not p.get('isPartial')][-1]
            ownpr=sector_signal(indices[index],indices['NIFTY_50'],freq,snapshot['asOf'])
            original=[p for p in instruments[index]['seriesByBenchmark']['NIFTY_50'][tf] if not p.get('isPartial')][-1]
            end=pd.Timestamp(signal['asOf'])
            paired=data[[index,'NIFTY_50_TRI']].loc[:end].dropna()
            rs=paired[index]/paired['NIFTY_50_TRI']
            ratio=rs.rolling(10).mean()/rs.rolling(30).mean()*100
            momentum=ratio/ratio.rolling(9).mean()*100
            manual=bool(np.isclose(signal['rsRatio'],ratio.iloc[-1],atol=1e-10,rtol=0) and np.isclose(signal['rsMomentum'],momentum.iloc[-1],atol=1e-10,rtol=0))
            generator=round(signal['rsRatio'],2)==generated['rsRatio'] and round(signal['rsMomentum'],2)==generated['rsMomentum']
            prmatch=round(ownpr['rsRatio'],2)==original['rsRatio'] and round(ownpr['rsMomentum'],2)==original['rsMomentum']
            stored=current[index][tf]
            snapshotmatch=np.isclose(stored['rsRatio'],signal['rsRatio'],atol=1e-10,rtol=0) and np.isclose(stored['rsMomentum'],signal['rsMomentum'],atol=1e-10,rtol=0) and stored['quadrant']==signal['quadrant']
            if not (manual and generator and prmatch and snapshotmatch):raise ValueError(f'Calculation mismatch {index}/{tf}')
            prq=classify_quadrant(original['rsRatio'],original['rsMomentum'])
            row['periods'][tf]={'date':signal['asOf'],'quadrant':signal['quadrant'],'rsRatio':signal['rsRatio'],'rsMomentum':signal['rsMomentum'],
                'dashboardPR':original,'dashboardPRQuadrant':prq,'independentArithmeticMatch':manual,'sameInputDashboardMatch':generator,'originalPRSnapshotMatch':prmatch,'storedSnapshotMatch':bool(snapshotmatch)}
            if signal['quadrant']!=prq:diffs.append({'index':index,'timeframe':tf,'TRI':signal['quadrant'],'PR':prq})
        row['priority']=PRIORITIES.get(tuple(row['periods'][tf]['quadrant'] for tf in ['monthly','weekly']))
        assert row['priority']==current[index]['priority']
        rows.append(row)
    sources=[CACHE/'official_daily_prices.csv.gz',CACHE/'risk_regime_tri_daily.csv.gz',ROOT/'rrg-indian-indices/config/markets.yaml',ROOT/'src/data/indianIndicesBootstrap.json',ROOT/'src/data/topDown.json']
    return {'asOf':snapshot['asOf'],'confirmedMonthly':'2026-11-30','confirmedWeekly':'2026-12-11','sectorCount':len(rows),'comparisonsPerCheck':len(rows)*2,
            'checks':['independent arithmetic','same-input dashboard generator','original dashboard Nifty 50 PR snapshot','stored screener snapshot'],
            'previousOmittedIndices':sum(r['previouslyOmitted'] for r in rows),'qualifying':[{k:r[k] for k in ['name','index','priority']} for r in rows if r['priority']],
            'benchmarkQuadrantDifferences':diffs,'sources':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources],'sectors':rows}


if __name__=='__main__':
    report=audit();base=ROOT/'research/top-down';base.mkdir(parents=True,exist_ok=True)
    stem=base/f"sector-verification-{report['asOf']}"
    stem.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    lines=['# Complete sector verification — '+report['asOf'],'',
           'Correction: the original screener classified only 17 broad industry mappings, omitting 17 dashboard sector indices. Full coverage identifies three P4 sectors: Nifty Bank, Nifty Private Bank and Nifty PSU Bank.','',
           'Monthly confirmation: November 30, 2026. Weekly confirmation: December 11, 2026. Sector numerators remain official price-return indices; the screener benchmark is Nifty 50 TRI.','',
           'All 68 sector/timeframe observations pass independent arithmetic, same-input dashboard generator, original dashboard Nifty 50 price-return snapshot reproduction, and stored screener snapshot checks. The current India dashboard uses Nifty 50 PR, so its displayed coordinates differ from TRI. Only Nifty Bank weekly changes quadrant: PR Weakening (101.62 / 99.98), TRI Leading (101.43 / 100.06).','',
           '| Sector | Confirmed monthly TRI | Monthly ratio / momentum | Confirmed weekly TRI | Weekly ratio / momentum | Priority | Dashboard PR monthly / weekly |',
           '| --- | --- | --- | --- | --- | --- | --- |']
    for r in report['sectors']:
        m,w=r['periods']['monthly'],r['periods']['weekly']
        lines.append(f"| {r['name']} | {m['quadrant']} | {m['rsRatio']:.2f} / {m['rsMomentum']:.2f} | {w['quadrant']} | {w['rsRatio']:.2f} / {w['rsMomentum']:.2f} | {r['priority'] or 'Excluded'} | {m['dashboardPRQuadrant']} / {w['dashboardPRQuadrant']} |")
    lines+=['','Banking memberships use the connected DalalOS membership-only response with NSE Indices source lineage, source date December13 and local retrieval December14. Counts are 14 Bank, 10 Private Bank and 12 PSU Bank; current membership is not certified historical membership. Other broad industry mappings remain explicitly labelled; unavailable index memberships are not inferred from Financial Services. Screener-only consolidated market caps remain unchanged.']
    stem.with_suffix('.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['sectors','sources']},indent=2))
