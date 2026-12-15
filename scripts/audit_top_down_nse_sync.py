"""Verify actual Top-Down membership and confirmed rotation parity with India RRG."""
import json
from pathlib import Path
from nse_industry_rrg import build_nse_rrg, signature, load_inputs, columns
from top_down import build_payload, PRIORITIES
from rrg_math import classify_quadrant
from generate_rrg_data import format_sharpely_date
import pandas as pd

root=Path(__file__).resolve().parents[1]
top=build_payload()
files,asof=signature()
source,frame,prices,indices,total=load_inputs(files,asof)
assert {s['symbol'] for s in top['stocks']}=={s['Symbol'] for s in source['universe']}
checks=[];coverage={}
for level,key,membership in [('sector','sectors','sectorIds'),('industry','industries','industryIds'),('basic','subIndustries','subIndustryIds')]:
    name_col,code_col,prefix=columns(level)
    groups={g['id']:g for g in top[key]}
    source_code={'sector':'sectorCode','industry':'industryCode','basic':'basicIndustryCode'}[level]
    assert {g['classificationCode'] for g in groups.values()}=={r[source_code] for r in source['catalog']}
    for code,members in frame.groupby(code_col):
        identity=prefix+code
        actual={s['symbol'] for s in top['stocks'] if identity in s[membership]}
        assert actual==set(members['Symbol']),identity
    india=build_nse_rrg(level)
    for instrument in india['instruments']:
        group=groups[instrument['id']]
        assert group['fullIndexMembers']==instrument['constituentCount']
        for tf in ('weekly','monthly'):
            points=[p for p in instrument['series'][tf] if not p.get('isPartial')]
            if not points:
                assert group[tf]['quadrant'] is None
                continue
            point=points[-1];period=group[tf]
            assert point['date']==format_sharpely_date(pd.Timestamp(period['asOf']))
            assert point['rsRatio']==round(period['rsRatio'],2),(level,instrument['id'],tf)
            assert point['rsMomentum']==round(period['rsMomentum'],2)
            assert classify_quadrant(point['rsRatio'],point['rsMomentum'])==period['quadrant']
            checks.append(dict(level=level,id=instrument['id'],timeframe=tf,match=True))
    for group in groups.values():
        assert group['priority']==(None if any(group[tf].get('isStale') for tf in ('monthly','weekly')) else PRIORITIES.get((group['monthly']['quadrant'],group['weekly']['quadrant'])))
    coverage[level]=dict(groups=len(groups),weeklyReady=len(india['instruments']),priorities={p:sum(g['priority']==p for g in groups.values()) for p in ('P1','P2','P3','P4')})
report=dict(asOf=asof,stocks=total,mapped=len(frame),unclassified=total-len(frame),coverage=coverage,confirmedChecks=len(checks),fingerprint=top['fingerprint'],checks=checks)
out=root/'research/top-down/nse-shared-parity-2026-12-14.json'
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='checks'}))
