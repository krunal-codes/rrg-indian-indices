"""Read-only evidence coverage; counts are not financial scores or complete statements."""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path

from audit_dvmg_membership import verified_bytes
from audit_dvmg_transition import assemble_pages
from dvmg_store import ROOT,EvidenceStore,now,utc
from query_dvmg_evidence import financial_view,revision_view

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/coverage-ledger'


def cohort_at(as_of):
    path=ROOT/'research/dvmg/reports/phase-3/nifty100/capture-manifest.json'
    manifest=json.loads(path.read_text())
    if utc(as_of)<utc(manifest['captured_no_later_than']):return [],'unavailable_at_knowledge_cutoff'
    by_isin=defaultdict(dict)
    for entry in manifest['artifacts']:
        wrapper=json.loads(verified_bytes(ROOT,entry));texts=[json.loads(x['text']) for x in wrapper['content'] if x['type']=='text']
        if wrapper.get('isError') or len(texts)!=1:raise ValueError('Invalid cohort response envelope')
        for row in assemble_pages(texts,entry['claimed_date'],index_id='nse:nifty_100'):
            by_isin[row['isin']][entry['claimed_date']]=row['nse_symbol']
    rows=[{'cohort_isin':isin,'vendor_claimed_membership':dates,'symbols':sorted(set(dates.values()))}
        for isin,dates in sorted(by_isin.items())]
    return rows,'available_vendor_claims_only'


def entity_coverage(rows,groups):
    financial=[r for r in rows if r['kind']=='financial']
    numeric=[r for r in financial if r['payload'].get('value_inr_crore') is not None]
    annual={tuple(r['payload'].get(k) for k in ['period_start','period_end','statement_basis','accounting_regime','accounting_model'])
        for r in financial if r['payload'].get('period_kind')=='annual'}
    all_periods={tuple(r['payload'].get(k) for k in ['period_start','period_end','statement_basis','period_kind']) for r in financial}
    sessions=[r for r in rows if r['payload'].get('record_type')=='identity_session_observation']
    observed_dates={r['payload']['session_date'] for r in sessions if r['payload']['observation_status']=='observed'}
    absence_dates={r['payload']['session_date'] for r in sessions if r['payload']['observation_status']!='observed'}
    return {'financial_observations':len(financial),'numeric_observations':len(numeric),
        'unavailable_financial_observations':len(financial)-len(numeric),
        'selected_group_status_counts':dict(Counter(g['status'] for g in groups)),
        'reported_period_basis_groups':len(all_periods),'reviewed_annual_scope_groups':len(annual),
        'annual_scopes':[dict(zip(['start','end','statement_basis','accounting_regime','accounting_model'],x)) for x in sorted(annual,key=str)],
        'complete_statements_verified':False,
        'metrics_with_numeric_observations':sorted({r['payload']['metric'] for r in numeric}),
        'metrics_with_unavailable_observations':sorted({r['payload']['metric'] for r in financial if r not in numeric}),
        'publication_lineage_observations':sum(r['payload'].get('record_type')=='publication_lineage_observation' for r in rows),
        'original_vintage_financial_observations':sum(r['certified_public_available_at'] is not None for r in financial),
        'independent_original_source_keys':sorted({key for r in financial for key in r['original_source_keys']}),
        'identity_session_dates_observed':sorted(observed_dates),'identity_session_dates_not_observed':sorted(absence_dates),
        'identity_session_observations':len(sessions),'price_observations':sum(r['kind']=='price' for r in rows),
        'evidence_issues':sum(r['kind']=='evidence_issue' for r in rows),
        'event_observations':sum(r['kind']=='event' for r in rows),'revision_fact_observations':sum(r['kind']=='revision_fact' for r in rows),
        'quality_flags':sorted({flag for r in rows for flag in r['quality']}),
        'historical_security_mapping_certified':False,'executable_price_history_certified':False}


