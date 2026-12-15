"""Validate readiness accounting and stable admission cutoffs without DB writes."""
from datetime import datetime,timedelta
import json

from dvmg_store import ROOT,EvidenceStore,now
from dvmg_readiness_matrix import DIRECTORY,matrix,write_matrix


def check(result):
    s=result['summary']
    if s['metadata_reviews_pending']+s['validated_separate_metadata_supports']!=s['observations_with_incomplete_scope']:
        raise ValueError('Metadata support accounting mismatch')
    if s['balance_scope_reviews_pending']+s['validated_separate_instant_supports']!=s['balance_scope_candidates']:
        raise ValueError('Scope candidate accounting mismatch')
    if s['definition_reviews_pending']+s['validated_separate_definition_supports']!=s['stored_definition_missing']:
        raise ValueError('Definition metadata accounting mismatch')
    if s['financial_observations']!=result['cohort_coverage_summary']['observation_counts'].get('financial',0):
        raise ValueError('Financial coverage totals differ')
    for r in result['rows']:
        if r['numeric_observations']+r['missing_value_observations']!=r['financial_observations']:
            raise ValueError('Financial value-state accounting mismatch')
        if r['phase4_ready'] or r['uniform_feature_inputs_certified']:raise ValueError('Unsupported feature readiness')
    return True


def main():
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=s.snapshot()['logical_sha256'];current=write_matrix(s,now(),DIRECTORY);check(current)
        first=json.loads((ROOT/'research/dvmg/reports/phase-3/polycab-admission/import-validation.json').read_text())
        clock=first['import_observed_at']
        cutoff=(datetime.fromisoformat(clock.replace('Z','+00:00'))-timedelta(microseconds=1)).isoformat()
        old=matrix(s,cutoff);admitted=matrix(s,clock)
        check(old);check(admitted)
        assert admitted['summary']['financial_observations']-old['summary']['financial_observations']==14
        assert admitted['summary']['validated_separate_instant_supports']-old['summary']['validated_separate_instant_supports']==3
        assert old['summary']['balance_scope_reviews_pending']-admitted['summary']['balance_scope_reviews_pending']==3
        assert s.snapshot()['logical_sha256']==before
        # These views deliberately omit cohort claims; only pilot cutoffs are compared.
        (DIRECTORY/'before-polycab-admission.json').write_text(json.dumps(old,indent=2)+'\n')
        (DIRECTORY/'at-polycab-admission.json').write_text(json.dumps(admitted,indent=2)+'\n')
        result={'checked_at':now(),'database_logical_sha256':before,'database_unchanged':True,
            'current_summary':current['summary'],'pre_polycab_cutoff':cutoff,
            'at_polycab_admission':clock,'new_financial_rows_at_boundary':14,
            'new_validated_scope_annotations_at_boundary':3,'summary_accounting_passed':True,
            'provider_calls':0,'provider_payments_inr':0}
        (DIRECTORY/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))
    finally:s.close()


if __name__=='__main__':main()
