#!/usr/bin/env python3
"""Build the downside-first app using only Screener MCP and yfinance inputs.

The saved local constituent CSV supplies identity/classification metadata only.
No prior provider quote, issuer PDF, regulatory overlay or historical evidence
store is read as an analytical input.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from statistics import median

import build_dvmg_current as normalizer
from dvmg_current_engine import calculate, number, ratio, growth
from dvmg_risk_filter import apply_risk_filter

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/dvmg/current/screener-yfinance'
CONFIG=ROOT/'config/dvmg/source-only.json'


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ownership_context(response, symbol):
    data=response.get('data') or {}
    notes=(data.get('screener_analysis') or {}).get('cons') or []
    pledge,change=None,None
    matched=[]
    if response.get('status') in ('ok','partial') and data.get('symbol')==symbol:
        for note in notes:
            p=re.fullmatch(r'Promoters have pledged ([0-9]+(?:\.[0-9]+)?)% of their holding\.',note)
            q=re.fullmatch(r'Promoter holding has decreased over last quarter: (-[0-9]+(?:\.[0-9]+)?)%',note)
            if p and 0<=float(p[1])<=100:pledge=float(p[1]);matched.append(note)
            if q:change=float(q[1]);matched.append(note)
    return {'source':'Screener.in MCP current analysis','source_url':f'https://www.screener.in/company/{symbol}/',
            'observed_at':response.get('_retrieved_at'),'underlying_filing_period':None,
            'flagged_pledge_pct':pledge,'flagged_promoter_change_pp':change,'source_notes':matched,
            'interpretation':'Only explicit Screener analysis flags are parsed. Missing flags are unknown, not zero. Underlying filing period is not returned by this overview; promoter changes can have explanations other than selling.'}


def assemble_universe():
    members=list(csv.DictReader((BASE/'universe-metadata.csv').open()))
    quotes=[]
    for member in members:
        symbol=member['Symbol']; response=load(BASE/'overviews'/f'{symbol}.json')
        data=response.get('data') or {}
        if data and (data.get('symbol')!=symbol or data.get('nse_code')!=symbol):
            raise ValueError('Overview exact identity mismatch: '+symbol)
        if response.get('status') not in ('ok','partial'):data={}
        ratios=data.get('key_ratios') or {}; price=data.get('current_price');book=ratios.get('Book Value')
        industry=member.get('SubIndustry','').lower();name=member['Company Name'].lower()
        kind='bank' if 'bank' in industry or ('bank' in name and 'finance' not in industry) else 'general'
        pl=load(BASE/'screener'/f'{symbol}-profit_loss.json').get('data') or {}
        if any(r['label']=='Financing Profit' for r in pl.get('rows',[])) and kind!='bank':kind='nbfc'
        if 'insurance' in industry or 'insurance' in name:kind='insurer'
        about=(data.get('about') or '').lower()
        if re.search(r'\bholding compan(?:y|ies)\b',about):kind='holding'
        sectors=' '.join(data.get('sectors') or []).lower()
        if 'reit' in industry or 'reit' in name or 'real estate investment trusts' in sectors:kind='reit'
        if 'invit' in industry or 'invit' in name or 'infrastructure investment trusts' in sectors:kind='invit'
        warnings=[]
        if response.get('status') not in ('ok','partial'):warnings.append('Screener overview unavailable; quote inputs withheld')
        cap=ratios.get('Market Cap') if response.get('status') in ('ok','partial') else None
        quotes.append({'nse_symbol':symbol,'name':data.get('name') or member['Company Name'],
            'isin':member['ISIN Code'],'company_type':kind,'sector':member.get('YahooSector',''),
            'market_cap':cap*10_000_000 if number(cap) else None,'pe':ratios.get('Stock P/E'),
            'pb':ratio(price,book),'as_of':(data.get('price_freshness') or {}).get('price_as_of'),
            'quote_statement_basis':data.get('financial_type'),
            'valuation_warnings':warnings})
    result={'status':'success','source':'Local assembly of exact-symbol Screener MCP overviews; metadata from saved local universe',
            'as_of':max((q['as_of'] for q in quotes if q['as_of']),default=None),
            'data':{'truncated':False,'match_count':len(quotes),'results':quotes}}
    path=BASE/'raw/universe.json';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+'\n')
    return result


def enrich(rows, config):
    prices=load(BASE/'prices.json');benchmark=prices.get('benchmark',[])
    for row in rows:
        symbol=row['symbol']; fields=row['features']
        row['ownership_context']=ownership_context(load(BASE/'overviews'/f'{symbol}.json'),symbol)
        pl,_,plraw=normalizer.statement(symbol,'profit_loss')
        bs,_,bsraw=normalizer.statement(symbol,'balance_sheet')
        cash,_,cfraw=normalizer.statement(symbol,'cash_flow')
        ratios,_,ratraw=normalizer.statement(symbol,'ratios')
        basis=(plraw.get('data') or {}).get('financial_type')
        if (bsraw.get('data') or {}).get('financial_type')!=basis:bs={}
        if (cfraw.get('data') or {}).get('financial_type')!=basis:cash={}
        if (ratraw.get('data') or {}).get('financial_type')!=basis:ratios={}
        sales=pl.get('Sales',pl.get('Revenue',{})); dates=sorted(sales);annual=dates[-1] if dates else None
        duration=12 if len(dates)>=2 and normalizer.contiguous(dates[-2:]) else None
        row['annual_months']=duration
        if duration is None:
            row['warnings'].append('Adjacent annual endpoints do not establish a completed12-month reporting window; eligibility requires duration review')
        url=f'https://www.screener.in/company/{symbol}/'+('consolidated/' if basis=='consolidated' else '')
        def add(key,value,*,period=annual,source='Screener.in MCP',reason=None,unit='fraction'):
            fields[key]={'value':value if number(value) else None,'status':'available' if number(value) else 'missing',
                'period_end':period,'freshness_kind':'market' if source=='yfinance' else 'annual',
                'source':source,'source_url':url if source!='yfinance' else f'https://finance.yahoo.com/quote/{symbol}.NS/history/',
                'reporting_basis':basis if source!='yfinance' else 'Yahoo adjusted close',
                'reason':reason or (None if number(value) else 'Required permitted-source observations unavailable'), 'input_unit':unit}
        last3=dates[-3:];valid3=len(last3)==3 and normalizer.contiguous(last3)
        last5=dates[-5:];valid5=len(last5)==5 and normalizer.contiguous(last5)
        if row['model']=='non_financial':
            roce=[ratios.get('ROCE %',{}).get(d) for d in last5]
            add('roce_5y',sum(roce)/500 if valid5 and all(number(v) for v in roce) else None)
            for key,label in [('inventory_days','Inventory Days'),('cash_conversion_cycle','Cash Conversion Cycle')]:
                add(key,ratios.get(label,{}).get(annual),unit='days')
            for key,label in [('sales_cagr_5y','Sales'),('eps_cagr_5y','EPS in Rs')]:
                ds=dates[-6:];series=pl.get(label,{})
                val=growth(series[ds[-1]],series[ds[0]],5,scale=max(abs(series[d]) for d in ds),small_base_fraction=config['small_base_fraction']) if len(ds)==6 and normalizer.contiguous(ds) and all(number(series.get(d)) for d in ds) else None
                add(key,val,reason='Six contiguous annual endpoints, positive non-low starting base and matching source basis required' if val is None else 'Current provider-reported history; corporate-action and perimeter comparability not independently certified')
            eps=pl.get('EPS in Rs',{})
            add('eps_consistency',sum(eps[b]>eps[a] for a,b in zip(last3,last3[1:]))/2 if valid3 and all(number(eps.get(d)) for d in last3) else None)
            previous=dates[-2] if len(dates)>=2 and normalizer.contiguous(dates[-2:]) else None
            add('eps_yoy',growth(eps.get(annual),eps.get(previous)) if previous else None)
            add('fcf_yield',ratio(cash.get('Free Cash Flow',{}).get(annual),row['market_cap_cr']),reason='Explicit Screener FCF row divided by dated market capitalization; not net investing cash flow')
            add('cfo_yield',ratio(cash.get('Cash from Operating Activity',{}).get(annual),row['market_cap_cr']),reason='Reported operating cash flow yield; not free cash flow or distributable cash')
            def coverage(end):
                op=pl.get('Operating Profit',{}).get(end);dep=pl.get('Depreciation',{}).get(end)
                return ratio(op-dep,pl.get('Interest',{}).get(end)) if number(op) and number(dep) else None
            current_cover,prior_cover=coverage(annual),coverage(previous)
            add('interest_coverage_improvement',current_cover-prior_cover if previous and number(current_cover) and number(prior_cover) else None,unit='multiple')
            current_debt=normalizer.validated_leverage(bs,annual)['value']
            prior_debt=normalizer.validated_leverage(bs,previous)['value'] if previous else None
            add('leverage_improvement',prior_debt-current_debt if number(prior_debt) and number(current_debt) else None,unit='multiple')
            current_roce=ratios.get('ROCE %',{}).get(annual);prior_roce=ratios.get('ROCE %',{}).get(previous)
            add('roce_improvement',(current_roce-prior_roce)/100 if previous and number(current_roce) and number(prior_roce) else None)
            for key,old,new in [('interest_coverage_improvement',prior_cover,current_cover),('leverage_improvement',prior_debt,current_debt),('roce_improvement',ratio(prior_roce,100),ratio(current_roce,100))]:
                fields[key].update(previous_value=old,current_value=new,previous_period_end=previous)
            book_dates=sorted(set(bs.get('Equity Capital',{})) & set(bs.get('Reserves',{})))
            latest_book=book_dates[-1] if book_dates else None
            cap=bs.get('Equity Capital',{}).get(latest_book);reserves=bs.get('Reserves',{}).get(latest_book)
            equity=cap+reserves if number(cap) and number(reserves) else None
            add('risk_equity_cr',equity,period=latest_book,unit='INR crore')
            for key,label in [('risk_cfo_sum_3y','Cash from Operating Activity'),('risk_pat_sum_3y','Net Profit')]:
                series=cash.get(label,{}) if key=='risk_cfo_sum_3y' else pl.get(label,{})
                add(key,sum(series[d] for d in last3) if valid3 and all(number(series.get(d)) for d in last3) else None,unit='INR crore')
            pat=pl.get('Net Profit',{})
            add('risk_loss_years_3y',sum(pat[d]<0 for d in last3) if valid3 and all(number(pat.get(d)) for d in last3) else None,unit='years')
            op=pl.get('Operating Profit',{}).get(annual);dep=pl.get('Depreciation',{}).get(annual)
            add('risk_ebit_cr',op-dep if number(op) and number(dep) else None,unit='INR crore')
            add('risk_other_income_cr',pl.get('Other Income',{}).get(annual),unit='INR crore')
        elif row['model'] in ('bank','nbfc'):
            # Explicit lending P&L identity binds the total-income arithmetic.
            vals=[pl.get(k,{}).get(annual) for k in ('Revenue','Interest','Expenses','Financing Profit','Other Income','Depreciation','Profit before tax')]
            if all(number(v) for v in vals):
                rev,interest,expenses,financing,other,dep,pbt=vals
                if abs(rev-interest-expenses-financing)<=3 and abs(financing+other-dep-pbt)<=3:
                    row.update(annual_revenue_cr=rev+other,annual_revenue_cr_as_of=annual,annual_months=duration,
                        annual_definition='Screener lending Revenue + Other Income; P&L financing-profit and pre-tax-profit identities checked within reported rounding',annual_income_source_url=url,annual_income_basis=basis)
            row['warnings'].append('Bank/NBFC Durability and Growth are not published: complete risk and comparable NII inputs are unavailable from the permitted source profile. PB valuation is a limited relative measure, not full financial risk clearance.')
        elif number(pl.get('Sales',{}).get(annual)):
            row.update(annual_revenue_cr=pl['Sales'][annual],annual_revenue_cr_as_of=annual,annual_months=duration,
                       annual_definition='Reported Screener financial-business Sales line; source-specific revenue definition retained',annual_income_source_url=url,annual_income_basis=basis)
        if row['model'] in ('bank','nbfc'):
            quarterly=load(BASE/'screener'/f'{symbol}-quarterly.json').get('data') or {}
            if quarterly.get('financial_type')==basis:
                qdates=[normalizer.period(d) for d in quarterly.get('quarters',[])]
                for key,label in [('reported_gnpa','Gross NPA %'),('reported_nnpa','Net NPA %')]:
                    source_row=next((r for r in quarterly.get('rows',[]) if r['label']==label),None)
                    pairs=[(d,v) for d,v in zip(qdates,source_row.get('values',[])) if d and number(v)] if source_row else []
                    if pairs:
                        end,value=max(pairs)
                        add(key,value/100,period=end,reason='Explicit source NPA percentage; not Stage3 or financing margin')
                        fields[key]['freshness_kind']='quarterly'
        for key,label,current in [('historical_pe_5y','P/E (year-end)','pe'),('historical_pb_5y','P/B (year-end)','pb')]:
            vals=[ratios.get(label,{}).get(d) for d in last5]
            med=median(vals) if valid5 and all(number(v) and v>0 for v in vals) else None
            cell=fields.get(current,{})
            add(key,ratio(cell.get('value'),med) if cell.get('status')=='available' else None,period=row['market_cap_cr_as_of'],unit='multiple')
            fields[key].update(freshness_kind='market',historical_median=med,historical_periods=last5,historical_basis='Five fiscal-year-end observations; not a daily historical median',historical_observations=sum(number(v) and v>0 for v in vals))
        for key in ('pe','pb'):
            if key in fields:fields[key]['source_formula']='Screener overview Stock P/E' if key=='pe' else 'Screener overview current_price / positive Book Value'
        # Match exact Yahoo sessions; never forward-fill a missing stock day.
        stock=prices.get('stocks',{}).get(symbol,[]);by_date={p['date']:p for p in stock}
        cutoff=benchmark[-1]['date'] if benchmark else None
        if cutoff in by_date:
            observations=[p for p in stock if p['date']<=cutoff]
            period=cutoff
            start=benchmark[-64]['date'] if len(benchmark)>=64 else None
            initial=by_date.get(start,{}).get('close')
            ret=ratio(by_date[cutoff]['close'],initial)
            add('return_3m',ret-1 if ret is not None else None,period=period,source='yfinance')
            tail=observations[-80:]
            valid=len(tail)==80 and all(number(p.get('volume')) and p['volume']>=0 and p.get('split')==0 for p in tail)
            volume=ratio(sum(p['volume'] for p in tail[-20:])/20,sum(p['volume'] for p in tail[:-20])/60) if valid else None
            add('relative_volume',volume,period=period,source='yfinance',unit='multiple',reason='Split-free latest20/prior60 average raw volume; unknown metadata or events withhold this feature')
            peak=0;worst=0
            for p in observations[-252:]:
                peak=max(peak,p['close']);worst=min(worst,p['close']/peak-1)
            add('risk_drawdown',worst if len(observations)>=252 else None,period=period,source='yfinance')
        # Only admitted score features and clearly labelled supporting diagnostics.
        row['features']={k:v for k,v in fields.items() if k in config['features'] or k.startswith(('signal_','reported_','risk_')) or k in ('return_12m','sales_yoy','eps_yoy')}
    return rows


def manifest():
    files=[CONFIG,BASE/'universe-metadata.csv',BASE/'raw/universe.json',BASE/'prices.json',
           *(BASE/'screener').glob('*.json'),*(BASE/'overviews').glob('*.json'),*(BASE/'price-batches').glob('*.json')]
    return [{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(files) if p.exists()]


def main():
    global BASE,CONFIG
    parser=argparse.ArgumentParser();parser.add_argument('--as-of',required=True);parser.add_argument('--allow-incomplete',action='store_true');parser.add_argument('--directory',type=Path,default=BASE);parser.add_argument('--config',type=Path,default=CONFIG);args=parser.parse_args()
    BASE=args.directory.resolve();CONFIG=args.config.resolve()
    if not BASE.is_relative_to(ROOT/'data/dvmg/current') or not CONFIG.is_relative_to(ROOT/'config/dvmg'):raise ValueError('Source or configuration outside allowed roots')
    status=load(BASE/'overview-acquisition.json')
    if status.get('running'):raise RuntimeError('Source acquisition is running; no snapshot build')
    if status.get('status')!='completed' and not args.allow_incomplete:raise RuntimeError('Complete acquisition required before release')
    config=load(CONFIG)
    if config.get('allowed_sources')!=['Screener.in MCP','yfinance']:raise ValueError('Allowed-source policy changed')
    source=assemble_universe();before=manifest()
    normalizer.BASE=BASE;normalizer.RAW=BASE/'screener';normalizer.CONFIG=CONFIG
    normalizer.CLASSIFICATION_CSV=BASE/'universe-metadata.csv'
    rows,_=normalizer.normalized_rows(args.as_of)
    rows=enrich(rows,config)
    payload=calculate(rows,as_of=args.as_of,universe=f'Saved Indian equity research universe ({len(rows)} identities; not certified current index membership)',config=config)
    apply_risk_filter(payload,config['downside_policy'])
    payload.update(methodology_config=config,source_as_of=source['as_of'],generated_at=datetime.now(timezone.utc).isoformat(),source_policy={'allowed':['Screener.in MCP','yfinance'],'universe_metadata':'Saved local identity/classification list; membership not newly certified','acquisition_complete':status.get('status')=='completed'},input_manifest=before)
    payload['limitations'] += ['Risk checks reduce avoidable exposure; retained is not a guarantee of safety or future returns.', 'Some financial-company risk and growth inputs cannot be supported by the permitted data; those scores remain unavailable.', 'Three/five-year historical PE and PB use fiscal-year-end observations, not full daily valuation histories.', 'Yahoo observed-session windows are not an independently certified exchange calendar; missing observations are never filled.']
    if manifest()!=before:raise RuntimeError('Source changed during build; no snapshot written')
    target=BASE/'snapshot.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n');tmp.replace(target)
    Path('research/dvmg/reports/source-only-coverage.json').write_text(json.dumps({k:payload[k] for k in ('model_version','as_of','counts','selection_counts','source_policy')},indent=2)+'\n')
    print(json.dumps({'counts':payload['counts'],'selection':payload['selection_counts']},indent=2))


if __name__=='__main__':main()