def ledger(store,as_of,cohort,cohort_status):
    cutoff=utc(as_of);observations=[]
    for raw in store.query(cutoff):
        row={**raw,'payload':json.loads(raw['payload_json']),'quality':json.loads(raw['quality_json'])}
        row['original_source_keys']=[e['source_key'] for e in store.evidence_at(row['observation_key'],cutoff)
            if e['role']=='original' and e['status']=='verified']
        observations.append(row)
    by_entity=defaultdict(list)
    for row in observations:by_entity[row['entity_ref']].append(row)
    view=financial_view(store,cutoff);groups=defaultdict(list)
    for group in view['groups']:groups[group['dimensions']['entity_ref']].append(group)
    cohort_rows=[];linked_entities=set();symbol_owners=defaultdict(set)
    for member in cohort:
        for symbol in member['symbols']:symbol_owners[symbol].add(member['cohort_isin'])
    for member in cohort:
        entities=['pilot:'+s for s in member['symbols']]
        candidates=[e for e in entities if e in by_entity]
        # Do not combine two issuer histories because a later vendor alias matches.
        collision=any(len(symbol_owners[symbol])>1 for symbol in member['symbols'])
        matched=candidates[0] if len(candidates)==1 and not collision else None
        if matched:linked_entities.add(matched)
        coverage=entity_coverage(by_entity.get(matched,[]),groups.get(matched,[]))
        cohort_rows.append({**member,'symbol_candidate_entities':candidates,'matched_candidate_entity':matched,
            'candidate_association_status':'ambiguous_cohort_symbol' if collision else 'exact_symbol_candidate' if matched else 'unavailable_or_ambiguous_entity',
            'candidate_match_basis':'Exact vendor-returned symbol only; not certified historical ISIN join',**coverage})
    outside=[{'entity_ref':entity,'scope':'supplementary stress/pilot issuer, outside the two-date cohort',
        **entity_coverage(rows,groups.get(entity,[]))} for entity,rows in sorted(by_entity.items())
        if entity.startswith('pilot:') and entity not in linked_entities]
    period_counts=Counter((r['payload'].get('period_end'),r['payload'].get('statement_basis'),r['payload'].get('period_kind'))
        for r in observations if r['kind']=='financial')
    active_issues=[r for r in observations if r['kind']=='evidence_issue']
    resolutions=defaultdict(list)
    for r in observations:
        if r['payload'].get('record_type')=='evidence_resolution' and r['payload'].get('resolved_issue_key'):
            resolutions[r['payload']['resolved_issue_key']].append(r['observation_key'])
    issues=[{'observation_key':r['observation_key'],'entity_ref':r['entity_ref'],'natural_key':r['natural_key'],
        'status':'recovery_evidence_recorded' if r['observation_key'] in resolutions else 'unresolved',
        'resolution_observation_keys':resolutions.get(r['observation_key'],[]),'quality':r['quality']}
        for r in active_issues]
    numeric=sum(r['kind']=='financial' and r['payload'].get('value_inr_crore') is not None for r in observations)
    summary={'observation_counts':dict(Counter(r['kind'] for r in observations)),
        'definition_claims_by_entity':dict(Counter(r['entity_ref'] for r in observations
            if r['payload'].get('record_type')=='financial_definition_claim')),
        'metadata_claims_by_entity':dict(Counter(r['entity_ref'] for r in observations
            if r['kind']=='event' and r['payload'].get('record_type')=='financial_metadata_claim')),
        'scope_claims_by_entity':dict(Counter(r['entity_ref'] for r in observations
            if r['payload'].get('record_type')=='financial_scope_claim')),
        'reviewed_financial_windows':[{'entity':r['entity_ref'],
            'period_ends':r['payload']['financial_period_ends'],
            'new_financial_observations':r['payload']['new_financial_observations'],
            'existing_observations_supported':r['payload']['existing_observations_supported'],
            'complete_statement_verified':False,'original_publication_certified':False}
            for r in observations if r['payload'].get('record_type')=='financial_window_reconciliation'],
        'numeric_financial_observations':numeric,'unavailable_financial_observations':sum(r['kind']=='financial' for r in observations)-numeric,
        'financial_issuers':len({r['entity_ref'] for r in observations if r['kind']=='financial'}),
        'publication_lineage_observations_by_entity':{entity:sum(r['payload'].get('record_type')=='publication_lineage_observation' for r in rows)
            for entity,rows in by_entity.items() if any(r['payload'].get('record_type')=='publication_lineage_observation' for r in rows)},
        'cohort_identities':len(cohort_rows),'cohort_identities_with_symbol_matched_financials':sum(bool(r['financial_observations']) for r in cohort_rows),
        'cohort_identities_without_symbol_matched_financials':sum(not r['financial_observations'] for r in cohort_rows),
        'cohort_symbol_matched_financial_observations':sum(r['financial_observations'] for r in cohort_rows),
        'supplementary_financial_observations':sum(r['financial_observations'] for r in outside),
        'supplementary_issuer_rows':len(outside),'certified_original_vintage_financial_observations':sum(r['kind']=='financial' and r['certified_public_available_at'] is not None for r in observations),
        'complete_statements_verified':0,'historical_security_mappings_certified':0,
        'evidence_issues_unresolved':sum(i['status']=='unresolved' for i in issues),
        'evidence_issues_with_recovery_evidence':sum(i['status']=='recovery_evidence_recorded' for i in issues)}
    return {'as_of':cutoff,'mode':'observed_local_evidence','cohort_status':cohort_status,
        'cohort_scope':'Two vendor-claimed Nifty 100 dates only: 2026-09-29 and 2026-09-30',
        'summary':summary,'cohort_rows':cohort_rows,'supplementary_issuers':outside,'evidence_issues':issues,
        'financial_period_basis_observation_counts':[{'period_end':k[0],'statement_basis':k[1],'period_kind':k[2],
            'observation_count':v} for k,v in sorted(period_counts.items(),key=str)],
        'financial_group_status_counts':dict(Counter(g['status'] for g in view['groups'])),
        'revision_group_status_counts':dict(Counter(g['status'] for g in revision_view(store,cutoff)['groups'])),
        'phase4_ready':False,'gate_reasons':['Original financial publication vintages uncertified',
            'Uniform historical statement windows and universe coverage incomplete',
            'Historical security mappings and financial comparability incomplete'],
        'limitations':['Observation counts do not count independent complete company statements.',
            'Reviewed annual scopes contain selected fields, without completeness certification.',
            'Cohort association by exact returned symbol is a candidate match only.',
            'A linked source recovery preserves the original issue and does not certify publication or trading eligibility.']}


