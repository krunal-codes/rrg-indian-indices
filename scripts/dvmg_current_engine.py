"""Current-only, configurable independent factor engine. No historical outcome code.

Inputs are normalized source observations, never fabricated defaults. Percentiles
are frozen to the complete named batch, before any dashboard filter is applied.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/dvmg/current.json'


def number(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def ratio(numerator, denominator, *, positive=True, epsilon=1e-9):
    if not number(numerator) or not number(denominator):
        return None
    if abs(denominator) <= epsilon or (positive and denominator <= epsilon):
        return None
    result = numerator / denominator
    return result if math.isfinite(result) else None


def growth(end, start, years=1, *, scale=None, small_base_fraction=0.1):
    if not number(end) or not number(start) or start <= 0 or end <= 0 or years <= 0:
        return None
    if number(scale) and start < abs(scale) * small_base_fraction:
        return None
    result = (end / start) ** (1 / years) - 1
    return result if math.isfinite(result) else None


def percentile(values, direction='higher', minimum=5):
    """Average ranks, inclusive 0..100. Singleton/short universes unavailable."""
    valid = sorted((value, key) for key, value in values.items() if number(value))
    if len(valid) < max(2, minimum):
        return {key: None for key in values}
    result = {key: None for key in values}
    i = 0
    while i < len(valid):
        j = i + 1
        while j < len(valid) and valid[j][0] == valid[i][0]:
            j += 1
        score = 100 * ((i + j - 1) / 2) / (len(valid) - 1)
        if direction == 'lower':
            score = 100 - score
        for _, key in valid[i:j]:
            result[key] = score
        i = j
    return result


def dated(value, as_of, max_days):
    try:
        age = (date.fromisoformat(as_of) - date.fromisoformat(value[:10])).days
        return 0 <= age <= max_days
    except (ValueError, TypeError, AttributeError):
        return False


def eligibility(row, config, as_of):
    reasons, pending = [], []
    if row.get('security_type') != 'company' or row.get('exchange') not in ('NSE', 'BSE'):
        reasons.append('Not an identified NSE/BSE company security')
    for key, threshold, label, age in (
        ('market_cap_cr', config['eligibility']['market_cap_cr'], 'Market capitalization', config['max_market_age_days']),
        ('annual_revenue_cr', config['eligibility']['annual_revenue_cr'], 'Latest completed annual revenue / income', config['max_annual_age_days']),
    ):
        value = row.get(key)
        if number(value) and value < threshold:
            reasons.append(f'{label} below INR {threshold} crore')
        elif not number(value) or not dated(row.get(key + '_as_of'), as_of, age):
            pending.append(f'{label} missing, stale or future-dated')
    if row.get('annual_months') != 12:
        pending.append('A completed 12-month annual reporting period is required; TTM/quarters cannot substitute')
    if not row.get('isin'):
        pending.append('Permanent company identity unavailable')
    return {'status': 'not_eligible' if reasons else 'pending' if pending else 'eligible',
            'reasons': reasons + pending}


def deduplicate(rows):
    """Only exact permanent IDs; conflicting dual listings are held for review."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row.get('isin') or 'unresolved:' + row['symbol']].append(row)
    result = []
    for isin, listings in grouped.items():
        selected = dict(sorted(listings, key=lambda r: (r.get('exchange') != 'NSE', r['symbol']))[0])
        selected['listings'] = sorted({r['symbol'] for r in listings})
        # Never silently choose different reported financial values across listings.
        if any({k:v for k,v in r.items() if k not in ('exchange','symbol','name')} !=
               {k:v for k,v in selected.items() if k not in ('exchange','symbol','name','listings')}
               for r in listings):
            selected['identity_conflict'] = True
        result.append(selected)
    return sorted(result, key=lambda r: r['symbol'])


