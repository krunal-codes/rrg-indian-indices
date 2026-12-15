"""Second-issuer bounded source audit and overlap plan; no financial admission."""
from decimal import Decimal
import hashlib
import json

from audit_dvmg_tcs_window import reconstruct as source_window
from dvmg_store import ROOT,EvidenceStore,now
import import_dvmg_reviewed as reviewed

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/polycab-window'
INSTANTS={'Assets','Liabilities','EquityAttributableToOwnersOfParent'}


def reconstruct():
    manifest_path=DIRECTORY/'retrieval.json';manifest=json.loads(manifest_path.read_text())
    result=source_window(manifest,symbol='POLYCAB',isin='INE455K01017',scrip_code='542652')
    old=json.loads(reviewed.BATCH.read_text());reviewed.validate_batch(old)
    previous={r['payload']['source_concept']:r for r in old['records'] if r['entity_ref']=='pilot:POLYCAB'}
    if len(previous)!=7:raise ValueError('Unexpected existing reviewed Polycab field count')
    current=next(r for r in result['rows'] if r['period_end']=='2026-03-31')
    overlap=[]
    for c in current['comparisons']:
        prior=previous[c['concept']];p=prior['payload']
        if c['status']!='exact_match' or Decimal(p['value_inr_crore'])!=Decimal(c['primary_value_inr'])/Decimal(10000000):
            raise ValueError('Existing FY2026 value differs from recaptured source')
        if p['source_sha256']!=current['source']['sha256'] or p['source_url']!=current['source']['url']:
            raise ValueError('Different source vintage; a separate source review is required')
        instant=c['concept'] in INSTANTS
        overlap.append({'source_concept':c['concept'],'existing_reviewed_record':prior,
            'value_matches':True,'recaptured_primary_bytes_match':True,
            'verified_source_period_kind':'instant' if instant else 'annual',
            'verified_source_period_start':None if instant else current['period_start'],
            'stored_period_kind':p['period_kind'],'stored_period_start':p['period_start'],
            'scope_review_required':instant and (p['period_kind']!='instant' or p['period_start'] is not None),
            'automatic_rewrite_allowed':False})
    inputs=[]
    for path in (manifest_path,reviewed.BATCH):
        raw=path.read_bytes();inputs.append({'local_path':str(path.relative_to(ROOT)),
            'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    return {**result,'inputs':inputs,'fy2026_overlap_review':overlap,
        'overlap_summary':{'existing_values_matched':7,'existing_source_bytes_matched':7,
            'stored_balance_sheet_scope_reviews_required':sum(r['scope_review_required'] for r in overlap),
            'earlier_period_candidate_values':14,'automatic_rewrite_or_duplicate_admission':False},
        'provider_acquisition':{'calls':manifest['provider_calls'],'credits_charged':manifest['credits_charged']}}


def main():
    result=reconstruct();store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        before=store.snapshot()['logical_sha256'];visible=store.query(now(),kind='financial',entity='pilot:POLYCAB')
        matched_keys=[]
        for item in result['fy2026_overlap_review']:
            prior=item['existing_reviewed_record']
            matches=[r for r in visible if r['natural_key']==prior['natural_key'] and json.loads(r['payload_json'])==prior['payload']]
            if len(matches)!=1:raise ValueError('Existing reviewed Polycab observation missing/ambiguous')
            row=matches[0];evidence=store.evidence_at(row['observation_key'],now())
            if not any(e['role']=='original' and e['artifact_sha256']==prior['payload']['source_sha256'] for e in evidence):
                raise ValueError('Original evidence missing')
            matched_keys.append(row['observation_key'])
        if store.snapshot()['logical_sha256']!=before:raise ValueError('Source audit changed DB')
        result.update(checked_at=now(),database_logical_sha256=before,database_unchanged=True,
            existing_reviewed_observation_keys=matched_keys,
            limitations=['Selected current source bytes only; original publication and revision completeness unverified.',
                'Three annual observations span two growth intervals, not a three-year CAGR.',
                'Prior-year context unavailability is limited to the inspected machine-readable files.',
                'Existing FY2026 balance-sheet duration labels need separately timed scope review; no rewriting.',
                'This audit admits no financial facts, scope claims, scores, prices or security mappings.'])
        (DIRECTORY/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({'source_checks':result['summary'],'overlap':result['overlap_summary'],
                          'database_unchanged':True},indent=2))
    finally:store.close()


if __name__=='__main__':main()
