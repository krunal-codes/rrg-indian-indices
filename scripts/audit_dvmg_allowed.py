#!/usr/bin/env python3
"""Source-policy, numerical-reference and downside-decision release gates."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

from dvmg_current_engine import number, validate_config
from dvmg_risk_filter import assess

ROOT=Path(__file__).resolve().parents[1]
DB_SHA='70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def native_table(directory,symbol,kind):
    from datetime import datetime
    import calendar
    path=directory/'screener'/f'{symbol}-{kind}.json'
    data=(json.loads(path.read_text()).get('data') or {}) if path.exists() else {}
    dates=[]
    for label in data.get('years',[]):
        try:
            d=datetime.strptime(label,'%b %Y');dates.append(f'{d.year}-{d.month:02d}-{calendar.monthrange(d.year,d.month)[1]}')
        except ValueError:dates.append(None)
    return {r['label']:{d:v for d,v in zip(dates,r['values']) if d} for r in data.get('rows',[])},data.get('financial_type')


def audit(directory):
    directory=directory.resolve()
    if not directory.is_relative_to(ROOT/'data/dvmg/current'):raise ValueError('Outside current-data root')
    snapshot=json.loads((directory/'snapshot.json').read_text());config=snapshot['methodology_config']
    validate_config(config)
    assert config['allowed_sources']==['Screener.in MCP','yfinance']
    assert snapshot['source_policy']['acquisition_complete'] is True
    assert snapshot['config_sha256']==hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    for source in snapshot['input_manifest']:
        path=(ROOT/source['path']).resolve()
        assert path.is_relative_to(directory) or path==ROOT/'data/nifty500_constituents.csv' or path.is_relative_to(ROOT/'config/dvmg')
        assert path.is_file() and sha(path)==source['sha256'],source['path']
        if path.is_relative_to(directory):
            relative=path.relative_to(directory)
            assert relative.parts[0] in {'raw','overviews','screener','price-batches','prices.json','universe-metadata.csv'},relative
            if relative.parts[0]=='raw':assert str(relative)=='raw/universe.json'
    rows=snapshot['stocks'];symbols=[r['symbol'] for r in rows]
    price_data=json.loads((directory/'prices.json').read_text())
    benchmark={p['date']:p['price_close'] for p in price_data['benchmark']}
    universe=json.loads((directory/'raw/universe.json').read_text())
    assert len(rows)==universe['data']['match_count'] and len(set(symbols))==len(symbols)
    assert len({r['isin'] for r in rows})==len(rows)
    allowed_hosts={'www.screener.in','screener.in','finance.yahoo.com'}
    eligible=[r for r in rows if r['eligibility']['status']=='eligible']
    for row in rows:
        assert set(row['scores'])==set('DVMG')
        assert row['selection']==assess(row,config['downside_policy'])
        if row['selection']['status']=='retain':
            assert all(row['scores'][f]['value'] is not None for f in 'DVG')
            assert not row['selection']['exclusions'] and not row['selection']['review_reasons']
        if row['selection']['status']=='exclude':assert not row['selection']['candidate']
        for score,explanation in row['scores'].items():
            expected=config['momentum'] if score=='M' else config['models'][row['model']][score]
            assert [f['key'] for f in explanation['features']]==expected
            assert explanation['value'] is None or (0<=explanation['value']<=100 and explanation['coverage']>=.8)
            for cell in explanation['features']:
                if cell.get('source_url'):assert urlsplit(cell['source_url']).hostname in allowed_hosts,(row['symbol'],cell['source_url'])
                if cell['percentile'] is not None:assert cell.get('status')=='available' and cell['reference_size']>=config['minimum_reference_size']
                if cell['key'] in ('rs_12m','rs_6m') and cell['value'] is not None:
                    assert cell['benchmark']=='NIFTY_50_PRICE' and 'both sides' in cell['benchmark_basis']
        if row['model'] in ('bank','nbfc'):assert row['scores']['D']['value'] is None and row['scores']['G']['value'] is None
        if row in eligible:
            for target,source in [('industry_rs','return_12m'),('industry_growth','sales_yoy')]:
                base=row['features'].get(source,{})
                peers=[p['features'].get(source,{}) for p in eligible if p['symbol']!=row['symbol'] and p.get('industry')==row.get('industry') and row.get('industry') and (target=='industry_rs' or p['model']==row['model'])]
                peers=[p for p in peers if p.get('period_end')==base.get('period_end') and (target=='industry_rs' or p.get('reporting_basis')==base.get('reporting_basis')) and p.get('status')=='available' and number(p.get('value'))]
                med=median(p['value'] for p in peers) if len(peers)>=config['minimum_industry_peers'] else None
                expected=base.get('value')-med if base.get('status')=='available' and number(base.get('value')) and number(med) else None
                assert row['features'][target]['value']==expected,(row['symbol'],target)
        if row['model']=='non_financial':
            pl,basis=native_table(directory,row['symbol'],'profit_loss')
            cf,cash_basis=native_table(directory,row['symbol'],'cash_flow')
            bs,book_basis=native_table(directory,row['symbol'],'balance_sheet')
            for key,label in [('cfo_yield','Cash from Operating Activity'),('fcf_yield','Free Cash Flow')]:
                cell=row['features'].get(key,{})
                if cell.get('status')=='available':
                    assert cash_basis==basis
                    raw=cf[label][cell['period_end']]
                    assert abs(cell['value']-raw/row['market_cap_cr'])<1e-10
            cell=row['features'].get('interest_coverage_improvement',{})
            if cell.get('status')=='available':
                def cover(d):return (pl['Operating Profit'][d]-pl['Depreciation'][d])/pl['Interest'][d]
                assert abs(cell['value']-(cover(cell['period_end'])-cover(cell['previous_period_end'])))<1e-10
            cell=row['features'].get('leverage_improvement',{})
            if cell.get('status')=='available':
                assert book_basis==basis
                def debt(d):return bs['Borrowings'][d]/(bs['Equity Capital'][d]+bs['Reserves'][d])
                assert abs(cell['value']-(debt(cell['previous_period_end'])-debt(cell['period_end'])))<1e-10
        prices={p['date']:p for p in price_data['stocks'].get(row['symbol'],[])}
        for key in ('rs_12m','rs_6m'):
            cell=row['features'].get(key,{})
            if cell.get('status')=='available':
                start,end=cell['start_date'],cell['period_end']
                expected=prices[end]['price_close']/prices[start]['price_close']-benchmark[end]/benchmark[start]
                assert abs(cell['value']-expected)<1e-10
        # Independently reconstruct five-year valuation medians from native rows.
        ratios=json.loads((directory/'screener'/f'{row["symbol"]}-ratios.json').read_text()) if (directory/'screener'/f'{row["symbol"]}-ratios.json').exists() else {}
        data=ratios.get('data') or {};years=data.get('years',[])
        for key,label,current in [('historical_pe_5y','P/E (year-end)','pe'),('historical_pb_5y','P/B (year-end)','pb')]:
            cell=row['features'].get(key,{})
            if cell.get('status')!='available':continue
            periods=cell['historical_periods'];source_row=next(r for r in data['rows'] if r['label']==label)
            # Native year-end labels are exact; no daily points are invented.
            import calendar
            from datetime import datetime
            converted={}
            for label_date,value in zip(years,source_row['values']):
                try:d=datetime.strptime(label_date,'%b %Y')
                except ValueError:continue
                converted[f'{d.year}-{d.month:02d}-{calendar.monthrange(d.year,d.month)[1]}']=value
            values=[converted[d] for d in periods]
            assert len(values)==5 and all(number(v) and v>0 for v in values)
            assert cell['historical_median']==median(values)
            assert abs(cell['value']-row['features'][current]['value']/median(values))<1e-10
    # Full current universe has usable groups; an all-missing base dependency is a release regression.
    assert any(r['features'].get('industry_rs',{}).get('status')=='available' for r in eligible)
    assert any(r['features'].get('industry_growth',{}).get('status')=='available' for r in eligible)
    decisions=Counter(r['selection']['status'] for r in rows)
    assert snapshot['selection_counts']=={**{k:decisions[k] for k in ('retain','review','exclude')}, 'candidates':sum(r['selection']['candidate'] for r in rows)}
    assert sha(ROOT/'data/dvmg/evidence.sqlite')==DB_SHA
    return {'status':'passed','model_version':snapshot['model_version'],'counts':snapshot['counts'],
            'selection_counts':snapshot['selection_counts'],'snapshot_sha256':sha(directory/'snapshot.json'),
            'source_manifest_entries':len(snapshot['input_manifest']),'permitted_providers_only':True,
            'independent_scores':True,'unsupported_financial_scores_withheld':True,
            'historical_database_sha256':DB_SHA,
            'feature_coverage':{f:sum(r['features'].get(f,{}).get('status')=='available' for r in rows) for f in config['features']}}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,default=ROOT/'data/dvmg/current/screener-yfinance');args=parser.parse_args()
    report=audit(args.directory)
    (ROOT/'research/dvmg/reports/source-only-release-checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
