"""Synthetic unit fixtures only. Production snapshots use preserved source responses."""
import copy
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_current_engine import CONFIG, calculate, eligibility, percentile, ratio, growth, deduplicate, validate_config
from build_dvmg_current import period, contiguous, statement


def config():return json.loads(CONFIG.read_text())


def company(i, **changes):
    c=config()
    row={'symbol':f'TEST{i}','name':'Synthetic unit fixture','isin':f'TESTISIN{i}', 'security_type':'company','exchange':'NSE','model':'non_financial','industry':'Synthetic peers',
         'market_cap_cr':1000,'market_cap_cr_as_of':'2026-12-11','annual_revenue_cr':500,'annual_revenue_cr_as_of':'2026-03-31','annual_months':12,
         'features':{k:{'value':i+1,'status':'available','source':'Synthetic test fixture only'} for k in c['features']}}
    row.update(changes);return row


def test_config_matches_user_gates_and_all_family_sums():validate_config(config())


def test_exact_tie_percentile_and_lower_direction():
    values={'a':1,'b':2,'c':2,'d':4,'e':5}
    assert percentile(values)=={'a':0,'b':37.5,'c':37.5,'d':75,'e':100}
    assert percentile(values,'lower')['b']==62.5


def test_singleton_invalid_values_and_short_reference():
    assert percentile({'a':1},minimum=1)=={'a':None}
    assert all(v is None for v in percentile({'a':1,'b':None,'c':float('nan'),'d':True}).values())
    assert set(percentile(dict.fromkeys('abcde',2)).values())=={50}


@pytest.mark.parametrize('value',[None, True, float('nan'),float('inf'),-1,0,1e-12])
def test_unsafe_denominators_unavailable(value):assert ratio(100,value) is None


@pytest.mark.parametrize('start',[None,0,-10,1e-12])
def test_growth_invalid_or_low_base(start):assert growth(100,start,3,scale=100) is None


def test_no_conventional_cagr_on_loss_to_profit():assert growth(100,-50,3) is None


def test_thresholds_inclusive_and_annual_required():
    r=company(1,market_cap_cr=500,annual_revenue_cr=100)
    assert eligibility(r,config(),'2026-12-12')['status']=='eligible'
    assert eligibility({**r,'annual_months':3},config(),'2026-12-12')['status']=='pending'
    assert eligibility({**r,'annual_revenue_cr':99},config(),'2026-12-12')['status']=='not_eligible'


@pytest.mark.parametrize('changes',[{'market_cap_cr':None},{'annual_revenue_cr':None},{'market_cap_cr_as_of':'2026-10-01'},{'market_cap_cr_as_of':'2027-01-01'},{'isin':None}])
def test_missing_stale_future_and_identity_are_pending(changes):
    assert eligibility(company(1,**changes),config(),'2026-12-12')['status']=='pending'


def test_non_company_is_ineligible():
    assert eligibility(company(1,security_type='ETF'),config(),'2026-12-12')['status']=='not_eligible'


def test_missing_eligibility_does_not_change_population_silently():
    rows=[company(i) for i in range(7)];rows[-1]['annual_revenue_cr']=None
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    assert not out['population_complete']
    assert all(s['scores']['D']['reference_status']=='confirmed_eligible_subset' for s in out['stocks'])
    assert sum(s['scores']['D']['value'] is not None for s in out['stocks'])==6
    assert out['counts']['eligibility']['pending']==1
    strict=config();strict['require_complete_eligibility_reference']=True
    held=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture',config=strict)
    assert all(s['scores']['D']['value'] is None for s in held['stocks'])


def test_market_cap_has_no_score_bias_and_score_changes_are_independent():
    rows=[company(i) for i in range(7)]
    a=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    rows[2]['market_cap_cr']=100000
    rows[2]['features']['quarter_eps_yoy']['value']=100
    b=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    assert [s['scores']['D'] for s in a['stocks']]==[s['scores']['D'] for s in b['stocks']]
    assert [s['scores']['V'] for s in a['stocks']]==[s['scores']['V'] for s in b['stocks']]
    assert set(b['stocks'][0]['scores'])==set('DVMG')


