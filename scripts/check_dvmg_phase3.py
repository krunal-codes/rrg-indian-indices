"""One offline current-store check, with historical batch validation and replay.

Leaves older reports unchanged and writes only a new consolidated check report.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import ROOT,EvidenceStore,canonical,now,rebuild,utc
import import_dvmg_reviewed as reviewed
import dvmg_identity_events as identity
import dvmg_series_sessions as sessions
import dvmg_session_window as window
import dvmg_renamed_issuer as rename
import dvmg_publication_lineage as publication
import audit_dvmg_tcs_window as tcs_window
import import_dvmg_tcs_window as tcs_admission
from audit_dvmg_tcs_admission import check as check_tcs_admission
from dvmg_tcs_reconciliation import reconciliation_view
import audit_dvmg_tcs_definitions as definitions
import dvmg_tcs_definition_claims as definition_admission
from audit_dvmg_tcs_definition_admission import check as check_definition_admission
import audit_dvmg_polycab_window as polycab_window
import dvmg_polycab_admission as polycab_admission
from audit_dvmg_polycab_admission import check as check_polycab_admission
from dvmg_coverage_ledger import DIRECTORY,write_ledger
from dvmg_readiness_matrix import DIRECTORY as READINESS_DIRECTORY,write_matrix
from audit_dvmg_readiness_matrix import check as check_readiness
import dvmg_bse_scope as bse_scope
from audit_dvmg_bse_scope import check as check_bse_scope
import dvmg_idea_scope as idea_scope
from audit_dvmg_idea_scope import check as check_idea_scope
import dvmg_indhotel_scope as indhotel_scope
from audit_dvmg_indhotel_scope import check as check_indhotel_scope
from dvmg_remaining_scope import ISSUERS as SCOPE_ISSUERS
from dvmg_metadata_inventory import write_inventory
from dvmg_definition_inventory import write_inventory as write_definition_inventory
import dvmg_apar_annual_metadata as apar_annual_metadata
import dvmg_apar_annual_definitions as apar_annual_definitions
import dvmg_apar_quarterly_definitions as apar_quarterly_definitions
import dvmg_bajfinance_definitions as bajfinance_definitions
from audit_dvmg_apar_definition_admission import check as check_apar_definition
import dvmg_apar_quarterly_metadata as apar_quarterly_metadata
import dvmg_hdfc_metadata as hdfc_metadata
import dvmg_kei_metadata as kei_metadata
import dvmg_polycab_metadata as polycab_metadata
import dvmg_rec_metadata as rec_metadata
import dvmg_suzlon_metadata as suzlon_metadata
from audit_dvmg_apar_metadata_admission import check as check_apar_metadata


BATCHES=[('reviewed_financials',reviewed,reviewed.validate_batch,reviewed.import_batch),
    ('identity_claims',identity,identity.validate,identity.admit),
    ('sampled_sessions',sessions,sessions.validate,sessions.admit),
    ('bounded_window',window,window.validate,window.admit),
    ('renamed_issuer',rename,rename.validate,rename.admit),
    ('publication_lineage',publication,publication.validate,publication.admit),
    ('tcs_financial_window',tcs_admission,tcs_admission.validate_batch,tcs_admission.import_batch),
    ('tcs_definition_claims',definition_admission,definition_admission.validate_batch,definition_admission.import_batch),
    ('polycab_financial_window',polycab_admission,polycab_admission.validate_batch,polycab_admission.import_batch),
    ('bse_scope_claims',bse_scope,bse_scope.validate_batch,bse_scope.import_batch),
    ('idea_scope_claims',idea_scope,idea_scope.validate_batch,idea_scope.import_batch),
    ('indhotel_scope_claims',indhotel_scope,indhotel_scope.validate_batch,indhotel_scope.import_batch)]
BATCHES += [(symbol.lower()+'_scope_claims',module,module.validate_batch,module.import_batch)
    for symbol,module in SCOPE_ISSUERS.items()]
BATCHES.append(('apar_annual_metadata',apar_annual_metadata,apar_annual_metadata.validate_batch,apar_annual_metadata.import_batch))
BATCHES.append(('apar_annual_definitions',apar_annual_definitions,apar_annual_definitions.validate_batch,apar_annual_definitions.import_batch))
BATCHES.append(('apar_quarterly_definitions',apar_quarterly_definitions,apar_quarterly_definitions.validate_batch,apar_quarterly_definitions.import_batch))
BATCHES.append(('bajfinance_definitions',bajfinance_definitions,bajfinance_definitions.validate_batch,bajfinance_definitions.import_batch))
BATCHES.append(('apar_quarterly_metadata',apar_quarterly_metadata,apar_quarterly_metadata.validate_batch,apar_quarterly_metadata.import_batch))
BATCHES.append(('hdfc_metadata',hdfc_metadata,hdfc_metadata.validate_batch,hdfc_metadata.import_batch))
BATCHES.append(('kei_metadata',kei_metadata,kei_metadata.validate_batch,kei_metadata.import_batch))
BATCHES.append(('polycab_metadata',polycab_metadata,polycab_metadata.validate_batch,polycab_metadata.import_batch))
BATCHES.append(('rec_metadata',rec_metadata,rec_metadata.validate_batch,rec_metadata.import_batch))
BATCHES.append(('suzlon_metadata',suzlon_metadata,suzlon_metadata.validate_batch,suzlon_metadata.import_batch))


def run():
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');snapshot=s.snapshot();checks=[];batches=[]
    try:
        for label,module,validator,importer in BATCHES:
            path=module.BATCH;batch=json.loads(path.read_text());validator(batch)
            first=json.loads((path.parent/'import-validation.json').read_text())
            prior=EvidenceStore.readonly(ROOT/first['backup'])
            try:
                old=prior.snapshot()
                retained={table:set(map(canonical,rows))<=set(map(canonical,snapshot['tables'][table])) for table,rows in old['tables'].items()}
            finally:prior.close()
            if not all(retained.values()):raise ValueError('Earlier evidence changed: '+label)
            keys=first.get('batch_observation_keys',first.get('observation_keys'))
            if not keys or len(keys)!=len(set(keys)):raise ValueError('Missing or duplicated admission keys')
            clock=utc(first['import_observed_at'])
            for key in keys:
                row=s.db.execute('SELECT * FROM observations WHERE observation_key=?',(key,)).fetchone()
                if row is None or row['available_observed_at']<clock:raise ValueError('Admission knowledge clock mismatch')
            checks.append({'batch':label,'source_reconstruction':'passed','prior_rows_retained':True,
                'first_admission_clock':clock,'admitted_observations':len(keys),'knowledge_clocks_passed':True})
            batches.append((importer,batch,path))
        verification=s.verify()
        if verification['certified_publication_observations']!=0:raise ValueError('Unexpected publication certification in current Phase 3 schema')
        if not window.window_view(s,now())['complete_for_reviewed_plan']:raise ValueError('VAML planned coverage no longer complete')
        if rename.name_view(s,now(),'2025-07-10')['source_name_exact']!='MACROTECH DEVELOPERS LTD':raise ValueError('Historical name rewritten')
        if rename.name_view(s,now(),'2025-07-11')['source_name_exact']!='LODHA DEVELOPERS LIMITED':raise ValueError('New name missing')
        lineage=publication.publication_view(s,now())
        if len(lineage['observations'])!=2 or lineage['certified_original_vintage'] or lineage['historical_backtest_allowed']:
            raise ValueError('Unexpected publication-lineage query result')
        candidate=tcs_window.reconstruct(json.loads((tcs_window.DIRECTORY/'network-recovery.json').read_text()))
        if candidate['summary']['comparison_status_counts']!={'exact_match':21}:
            raise ValueError('TCS selected-field source comparisons changed')
        if candidate['summary']['later_comparative_status_counts']!={'unavailable':14}:
            raise ValueError('TCS comparative availability changed')
        tcs_review=check_tcs_admission(s,json.loads(tcs_admission.BATCH.read_text()),
            json.loads((tcs_admission.DIRECTORY/'import-validation.json').read_text()))
        tcs_display=reconciliation_view(s,now())
        if tcs_display['summary']['available_cells']!=21 or tcs_display['uniform_feature_inputs_certified']:
            raise ValueError('Unexpected reviewed TCS reconciliation result')
        definition_review=json.loads(definitions.REVIEW.read_text())
        definitions.validate(definition_review)
        admitted_definitions=check_definition_admission(s,json.loads(definition_admission.BATCH.read_text()),
            json.loads((definition_admission.DIRECTORY/'import-validation.json').read_text()))
        polycab=polycab_window.reconstruct()
        if polycab['summary']['comparison_status_counts']!={'exact_match':21} or polycab['overlap_summary']['stored_balance_sheet_scope_reviews_required']!=3:
            raise ValueError('Polycab source/overlap plan changed')
        polycab_review=check_polycab_admission(s,json.loads(polycab_admission.BATCH.read_text()),
            json.loads((polycab_admission.DIRECTORY/'import-validation.json').read_text()))
        bse_review=check_bse_scope(s,json.loads(bse_scope.BATCH.read_text()),
            json.loads((bse_scope.DIRECTORY/'import-validation.json').read_text()))
        idea_review=check_idea_scope(s,json.loads(idea_scope.BATCH.read_text()),
            json.loads((idea_scope.DIRECTORY/'import-validation.json').read_text()))
        indhotel_review=check_indhotel_scope(s,json.loads(indhotel_scope.BATCH.read_text()),
            json.loads((indhotel_scope.DIRECTORY/'import-validation.json').read_text()))
        remaining_reviews={symbol:check_bse_scope(s,json.loads(module.BATCH.read_text()),
            json.loads((module.DIRECTORY/'import-validation.json').read_text()),module=module)
            for symbol,module in SCOPE_ISSUERS.items()}
        apar_metadata=check_apar_metadata(s,json.loads(apar_annual_metadata.BATCH.read_text()),
            json.loads((apar_annual_metadata.DIRECTORY/'import-validation.json').read_text()))
        apar_quarterly=check_apar_metadata(s,json.loads(apar_quarterly_metadata.BATCH.read_text()),
            json.loads((apar_quarterly_metadata.DIRECTORY/'import-validation.json').read_text()),module=apar_quarterly_metadata)
        hdfc_review=check_apar_metadata(s,json.loads(hdfc_metadata.BATCH.read_text()),
            json.loads((hdfc_metadata.DIRECTORY/'import-validation.json').read_text()),module=hdfc_metadata)
        kei_review=check_apar_metadata(s,json.loads(kei_metadata.BATCH.read_text()),
            json.loads((kei_metadata.DIRECTORY/'import-validation.json').read_text()),module=kei_metadata)
        polycab_metadata_review=check_apar_metadata(s,json.loads(polycab_metadata.BATCH.read_text()),
            json.loads((polycab_metadata.DIRECTORY/'import-validation.json').read_text()),module=polycab_metadata)
        rec_metadata_review=check_apar_metadata(s,json.loads(rec_metadata.BATCH.read_text()),
            json.loads((rec_metadata.DIRECTORY/'import-validation.json').read_text()),module=rec_metadata)
        suzlon_metadata_review=check_apar_metadata(s,json.loads(suzlon_metadata.BATCH.read_text()),
            json.loads((suzlon_metadata.DIRECTORY/'import-validation.json').read_text()),module=suzlon_metadata)
        apar_annual_definition_review=check_apar_definition(s,json.loads(apar_annual_definitions.BATCH.read_text()),
            json.loads((apar_annual_definitions.DIRECTORY/'import-validation.json').read_text()),module=apar_annual_definitions)
        apar_quarterly_definition_review=check_apar_definition(s,json.loads(apar_quarterly_definitions.BATCH.read_text()),
            json.loads((apar_quarterly_definitions.DIRECTORY/'import-validation.json').read_text()),module=apar_quarterly_definitions)
        bajfinance_definition_review=check_apar_definition(s,json.loads(bajfinance_definitions.BATCH.read_text()),
            json.loads((bajfinance_definitions.DIRECTORY/'import-validation.json').read_text()),module=bajfinance_definitions)
        with TemporaryDirectory(prefix='phase3-replay-') as tmp:
            restored=rebuild(snapshot,Path(tmp)/'e.sqlite')
            try:
                for importer,batch,path in batches:
                    importer(restored,batch,path)
                    if restored.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Batch replay changed evidence')
            finally:restored.close()
        ledger=write_ledger(s,now(),DIRECTORY)
        readiness=write_matrix(s,now(),READINESS_DIRECTORY);check_readiness(readiness)
        metadata=write_inventory(s,now())
        if metadata['summary']['incomplete_observations']!=readiness['summary']['observations_with_incomplete_scope']:
            raise ValueError('Incomplete metadata inventory and matrix differ')
        definition_inventory=write_definition_inventory(s,readiness['as_of'])
        for field in ['stored_definition_missing','validated_separate_definition_supports','definition_reviews_pending']:
            if definition_inventory['summary'][field]!=readiness['summary'][field]:raise ValueError('Definition inventory and matrix differ: '+field)
        for field in ['validated_separate_metadata_supports','metadata_reviews_pending']:
            if metadata['summary'][field]!=readiness['summary'][field]:raise ValueError('Metadata support counts differ: '+field)
        if s.snapshot()['logical_sha256']!=snapshot['logical_sha256']:raise ValueError('Read-only checks changed DB')
        result={'checked_at':now(),'verification':verification,'batches':checks,
            'source_audited_financial_windows':{'TCS_FY2024_FY2026':candidate['summary'],
                'POLYCAB_FY2024_FY2026':polycab['summary']},
            'polycab_candidate_overlap':polycab['overlap_summary'],
            'polycab_financial_admission':polycab_review,
            'bse_scope_admission':bse_review,
            'idea_scope_admission':idea_review,
            'indhotel_scope_admission':indhotel_review,
            'profiled_scope_admissions':remaining_reviews,
            'financial_window_admission':tcs_review,
            'financial_window_reconciliation':tcs_display['summary'],
            'source_definition_review':{'claims':len(definition_review['claims']),'source_reconstruction':'passed'},
            'definition_claim_admission':admitted_definitions,
            'fresh_rebuild_and_all_batch_replays':'passed','current_query_checks':'passed',
            'read_only_database_digest_unchanged':True,'coverage_summary':ledger['summary'],
            'readiness_summary':readiness['summary'],
            'metadata_source_inventory':metadata['summary'],
            'definition_source_inventory':definition_inventory['summary'],
            'apar_annual_definition_admission':apar_annual_definition_review,
            'apar_quarterly_definition_admission':apar_quarterly_definition_review,
            'bajfinance_definition_admission':bajfinance_definition_review,
            'apar_annual_metadata_admission':apar_metadata,
            'apar_quarterly_metadata_admission':apar_quarterly,
            'hdfc_metadata_admission':hdfc_review,
            'kei_metadata_admission':kei_review,
            'polycab_metadata_admission':polycab_metadata_review,
            'rec_metadata_admission':rec_metadata_review,
            'suzlon_metadata_admission':suzlon_metadata_review,
            'phase4_ready':False,'provider_calls':0,'provider_payments_inr':0}
        (DIRECTORY/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))
    finally:s.close()


if __name__=='__main__':run()
