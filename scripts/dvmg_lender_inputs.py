"""Strict current-vintage lender observations; no industrial financial aliases.

Secondary exchange-XBRL data is not an independently certified filing extraction.
Three annual endpoints support two YoY comparisons, never a three-year CAGR.
"""
from datetime import date, timedelta
from dvmg_current_engine import number, ratio, growth


def annual_periods(payload, symbol, isin, as_of):
    data = payload.get('data') or {}
    if (payload.get('status') != 'success' or data.get('nse_symbol') != symbol
            or data.get('isin') != isin or data.get('currency') != 'INR'
            or data.get('period_type') != 'annual'
            or data.get('statement_type') not in ('standalone', 'consolidated')):
        return [], 'Exact current symbol/ISIN, annual INR and explicit statement scope required'
    scope = data['statement_type']
    if (data.get('statement_scope') or {}).get('served',scope)!=scope:
        return [], 'Conflicting served and declared reporting scopes require review'
    result = []
    for p in data.get('periods', []):
        try:
            end = date.fromisoformat(p['period_end'])
            start = date.fromisoformat(p['period_start'])
            filed = date.fromisoformat(p['filed_at'][:10]) if p.get('filed_at') else None
            valid = (p.get('months') == 12 and p.get('flow_basis') == 'annual'
                     and 364 <= (end-start).days <= 366 and end <= date.fromisoformat(as_of)
                     and (filed is None or filed <= date.fromisoformat(as_of))
                     and p.get('statement_type', scope) == scope and not p.get('basis_fallback')
                     and p.get('data_basis') == 'as_filed' and p.get('source_document_url'))
        except (KeyError, ValueError, TypeError):
            valid = False
        if valid:
            result.append(p)
    if len({p['period_end'] for p in result}) != len(result):
        return [], 'Duplicate annual endpoints require review; no arbitrary row selection'
    return sorted(result, key=lambda p:p['period_end']), None


def adjacent(rows):
    return all(int(b['period_end'][:4])-int(a['period_end'][:4]) == 1
               and a['period_end'][5:] == b['period_end'][5:]
               and date.fromisoformat(b['period_start']) == date.fromisoformat(a['period_end'])+timedelta(days=1)
               for a,b in zip(rows, rows[1:]))