def test_negative_multiples_never_attractive():
    rows=[company(i) for i in range(7)];rows[0]['features']['pe']['value']=-5
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    row=out['stocks'][0]
    feature=next(f for f in row['scores']['V']['features'] if f['key']=='pe')
    assert feature['percentile'] is None
    assert row['scores']['V']['value'] is None


def test_family_weights_and_explanations_reconcile():
    out=calculate([company(i) for i in range(7)],as_of='2026-12-12',universe='Synthetic unit fixture')
    for row in out['stocks']:
        for score in row['scores'].values():
            if score['value'] is not None:
                assert round(sum(f['weighted_contribution'] or 0 for f in score['features']),2)==score['value']
                assert round(sum(score['family_contributions'].values()),2)==score['value']


def test_mandatory_feature_missing_prevents_score_despite_high_coverage():
    rows=[company(i) for i in range(7)];rows[0]['features']['cfo_pat_3y']['value']=None
    row=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')['stocks'][0]
    assert row['scores']['D']['coverage']==.85
    assert row['scores']['D']['value'] is None
    assert row['scores']['D']['partial_value'] is not None
    assert row['queue']=='insufficient_data'


def test_financial_models_do_not_fall_back_to_industrial_metrics():
    rows=[company(i,model='life_insurer') for i in range(7)]
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    assert all(s['scores']['D']['value'] is None and not s['scores']['D']['features'] for s in out['stocks'])
    assert all(s['scores']['M']['value'] is not None for s in out['stocks'])


def test_exact_isin_duplicate_and_conflict_handling():
    a=company(1);b={**copy.deepcopy(a),'symbol':'TEST1B','exchange':'BSE'}
    assert len(deduplicate([a,b]))==1
    assert not deduplicate([a,b])[0].get('identity_conflict')
    b['annual_revenue_cr']=99
    assert deduplicate([a,b])[0]['identity_conflict']


def test_reproducible_and_no_input_mutation():
    rows=[company(i) for i in range(7)];original=copy.deepcopy(rows)
    one=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    two=calculate(list(reversed(rows)),as_of='2026-12-12',universe='Synthetic unit fixture')
    assert one==two
    assert rows==original


def test_nonstandard_periods_not_silently_annualized():
    assert period('Mar 2024 15m') is None
    assert period('Dec 2022 (S)') is None
    assert period('Mar 2026')=='2026-03-31'
    assert not contiguous(['2024-03-31','2026-03-31'])


def test_unreviewed_fixed_gate_change_rejected():
    c=config();c['eligibility']['market_cap_cr']=100
    with pytest.raises(ValueError):validate_config(c)


def test_duplicate_metrics_or_excess_weights_rejected():
    c=config();c['models']['non_financial']['D'].append('roce')
    with pytest.raises(ValueError):validate_config(c)


def test_insurance_models_use_business_description_not_generic_insurer_default():
    from build_dvmg_current import choose_model
    assert choose_model({'company_type':'insurer','name':'SBI Life Insurance Company','nse_symbol':'SBILIFE'},'Insurance')=='life_insurer'
    assert choose_model({'company_type':'insurer','name':'Unclassified insurer','nse_symbol':'TEST'},'Insurance')=='other_financial'


def test_or_patterns_deduplicate_and_never_require_momentum_for_fundamentals():
    c=config();c['patterns']=[{'id':'route_one','minimum':{'D':0,'G':0}},{'id':'route_two','minimum':{'D':0,'G':0}}]
    rows=[company(i) for i in range(7)]
    for r in rows:
        for key in c['momentum']:r['features'][key]['value']=None
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture',config=c)
    assert out['counts']['queues']['primary']==7
    assert all(r['patterns']==['route_one','route_two'] and r['scores']['M']['value'] is None for r in out['stocks'])


def test_borderline_exact_gap_and_not_zero_fill():
    rows=[company(i) for i in range(7)]
    first=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')['stocks'][0]
    c=config();c['patterns']=[{'id':'near','minimum':{'D':first['scores']['D']['value']+2}}]
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture',config=c)['stocks'][0]
    assert out['queue']=='borderline'
    assert out['qualification_requirements'][0]['requirements'][0]['gap']==2