def validate_config(config):
    if config['eligibility'] != {'market_cap_cr': 500, 'annual_revenue_cr': 100}:
        raise ValueError('Fixed user eligibility thresholds changed')
    if not number(config['minimum_weight_coverage']) or not 0 < config['minimum_weight_coverage'] <= 1:
        raise ValueError('Invalid coverage policy')
    if config['minimum_reference_size']<2 or config['minimum_industry_peers']<1:
        raise ValueError('Invalid reference population policy')
    for key,spec in config['features'].items():
        if not number(spec['weight']) or spec['weight']<=0 or spec['direction'] not in ('higher','lower'):
            raise ValueError('Feature has invalid direction or nonpositive/nonfinite weight: '+key)
    def check(keys,limits):
        if not keys:return
        if len(set(keys))!=len(keys) or any(k not in config['features'] for k in keys):
            raise ValueError('Duplicate or unknown selected features')
        if abs(sum(config['features'][k]['weight'] for k in keys)-100)>1e-8:
            raise ValueError('Selected feature weights do not sum to 100')
        family=defaultdict(float)
        for key in keys:family[config['features'][key]['family']]+=config['features'][key]['weight']
        if any(name not in limits or weight>limits[name]+1e-8 for name,weight in family.items()):
            raise ValueError('Configured feature-family weight limit exceeded')
    for name,model in config['models'].items():
        for score,keys in model.items():
            check(keys,config['family_weight_limits'][name][score])
            required=config['required_by_model'][name][score]
            if any(key not in keys for key in required):raise ValueError('Required feature is outside selected model')
    check(config['momentum'],config['momentum_family_weight_limits'])


def discovery_signals(row, config, as_of):
    """Three-state observations independent of factor aggregation and sector RRG."""
    cells=row['features']
    def value(key):
        cell=cells.get(key,{})
        return cell.get('value') if cell.get('status')=='available' and number(cell.get('value')) else None
    def positive(key):
        v=value(key)
        return v>0 if v is not None else None
    def either(a,b):return True if a is True or b is True else None if a is None or b is None else False
    def every(items):return False if False in items else None if None in items else True
    pat=cells.get('signal_pat',{})
    loss=(pat.get('previous_value')<0 and pat.get('current_value')>0) if value('signal_pat') is not None and number(pat.get('previous_value')) and number(pat.get('current_value')) else None
    leverage=value('signal_leverage')
    balance=either(leverage<0 if leverage is not None else None,positive('signal_equity_restored'))
    rs=next((f.get('percentile') for f in row['scores']['M']['features'] if f['key']=='rs_12m'),None)
    exceptional=every([rs>=config.get('discovery',{}).get('exceptional_rs_percentile',85) if number(rs) else None,positive('rs_12m'),positive('industry_rs')])
    technical=row.get('technical_context',{})
    stage=(technical.get('stage')=='Stage 2') if dated(technical.get('stage_as_of'),as_of,config['max_market_age_days']) and technical.get('stage') else None
    states={'loss_to_profit':loss,'cfo_improving':positive('signal_cfo'),'roce_improving':positive('signal_roce'),
        'margin_improving':positive('signal_margin'),'balance_improving':balance,
        'fundamental_improving':either(positive('signal_roce'),positive('sales_acceleration')),
        'exceptional_rs':exceptional,'fresh_stage2':stage}
    if row['model']!='non_financial':
        for key in states:
            if key!='fresh_stage2':states[key]=None
    return {key:{'status':'met' if state is True else 'not_met' if state is False else 'unavailable',
        'value':state,'note':'Source-backed current research observation; not a forecast or validated turnaround. Annual comparison evidence is available in raw metrics.'} for key,state in states.items()}


