"""Synthetic tests for current issuer policy-break protections."""
import hashlib,json,copy,sys
from pathlib import Path
from types import SimpleNamespace
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_lender_comparability as comparability


@pytest.fixture
def reviewed(tmp_path,monkeypatch):
    raw=b'Synthetic Bank Investments changed April 1, 2024. Prior financial year not comparable.'
    claim={'symbol':'TEST','isin':'TESTISIN','review_status':'visual_page_reviewed','statement_basis':'standalone',
        'effect':'withhold_cross_policy_growth','observed_date':'2026-12-12','pdf_page':1,
        'page_guards':['Investments changed','Prior financial year not comparable'],
        'effective_date_anchor':'April 1, 2024','effective_date':'2024-04-01','note':'Issuer explicitly states a policy break; cross-boundary growth withheld',
        'source_url':'https://example.invalid/synthetic-fixture'}
    for key,content in [('pdf',b'synthetic'),('text',raw),('render',b'synthetic review')]:
        (tmp_path/key).write_bytes(content);claim[key]={'path':key,'sha256':hashlib.sha256(content).hexdigest()}
    def save(c=claim):
        path=tmp_path/'claims.json';path.write_text(json.dumps({'claims':[c]}));return comparability.sha(path)
    monkeypatch.setattr(comparability.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=raw))
    return tmp_path,claim,save


def run(features,base,pin,**changes):
    return comparability.apply_comparability(features,base,symbol=changes.get('symbol','TEST'),isin=changes.get('isin','TESTISIN'),as_of=changes.get('as_of','2026-12-12'),expected_sha256=pin)


def test_cross_policy_growth_withheld_but_latest_yoy_raw_values_and_D_preserved(reviewed):
    base,c,save=reviewed
    cross={'reporting_basis':'standalone','value':.3,'status':'available','observation_periods':['2024-03-31','2025-03-31','2026-03-31']}
    recent={'reporting_basis':'standalone','value':.2,'status':'available','observation_periods':['2025-03-31','2026-03-31']}
    f={'lender_nii_acceleration':copy.deepcopy(cross),'lender_pat_acceleration':copy.deepcopy(cross),
       'lender_nii_consistency':copy.deepcopy(cross),'lender_nii_yoy':copy.deepcopy(recent),'lender_consistency':copy.deepcopy(cross)}
    assert run(f,base,save())
    for key in ['lender_nii_acceleration','lender_pat_acceleration','lender_nii_consistency']:
        assert f[key]['value'] is None and f[key]['reported_value']==.3 and f[key]['status']=='non_comparable'
        assert f[key]['comparability_source_url'].endswith('#page=1')
    assert f['lender_nii_yoy']==recent and f['lender_consistency']==cross


@pytest.mark.parametrize('field,value',[
    ('isin','WRONG'),('review_status','pending'),('statement_basis','unknown'),('effect','backcast'),
    ('effective_date','2025-04-01'),('effective_date_anchor','April 2, 2024'),('pdf_page',2),('page_guards',['missing statement'])])
def test_invalid_or_unsupported_review_never_changes_inputs(reviewed,field,value):
    base,c,save=reviewed;c[field]=value
    with pytest.raises(ValueError):run({},base,save())


def test_no_backdating_no_changed_claims_and_no_scope_leak(reviewed):
    base,c,save=reviewed;pin=save()
    with pytest.raises(ValueError,match='backdating'):run({},base,pin,as_of='2026-12-11')
    with pytest.raises(ValueError,match='unpinned'):run({},base,'wrong')
    assert run({},base,pin,symbol='UNREVIEWED')==[]
    (base/c['render']['path']).write_bytes(b'changed')
    with pytest.raises(ValueError,match='changed'):run({},base,pin)


def test_different_statement_scope_never_excluded(reviewed):
    base,c,save=reviewed
    features={'lender_pat_yoy':{'value':.1,'status':'available','reporting_basis':'consolidated','observation_periods':['2024-03-31','2025-03-31']}}
    before=copy.deepcopy(features)
    with pytest.raises(ValueError,match='basis mismatch'):run(features,base,save())
    assert features==before

