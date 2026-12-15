#!/usr/bin/env python3
"""Reconcile preserved current screen pages against complete source membership.

Source metric-range paging was not sufficient: four constituents were omitted.
Complete membership and four explicit quotes/profile responses close that gap.
No manufactured values or inferred source classifications are used.
"""
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/dvmg/current'
TARGET=BASE/'nifty500'

def load(path):return json.loads(path.read_text())


def main():
    raw=TARGET/'raw'
    pages=[load(p) for p in sorted(raw.glob('universe-page-*.json'))]
    members=[r for p in ('members-verified-fields.json','members-tail.json') for r in load(raw/p)['data']['constituents']]
    expected=load(raw/'members-verified-fields.json')['data']['total_members']
    if len({m['isin'] for m in members})!=expected or load(raw/'members-tail.json')['data']['has_more']:raise ValueError('Membership response incomplete')
    snapshots={p['data']['snapshot']['id'] for p in pages}
    sessions={p['as_of'] for p in pages}
    if len(snapshots)!=1 or len(sessions)!=1:raise ValueError('Mixed source snapshots')
    screen={r['isin']:r for p in pages for r in p['data']['results']}
    additions=[]
    for item in load(raw/'missing-quotes.json')['data']:
        if item['status']!='success' or item['as_of'] not in sessions:raise ValueError('Bad supplement quote')
        quote=item['quote'];sym=quote['nse_symbol'];profile=load(raw/f'{sym}-profile.json')
        identity=profile['data']['identity']
        if identity['isin']!=quote['isin'] or identity['nse_symbol']!=sym:raise ValueError('Quote/profile identity mismatch')
        member=next(m for m in members if m['isin']==quote['isin'])
        result={**quote,'name':member['name'],'sector':member['sector'],'company_type':identity['company_type'],
                'valuation_warnings':quote.get('valuation_notes',[]),'source_supplement':f'{sym}-profile.json and missing-quotes.json'}
        screen[quote['isin']]=result;additions.append(sym)
    if set(screen)!=set(m['isin'] for m in members):raise ValueError('Missing/extra ISIN in current universe')
    source=pages[0]
    payload={**source,'data':{**source['data'],'results':sorted(screen.values(),key=lambda r:r['nse_symbol']),'match_count':expected,'truncated':False,'returned_rows':expected,'total_rows':expected,'next_cursor':None,'has_more':False},
             'assembly_note':'Current metric snapshot reconciled against complete independently paginated source membership; four skipped metric-range records supplemented explicitly.',
             'membership_as_of':load(raw/'members-verified-fields.json')['data']['membership_as_of'],'supplemented_symbols':additions}
    path=raw/'universe.json'
    if path.exists() and load(path)!=payload:raise ValueError('Existing frozen universe differs; preserve it and review a new batch')
    if not path.exists():path.write_text(json.dumps(payload,indent=2)+'\n')
    # Reuse successful original source bytes; never re-fetch or alter their clocks.
    copied=0
    for symbol in (r['nse_symbol'] for r in screen.values()):
        for original in (BASE/'screener').glob(f'{symbol}-*.json'):
            target=TARGET/'screener'/original.name;target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():shutil.copyfile(original,target);copied+=1
        for original in (BASE/'raw').glob(f'{symbol}-annual*.json'):
            target=raw/original.name
            if not target.exists():shutil.copyfile(original,target)
    print(json.dumps({'members':expected,'quote_records':len(screen),'supplemented':additions,'reused_financial_files':copied}))

if __name__=='__main__':main()
