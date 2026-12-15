#!/usr/bin/env python3
"""Build local current DVMG snapshot from preserved Screener MCP inputs and prices.

This reads source files only. It never scrapes, mutates the evidence store, runs a
backtest, or imports third-party factor scores. Numeric money is INR crore except
explicitly labelled per-share prices. Use --as-of YYYY-MM-DD for reproducibility.
"""
from __future__ import annotations
import argparse
import calendar
import fcntl
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
from statistics import median, stdev
from dvmg_current_engine import ROOT, CONFIG, calculate, number, ratio, growth, dated

from dvmg_lender_inputs import lender_inputs
from dvmg_regulatory_inputs import regulatory_inputs
from dvmg_lender_comparability import apply_comparability

BASE = ROOT / 'data/dvmg/current'
RAW = BASE / 'screener'
CLASSIFICATION_CSV = ROOT/'data/nifty500_constituents.csv'


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def period(label):
    try:
        d = datetime.strptime(label, '%b %Y')
        return f'{d.year}-{d.month:02d}-{calendar.monthrange(d.year,d.month)[1]}'
    except (ValueError, TypeError):
        return None


def statement(symbol, kind):
    default=load(RAW/f'{symbol}-profit_loss.json');alternate=load(RAW/f'{symbol}-profit_loss-standalone.json')
    def latest(obj):return max((period(y) for y in (obj.get('data') or {}).get('years',[]) if period(y)),default='')
    suffix='-standalone' if alternate.get('status') in ('ok','partial') and latest(alternate)>latest(default) else ''
    obj = load(RAW / f'{symbol}-{kind}{suffix}.json')
    data = obj.get('data') or {}
    if obj.get('status') not in ('ok','partial') or data.get('symbol') != symbol or data.get('financial_type') not in ('consolidated','standalone'):
        return {}, {}, obj
    if data.get('units') != '₹ Cr unless the label says % or days':
        return {}, {}, obj
    years = data.get('years', [])
    values = {row['label']:{period(label):v for label,v in zip(years,row['values']) if period(label)} for row in data.get('rows',[]) if len(row.get('values',[])) == len(years)}
    # Preserve the source response, but do not rank explicitly suspect cells.
    for row in data.get('rows',[]):
        if row.get('data_quality_flag'):
            for flag in row.get('flags',[]):
                d=period(flag.get('period'))
                if d in values.get(row['label'],{}):values[row['label']][d]=None
    return values, data.get('row_sources',{}), obj


def contiguous(dates):
    return all(datetime.fromisoformat(b).year-datetime.fromisoformat(a).year==1 and a[5:]==b[5:] for a,b in zip(dates,dates[1:]))


def validated_leverage(balance, reporting_date):
    """Require explicit source components; genuine zero debt/reserves is allowed."""
    capital=balance.get('Equity Capital',{}).get(reporting_date)
    reserves=balance.get('Reserves',{}).get(reporting_date)
    borrowings=balance.get('Borrowings',{}).get(reporting_date)
    if not all(number(v) for v in (capital,reserves,borrowings)):
        return {'value':None,'status':'missing','reason':'Explicit capital, reserves and borrowings required; no missing-to-zero inference','equity':None}
    equity=capital+reserves
    if equity<=0 or borrowings<0:
        return {'value':None,'status':'invalid_ratio','reason':'Nonpositive source equity or negative borrowings; industrial debt/equity unavailable','equity':equity}
    return {'value':borrowings/equity,'status':'available','reason':None,'equity':equity}


def choose_model(quote, industry):
    # Business-model classifications are research annotations, never sector exclusions.
    industry=(quote.get('business_industry') or industry).lower()
    if 'holding company' in industry or 'investment company' in industry:return 'other_financial'
    if quote['company_type']=='bank':return 'bank'
    if 'life insurance' in industry or 'life insurance' in quote.get('name','').lower(): return 'life_insurer'
    if 'general insurance' in industry or 'general insurance' in quote.get('name','').lower(): return 'general_insurer'
    if 'insurance' in industry or quote['company_type']=='insurer': return 'other_financial'
    if 'asset management' in industry: return 'amc'
    if 'exchange' in industry or quote['nse_symbol']=='BSE': return 'exchange'
    if 'broker' in industry or 'broking' in industry: return 'broker'
    if quote['company_type']=='nbfc':return 'nbfc'
    if quote.get('sector')=='Financial Services': return 'other_financial'
    return 'non_financial' if quote['company_type']=='general' else 'unclassified'