def test_long_term_window_excluded_and_missing_not_promoted(reviewed):
    base,c,save=reviewed
    f={'lender_nii_cagr_3y':{'value':.1,'status':'available','reporting_basis':'standalone','observation_periods':['2023-03-31','2024-03-31','2025-03-31','2026-03-31']},
       'lender_pat_cagr_3y':{'value':None,'status':'missing','reporting_basis':'standalone','observation_periods':['2024-03-31','2025-03-31','2026-03-31']}}
    before=copy.deepcopy(f['lender_pat_cagr_3y']);run(f,base,save())
    assert f['lender_nii_cagr_3y']['value'] is None
    assert f['lender_pat_cagr_3y']==before


def test_consolidated_claim_needs_explicit_source_perimeter(reviewed,monkeypatch):
    base,c,save=reviewed;c['statement_basis']='consolidated'
    features={'lender_pat_acceleration':{'value':.1,'status':'available','reporting_basis':'consolidated','observation_periods':['2024-03-31','2025-03-31','2026-03-31']}}
    with pytest.raises(ValueError,match='consolidated perimeter'):run(features,base,save())
    raw=(base/c['text']['path']).read_bytes()+b' The above consolidated financial results of Synthetic Bank and its subsidiary.'
    (base/c['text']['path']).write_bytes(raw);c['text']['sha256']=hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(comparability.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=raw))
    c['scope_anchor']='The above consolidated financial results of Synthetic Bank and its subsidiary.'
    run(features,base,save())
    assert features['lender_pat_acceleration']['status']=='non_comparable'
    wrong={'lender_pat_acceleration':{'value':.1,'status':'available','reporting_basis':'standalone'}}
    with pytest.raises(ValueError,match='basis mismatch'):run(wrong,base,save())


@pytest.fixture
def annual_reviewed(reviewed,monkeypatch):
    base,c,save=reviewed
    raw=(base/c['text']['path']).read_bytes()+b' Annual statements March 31, 2025 and March 31, 2026.'
    (base/c['text']['path']).write_bytes(raw);c['text']['sha256']=hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(comparability.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=raw))
    c.update(effect='withhold_reviewed_annual_comparison',annual_comparison=['2025-03-31','2026-03-31'],
        annual_period_anchors={'2025-03-31':'March 31, 2025','2026-03-31':'March 31, 2026'})
    return base,c,save


def test_reviewed_annual_pair_blocks_latest_growth_but_preserves_observations(annual_reviewed):
    base,c,save=annual_reviewed
    recent={'value':.2,'status':'available','reporting_basis':'standalone','observation_periods':['2025-03-31','2026-03-31']}
    old={'value':.1,'status':'available','reporting_basis':'standalone','observation_periods':['2024-03-31','2025-03-31']}
    f={'lender_nii_yoy':copy.deepcopy(recent),'lender_pat_yoy':copy.deepcopy(old),'lender_nii_cr':copy.deepcopy(recent)}
    run(f,base,save())
    assert f['lender_nii_yoy']['value'] is None and f['lender_nii_yoy']['reported_value']==.2
    assert f['lender_pat_yoy']==old and f['lender_nii_cr']==recent


@pytest.mark.parametrize('field,value',[
    ('annual_comparison',['2026-03-31','2025-03-31']),
    ('annual_comparison',['2024-03-31','2026-03-31']),
    ('annual_comparison',['2025-03-31','2025-03-31']),
    ('annual_comparison',['2026-03-31','2027-03-31']),
    ('annual_period_anchors',{'2025-03-31':'March 31, 2024','2026-03-31':'March 31, 2026'}),
    ('annual_period_anchors',{})])
def test_unbound_annual_pair_is_rejected(annual_reviewed,field,value):
    base,c,save=annual_reviewed;c[field]=value
    with pytest.raises(ValueError):run({},base,save())


def test_latest_annual_note_updates_blocked_provenance_without_losing_derived_value(annual_reviewed):
    base,c,save=annual_reviewed
    cell={'value':None,'reported_value':-.1,'status':'non_comparable','reporting_basis':'standalone',
        'observation_periods':['2024-03-31','2025-03-31','2026-03-31'],'reason':'Previous policy review'}
    f={'lender_nii_acceleration':cell};run(f,base,save())
    assert cell['reported_value']==-.1 and cell['reason']==c['note']


def test_duplicate_effect_does_not_silently_repeat_review(annual_reviewed):
    base,c,save=annual_reviewed;save()
    (base/'claims.json').write_text(json.dumps({'claims':[c,c]}))
    with pytest.raises(ValueError,match='Duplicate'):run({},base,comparability.sha(base/'claims.json'))
