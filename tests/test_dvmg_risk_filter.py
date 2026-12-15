import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from dvmg_risk_filter import assess

POLICY = dict(severe_debt_equity=2, debt_service_coverage=1, cash_loss_debt_equity=1,
              minimum_cash_conversion=.5, review_interest_coverage=2, review_roce=.08,
              review_debt_equity=1, other_income_ebit_fraction=.5, pe_history_multiple=1.75,
              premium_min_growth=.1, drawdown_review=.35)


def stock(**values):
    base = dict(risk_equity_cr=100, debt_equity=.2, interest_coverage=8, cfo_pat_3y=1,
                roce=.2, reported_group_pat_cr=20, reported_operating_cash_cr=25)
    base.update(values)
    return dict(model='non_financial', eligibility={'status': 'eligible', 'reasons': []},
                scores={s: {'value': 70} for s in 'DVMG'}, patterns=['quality_growth'],
                features={k: {'status': 'available', 'value': v} for k, v in base.items()})


def test_healthy_company_retained_despite_weak_price_trend():
    r = assess(stock(price_sma200=-.2), POLICY)
    assert r['status'] == 'retain' and r['candidate'] and r['timing_notes']


def test_severe_debt_service_combination_excludes():
    r = assess(stock(debt_equity=2.1, interest_coverage=.8), POLICY)
    assert r['status'] == 'exclude' and not r['candidate']
    assert r['exclusions'][0]['evidence']['interest_coverage'] == .8


def test_high_debt_alone_requires_context_not_automatic_exclusion():
    r = assess(stock(debt_equity=2.1), POLICY)
    assert r['status'] == 'review' and not r['exclusions']


def test_cash_losses_and_leverage_exclude_but_cash_loss_alone_does_not():
    values = dict(risk_cfo_sum_3y=-10, risk_pat_sum_3y=30)
    assert assess(stock(debt_equity=1.1, **values), POLICY)['status'] == 'exclude'
    assert assess(stock(**values), POLICY)['status'] == 'retain'


def test_missing_required_evidence_is_review_not_clearance():
    r = stock()
    r['scores']['D']['value'] = None
    assert assess(r, POLICY)['status'] == 'review'


def test_financials_do_not_use_industrial_debt_rules():
    r = stock(debt_equity=10, interest_coverage=.1, risk_equity_cr=-100)
    r['model'] = 'bank'
    result = assess(r, POLICY)
    assert result['status'] == 'review' and not result['exclusions']


def test_expensive_fast_growth_is_not_rejected_by_pe_alone():
    assert assess(stock(historical_pe_5y=2, eps_cagr_3y=.3), POLICY)['status'] == 'retain'
    assert assess(stock(historical_pe_5y=2, eps_cagr_3y=.05), POLICY)['status'] == 'review'


def test_nonpositive_equity_excludes_even_when_debt_ratio_unavailable():
    r = stock(risk_equity_cr=0)
    r['features']['debt_equity'] = {'value': None, 'status': 'invalid_ratio'}
    assert assess(r, POLICY)['status'] == 'exclude'


def test_stale_numeric_value_cannot_trigger_exclusion():
    r = stock(risk_equity_cr=-100)
    r['features']['risk_equity_cr']['status'] = 'stale'
    result = assess(r, POLICY)
    assert result['status'] == 'review' and not result['exclusions']


def test_high_relative_scores_do_not_clear_weak_absolute_profitability():
    r=stock(roce=.02)
    for score in r['scores'].values():score['value']=95
    result=assess(r,POLICY)
    assert result['status']=='review' and any(x['rule']=='low_roce' for x in result['review_reasons'])


def test_explicit_pledge_flag_requires_review_without_inventing_zero_for_others():
    r=stock();r['ownership_context']={'flagged_pledge_pct':42.8,'flagged_promoter_change_pp':None}
    assert assess(r,POLICY)['status']=='review'
    r['ownership_context']={'flagged_pledge_pct':None,'flagged_promoter_change_pp':None}
    assert assess(r,POLICY)['status']=='retain'


def test_upside_route_and_growth_cannot_override_severe_financial_risk():
    r=stock(debt_equity=3,interest_coverage=.5)
    r['scores']['G']['value']=99
    result=assess(r,POLICY)
    assert result['status']=='exclude' and not result['candidate'] and result['upside_routes']
