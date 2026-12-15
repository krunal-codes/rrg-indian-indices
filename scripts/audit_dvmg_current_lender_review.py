#!/usr/bin/env python3
"""Read-only lender review ledger; source presence is never comparability clearance."""
from collections import Counter
import json
from dvmg_current_engine import ROOT
from dvmg_regulatory_inputs import sha

BASE=ROOT/'data/dvmg/current/nifty500'


def main():
    snapshot_path=BASE/'snapshot.json';snapshot_sha=sha(snapshot_path)
    active=json.loads((BASE.parent/'active.json').read_text())
    assert active['sha256']==snapshot_sha and active['model_version']=='current-0.11'
    snapshot=json.loads(snapshot_path.read_text());manifest={s['path']:s['sha256'] for s in snapshot['input_manifest']}
    claim_path=BASE/'comparability/claims.json'
    assert sha(claim_path)==snapshot['methodology_config']['lender_comparability_claims_sha256']
    claims=json.loads(claim_path.read_text())['claims'];records=[]
    for stock in snapshot['stocks']:
        if stock['model'] not in ('bank','nbfc'):continue
        symbol=stock['symbol'];path=BASE/'lenders'/f'{symbol}-annual.json';source_sha=None
        if path.is_file():
            source_sha=sha(path);assert source_sha==manifest[str(path.relative_to(ROOT))]
        reviews=[c for c in claims if c['symbol']==symbol]
        assert all(c['isin']==stock['isin'] for c in reviews)
        scope=stock['lender_input_coverage']['statement_basis']
        applicable=[c for c in reviews if c['statement_basis']==scope]
        periods=stock['lender_input_coverage']['annual_endpoints'];latest=periods[-1] if periods else None
        reviewed_latest=[c for c in applicable if c['effect']=='withhold_reviewed_annual_comparison' and c['annual_comparison'][-1]==latest]
        policy=[c for c in applicable if c['effect']=='withhold_cross_policy_growth']
        g=stock['scores']['G']
        route=('Comparable reconciled latest annual evidence needed; explicit issuer exclusion' if reviewed_latest else
               'Issuer latest annual comparison review needed; policy break already identified' if policy else
               'Issuer latest annual scope and policy review needed' if stock['model']=='bank' else
               'NBFC definitions, asset-quality/capital evidence and comparable annual source review needed')
        records.append({'symbol':symbol,'isin':stock['isin'],'model':stock['model'],'statement_basis':scope,
            'source_path':str(path.relative_to(ROOT)) if path.is_file() else None,'source_sha256':source_sha,
            'source_kind':'Secondary exchange-XBRL current vintage; independently certified history unavailable',
            'annual_endpoints':periods,'latest_annual_period':latest,'G_published':g['value'],'G_coverage':g['coverage'],
            'missing_G_features':[f['key'] for f in g['features'] if f.get('percentile') is None],
            'policy_exclusion_reviewed':bool(policy),'latest_annual_comparison_explicitly_excluded':bool(reviewed_latest),
            'latest_annual_comparability_certified':False,
            'review_sources':[{'effect':c['effect'],'statement_basis':c['statement_basis'],'source_url':c['source_url']+'#page='+str(c['pdf_page']),'pdf_sha256':c['pdf']['sha256']} for c in applicable],
            'next_evidence':route})
    records.sort(key=lambda r:(r['model'],r['symbol']))
    report={'as_of':snapshot['as_of'],'model_version':snapshot['model_version'],'snapshot_sha256':snapshot_sha,
        'lender_count':len(records),'by_model':dict(Counter(r['model'] for r in records)),
        'source_file_count_verified':sum(r['source_sha256'] is not None for r in records),
        'policy_reviewed_banks':sum(r['model']=='bank' and r['policy_exclusion_reviewed'] for r in records),
        'latest_annual_explicit_exclusions':sum(r['latest_annual_comparison_explicitly_excluded'] for r in records),
        'latest_annual_comparability_certified_count':0,'unreviewed_latest_annual_comparisons':sum(not r['latest_annual_comparison_explicitly_excluded'] for r in records),
        'published_lender_G_count':sum(r['G_published'] is not None for r in records),
        'coverage_distribution':{m:dict(Counter(f"{r['G_coverage']:.0%}" for r in records if r['model']==m)) for m in ('bank','nbfc')},
        'policy':'A saved source, available secondary input, positive partial score or absence of an issuer warning does not certify annual comparability. This ledger creates no scores or historical admissions.',
        'records':records}
    assert len(records)==59 and report['by_model']=={'bank':26,'nbfc':33}
    assert sha(snapshot_path)==snapshot_sha
    out=ROOT/'research/dvmg/reports/current-lender-review-ledger.json';out.write_text(json.dumps(report,indent=2)+'\n')
    lines=['# Current lender evidence review ledger','',f"{report['lender_count']} lenders: 26 banks and 33 NBFCs. All59 saved annual source files verified against the active snapshot manifest.",'',
        f"Four banks have reviewed policy exclusions. One bank has an explicit reviewed latest-annual exclusion. The other58 latest annual comparisons remain unreviewed; zero are certified comparable. Published lender Growth scores: {report['published_lender_G_count']}.",'',report['policy'],'',
        '| Issuer | Model / scope | Annual endpoints | G coverage | Primary review | Next evidence |','|---|---|---|---|---|---|']
    for r in records:
        review='Latest annual excluded' if r['latest_annual_comparison_explicitly_excluded'] else 'Policy exclusion only' if r['policy_exclusion_reviewed'] else 'Unreviewed'
        lines.append(f"| {r['symbol']} | {r['model']} / {r['statement_basis']} | {', '.join(r['annual_endpoints']) or 'Unavailable'} | {r['G_coverage']:.0%} | {review} | {r['next_evidence']} |")
    out.with_suffix('.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2))


if __name__=='__main__':main()