def lender_inputs(payload, *, symbol, isin, model, as_of, small_base_fraction=.1):
    """Return independent raw features, explicit missing reasons and source coverage."""
    if model not in ('bank','nbfc'):
        return {}, {'status':'not_applicable','reason':'Separate financial business model required'}
    periods, error = annual_periods(payload, symbol, isin, as_of)
    data = payload.get('data') or {}
    latest = periods[-1] if periods else {}
    end = latest.get('period_end')
    features = {}
    def add(key, value, formula, used=None, reason=None, unit='fraction'):
        used = used or ([latest] if latest else [])
        features[key] = {'value':value if number(value) else None,
            'status':'available' if number(value) else 'missing', 'period_end':end,
            'freshness_kind':'annual','reporting_basis':data.get('statement_type'),
            'source':'DalalOS exchange-XBRL annual response; current vintage',
            'source_url':latest.get('source_document_url'),'announcement_date':latest.get('filed_at'),
            'input_unit':unit, 'source_formula':formula,
            'reason':None if number(value) else error or reason or 'Required comparable source observations unavailable',
            'observation_periods':[p['period_end'] for p in used],
            'source_observations':[{'period_end':p['period_end'],'source_url':p.get('source_document_url'),
                'reporting_basis':data.get('statement_type')} for p in used]}
    def inc(p, key):return (p.get('income') or {}).get(key)
    def bs(p, key):
        return (p.get('balance_sheet') or {}).get(key) if p.get('balance_sheet_as_of')==p.get('period_end') else None
    pair=periods[-2:]
    pair_ok=len(pair)==2 and adjacent(pair)
    triple=periods[-3:]
    triple_ok=len(triple)==3 and adjacent(triple)
    def owners(p):
        income=p.get('income') or {};basis=(p.get('balance_sheet') or {}).get('stockholders_equity_basis','')
        # The provider definition allows total equity when owners equity is absent.
        # A consolidated unlabelled equity number cannot certify owners ROE.
        valid = (data.get('statement_type')=='standalone' or
                 income.get('attribution_status')=='reconciled' and basis in ('owners_equity','attributable_to_owners'))
        return valid
    avg_assets=sum(bs(p,'total_assets') for p in pair)/2 if pair_ok and all(number(bs(p,'total_assets')) and bs(p,'total_assets')>0 for p in pair) else None
    avg_equity=sum(bs(p,'stockholders_equity') for p in pair)/2 if pair_ok and all(owners(p) and number(bs(p,'stockholders_equity')) and bs(p,'stockholders_equity')>0 for p in pair) else None
    pat=inc(latest,'net_income')
    owners_pat=inc(latest,'net_income') if data.get('statement_type')=='standalone' else inc(latest,'net_income_owners')
    add('lender_roa',ratio(pat,avg_assets),'Group PAT / mean adjacent opening and closing group total assets',pair)
    add('lender_roe',ratio(owners_pat,avg_equity),'Owners PAT / mean adjacent explicit owners equity; standalone uses entity PAT/equity',pair,
        'Owners PAT attribution and owners equity scope not certified, or adjacent balances unavailable')
    aq=latest.get('asset_quality') or {}
    for key,source in [('gnpa','gross_npa_pct'),('nnpa','net_npa_pct')]:
        raw=aq.get(source)
        pair_valid=not (number(aq.get('gross_npa_pct')) and number(aq.get('net_npa_pct')) and aq['net_npa_pct']>aq['gross_npa_pct'])
        valid=number(raw) and 0<=raw<=100 and pair_valid
        add(key,raw/100 if valid else None,'Source-disclosed '+source+' / 100; no Stage3-to-NPA alias',reason='Explicit NPA ratio unavailable or internally inconsistent; no Stage3 alias')
    for key in ('capital_adequacy','liquidity_coverage'):
        add(key,None,'Explicit scope-bound disclosed '+key+'; no inference from balance-sheet debt',reason='Capital/liquidity disclosure not present in the annual source schema')
    add('lender_consistency',sum(inc(p,'net_income')>0 for p in triple)/3 if triple_ok and all(number(inc(p,'net_income')) for p in triple) else None,
        'Share of three adjacent completed annual periods with positive group PAT',triple)
    for key,source in [('lender_nii_cr','net_interest_income'),('lender_group_pat_cr','net_income')]:
        add(key,ratio(inc(latest,source),10_000_000),'Reported annual '+source+'; INR / 10 million',unit='INR crore')
    def yoy(rows,line):
        vals=[inc(p,line) for p in rows]
        return growth(vals[-1],vals[0],scale=max(abs(v) for v in vals),small_base_fraction=small_base_fraction) if len(rows)==2 and adjacent(rows) and all(number(v) for v in vals) else None
    for prefix,line in [('nii','net_interest_income'),('pat','net_income')]:
        recent=yoy(pair,line) if pair_ok else None
        add('lender_'+prefix+'_yoy',recent,'Adjacent completed annual '+line+' growth; positive/non-low base required',pair)
        prior=yoy(triple[:2],line) if triple_ok else None
        add('lender_'+prefix+'_acceleration',recent-prior if number(recent) and number(prior) else None,
            'Latest annual YoY '+line+' growth minus previous annual YoY; not quarterly acceleration',triple)
        four=periods[-4:];vals=[inc(p,line) for p in four]
        full=len(four)==4 and adjacent(four) and all(number(v) for v in vals)
        add('lender_'+prefix+'_cagr_3y',growth(vals[-1],vals[0],3,scale=max(abs(v) for v in vals),small_base_fraction=small_base_fraction) if full else None,
            'Three-year '+line+' CAGR from four adjacent annual endpoints; positive/non-low base required',four,
            'Four comparable annual endpoints required; free three-year history may contain only three endpoints')
    nii_values=[inc(p,'net_interest_income') for p in triple]
    add('lender_nii_consistency',sum(b>a for a,b in zip(nii_values,nii_values[1:]))/2 if triple_ok and all(number(v) for v in nii_values) else None,
        'Share of two adjacent annual comparisons with increasing reported NII',triple)
    # NII / total income is not net interest margin and not an efficiency substitute.
    add('lender_efficiency_improvement',None,'Scope-bound comparable cost-to-income improvement; not NII / income',reason='Comparable operating-efficiency disclosure unavailable; NII / income is not used as NIM')
    prior_aq=(pair[0].get('asset_quality') or {}) if pair_ok else {}
    prior_npa=prior_aq.get('gross_npa_pct');now_npa=aq.get('gross_npa_pct')
    npa_change=(now_npa-prior_npa)/100 if model=='bank' and number(prior_npa) and number(now_npa) and 0<=prior_npa<=100 and 0<=now_npa<=100 else None
    add('lender_gnpa_change',npa_change,'Latest bank GNPA fraction minus preceding comparable annual GNPA fraction',pair)
    coverage={'status':'partial' if periods else 'unavailable','reason':error,
        'model':model,'statement_basis':data.get('statement_type'),'annual_endpoints':[p['period_end'] for p in periods],
        'source_history_clipped':bool((payload.get('meta') or {}).get('history',{}).get('clipped_by_plan')),
        'missing_fields':[k for k,v in features.items() if v['value'] is None],
        'source_stale':bool(payload.get('stale')),
        'note':'Secondary-source current research; source scope, NPA conventions and independent filing verification remain limited. No loan-book growth inferred from total assets.'}
    if payload.get('stale'):
        for cell in features.values():
            if cell['status']=='available':cell.update({'reported_value':cell['value'],'value':None,'status':'stale','reason':'Provider explicitly marks this response stale; current factor input withheld'})
        coverage['status']='stale'
    return features, coverage