def test_future_feature_period_is_withheld_without_rewriting_input():
    rows=[company(i) for i in range(7)]
    rows[0]['features']['roce']['period_end']='2027-03-31'
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    feature=next(f for f in out['stocks'][0]['scores']['D']['features'] if f['key']=='roce')
    assert feature['status']=='future_dated' and feature['percentile'] is None
    assert rows[0]['features']['roce']['value']==1


def test_regulatory_nbfc_tag_does_not_force_investment_holdings_into_lending_model():
    from build_dvmg_current import choose_model
    assert choose_model({'company_type':'nbfc','business_industry':'Holding Company','name':'Synthetic holding','nse_symbol':'TEST'},'Financial Services')=='other_financial'
    assert choose_model({'company_type':'nbfc','business_industry':'Investment Company','name':'Synthetic investor','nse_symbol':'TEST'},'Financial Services')=='other_financial'


def test_specialized_activity_overrides_broad_regulatory_nbfc_tag():
    from build_dvmg_current import choose_model
    q={'company_type':'nbfc','name':'Synthetic financial','nse_symbol':'TEST'}
    assert choose_model(q,'Asset Management')=='amc'
    assert choose_model(q,'Stock Broking')=='broker'
    assert choose_model(q,'Non Banking Financial Company')=='nbfc'


def test_negative_industrial_leverage_never_ranks_as_strong_balance_sheet():
    rows=[company(i) for i in range(7)]
    rows[0]['features']['debt_equity']['value']=-2
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')['stocks'][0]
    feature=next(f for f in out['scores']['D']['features'] if f['key']=='debt_equity')
    assert feature['percentile'] is None


def test_same_model_industry_median_excludes_target():
    rows=[company(i) for i in range(7)]
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')['stocks'][0]
    feature=next(f for f in out['scores']['V']['features'] if f['key']=='industry_pe')
    assert feature['industry_median']==4.5
    assert feature['value']==pytest.approx(1/4.5)


def test_fundamental_reference_models_are_separate_but_momentum_is_common():
    rows=[company(i,model='bank' if i<3 else 'non_financial') for i in range(7)]
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')
    assert all(r['scores']['D']['value'] is None for r in out['stocks'])
    assert all(r['scores']['M']['value'] is not None for r in out['stocks'])
    assert all(r['scores']['M']['features'][0]['reference_size']==7 for r in out['stocks'])


def test_statement_preserves_explicit_standalone_and_partial_data(tmp_path,monkeypatch):
    import build_dvmg_current as adapter
    monkeypatch.setattr(adapter,'RAW',tmp_path)
    source={'status':'partial','data':{'symbol':'TEST','financial_type':'standalone','units':'₹ Cr unless the label says % or days','years':['Mar 2026'],'rows':[{'label':'Sales','values':[100]}]},'warnings':['Consolidated unavailable; standalone served']}
    (tmp_path/'TEST-profit_loss.json').write_text(json.dumps(source))
    values,_,raw=adapter.statement('TEST','profit_loss')
    assert values['Sales']['2026-03-31']==100
    assert raw['warnings']==source['warnings']
    source['data']['symbol']='ALIAS'
    (tmp_path/'TEST-profit_loss.json').write_text(json.dumps(source))
    assert adapter.statement('TEST','profit_loss')[0]=={}


def test_source_quality_flags_withhold_only_the_flagged_period(tmp_path,monkeypatch):
    import build_dvmg_current as adapter
    monkeypatch.setattr(adapter,'RAW',tmp_path)
    source={'status':'ok','data':{'symbol':'TEST','financial_type':'consolidated','units':'₹ Cr unless the label says % or days','years':['Mar 2025','Mar 2026'],'rows':[{'label':'Debtor Days','values':[90,1400],'data_quality_flag':True,'flags':[{'period':'Mar 2026','value':1400,'data_quality_flag':True,'reason':'Source review needed'}]}]}}
    (tmp_path/'TEST-ratios.json').write_text(json.dumps(source))
    values,_,raw=adapter.statement('TEST','ratios')
    assert values['Debtor Days']=={'2025-03-31':90,'2026-03-31':None}
    assert raw['data']['rows'][0]['values']==[90,1400]


