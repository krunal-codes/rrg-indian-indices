"""Current financial risk checks; separate from the four factor scores.

Thresholds are disclosed research rules, not calibrated loss probabilities.
Missing evidence never constitutes risk clearance. Price weakness alone does
not exclude a fundamentally sound company.
"""
from dvmg_current_engine import number


def assess(row, policy):
    features = row['features']
    def value(key):
        cell = features.get(key, {})
        return cell.get('value') if cell.get('status') == 'available' and number(cell.get('value')) else None
    excluded, review, timing = [], [], []
    def add(target, key, explanation, **evidence):
        target.append({'rule': key, 'explanation': explanation, 'evidence': evidence})
    if row['eligibility']['status'] == 'not_eligible':
        add(excluded, 'eligibility', '; '.join(row['eligibility']['reasons']))
    elif row['eligibility']['status'] != 'eligible':
        add(review, 'eligibility_unresolved', '; '.join(row['eligibility']['reasons']))
    industrial = row['model'] == 'non_financial'
    ownership=row.get('ownership_context') or {}
    pledge=ownership.get('flagged_pledge_pct')
    if number(pledge) and pledge>0:
        add(review,'promoter_pledge_flag','Screener explicitly flags promoter pledging; verify the underlying filing and funding risk before relying on the scores.', flagged_pledge_pct=pledge)
    holding_change=ownership.get('flagged_promoter_change_pp')
    if number(holding_change) and holding_change<=-policy.get('promoter_decline_review_pp',2):
        add(review,'promoter_holding_change','Screener flags a material quarter-on-quarter promoter holding decline. Investigate the transaction and share-count effects.', change_percentage_points=holding_change)
    equity = value('risk_equity_cr')
    debt, coverage = value('debt_equity'), value('interest_coverage')
    cash_conversion = value('cfo_pat_3y')
    if industrial and equity is not None and equity <= 0:
        add(excluded, 'nonpositive_equity', 'Reported capital plus reserves is nonpositive.', equity_cr=equity)
    if industrial and debt is not None and coverage is not None and debt >= policy['severe_debt_equity'] and coverage < policy['debt_service_coverage']:
        add(excluded, 'debt_service_stress', 'High leverage and operating EBIT below interest expense occur together.', debt_equity=debt, interest_coverage=coverage)
    if industrial and debt is not None and debt >= policy['cash_loss_debt_equity']:
        cash, profit = value('risk_cfo_sum_3y'), value('risk_pat_sum_3y')
        if cash is not None and profit is not None and cash <= 0 < profit:
            add(excluded, 'cash_earnings_and_leverage', 'Three-year operating cash flow is nonpositive despite positive cumulative reported profit, with material leverage.', cfo_3y_cr=cash, pat_3y_cr=profit, debt_equity=debt)
        if value('risk_loss_years_3y') == 3:
            add(excluded, 'persistent_losses_and_leverage', 'Three consecutive annual losses and material leverage require exclusion from the investable shortlist.', loss_years=3, debt_equity=debt)
    if industrial:
        if equity is None or debt is None:
            add(review, 'missing_balance_risk', 'Current positive equity and a valid leverage denominator have not both been established.')
        for key, threshold, rule, explanation in [
            ('cfo_pat_3y', policy['minimum_cash_conversion'], 'weak_cash_conversion', 'Three-year cash conversion is below the research threshold.'),
            ('interest_coverage', policy['review_interest_coverage'], 'thin_interest_cover', 'Operating interest cover is thin.'),
            ('roce', policy['review_roce'], 'low_roce', 'Latest ROCE is below the research reference.')]:
            observed = value(key)
            if observed is not None and observed < threshold:
                add(review, rule, explanation, value=observed, threshold=threshold)
        for key in ('reported_group_pat_cr', 'reported_operating_cash_cr'):
            observed = value(key)
            if observed is not None and observed < 0:
                add(review, key, 'Latest annual reported profit or operating cash flow is negative.', value=observed)
        if debt is not None and debt > policy['review_debt_equity']:
            add(review, 'leverage_review', 'Leverage requires company and industry context.', debt_equity=debt)
        other, ebit = value('risk_other_income_cr'), value('risk_ebit_cr')
        if other is not None and ebit is not None and other > max(0, ebit) * policy['other_income_ebit_fraction']:
            add(review, 'other_income_dependency', 'Other income is material relative to operating EBIT; reported earnings need review.', other_income_cr=other, operating_ebit_cr=ebit)
    else:
        add(review, 'specialized_risk_inputs', 'Permitted source outputs do not establish complete accounting-appropriate financial risk coverage; no industrial risk rules substituted.')
    for score in ('D', 'V', 'G'):
        if row['scores'][score]['value'] is None:
            add(review, 'incomplete_' + score, score + ' evidence is insufficient for a standard score.')
    pe_premium, eps_growth = value('historical_pe_5y'), value('eps_cagr_3y')
    if industrial and pe_premium is not None and eps_growth is not None and pe_premium > policy['pe_history_multiple'] and eps_growth < policy['premium_min_growth']:
        add(review, 'valuation_growth_mismatch', 'PE is well above its five-year year-end median while historical EPS growth is modest; investigate sustainability.', pe_to_history=pe_premium, eps_cagr_3y=eps_growth)
    if value('price_sma200') is not None and value('price_sma200') < 0:
        add(timing, 'below_sma200', 'Price is below its 200-day average. Timing caution only; not a fundamental exclusion.')
    if row['scores']['M']['value'] is None:
        add(timing, 'momentum_unavailable', 'Momentum history is incomplete or stale; entry timing cannot be assessed by this profile.')
    liquidity=row.get('liquidity_review') or {}
    if liquidity.get('observed_sessions',0)>=40 and liquidity.get('zero_volume_sessions',0)>=policy.get('zero_volume_review_sessions',6):
        add(review, 'illiquidity', 'Repeated zero-volume observations require liquidity review; no suspension is inferred.', zero_volume_sessions=liquidity['zero_volume_sessions'])
    if value('risk_drawdown') is not None and value('risk_drawdown') < -policy['drawdown_review']:
        add(timing, 'drawdown', 'The observed price history has a material drawdown; size and timing require care.', drawdown=value('risk_drawdown'))
    status = 'exclude' if excluded else 'review' if review else 'retain'
    return {'status': status, 'exclusions': excluded, 'review_reasons': review, 'timing_notes': timing,
            'upside_routes': row.get('patterns', []), 'candidate': status == 'retain' and bool(row.get('patterns')),
            'interpretation': 'Retained means no configured exclusion or review trigger was detected in available evidence; it is not a safety certification or buy instruction.'}


def apply_risk_filter(payload, policy):
    for row in payload['stocks']:
        row['selection'] = assess(row, policy)
    payload['selection_counts'] = {status: sum(r['selection']['status'] == status for r in payload['stocks'])
                                   for status in ('retain', 'review', 'exclude')}
    payload['selection_counts']['candidates'] = sum(r['selection']['candidate'] for r in payload['stocks'])
    payload['risk_policy'] = policy
    return payload