def normalized_rows(as_of):
    settings=load(CONFIG)
    allowed_only=settings.get('allowed_sources')==['Screener.in MCP','yfinance']
    source = load(BASE / 'raw/universe.json')
    if source.get('status') != 'success' or source['data'].get('truncated') or len(source['data']['results']) != source['data']['match_count']:
        raise ValueError('A complete, untruncated named universe is required')
    classification={r['Symbol']:r for r in csv.DictReader(CLASSIFICATION_CSV.open())}
    prices = load(BASE / 'prices.json')
    tri=load(BASE/'benchmark-tri.json') if not allowed_only else {}
    latest_stock=max((v[-1]['date'] for v in prices.get('stocks',{}).values() if v),default=None)
    comparable=[r for r in tri.get('records',[]) if number(r.get('close')) and r['close']>0 and latest_stock and r['date']<=latest_stock] if tri.get('basis')=='total_return' else []
    if allowed_only:
        comparable=[r for r in prices.get('benchmark',[]) if number(r.get('close')) and r['close']>0 and latest_stock and r['date']<=latest_stock]
    prices={**prices,'benchmark':sorted(comparable,key=lambda r:r['date'])}
    stage_payload={} if allowed_only else load(ROOT/'src/data/stage2Stocks.json');stage_rows={r['symbol']:r for r in stage_payload.get('stocks',[])}
    ath_payload={} if allowed_only else load(ROOT/'src/data/athBreakouts.json');ath_rows={r['symbol']:r for r in ath_payload.get('stocks',[])}
    result=[]
    for quote in source['data']['results']:
        symbol=quote['nse_symbol']
        meta=classification.get(symbol,{})
        industry=meta.get('SubIndustry') or ''
        profile={} if allowed_only else load(BASE/'raw'/f'{symbol}-profile.json').get('data') or {}
        business_industry=(profile.get('identity') or {}).get('industry')
        lender_source={} if allowed_only else load(BASE/'lenders'/f'{symbol}-annual.json')
        lender_identity=lender_source.get('data') or {}
        lender_industry=lender_identity.get('industry') if lender_identity.get('isin')==quote['isin'] and lender_identity.get('nse_symbol')==symbol else None
        business_industry=business_industry or lender_industry
        model=choose_model({**quote,'business_industry':business_industry}, industry)
        if allowed_only and quote.get('company_type')=='holding':model='other_financial'
        pl, _, plraw=statement(symbol,'profit_loss')
        balance,_,bsraw=statement(symbol,'balance_sheet')
        cf, _, cfraw=statement(symbol,'cash_flow')
        ratios, ratio_sources, ratioraw=statement(symbol,'ratios')
        reporting_basis=(plraw.get('data') or {}).get('financial_type')
        basis_warnings=[]
        if (bsraw.get('data') or {}).get('financial_type')!=reporting_basis:balance={};basis_warnings.append('Balance/P&L scopes differ or raw balance unavailable; leverage requires review')
        if (cfraw.get('data') or {}).get('financial_type')!=reporting_basis:cf={};basis_warnings.append('Cash-flow/P&L reporting scopes differ; derived combinations withheld')
        if (ratioraw.get('data') or {}).get('financial_type')!=reporting_basis:ratios={};basis_warnings.append('Ratio/P&L reporting scopes differ; derived combinations withheld')
        sales_label='Revenue' if quote['company_type'] in ('bank','nbfc') else 'Sales'
        sales=pl.get(sales_label,{})
        # No guess between industrial revenue, interest earned, premium or total income.
        annual_dates=sorted(sales)
        annual=annual_dates[-1] if annual_dates else None
        pat=pl.get('Net Profit',{})
        eps=pl.get('EPS in Rs',{})
        fields={}
        source_url=f'https://www.screener.in/company/{symbol}/consolidated/'
        row={'symbol':symbol,'name':quote['name'],'isin':quote['isin'],'exchange':'NSE','security_type':'company' if quote['company_type'] not in ('reit','invit','etf','fund') else quote['company_type'],
             'model':model,'classification_source':'Provider current company_type and explicit profile/identity industry, then local NSE subindustry; source-specific research annotation',
             'business_industry':business_industry,
             'industry':industry,'sector':quote.get('sector','Unrecorded'),
             'market_cap_cr':ratio(quote.get('market_cap'),10_000_000),'market_cap_cr_as_of':quote.get('as_of',source['as_of']),
             'annual_revenue_cr':sales.get(annual),'annual_revenue_cr_as_of':annual,'annual_months':12 if annual else None,
             'annual_definition':sales_label+'; source-reported annual '+('financial-business income; definition review pending' if model!='non_financial' else 'sales'),
             'statement_basis':(reporting_basis or 'unavailable')+' as labelled by Screener MCP after consolidated request; independent scope audit pending',
             'features':fields,'warnings':list(quote.get('valuation_warnings',[]))+list(plraw.get('warnings',[]))+list(cfraw.get('warnings',[]))+list(ratioraw.get('warnings',[]))+basis_warnings+['Source retrieval timestamps do not establish original filing dates.', 'Secondary-source annual figures may be restated; current-vintage use only.']}
        def add(key,value,*,date_=annual,reason=None,source_='Screener.in via local MCP',unit='fraction',status=None):
            fields[key]={'value':value if number(value) else None,'status':status or ('available' if number(value) else 'missing'),
                'source':source_,'source_url':source_url if source_!='Yahoo Finance adjusted daily cache' else f'https://finance.yahoo.com/quote/{symbol}.NS/history/',
                'period_end':date_,'announcement_date':None,'reporting_basis':reporting_basis if source_!='Yahoo Finance adjusted daily cache' else 'adjusted close',
                'reason':reason if reason else None if number(value) else 'Source input or valid denominator unavailable','input_unit':unit,
                'freshness_kind':'market' if source_ in ('Yahoo Finance adjusted daily cache','DalalOS dated closing ratio snapshot','Screener.in MCP dated overview') else 'quarterly' if key in ('quarter_sales_yoy','quarter_eps_yoy','sales_acceleration','eps_acceleration') else 'annual'}
        # Source PE/PB are dated quote ratios, never third-party factor scores.
        for key in ('pe','pb'):
            value=quote.get(key)
            add(key,value,date_=quote.get('as_of',source['as_of']),source_='Screener.in MCP dated overview' if allowed_only else 'DalalOS dated closing ratio snapshot',unit='multiple',status='available' if number(value) and value>0 else 'invalid_ratio' if number(value) else 'missing',reason='Nonpositive valuation multiple is not cheap' if number(value) and value<=0 else None)
            if not allowed_only:fields[key]['source_url']='https://dalalos.in/'
            elif quote.get('quote_statement_basis')!=reporting_basis:
                fields[key].update(value=None,status='scope_mismatch',reason='Screener overview and financial statement reporting scopes differ; valuation combinations withheld')
        # Non-financial, source-specific metrics. Borrowings include source lease treatment.
        for key,label,scale in [('roce','ROCE %',100),('receivable_days','Debtor Days',1),('debt_equity','Debt to equity',1)]:
            add(key,ratio(ratios.get(label,{}).get(annual),scale))
            fields[key]['definition_source']=ratio_sources.get(label)
            source_row=next((r for r in (ratioraw.get('data') or {}).get('rows',[]) if r['label']==label),{})
            flagged=next((f for f in source_row.get('flags',[]) if period(f.get('period'))==annual),None)
            if flagged:
                fields[key].update({'reported_value':ratio(flagged.get('value'),scale),'status':'suspect_source','reason':flagged.get('reason'),'source_quality_flag':True})
        leverage=validated_leverage(balance,annual)
        # Raw component checks replace the source helper's missing-to-zero fallback.
        add('debt_equity',leverage['value'],status=leverage['status'],reason=leverage['reason'],unit='multiple')
        fields['debt_equity']['source_formula']='Explicit Borrowings / (Equity Capital + Reserves), same reporting basis and annual date; source lease treatment retained'
        fields['debt_equity']['equity_denominator_cr']=leverage['equity']
        if number(leverage['equity']) and leverage['equity']<=0:
            row['warnings'].append('Annual capital plus reserves is nonpositive; leverage ratio withheld and equity review required')
        latest_book_dates=sorted(set(balance.get('Equity Capital',{})) & set(balance.get('Reserves',{})))
        latest_book=latest_book_dates[-1] if latest_book_dates else None
        book_cap=balance.get('Equity Capital',{}).get(latest_book);book_res=balance.get('Reserves',{}).get(latest_book)
        if not number(book_cap) or not number(book_res) or book_cap+book_res<=0:
            fields['pb'].update({'status':'invalid_ratio' if number(book_cap) and number(book_res) else 'missing','reason':'Positive explicit latest source capital plus reserves required for PB comparison'})
        add('roce_3y',None)
        for key,series_ in [('reported_annual_revenue_cr',sales),('reported_group_pat_cr',pat),('reported_operating_cash_cr',cf.get('Cash from Operating Activity',{})),('reported_interest_expense_cr',pl.get('Interest',{})),('reported_total_assets_cr',balance.get('Total Assets',{}))]:
            add(key,series_.get(annual),unit='INR crore')
            fields[key]['source_formula']='Reported source financial value; unscored input. Lending cash flows are not industrial cash-conversion measures.'
        last3=annual_dates[-3:]
        valid3=len(last3)==3 and contiguous(last3)
        if valid3 and all(number(ratios.get('ROCE %',{}).get(d)) for d in last3):
            add('roce_3y',sum(ratios['ROCE %'][d] for d in last3)/300)
        op=pl.get('Operating Profit',{}); dep=pl.get('Depreciation',{})
        def margin(d):
            return ratio(op[d]-dep[d],sales.get(d)) if number(op.get(d)) and number(dep.get(d)) else None
        add('op_margin',margin(annual))
        # Unscored, source-bound adjacent annual comparisons; never conventional CAGR.
        previous=annual_dates[-2] if len(annual_dates)>=2 and contiguous(annual_dates[-2:]) else None
        comparisons={
            'signal_pat':(pat.get(previous),pat.get(annual),'INR crore'),
            'signal_cfo':(cf.get('Cash from Operating Activity',{}).get(previous),cf.get('Cash from Operating Activity',{}).get(annual),'INR crore'),
            'signal_roce':(ratio(ratios.get('ROCE %',{}).get(previous),100),fields['roce']['value'],'fraction'),
            'signal_margin':(margin(previous),margin(annual),'fraction'),
            'signal_leverage':(validated_leverage(balance,previous)['value'],leverage['value'],'multiple'),
        }
        for key,(old,new,unit_) in comparisons.items():
            usable=model=='non_financial' and previous and number(old) and number(new)
            add(key,new-old if usable else None,unit=unit_,reason=None if usable else 'Comparable adjacent annual observations in the same nonfinancial reporting scope required')
            fields[key].update({'previous_value':old,'current_value':new,'previous_period_end':previous,
                'source_formula':'Current minus previous adjacent 12-month annual source value; unscored research evidence only'})
        old_equity=validated_leverage(balance,previous)['equity'] if previous else None
        usable=model=='non_financial' and previous and number(old_equity) and number(leverage['equity'])
        add('signal_equity_restored',1 if usable and old_equity<=0 and leverage['equity']>0 else 0 if usable else None,unit='indicator')
        fields['signal_equity_restored'].update({'previous_value':old_equity,'current_value':leverage['equity'],'previous_period_end':previous,'source_formula':'Explicit capital plus reserves moves from nonpositive to positive; no missing-to-zero inference'})

        interest=pl.get('Interest',{}).get(annual)
        add('interest_coverage',ratio(op.get(annual)-dep.get(annual),interest) if number(op.get(annual)) and number(dep.get(annual)) else None)
        cash=cf.get('Cash from Operating Activity',{})
        if model=='non_financial':
            other=pl.get('Other Income',{}).get(annual)
            ebit=op.get(annual)-dep.get(annual) if number(op.get(annual)) and number(dep.get(annual)) else None
            if number(other) and number(ebit) and other>max(0,ebit)*settings['signal_warnings']['other_income_share_of_ebit']:
                row['warnings'].append('Reported other income is material relative to operating EBIT; earnings/valuation normalization requires source review')
            if number(cash.get(annual)) and cash[annual]<0 and number(pat.get(annual)) and pat[annual]>0:
                row['warnings'].append('Latest annual operating cash flow is negative while reported PAT is positive')
            if number(pat.get(annual)) and pat[annual]<0:row['warnings'].append('Latest annual reported group PAT is negative')
            debt=fields['debt_equity']['value']
            if number(debt) and debt<0:
                fields['debt_equity'].update({'value':None,'status':'invalid_ratio','reason':'Negative debt/equity is not a valid industrial leverage comparison; negative equity or source definition needs review'})
                row['warnings'].append('Negative source debt/equity; equity and borrowings need independent review')
        if valid3 and all(number(cash.get(d)) and number(pat.get(d)) for d in last3):
            add('cfo_pat_3y',ratio(sum(cash[d] for d in last3),sum(pat[d] for d in last3),epsilon=settings['denominators']['financial_cr']))
        if valid3 and all(number(cash.get(d)) for d in last3):
            add('positive_cfo_years',sum(cash[d]>0 for d in last3)/3)
        if valid3 and all(number(pat.get(d)) for d in last3):
            add('profitable_years',sum(pat[d]>0 for d in last3)/3)
        add('fcf_margin',ratio(cf.get('Free Cash Flow',{}).get(annual),sales.get(annual)),reason='Provider-labelled FCF; detailed capex definition independently unverified')
        fields['fcf_margin']['source_formula']='Screener MCP Free Cash Flow row; not net investing cash flow'
        add('dilution',None,reason='Shares outstanding and corporate-action reconciliation unavailable; equity-capital change is not used as an alias')
        previous=annual_dates[-2] if len(annual_dates)>1 else None
        add('sales_yoy',growth(sales.get(annual),sales.get(previous),scale=max(sales.values()) if sales and all(number(v) for v in sales.values()) else None,small_base_fraction=settings['small_base_fraction']) if previous and contiguous([previous,annual]) else None)
        for key,series in [('sales_cagr_3y',sales),('eps_cagr_3y',eps)]:
            dates=annual_dates[-4:]
            value=None
            if len(dates)==4 and contiguous(dates) and all(number(series.get(d)) for d in dates):
                value=growth(series[dates[-1]],series[dates[0]],3,scale=max(abs(series[d]) for d in dates),small_base_fraction=settings['small_base_fraction'])
            add(key,value,reason=None if value is not None else 'Four contiguous annual endpoints with positive non-low base required')
            fields[key]['source_formula']=(sales_label if key=='sales_cagr_3y' else 'EPS in Rs')+' annual source line; four contiguous endpoints, positive and non-low starting base'
            if key=='eps_cagr_3y' and value is not None:
                fields[key]['adjustment_status']='Current-vintage provider EPS; split/bonus adjustment not independently certified'
        add('margin_expansion',margin(annual)-margin(previous) if previous and number(margin(annual)) and number(margin(previous)) else None)
        add('sales_consistency',sum(sales[b]>sales[a] for a,b in zip(last3,last3[1:]))/2 if valid3 and all(number(sales.get(d)) for d in last3) else None)
        add('peg',ratio(fields['pe']['value'],100*fields['eps_cagr_3y']['value']) if number(fields['eps_cagr_3y']['value']) else None)
        for key,label,current in [('historical_pe','P/E (year-end)','pe'),('historical_pb','P/B (year-end)','pb')]:
            values=[ratios.get(label,{}).get(d) for d in last3]
            positive=[v for v in values if number(v) and v>0]
            med=median(positive) if valid3 and len(positive)==3 else None
            add(key,ratio(fields[current]['value'],med) if fields[current].get('status')=='available' else None,date_=source['as_of'],unit='multiple')
            fields[key].update({'historical_median':med,'historical_observations':len(positive),'historical_basis':'three fiscal-year-end observations, not a daily median','historical_periods':last3})
        # Quarterly inputs are intentionally separate from TTM and annual data.
        qp=load(RAW/f'{symbol}-quarterly.json').get('data') or {}
        if qp.get('financial_type')!=reporting_basis:
            qp={}
            row['warnings'].append('Quarter/P&L scopes differ or quarters unavailable; quarterly combinations withheld')
        qdates=[period(d) for d in qp.get('quarters',[])]
        qrows={r['label']:dict(zip(qdates,r['values'])) for r in qp.get('rows',[]) if len(r.get('values',[]))==len(qdates)}
        for prefix,label in [('sales',sales_label),('eps','EPS in Rs')]:
            series=qrows.get(label,{})
            ds=sorted(d for d in series if d)
            def qgrowth(d):
                try: base=f'{int(d[:4])-1}{d[4:]}'
                except (TypeError,ValueError):return None
                return growth(series.get(d),series.get(base),scale=max(abs(v) for v in series.values() if number(v)),small_base_fraction=settings['small_base_fraction'])
            previous_quarter=None
            if ds:
                latest=datetime.fromisoformat(ds[-1]);month_index=latest.year*12+latest.month-1-3
                year,month=divmod(month_index,12);month+=1
                previous_quarter=f'{year}-{month:02d}-{calendar.monthrange(year,month)[1]}'
            discrete=previous_quarter in series if previous_quarter else False
            curr=qgrowth(ds[-1]) if ds and discrete else None
            prev=qgrowth(previous_quarter) if discrete else None
            add(f'quarter_{prefix}_yoy',curr,date_=ds[-1] if ds else None)
            add(f'{prefix}_acceleration',curr-prev if number(curr) and number(prev) else None,date_=ds[-1] if ds else None)
        benchmark_dates=[r['date'] for r in prices.get('benchmark',[])]
        cutoff=benchmark_dates[-1] if benchmark_dates else None
        price_rows=[r for r in prices.get('stocks',{}).get(symbol,[]) if cutoff and r['date']<=cutoff]
        if price_rows:
            window=price_rows[-60:]
            zero_volume=sum(number(x.get('volume')) and x['volume']==0 for x in window)
            if zero_volume>=settings['signal_warnings']['zero_volume_sessions_in_60']:row['warnings'].append(f'{zero_volume} of last {len(window)} observed sessions have zero reported volume; liquidity review required')
            row['liquidity_review']={'observed_sessions':len(window),'zero_volume_sessions':zero_volume,'suspension_status':'unverified; no delisting inferred from download errors'}
            ds=[x['date'] for x in price_rows]; closes=[x['close'] for x in price_rows]; vols=[x['volume'] for x in price_rows]
            source_ok=ds[-1]==cutoff and dated(ds[-1],as_of,7) and len(closes)>=253 and (datetime.fromisoformat(ds[-1])-datetime.fromisoformat(ds[-253])).days<=settings['max_momentum_window_calendar_days'] and all(number(p) and p>0 for p in closes[-253:])
            if source_ok:
                stock_close={p['date']:p['close'] for p in price_rows}
                bench={p['date']:p['close'] for p in prices.get('benchmark',[])}
                def ret(n):
                    start=benchmark_dates[-1-n] if len(benchmark_dates)>n else None
                    result=ratio(stock_close.get(cutoff),stock_close.get(start))
                    return result-1 if result is not None else None
                ma=sum(closes[-200:])/200; oldma=sum(closes[-220:-20])/200
                for key,n in [('rs_12m',252),('rs_6m',126)]:
                    start=benchmark_dates[-1-n] if len(benchmark_dates)>n else None
                    br=ratio(bench.get(cutoff),bench.get(start));sr=ret(n)
                    if allowed_only:
                        price_only={p['date']:p.get('price_close') for p in price_rows}
                        price_ratio=ratio(price_only.get(cutoff),price_only.get(start))
                        sr=price_ratio-1 if price_ratio is not None else None
                    add(key,sr-(br-1) if br is not None and sr is not None else None,date_=ds[-1],source_='Yahoo Finance adjusted daily cache')
                    fields[key].update({'benchmark':'NIFTY_50_TRI','benchmark_basis':'total return; matched with dividend-aware adjusted stock prices','benchmark_source':tri.get('source'),'benchmark_source_url':tri.get('source_url'),'start_date':start})
                    if allowed_only:
                        fields[key].update(benchmark='NIFTY_50_PRICE',benchmark_basis='Price return excluding cash dividends on both sides; not total-return alpha',benchmark_source='yfinance ^NSEI',benchmark_source_url='https://finance.yahoo.com/quote/%5ENSEI/history/',reporting_basis='Yahoo split-adjusted price close excluding cash dividends')
                aligned=[stock_close.get(d) for d in benchmark_dates[-253:]]
                returns=[aligned[j]/aligned[j-1]-1 for j in range(1,len(aligned))] if len(aligned)==253 and all(number(v) and v>0 for v in aligned) else []
                for key,val in [('return_12m',ret(252)),('price_sma200',min(closes[-1]/ma-1,settings['trend_extension_cap'])),('sma200_slope',ma/oldma-1),('risk_adjusted',ratio(ret(252),stdev(returns)*252**0.5) if len(returns)==252 else None),('near_high',closes[-1]/max(closes[-252:])-1)]:
                    add(key,val,date_=ds[-1],source_='Yahoo Finance adjusted daily cache')
                if not returns:
                    missing=[d for d in benchmark_dates[-253:] if not number(stock_close.get(d))]
                    fields['risk_adjusted'].update({'reason':'Missing stock observations on benchmark sessions; no price fill performed','missing_observation_dates':missing})
                paired=[(closes[j]/closes[j-1]-1,vols[j]) for j in range(len(closes)-60,len(closes))]
                if all(number(v) and v>=0 for _,v in paired):
                    add('up_down_volume',ratio(sum(v for r,v in paired if r>0),sum(v for r,v in paired if r<0)),date_=ds[-1],source_='Yahoo Finance adjusted daily cache')
                    fields['up_down_volume']['reason']='Raw reported volume; cross-split/bonus volume comparability not independently certified. This is not proof of institutional accumulation.'
                    if allowed_only and any(p.get('split') is None or p.get('split')!=0 for p in price_rows[-60:]):
                        fields['up_down_volume'].update(value=None,status='non_comparable',reason='Split event or unknown split metadata in the volume window; no inferred volume adjustment')
                fields['price_sma200']['reported_value']=closes[-1]/ma-1
                fields['price_sma200']['transformation']='Upper scoring clip; actual extension preserved in reported_value'
                if closes[-1]/ma-1>settings['trend_extension_cap']:row['warnings'].append('Price extended more than 50% above SMA200; trend percentile input clipped')
            else:
                row['warnings'].append('Momentum price window stale, short, nonpositive or incomplete')
        # Financial cash flow is lending activity, not an industrial quality proxy.
        if model!='non_financial':
            for key in ['cfo_pat_3y','positive_cfo_years','fcf_margin','interest_coverage','debt_equity','roce','roce_3y','op_margin']:
                fields[key]={'value':None,'status':'not_applicable','reason':'Industrial formula not applied to specialized financial accounting'}
            row['warnings'].append('Specialized financial D/G inputs unavailable; retained for research rather than scored with industrial ratios')
        if not allowed_only and quote['company_type'] in ('bank','nbfc','insurer'):
            original=load(BASE/'raw'/f'{symbol}-annual.json').get('data') or {}
            alternative=load(BASE/'raw'/f'{symbol}-annual-standalone.json').get('data') or {}
            old_end=max((p.get('period_end','') for p in original.get('periods',[])),default='')
            new_end=max((p.get('period_end','') for p in alternative.get('periods',[])),default='')
            if alternative.get('periods') and new_end>old_end:
                original=alternative
                row['annual_income_scope_note']='Standalone used for income eligibility because the provider consolidated-income response was empty; no inference about issuer-wide consolidated availability'
                row['warnings'].append(row['annual_income_scope_note'])
            if original.get('isin')!=quote['isin'] or original.get('nse_symbol')!=symbol or original.get('period_type')!='annual':
                original={}
                row['warnings'].append('Financial-income response has no exact current ISIN/symbol/annual binding; eligibility withheld')
            periods=original.get('periods') or []
            if periods:
                latest=periods[0]
                reported=(latest.get('income') or {}).get('total_revenue')
                if number(reported) and latest.get('months')==12 and original.get('currency')=='INR' and original.get('statement_type') in ('consolidated','standalone'):
                    row['annual_income_basis']=original['statement_type']
                    row['annual_income_source_url']=latest.get('source_document_url')
                    row.update({'annual_revenue_cr':reported/10_000_000,'annual_revenue_cr_as_of':latest['period_end'],'annual_months':12,'annual_definition':'DalalOS income.total_revenue: financial-business total income as filed; not Screener interest earned alone'})
                else:
                    row.update({'annual_revenue_cr':None,'annual_months':None,'annual_definition':'Financial-business income definition unresolved'})
            else:
                row.update({'annual_revenue_cr':None,'annual_months':None,'annual_definition':'Financial-business income definition unresolved'})
        if not allowed_only and model in ('bank','nbfc'):
            lender_path=BASE/'lenders'/f'{symbol}-annual.json'
            lender_payload=load(lender_path) if lender_path.exists() else load(BASE/'raw'/f'{symbol}-annual.json')
            lender_fields,lender_coverage=lender_inputs(lender_payload,symbol=symbol,isin=quote['isin'],model=model,as_of=as_of,small_base_fraction=settings['small_base_fraction'])
            fields.update(lender_fields)
            comparability_notes=apply_comparability(fields,BASE/'comparability',symbol=symbol,isin=quote['isin'],as_of=as_of,expected_sha256=settings.get('lender_comparability_claims_sha256'))
            row['warnings'].extend(comparability_notes)
            lender_coverage['comparability_notes']=comparability_notes
            lender_coverage['missing_fields']=[k for k in lender_fields if fields[k]['value'] is None]
            lender_coverage['missing_fields']=sorted(set(lender_coverage['missing_fields'])|{k for k,v in lender_fields.items() if v.get('status')=='non_comparable'})
            primary_fields,scope_notes=regulatory_inputs(BASE/'primary',symbol,quote['isin'],model,as_of,settings['max_quarter_age_days'],settings.get('regulatory_claims_sha256'))
            fields.update(primary_fields)
            lender_coverage['regulatory_scope_notes']=scope_notes
            lender_coverage['missing_fields']=[key for key in lender_coverage['missing_fields'] if fields.get(key,{}).get('status')!='available']
            row['lender_input_coverage']=lender_coverage
            if scope_notes:row['warnings'].append('Regulatory CAR/LCR reference is a reviewed subset of banks; source selection and regulatory perimeters limit comparability. Current research only; no full-bank coverage claim')
            row['warnings']=[w for w in row['warnings'] if w!='Specialized financial D/G inputs unavailable; retained for research rather than scored with industrial ratios']
            row['warnings'].append('Lender D/G coverage remains partial: capital, liquidity, owners-equity attribution and comparable long-term history may be unavailable; no industrial fallback')
            change=lender_fields.get('lender_gnpa_change',{}).get('value')
            if number(change) and change>0:row['warnings'].append('Reported annual bank gross NPA ratio increased; credit-quality review required. Loan growth not inferred from total assets.')
        stage=stage_rows.get(symbol);ath=ath_rows.get(symbol)
        row['technical_context']={'stage':stage.get('stage') if stage else None,'stock_rrg':stage.get('rrgQuadrant') if stage else None,
            'stage_as_of':stage_payload.get('asOfDate'),'stage_freshness':'available' if dated(stage_payload.get('asOfDate'),as_of,7) else 'stale','stock_rrg_timeframe':'weekly','above_sma200':stage.get('above200Sma') if stage else None,
            'ath_bucket':ath.get('bucket') if ath else None,'ath_as_of':ath_payload.get('asOfDate'),'ath_freshness':'available' if dated(ath_payload.get('asOfDate'),as_of,7) else 'stale',
            'ath_status':'Observed candidate in saved ATH screen' if ath else 'Not observed in saved candidate screen; not proof of no breakout',
            'sector_rrg':None,'sector_rrg_status':'Available in existing sector module; mapping not independently bound to this row',
            'used_in_dvmg':False,'source':'Existing local Stage2 / ATH payloads; separately dated and possibly stale'}
        if allowed_only:
            row['classification_source']='Screener MCP sector/name and financial layout; saved local universe metadata'
            if model!='non_financial':
                row.update(annual_revenue_cr=None,annual_months=None,annual_definition='Financial total-income definition not certified by permitted statement layout')
            row['features']={k:v for k,v in fields.items() if k in settings['features'] or k.startswith(('signal_','reported_')) or k in ('return_12m','sales_yoy','eps_yoy')}
            row['technical_context']={'used_in_dvmg':False,'source':'Unavailable in this source-restricted release','stage_freshness':'unavailable','ath_freshness':'unavailable'}
        result.append(row)
    return result, source