def test_raw_leverage_never_zero_fills_missing_equity_components():
    from build_dvmg_current import validated_leverage
    date='2026-03-31'
    balance={'Equity Capital':{date:10},'Borrowings':{date:5}}
    assert validated_leverage(balance,date)['value'] is None
    balance['Reserves']={date:0}
    assert validated_leverage(balance,date)['value']==.5
    balance['Borrowings'][date]=0
    assert validated_leverage(balance,date)['value']==0
    balance['Reserves'][date]=-20
    assert validated_leverage(balance,date)['status']=='invalid_ratio'


def test_family_cap_rejects_redundant_weight_shift_even_when_total_is_100():
    c=config();c['features']['roce']['weight']+=5;c['features']['dilution']['weight']-=4;c['features']['interest_coverage']['weight']-=1
    with pytest.raises(ValueError,match='family'):validate_config(c)


def test_config_refuses_unknown_direction_and_nonfinite_weight():
    c=config();c['features']['pe']['direction']='cheap'
    with pytest.raises(ValueError):validate_config(c)
    c=config();c['features']['pe']['weight']=float('nan')
    with pytest.raises(ValueError):validate_config(c)


def test_stale_quarter_is_not_ranked_as_current_growth():
    rows=[company(i) for i in range(7)]
    rows[0]['features']['quarter_sales_yoy'].update({'period_end':'2024-09-30','freshness_kind':'quarterly'})
    out=calculate(rows,as_of='2026-12-12',universe='Synthetic unit fixture')['stocks'][0]
    feature=next(f for f in out['scores']['G']['features'] if f['key']=='quarter_sales_yoy')
    assert feature['status']=='stale' and feature['percentile'] is None and feature['reported_value']==1


def turnaround_fixture():
    row=company(0)
    row['features']={}
    for key,old,new in [('pat',-10,4),('cfo',-5,10),('roce',-.01,.08),('margin',-.1,.05),('leverage',2,1)]:
        row['features']['signal_'+key]={'value':new-old,'previous_value':old,'current_value':new,'status':'available','period_end':'2026-03-31','freshness_kind':'annual'}
    return row


def test_turnaround_can_qualify_without_scores_or_positive_historical_cagr():
    r=calculate([turnaround_fixture()],as_of='2026-12-12',universe='unit')['stocks'][0]
    assert r['patterns']==['financial_turnaround'] and r['queue']=='primary'
    assert all(r['scores'][s]['value'] is None for s in 'DVMG')


@pytest.mark.parametrize('key',['signal_cfo','signal_pat','signal_roce','signal_margin','signal_leverage'])
def test_turnaround_missing_or_stale_evidence_never_means_zero_or_met(key):
    row=turnaround_fixture();row['features'][key]['period_end']='2020-03-31'
    r=calculate([row],as_of='2026-12-12',universe='unit')['stocks'][0]
    assert 'financial_turnaround' not in r['patterns']


def test_financial_business_cannot_use_industrial_turnaround_route():
    row=turnaround_fixture();row['model']='bank'
    r=calculate([row],as_of='2026-12-12',universe='unit')['stocks'][0]
    assert 'financial_turnaround' not in r['patterns']


def test_routes_do_not_change_scores_and_stale_stage_is_unknown():
    rows=[company(i) for i in range(8)]
    c=config();other=copy.deepcopy(c);other['patterns']=[]
    a=calculate(copy.deepcopy(rows),as_of='2026-12-12',universe='unit',config=c)
    b=calculate(copy.deepcopy(rows),as_of='2026-12-12',universe='unit',config=other)
    assert [r['scores'] for r in a['stocks']]==[r['scores'] for r in b['stocks']]
    assert all(r['discovery_signals']['fresh_stage2']['value'] is None for r in a['stocks'])
