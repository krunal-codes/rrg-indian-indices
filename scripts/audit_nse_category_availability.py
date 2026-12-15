"""Read-only audit of every saved NSE category and its observed RRG availability."""
import csv
import json
from collections import Counter
from pathlib import Path
import pandas as pd
from nse_industry_rrg import signature, load_inputs, columns, build_nse_rrg
from basket_history import build_group_baskets, aligned_basket_periods

ROOT=Path(__file__).resolve().parents[1]

def main():
    files,asof=signature()
    source,meta,prices,indices,total=load_inputs(files,asof)
    rows=[]
    for level in ('sector','industry','basic'):
        groupcol,codecol,_=columns(level)
        baskets=build_group_baskets(prices,meta,group_col=groupcol)
        signals={i['classificationCode']:i for i in build_nse_rrg(level)['instruments']}
        codekey={'sector':'sectorCode','industry':'industryCode','basic':'basicIndustryCode'}[level]
        namekey={'sector':'sector','industry':'industry','basic':'basicIndustry'}[level]
        catalog={x[codekey]:x[namekey] for x in source['catalog']}
        assert len(catalog)=={'sector':22,'industry':59,'basic':197}[level]
        for code,name in sorted(catalog.items()):
            members=meta[meta[codecol]==code]
            basket=baskets.get(name,{})
            signal=signals.get(code,{})
            ready={tf:bool([p for p in signal.get('series',{}).get(tf,[]) if not p.get('isPartial')]) for tf in ('weekly','monthly')}
            counts={}
            history=basket.get('series',pd.Series(dtype=float))
            for tf,freq in [('weekly','W-FRI'),('monthly','ME')]:
                if history.empty:
                    counts[tf]=0
                else:
                    paired,_=aligned_basket_periods(history,indices['NIFTY_50_TRI'],freq)
                    counts[tf]=int(paired.loc[paired.index<pd.Timestamp(asof)].notna().sum())
            reason=('Available' if ready['monthly'] else 'No mapped current members' if members.empty else
                    'Single member; diversified basket requires two' if len(members)<2 else
                    'No valid observed basket returns' if history.empty else
                    'Insufficient contiguous observed history (39 completed months required)')
            rows.append(dict(level=level,code=code,name=name,members=len(members),weeklyReady=ready['weekly'],monthlyReady=ready['monthly'],
                completedWeeks=counts['weekly'],completedMonths=counts['monthly'],historyStart=basket.get('historyStart'),
                observedThrough=basket.get('asOf'),latestSession=basket.get('latestSession'),reason=reason,latestCoverageNote=basket.get('reason')))
    summary={level:dict(catalog=sum(r['level']==level for r in rows),monthlyReady=sum(r['monthlyReady'] for r in rows if r['level']==level),
             weeklyReady=sum(r['weeklyReady'] for r in rows if r['level']==level),monthlyMissingReasons=dict(Counter(r['reason'] for r in rows if r['level']==level and not r['monthlyReady']))) for level in ('sector','industry','basic')}
    base=ROOT/'research/india-rrg'/f'missing-categories-{asof}'
    base.mkdir(parents=True,exist_ok=True)
    with (base/'all-categories.csv').open('w') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (base/'audit.json').write_text(json.dumps(dict(asOf=asof,stocks=total,summary=summary,groups=rows),indent=2)+'\n')
    print(json.dumps(summary))
    print(json.dumps([r for r in rows if r['level']=='sector' and not r['monthlyReady']]))

if __name__=='__main__':main()
