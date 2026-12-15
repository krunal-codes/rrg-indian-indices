"""Official NSE main-board and SME identities for India RRG only."""
from pathlib import Path
import csv
import json
import re
import hashlib

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT/'data/india-rrg/sources/2026-12-14'
UNIVERSE=ROOT/'data/india-rrg/universe-2026-12-14.json'


def build_universe():
    stocks={}
    for filename,segment in [('EQUITY_L.csv','Main board'),('SME_EQUITY_L.csv','SME')]:
        for raw in csv.DictReader((SOURCES/filename).open()):
            row={key.strip().replace('_',' '):value.strip() for key,value in raw.items() if key}
            symbol=row['SYMBOL']
            record={'Symbol':symbol,'Company Name':row['NAME OF COMPANY'],'ISIN Code':row['ISIN NUMBER'],
                    'series':row['SERIES'],'segment':segment}
            if symbol in stocks:
                if stocks[symbol]['ISIN Code']!=record['ISIN Code']:raise ValueError('Conflicting NSE identity '+symbol)
                continue  # Main-board membership takes precedence after migration.
            stocks[symbol]=record
    trusts=SOURCES/'NSE_TRUSTS.csv'
    if trusts.exists():
        for row in csv.DictReader(trusts.open(encoding='utf-8-sig')):
            if row.get('SERIES') not in ('RR','IV','RT','ID'):continue
            symbol=row['SYMBOL'].strip()
            path=SOURCES/'quotes'/f'{symbol}.json'
            observed=json.loads(path.read_text()) if path.exists() else {}
            verified=observed.get('symbol')==symbol and bool(observed.get('isin'))
            stocks[symbol]={'Symbol':symbol,'Company Name':observed.get('name',symbol),'ISIN Code':observed.get('isin','') if verified else '',
                            'series':row['SERIES'],'segment':'REIT' if row['SERIES'] in ('RR','RT') else 'InvIT'}
    # Static trust lists also contain thinly traded securities absent from market watch.
    for filename,segment in [('INVITS_L.csv','InvIT'),('REITS_L.csv','REIT')]:
        path=SOURCES/filename
        if not path.exists():continue
        for raw in csv.DictReader(path.open(encoding='utf-8-sig')):
            row={k.strip().replace('_',' '):(v or '').strip() for k,v in raw.items() if k}
            if not re.fullmatch(r'IN[A-Z0-9]{10}',row.get('ISIN NUMBER','')):continue
            symbol=row['SYMBOL'];isin=row['ISIN NUMBER']
            existing=stocks.get(symbol)
            if existing and existing['ISIN Code'] and existing['ISIN Code']!=isin:
                raise ValueError('Conflicting NSE trust identity '+symbol)
            stocks[symbol]={'Symbol':symbol,'Company Name':row['NAME OF COMPANY'],'ISIN Code':isin,
                            'series':row['SERIES'],'segment':segment}
    renames=SOURCES/'identity-renames.json'
    for rename in json.loads(renames.read_text()) if renames.exists() else []:
        if rename['effectiveOn']>'2026-12-14':continue
        evidence=ROOT/rename['evidencePath']
        if hashlib.sha256(evidence.read_bytes()).hexdigest()!=rename['sha256']:
            raise ValueError('NSE rename evidence changed')
        old,new=rename['oldSymbol'],rename['newSymbol']
        if old not in stocks:continue
        if stocks[old]['ISIN Code']!=rename['isin'] or (new in stocks and stocks[new]['ISIN Code']!=rename['isin']):
            raise ValueError('Conflicting NSE rename identity '+old)
        record=stocks.pop(old)
        record.update(Symbol=new,**{'Company Name':rename['newName']},aliases=[old])
        stocks[new]=record
    isins=[row['ISIN Code'] for row in stocks.values() if row['ISIN Code']]
    if len(isins)!=len(set(isins)):raise ValueError('Duplicate NSE ISIN identity')
    result={'observedOn':'2026-12-14','sourceUrl':'https://www.nseindia.in/static/market-data/securities-available-for-trading',
            'stocks':sorted(stocks.values(),key=lambda row:row['Symbol'])}
    UNIVERSE.parent.mkdir(parents=True,exist_ok=True)
    temporary=UNIVERSE.with_suffix('.tmp');temporary.write_text(json.dumps(result,indent=2)+'\n');temporary.replace(UNIVERSE)
    return result


if __name__=='__main__':
    result=build_universe()
    print('NSE universe:',len(result['stocks']))
