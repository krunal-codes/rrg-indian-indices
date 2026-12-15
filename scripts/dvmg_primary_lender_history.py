"""Offline reconstruction of reviewed standalone bank annual P&L cells.

Research staging only: no scoring adapter, historical admission or filing clocks.
Current report comparatives are preserved; disagreements stop reconstruction.
"""
from datetime import date
import hashlib
import re
import subprocess
from dvmg_regulatory_inputs import checked_path


ROWS={'interest_earned':r'^\s*Interest Earned\s+',
      'interest_expended':r'^\s*Interest Expended\s+',
      'net_profit':r'^\s*Net Profit / loss\(-\) for the year\s+'}
CELL=r'(?<![\d,])\d+(?:,\d{2}){2}(?![\d,])'


def reconstruct_document(base,claim,*,symbol,isin):
    if claim['symbol']!=symbol or claim['isin']!=isin:raise ValueError('Exact current identity required')
    if claim.get('review_status')!='visual_pages_reviewed':raise ValueError('Visual page review required')
    if claim.get('statement_basis')!='standalone' or claim.get('source_unit')!='INR thousand':
        raise ValueError('Reviewed standalone INR-thousand statement required')
    for key in ['pdf','text','render']:checked_path(base,claim[key])
    result=subprocess.run(['pdftotext','-layout',str(base/claim['pdf']['path']),'-'],check=True,capture_output=True)
    if hashlib.sha256(result.stdout).hexdigest()!=claim['text']['sha256']:raise ValueError('Native text changed')
    pages=result.stdout.decode().split('\f')
    def page(number):
        if not isinstance(number,int) or not 1<=number<=len(pages):raise ValueError('Reviewed page outside document')
        return pages[number-1]
    text=page(claim['pdf_page']);normalized=re.sub(r'\s+',' ',text)
    if not claim.get('page_guards'):raise ValueError('Reviewed headings required')
    for guard in claim['page_guards']:
        if guard not in normalized:raise ValueError('Reviewed annual table heading absent')
    if 'in thousand' not in normalized:raise ValueError('Source monetary unit absent')
    if not claim.get('scope_reviews'):raise ValueError('Reviewed standalone perimeter evidence required')
    for review in claim['scope_reviews']:
        checked_path(base,review['render']);scope=re.sub(r'\s+',' ',page(review['pdf_page']))
        if not review.get('guards') or any(g not in scope for g in review['guards']):raise ValueError('Reviewed scope heading absent')
    ends=claim['annual_columns']
    if len(ends)!=2 or len(set(ends))!=2:raise ValueError('Two distinct reviewed annual columns required')
    years=[]
    for end in ends:
        dt=date.fromisoformat(end)
        if (dt.month,dt.day)!=(3,31) or dt.strftime('%d.%m.%Y') not in text:raise ValueError('Annual column date absent')
        years.append(dt.year)
    if years[0]!=years[1]+1:raise ValueError('Current and prior annual columns must be adjacent')
    if f'PROFIT & LOSS ACCOUNT FOR THE YEAR ENDED 31 MARCH, {years[0]}' not in normalized:
        raise ValueError('Completed annual P&L heading absent')
    source={}
    for key,pattern in ROWS.items():
        lines=[line for line in text.splitlines() if re.search(pattern,line)]
        if len(lines)!=1:raise ValueError('Source P&L row ambiguous or missing')
        # Indian groupings in this reviewed bank format; schedule numbers are separate.
        tokens=re.findall(CELL,lines[0])
        if len(tokens)!=2:raise ValueError('Expected two INR-thousand value cells')
        if tokens!=claim['reviewed_cells'][key]:raise ValueError('Reviewed monetary cells changed')
        source[key]=[int(t.replace(',',''))*1000 for t in tokens]
    records=[]
    for i,end in enumerate(ends):
        records.append({'symbol':symbol,'isin':isin,'period_end':end,'annual_period_label':f'FY{years[i]}',
            'statement_basis':'standalone','currency':'INR',
            **{k:v[i] for k,v in source.items()},
            'net_interest_income':source['interest_earned'][i]-source['interest_expended'][i],
            'source_url':claim['source_url']+'#page='+str(claim['pdf_page']),
            'source_pdf_sha256':claim['pdf']['sha256'],'source_page':claim['pdf_page'],
            'source_formula':'NII = explicitly labelled Interest Earned - Interest Expended; PAT = Net Profit / loss(-) for the year; INR thousand x1000',
            'original_filing_availability_certified':False})
    return records


def reconcile_series(documents):
    """Compare all overlap cells before choosing the latest report comparative."""
    if len(documents)<2:raise ValueError('Overlapping annual reports required')
    ends=[max(r['period_end'] for r in rows) for rows in documents]
    if ends!=sorted(set(ends)):raise ValueError('Reports must be unique and ordered oldest to newest')
    observations={};checks=[]
    for records in documents:
        for record in records:
            end=record['period_end']
            if end in observations:
                prior=observations[end]
                for key in ['symbol','isin','statement_basis','currency','interest_earned','interest_expended','net_profit','net_interest_income']:
                    if record[key]!=prior[key]:raise ValueError('Overlapping annual disclosure differs: '+end+' '+key)
                checks.append({'period_end':end,'matched_fields':['interest_earned','interest_expended','net_profit','net_interest_income'],'exact_match':True})
            observations[end]=record
    rows=sorted(observations.values(),key=lambda r:r['period_end'])
    if len(rows)!=4 or any(int(b['period_end'][:4])-int(a['period_end'][:4])!=1 for a,b in zip(rows,rows[1:])):
        raise ValueError('Four adjacent annual endpoints required')
    if len(checks)!=len(documents)-1:raise ValueError('Annual report chain must have exact adjacent overlaps')
    return rows,checks