def calculate(rows, *, as_of, universe, config=None):
    config = config or json.loads(CONFIG.read_text())
    validate_config(config)
    rows = deduplicate(rows)
    for row in rows:
        row['eligibility'] = eligibility(row, config, as_of)
        if row.get('identity_conflict'):
            row['eligibility'] = {'status':'pending','reasons':['Conflicting dual-listing inputs require identity review']}
        row['features'] = {key: dict(value) for key, value in row.get('features', {}).items()}
        for cell in row['features'].values():
            stamp=cell.get('period_end')
            try:
                future=stamp and date.fromisoformat(stamp[:10])>date.fromisoformat(as_of)
            except (ValueError,TypeError):future=False
            if future:
                cell.update({'value':None,'status':'future_dated','reason':'Source reporting period is after the current evaluation date'})
            elif stamp and cell.get('freshness_kind') in ('market','quarterly','annual'):
                age_limit={'market':config['max_market_age_days'],'quarterly':config['max_quarter_age_days'],'annual':config['max_annual_age_days']}[cell['freshness_kind']]
                if not dated(stamp,as_of,age_limit):
                    cell.update({'reported_value':cell.get('value'),'value':None,'status':'stale','reason':f'Source period exceeds configured {age_limit}-day age limit; excluded from percentiles'})
    # Unresolved annual eligibility means the intended reference population is incomplete.
    population_complete = not any(r['eligibility']['status'] == 'pending' for r in rows)
    eligible = [r for r in rows if r['eligibility']['status'] == 'eligible']
    peers_min = config['minimum_industry_peers']
    for row in eligible:
        model = row['model']
        peers = [p for p in eligible if p['model'] == model and p.get('industry') == row.get('industry') and p['symbol'] != row['symbol'] and row.get('industry')]
        for target, source, subtract in [('industry_pe','pe',False),('industry_pb','pb',False),('industry_growth','sales_yoy',True),('industry_rs','return_12m',True)]:
            # Price-relative industry comparisons share one universe across accounting models.
            selected_peers=([p for p in eligible if p['symbol']!=row['symbol'] and row.get('industry') and p.get('industry')==row.get('industry') and p['features'].get(source,{}).get('period_end')==row['features'].get(source,{}).get('period_end')] if target=='industry_rs' else peers)
            if target!='industry_rs' and config.get('peer_comparison_policy')=='matching_period_and_reporting_scope':
                base=row['features'].get(source,{})
                selected_peers=[p for p in selected_peers if p['features'].get(source,{}).get('period_end')==base.get('period_end') and p['features'].get(source,{}).get('reporting_basis')==base.get('reporting_basis')]
            values = [p['features'].get(source,{}).get('value') for p in selected_peers if p['features'].get(source,{}).get('status')=='available']
            values = [v for v in values if number(v) and (subtract or v > 0)]
            raw = row['features'].get(source,{}).get('value') if row['features'].get(source,{}).get('status')=='available' else None
            med = median(values) if len(values) >= peers_min else None
            value = raw - med if subtract and number(raw) and number(med) else ratio(raw, med) if not subtract and number(raw) and raw > 0 else None
            row['features'][target] = {**row['features'].get(source, {}), 'value':value,
                'status':'available' if value is not None else 'missing',
                'reason':None if value is not None else 'Insufficient economically comparable eligible peers or invalid source ratio',
                'industry_median':med,'peer_count':len(values), 'source':('Derived from all eligible same-industry, same-return-date price peers across accounting models; excludes company' if target=='industry_rs' else 'Derived from eligible same-model, same-industry peers; excludes company'),
                'source_url':row['features'].get(source,{}).get('source_url')}
    for row in eligible:
        if row['model'] not in ('bank','nbfc'):continue
        source=row['features'].get('lender_nii_yoy',{})
        peers=[r['features'].get('lender_nii_yoy',{}) for r in eligible if r['symbol']!=row['symbol'] and r['model']==row['model'] and r.get('industry') and r.get('industry')==row.get('industry')]
        vals=[p['value'] for p in peers if p.get('status')=='available' and number(p.get('value')) and p.get('period_end')==source.get('period_end') and p.get('reporting_basis')==source.get('reporting_basis')]
        med=median(vals) if len(vals)>=peers_min else None
        value=source.get('value')-med if source.get('status')=='available' and number(source.get('value')) and number(med) else None
        row['features']['lender_industry_nii']={**source,'value':value,'status':'available' if value is not None else 'missing','industry_median':med,'peer_count':len(vals),
            'reason':None if value is not None else 'Insufficient eligible lender peers with matching annual period, business model, industry and reporting scope',
            'source':'Eligible same-model/industry/period/scope NII YoY peers, excluding company'}
        if source.get('status')=='non_comparable':
            row['features']['lender_industry_nii'].pop('reported_value',None)
            row['features']['lender_industry_nii']['reason']='Base annual NII growth is non-comparable: '+source.get('reason','Reviewed issuer comparison excluded')
    references = {}
    for score in 'DVMG':
        groups = defaultdict(list)
        for row in eligible:
            groups['all_eligible' if score == 'M' else row['model']].append(row)
        for group, members in groups.items():
            keys = config['momentum'] if score == 'M' else config['models'].get(group,config['models']['unclassified'])[score]
            for key in keys:
                spec = config['features'][key]
                vals = {}
                for row in members:
                    cell = row['features'].get(key,{})
                    v = cell.get('value')
                    if number(v) and (spec['positive_only'] and v <= 0 or spec.get('nonnegative_only') and v < 0):
                        cell['status']='invalid_ratio'
                        cell['reason']='Value fails the documented positive/nonnegative financial definition; excluded from percentile reference'
                    if cell.get('status') != 'available' or not number(v) or spec['positive_only'] and v <= 0 or spec.get('nonnegative_only') and v < 0:
                        v = None
                    vals[row['symbol']] = v
                references[(score,group,key)] = (percentile(vals,spec['direction'],config['minimum_reference_size']), sum(number(v) for v in vals.values()),len(members))
    for row in rows:
        row['scores'] = {}
        warnings = list(row.get('warnings', []))
        for key, threshold in config['warnings'].items():
            feature = key.removesuffix('_below')
            value = row['features'].get(feature,{}).get('value')
            if number(value) and value < threshold:
                warnings.append(f'{feature} below research reference {threshold}; warning only')
        warnings.append('Governance coverage incomplete; absence of warnings is not clearance')
        row['warnings'] = sorted(set(warnings))
        for score in 'DVMG':
            group = 'all_eligible' if score == 'M' else row['model']
            keys = config['momentum'] if score == 'M' else config['models'].get(group,config['models']['unclassified'])[score]
            explanation, family_weights, family_available = [], defaultdict(float), defaultdict(float)
            for key in keys:
                spec = config['features'][key]
                cell = row['features'].get(key,{'value':None,'status':'missing','reason':'Source input unavailable'})
                ranks, count, group_size = references.get((score,group,key), ({},0,0))
                rank = ranks.get(row['symbol'])
                family_weights[spec['family']] += spec['weight']
                if rank is not None:
                    family_available[spec['family']] += spec['weight']
                explanation.append({**cell,'key':key,**spec,'percentile':rank,'reference_universe':universe+' / '+group,
                                    'reference_size':count,'eligible_reference_size':group_size})
            available = sum(e['weight'] for e in explanation if e['percentile'] is not None)
            total = sum(e['weight'] for e in explanation)
            coverage = available / total if total else 0
            # Preserve family caps. Normalize within a family, then across represented families.
            # Missing an entire family still reduces overall coverage and cannot vanish unnoticed.
            active_families = sum(w for family,w in family_weights.items() if family_available[family])
            for e in explanation:
                e['weighted_contribution'] = (e['percentile'] * e['weight'] / family_available[e['family']] * family_weights[e['family']] / active_families) if e['percentile'] is not None else None
            partial = sum(e['weighted_contribution'] for e in explanation if e['weighted_contribution'] is not None) if available else None
            required = config['required']['M'] if score=='M' else config['required_by_model'].get(row['model'],config['required_by_model']['unclassified'])[score]
            missing_required = [k for k in required if not any(e['key']==k and e['percentile'] is not None for e in explanation)]
            eligible_status = row['eligibility']['status']
            reasons = []
            if eligible_status != 'eligible': reasons += row['eligibility']['reasons']
            if not keys: reasons.append('Accounting-appropriate model inputs not yet supported')
            if not population_complete and config.get('require_complete_eligibility_reference',False): reasons.append('Intended universe eligibility coverage incomplete; provisional reference population')
            if coverage < config['minimum_weight_coverage']: reasons.append('Applicable feature-weight coverage below publication threshold')
            if missing_required: reasons.append('Missing mandatory features: '+', '.join(missing_required))
            standard = not reasons
            row['scores'][score] = {'value':round(partial,2) if standard else None,
                'partial_value':round(partial,2) if partial is not None and eligible_status=='eligible' else None,
                'classification':next((band for lower,band in config['score_bands'] if partial>=lower),None) if standard else None,
                'reference_status':'complete_confirmed_universe' if population_complete else 'confirmed_eligible_subset',
                'reference_warning':None if population_complete else 'Percentiles use every confirmed eligible company in this batch; unresolved eligibility records are excluded and retained for research',
                'status':('available' if population_complete else 'provisional_reference') if standard else 'not_eligible' if eligible_status=='not_eligible' else 'partial' if partial is not None and eligible_status=='eligible' else 'unavailable',
                'coverage':round(coverage,4),'missing_required':missing_required,'reasons':reasons,'features':explanation,
                'family_contributions':{family:sum(e['weighted_contribution'] or 0 for e in explanation if e['family']==family) for family in family_weights},
                'cap_reason':None}
            sparse=[f'{e["key"]}: {e["reference_size"]}/{e["eligible_reference_size"]}' for e in explanation if e['key'] in ('capital_adequacy','liquidity_coverage') and 0<e['reference_size']<e['eligible_reference_size']]
            if sparse:
                warning='Regulatory disclosure references cover a selected subset of eligible banks ('+'; '.join(sparse)+'). This is provisional research, not a complete bank-risk ranking.'
                row['scores'][score]['reference_warning']=' · '.join(filter(None,[row['scores'][score]['reference_warning'],warning]))
        row['discovery_signals']=discovery_signals(row,config,as_of)
        row['patterns'], near, unmet = [], [], []
        if row['eligibility']['status']=='eligible':
            for pattern in config['patterns']:
                conditions=[]
                for score,threshold in pattern['minimum'].items():
                    value = row['scores'][score]['value']
                    conditions.append({'score':score,'required':threshold,'actual':value,'gap':None if value is None else max(0,threshold-value)})
                signals=[row['discovery_signals'][key]['value'] for key in pattern.get('signals',[])]
                signals_met=all(v is True for v in signals)
                if signals_met and all(c['gap']==0 for c in conditions): row['patterns'].append(pattern['id'])
                elif conditions and signals_met and all(c['gap'] is not None and c['gap']<=config['borderline_tolerance'] for c in conditions): near.append(pattern['id'])
                unmet.append({'pattern':pattern['id'],'requirements':conditions,'signals':[{'key':key,**row['discovery_signals'][key]} for key in pattern.get('signals',[])]})
        row['borderline_patterns'] = near
        row['qualification_requirements'] = unmet
        row['queue'] = 'not_eligible' if row['eligibility']['status']=='not_eligible' else 'primary' if row['patterns'] else 'borderline' if near else 'insufficient_data' if row['eligibility']['status']=='pending' or any(row['scores'][s]['value'] is None for s in 'DVG') else 'not_shortlisted'
        row['data_confidence'] = {'coverage':{s:row['scores'][s]['coverage'] for s in 'DVMG'},'reference_population_complete':population_complete,'source_verified':False,'note':'Secondary-source inputs; complete independent manual verification pending'}
    return {'model_version':config['version'],'as_of':as_of,'universe':universe,'population_complete':population_complete,
            'freshness_policy':{'max_snapshot_age_days':config['max_market_age_days']},
            'reference_note':f'All {len(eligible)} confirmed eligible companies are included; {sum(r["eligibility"]["status"]=="pending" for r in rows)} eligibility records pending and retained outside the percentile reference.',
            'config_sha256':hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest(),
            'counts':{'total':len(rows),'eligibility':dict(Counter(r['eligibility']['status'] for r in rows)),
                      'queues':dict(Counter(r['queue'] for r in rows)), 'standard_scores':{s:sum(r['scores'][s]['value'] is not None for r in rows) for s in 'DVMG'}},
            'limitations':['Current-data research only; thresholds and weights are provisional.',
                'Scores measure relative factor strength, not probability of future returns.',
                'Equal scores across different accounting models do not imply equal absolute financial risk.',
                'Local internal use only; provider exchange-data display and redistribution rights are not certified.',
                'No historical recall, future multibagger prediction or backtesting claims.',
                'Specialized financial models without reliable inputs remain unavailable; no industrial ratios substituted.'],
            'active_patterns':[p['id'] for p in config['patterns']],'deferred_patterns':config['deferred_patterns'],'stocks':rows}