def main():
    global BASE, RAW
    parser=argparse.ArgumentParser();parser.add_argument('--as-of',required=True);parser.add_argument('--directory',type=Path);parser.add_argument('--universe')
    args=parser.parse_args()
    if args.directory is None:
        active=load(BASE/'active.json')
        args.directory=BASE/Path(active['snapshot']).parent if active.get('snapshot') else BASE
    BASE=args.directory.resolve();RAW=BASE/'screener'
    if not BASE.is_relative_to(ROOT/'data/dvmg/current'):raise ValueError('Current input directory outside local current-data root')
    if (BASE/'primary/claims.json').exists() and not load(CONFIG).get('regulatory_claims_sha256'):raise ValueError('Reviewed regulatory claims must be pinned in methodology configuration')
    if load(BASE/'lender-acquisition-status.json').get('running'):raise RuntimeError('Lender acquisition is active; prior snapshot preserved')
    guard=None
    if (BASE/'acquisition.lock').exists():
        guard=(BASE/'acquisition.lock').open('r')
        try:fcntl.flock(guard,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Source acquisition is active; no scoring snapshot published')
    def manifest():
        paths=[*RAW.glob('*.json'),*(BASE/'lenders').glob('*.json'),*(p for p in (BASE/'primary').rglob('*') if p.is_file()),*(p for p in (BASE/'comparability').rglob('*') if p.is_file()),*(BASE/'raw').glob('*.json'),BASE/'prices.json',BASE/'benchmark-tri.json',ROOT/'src/data/stage2Stocks.json',ROOT/'src/data/athBreakouts.json',ROOT/'data/nifty500_constituents.csv',CONFIG]
        return [{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths) if p.exists()]
    before=manifest()
    rows, source=normalized_rows(args.as_of)
    payload=calculate(rows,as_of=args.as_of,universe=args.universe or f'Current-source bounded universe ({len(rows)} records)')
    payload['methodology_config']=load(CONFIG)
    payload['generated_at']=datetime.now(timezone.utc).isoformat()
    payload['source_as_of']=source['as_of']
    if manifest()!=before:raise RuntimeError('Source inputs changed during calculation; prior snapshot preserved')
    payload['input_manifest']=before
    identity=hashlib.sha256(json.dumps({'as_of':args.as_of,'config':payload['config_sha256'],'inputs':payload['input_manifest']},sort_keys=True).encode()).hexdigest()
    history=BASE/'snapshots';history.mkdir(exist_ok=True)
    frozen=history/f'{args.as_of}-{identity}.json'
    if not frozen.exists():frozen.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n')
    output=BASE/'snapshot.json';temporary=output.with_suffix('.tmp');temporary.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n');temporary.replace(output)
    report=ROOT/'research/dvmg/reports'/('current-data-coverage.json' if BASE==ROOT/'data/dvmg/current' else f'current-{BASE.name}-coverage.json');report.write_text(json.dumps({k:v for k,v in payload.items() if k not in ('stocks','input_manifest')},indent=2)+'\n')
    print(json.dumps(payload['counts'],indent=2))

if __name__=='__main__':main()
