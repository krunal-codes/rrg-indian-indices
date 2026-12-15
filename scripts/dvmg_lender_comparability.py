"""Current-vintage issuer disclosures that block cross-policy lender growth.

Reported observations are retained. No inferred normalisation, restatement or
original publication clock is created from this current review.
"""
from datetime import date,datetime
import hashlib
import json
import re
import subprocess
from dvmg_current_engine import number
from dvmg_regulatory_inputs import checked_path,sha

GROWTH_KEYS={'lender_nii_cagr_3y','lender_pat_cagr_3y','lender_nii_yoy','lender_pat_yoy',
             'lender_nii_acceleration','lender_pat_acceleration','lender_nii_consistency'}


def apply_comparability(features,base,*,symbol,isin,as_of,expected_sha256=None):
    path=base/'claims.json'
    if not path.exists():
        if expected_sha256:raise ValueError('Pinned comparability review missing')
        return []
    if not expected_sha256 or sha(path)!=expected_sha256:raise ValueError('Comparability claims changed or unpinned')
    payload=json.loads(path.read_text());notes=[];seen=set();annual_notes=[]
    for claim in payload['claims']:
        if claim['symbol']!=symbol:continue
        if claim['isin']!=isin:raise ValueError('Comparability identity mismatch')
        identity=(symbol,claim.get('effect'))
        if identity in seen:raise ValueError('Duplicate current comparability review')
        seen.add(identity)
        if (claim.get('review_status')!='visual_page_reviewed' or claim.get('statement_basis') not in ('standalone','consolidated')
                or claim.get('effect') not in ('withhold_cross_policy_growth','withhold_reviewed_annual_comparison')):
            raise ValueError('Unsupported comparability review')
        if date.fromisoformat(as_of)<date.fromisoformat(claim['observed_date']):
            raise ValueError('Current review unavailable before observed date; no backdating')
        for key in ['pdf','text','render']:checked_path(base,claim[key])
        raw=subprocess.run(['pdftotext','-layout',str(base/claim['pdf']['path']),'-'],check=True,capture_output=True).stdout
        if hashlib.sha256(raw).hexdigest()!=claim['text']['sha256']:raise ValueError('Comparability native text changed')
        pages=raw.decode().split('\f');index=claim['pdf_page']-1
        if not 0<=index<len(pages):raise ValueError('Comparability page outside document')
        page=re.sub(r'\s+',' ',pages[index])
        if not claim.get('page_guards') or any(g not in page for g in claim['page_guards']):
            raise ValueError('Explicit issuer non-comparability disclosure absent')
        if claim['statement_basis']=='consolidated':
            scope=claim.get('scope_anchor','')
            if not scope or 'consolidated' not in scope.lower() or scope not in page:
                raise ValueError('Explicit consolidated perimeter anchor required')
        for review in claim.get('support_reviews',[]):
            checked_path(base,review['render']);index=review['pdf_page']-1
            if not 0<=index<len(pages):raise ValueError('Support review outside document')
            support=re.sub(r'\s+',' ',pages[index])
            if not review.get('guards') or any(g not in support for g in review['guards']):
                raise ValueError('Reviewed supporting disclosure absent')
        pair=None
        if claim['effect']=='withhold_cross_policy_growth':
            anchor=claim['effective_date_anchor']
            if anchor not in page:raise ValueError('Effective-date anchor absent')
            effective=datetime.strptime(anchor,'%B %d, %Y').date()
            if effective.isoformat()!=claim['effective_date'] or (effective.month,effective.day)!=(4,1):
                raise ValueError('Reviewed accounting-policy boundary changed')
            if effective>date.fromisoformat(as_of):raise ValueError('Future policy boundary')
            boundary=f'{effective.year+1}-03-31'
        else:
            pair=claim.get('annual_comparison',[])
            if len(pair)!=2 or len(set(pair))!=2:raise ValueError('Two distinct reviewed annual endpoints required')
            dates=[date.fromisoformat(p) for p in pair]
            if (dates[1].year!=dates[0].year+1 or any((d.month,d.day)!=(3,31) for d in dates)
                    or dates[1]>date.fromisoformat(as_of)):
                raise ValueError('Adjacent completed annual comparison required')
            anchors=claim.get('annual_period_anchors',{})
            if set(anchors)!=set(pair):raise ValueError('Annual endpoint anchors required')
            for end,anchor in anchors.items():
                if anchor not in page or datetime.strptime(anchor,'%B %d, %Y').date().isoformat()!=end:
                    raise ValueError('Annual endpoint anchor differs from reviewed page')
        if any(features[k].get('reporting_basis')!=claim['statement_basis'] for k in GROWTH_KEYS if k in features):
            raise ValueError('Comparability reporting basis mismatch')
        for key in GROWTH_KEYS:
            cell=features.get(key)
            if not cell:continue
            periods=[date.fromisoformat(p).isoformat() for p in cell.get('observation_periods',[])]
            crosses=(set(pair).issubset(periods) if pair else any(p<boundary for p in periods) and any(p>=boundary for p in periods))
            if crosses and ((cell.get('status')=='available' and number(cell.get('value'))) or (pair and cell.get('status')=='non_comparable')):
                preserved=cell.get('reported_value') if cell.get('status')=='non_comparable' else cell['value']
                cell.update(reported_value=preserved,value=None,status='non_comparable',reason=claim['note'],
                    comparability_source_url=claim['source_url']+'#page='+str(claim['pdf_page']),
                    comparability_pdf_sha256=claim['pdf']['sha256'],comparability_observed_date=claim['observed_date'])
        notes.append(claim['note'])
        if pair:annual_notes.append(claim['note'])
    return annual_notes or notes
