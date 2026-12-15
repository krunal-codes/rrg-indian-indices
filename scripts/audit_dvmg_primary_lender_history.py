#!/usr/bin/env python3
"""Audit reviewed primary annual bank histories without altering dashboard inputs."""
import argparse
import json
from pathlib import Path
from dvmg_current_engine import ROOT
from dvmg_regulatory_inputs import sha
from dvmg_primary_lender_history import reconstruct_document,reconcile_series
from dvmg_lender_comparability import apply_comparability
from dvmg_lender_comparability import apply_comparability


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--claims',type=Path,required=True);args=parser.parse_args()
    path=args.claims.resolve();base=path.parent;payload=json.loads(path.read_text());claims=payload['claims']
    symbol=claims[0]['symbol'];isin=claims[0]['isin']
    current=ROOT/'data/dvmg/current/nifty500/snapshot.json';before=sha(current)
    snapshot=json.loads(current.read_text());stock=next(r for r in snapshot['stocks'] if r['symbol']==symbol)
    if stock['isin']!=isin:raise ValueError('Snapshot identity differs')
    documents=[reconstruct_document(base,c,symbol=symbol,isin=isin) for c in claims]
    rows,overlaps=reconcile_series(documents)
    notes=apply_comparability({},current.parent/'comparability',symbol=symbol,isin=isin,as_of=payload['as_of'],expected_sha256=snapshot['methodology_config'].get('lender_comparability_claims_sha256'))
    comparability_base=current.parent/'comparability'
    replay=json.loads(json.dumps(stock['features']))
    review_notes=apply_comparability(replay,comparability_base,symbol=symbol,isin=isin,as_of=payload['as_of'],expected_sha256=snapshot['methodology_config'].get('lender_comparability_claims_sha256'))
    # Expose only raw annual observations. Do not create scores or historical clocks.
    prior=json.loads((ROOT/'data/dvmg/current/nifty500/lenders'/f'{symbol}-annual.json').read_text())
    comparisons=[]
    for p in prior['data']['periods']:
        primary=next((r for r in rows if r['period_end']==p['period_end']),None)
        if primary is None:continue
        comparisons.append({'period_end':p['period_end'],'statement_basis_agrees':prior['data']['statement_type']==primary['statement_basis'],
            'primary_minus_secondary_NII_INR':primary['net_interest_income']-p['income']['net_interest_income'],
            'primary_minus_secondary_PAT_INR':primary['net_profit']-p['income']['net_income'],
            'interpretation':'Diagnostic only; no provider merge or replacement'})
    report={'as_of':payload['as_of'],'active_model':snapshot['model_version'],'symbol':symbol,'isin':isin,
        'status':'Four primary annual endpoints reconstructed; accounting comparability unresolved; research staging only',
        'homogeneous_growth_series_certified':False,'current_comparability_review_notes':review_notes,
        'production_admission':False,'reviewed_report_count':len(claims),'reviewed_raw_monetary_cells':len(claims)*6,
        'comparability_status':'issuer_explicitly_non_comparable' if notes else 'not_certified',
        'comparability_notes':notes,
        'annual_observations':rows,'overlap_checks':overlaps,'secondary_diagnostics':comparisons,
        'claims_path':str(path.relative_to(ROOT)),'claims_sha256':sha(path),
        'sources':[{'url':c['source_url'],'pdf':c['pdf'],'native_text':c['text'],'table_render':c['render'],'scope_reviews':c['scope_reviews']} for c in claims],
        'next_requirements':['Issuer explicitly warns of non-comparability across FY2024/FY2025; do not create homogeneous CAGR or acceleration without reconciled evidence',
            'Build a minimum-five comparable bank reference for the newly populated long-term features; do not lower the minimum',
            'Bind exact flow-start/12-month duration evidence and complete series definition review before scoring adapter',
            'Keep operating-efficiency gaps explicit; do not infer loan growth from total assets',
            'No inference of original publication clocks from retrieval or signature dates'],
        'active_snapshot_sha256':before,'historical_database_sha256':sha(ROOT/'data/dvmg/evidence.sqlite')}
    if sha(current)!=before:raise ValueError('Active dashboard snapshot changed during read-only audit')
    out=ROOT/'research/dvmg/reports'/f'current-primary-{symbol.lower()}-history.json'
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['symbol','status','reviewed_report_count','reviewed_raw_monetary_cells','overlap_checks','secondary_diagnostics']},indent=2))


if __name__=='__main__':main()