def write_ledger(store,as_of,output):
    cohort,status=cohort_at(as_of);before=store.snapshot()['logical_sha256']
    result=ledger(store,as_of,cohort,status)
    if store.snapshot()['logical_sha256']!=before:raise ValueError('Coverage query mutated evidence')
    result.update(generated_at=now(),database_logical_sha256=before)
    manifest=ROOT/'research/dvmg/reports/phase-3/nifty100/capture-manifest.json'
    result['cohort_capture_manifest_sha256']=hashlib.sha256(manifest.read_bytes()).hexdigest() if cohort else None
    output.mkdir(parents=True,exist_ok=True)
    (output/'coverage.json').write_text(json.dumps(result,indent=2)+'\n')
    fields=['cohort_isin','symbols','matched_candidate_entity','financial_observations','numeric_observations',
        'unavailable_financial_observations','reported_period_basis_groups','reviewed_annual_scope_groups',
        'complete_statements_verified','original_vintage_financial_observations','identity_session_observations']
    with (output/'cohort-coverage.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in result['cohort_rows']:writer.writerow({k:'|'.join(row[k]) if isinstance(row[k],list) else row[k] for k in fields})
    probe_count=result['summary']['publication_lineage_observations_by_entity'].get('pilot:KEI',0)
    plan={'as_of':result['as_of'],'purpose':'Evidence acquisition priorities, not stock rankings or score thresholds',
        'completed_bounded_financial_windows':result['summary']['reviewed_financial_windows'],
        'completed_bounded_publication_probe':{'issuer':'KEI','observations':probe_count,
            'result':'insufficient_for_original_vintage' if probe_count else 'not_observed_at_cutoff',
            'next_action':'Require a new independently verifiable witness before repeating the same recapture/index checks'},
        'global_work':[{'order':1,'work':'Publication/version lineage of one already preserved financial filing pair',
            'bounded_start':'KEI original/revision metadata and exact source bytes; no automatic PIT promotion'},
            {'order':2,'work':'Review one uniform multi-period statement window on explicit accounting basis',
             'constraint':'Selected facts do not establish complete statements; banks/NBFCs stay separate'},
            {'order':3,'work':'Historical identifier validity beyond sampled session observations',
             'constraint':'No name-only or current-symbol historical joins'},
            {'order':4,'work':'Broader cohort acquisition after validating a repeatable coverage unit',
             'constraint':'Do not bulk-fetch all uncovered names before source/period/publication checks'}],
        'cohort_without_symbol_matched_financials':[{'isin':r['cohort_isin'],'symbols':r['symbols'],
            'membership_claims':r['vendor_claimed_membership']} for r in result['cohort_rows'] if not r['financial_observations']],
        'existing_financial_entities':[{'entity':r['matched_candidate_entity'],'unavailable_metrics':r['metrics_with_unavailable_observations'],
            'reviewed_annual_scope_groups':r['reviewed_annual_scope_groups'],'complete_statements_verified':False}
            for r in result['cohort_rows'] if r['financial_observations']],
        'issue_queue':result['evidence_issues'],'phase4_ready':False}
    (output/'acquisition-gaps.json').write_text(json.dumps(plan,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--as-of',default='now')
    parser.add_argument('--output',type=Path,default=DIRECTORY);args=parser.parse_args()
    s=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite')
    try:
        result=write_ledger(s,now() if args.as_of=='now' else args.as_of,args.output)
        print(json.dumps(result['summary'],indent=2))
    finally:s.close()


if __name__=='__main__':main()
