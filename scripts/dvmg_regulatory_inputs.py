"""Reconstruct visually reviewed current regulatory cells from immutable PDF inputs.

Regulatory and financial-statement perimeters are explicit distinct concepts.
No group/standalone alias, inferred filing clock, minimum-requirement substitution,
or automatic PDF-to-factor extraction is permitted.
"""
from datetime import datetime
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from dvmg_current_engine import ROOT, number, dated


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_path(base, descriptor):
    path=(base/descriptor['path']).resolve()
    if not path.is_relative_to(base.resolve()) or not path.is_file() or sha(path)!=descriptor['sha256']:
        raise ValueError('Primary review input missing, changed or outside source root')
    return path


def reviewed_ocr_pages(claim, base, pages):
    """Recreate only explicitly reviewed pages with pinned tools and OCR data."""
    recipe=claim['ocr']
    if recipe['language']!='eng' or recipe['psm']!=6 or recipe['scale_to']!=2200:
        raise ValueError('Unsupported reviewed OCR recipe')
    engine=subprocess.run(['tesseract','--version'],check=True,capture_output=True).stdout.decode().splitlines()[0]
    poppler=subprocess.run(['pdftoppm','-v'],check=True,capture_output=True).stderr.decode().splitlines()[0]
    dictionary=Path(recipe['traineddata_path'])
    if (engine!=recipe['engine_version'] or poppler!=recipe['renderer_version']
            or dictionary.name!='eng.traineddata' or not dictionary.is_file()
            or sha(dictionary)!=recipe['traineddata_sha256']):
        raise ValueError('Reviewed OCR tool or language data changed')
    seen=set()
    for item in recipe['pages']:
        page=item['pdf_page']
        if page in seen or not 1<=page<=len(pages):raise ValueError('Invalid or duplicate reviewed OCR page')
        seen.add(page)
        checked_path(base,item['render']);checked_path(base,item['text'])
        with tempfile.TemporaryDirectory(prefix='dvmg-regulatory-ocr-') as directory:
            prefix=Path(directory)/'page'
            subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-scale-to','2200','-singlefile','-png',str(base/claim['pdf']['path']),str(prefix)],check=True,capture_output=True)
            rendered=prefix.with_suffix('.png')
            if sha(rendered)!=item['render']['sha256']:raise ValueError('Reviewed OCR rendering changed')
            result=subprocess.run(['tesseract',str(rendered),'stdout','--tessdata-dir',str(dictionary.parent),'-l','eng','--psm','6'],check=True,capture_output=True)
            if hashlib.sha256(result.stdout).hexdigest()!=item['text']['sha256']:
                raise ValueError('Reviewed OCR text reconstruction changed')
            pages[page-1]=result.stdout.decode()
    if not {claim['pdf_page'],claim.get('period_page',claim['pdf_page'])}.issubset(seen):
        raise ValueError('Both value and reporting-date OCR pages must be reviewed')
    return pages


def reconstruct(claim, base):
    if claim.get('review_status')!='visual_table_reviewed' or claim.get('unit')!='percent':
        raise ValueError('Reviewed percentage cell required')
    if claim['metric'] not in ('capital_adequacy','liquidity_coverage'):
        raise ValueError('Unsupported regulatory metric')
    permitted={'consolidated_regulatory','standalone_regulatory','standalone_and_consolidated_regulatory','bank_regulatory'}
    if claim.get('reporting_basis') not in permitted or not claim.get('scope_note'):
        raise ValueError('Explicit regulatory perimeter and scope note required')
    for key in ('pdf','text','render',*(['scope_render'] if claim.get('scope_render') else [])):
        checked_path(base,claim[key])
    # Regenerate native text, rather than trusting editable saved extraction bytes.
    result=subprocess.run(['pdftotext','-layout',str(base/claim['pdf']['path']),'-'],check=True,capture_output=True)
    if hashlib.sha256(result.stdout).hexdigest()!=claim['text']['sha256']:
        raise ValueError('Primary PDF text reconstruction changed; review again')
    pages=result.stdout.decode().split('\f')
    mode=claim.get('extraction_method','native_text')
    if mode=='reviewed_page_ocr':pages=reviewed_ocr_pages(claim,base,pages)
    elif mode!='native_text':raise ValueError('Unsupported primary extraction method')
    index=claim['pdf_page']-1
    if not 0<=index<len(pages):raise ValueError('Reviewed page outside document')
    page=pages[index]
    context_page=claim.get('period_page',claim['pdf_page'])-1
    anchor=claim.get('period_anchor','')
    if not 0<=context_page<len(pages) or not anchor or anchor not in re.sub(r'\s+',' ',pages[context_page]):
        raise ValueError('Reviewed reporting-date anchor absent')
    normalized=re.sub(r'(\d)(st|nd|rd|th)\b',r'\1',anchor)
    # Preserve numeric date separators; remove punctuation only for named months.
    numeric_date=bool(re.fullmatch(r'\d{2}\.\d{2}\.\d{4}',normalized))
    if not numeric_date:normalized=re.sub(r'\s+',' ',normalized.replace(',',' ').replace('.','')).strip()
    normalized=re.sub(r'\bSept\b','Sep',normalized)
    parsed=None
    for fmt in ('%B %d %Y','%d %B %Y','%d %b %Y','%b %d %Y','%Y-%m-%d','%d.%m.%Y','%d-%b-%Y'):
        try:parsed=datetime.strptime(normalized,fmt).date().isoformat();break
        except ValueError:pass
    if parsed!=claim['period_end']:raise ValueError('Reporting date disagrees with source anchor')
    for context in claim.get('context_reviews',[]):
        checked_path(base,context['render'])
        context_index=context['pdf_page']-1
        if not 0<=context_index<len(pages) or not context.get('guards'):
            raise ValueError('Reviewed context page invalid')
        for guard in context['guards']:
            if guard not in pages[context_index]:raise ValueError('Reviewed context heading absent')
    for guard in claim['page_guards']:
        if guard not in page:raise ValueError('Reviewed period/scope/table heading absent')
    table=page
    if claim.get('table_block'):
        start,end=claim['table_block']['start'],claim['table_block']['end']
        if not start or not end or page.count(start)!=1 or page.count(end)!=1 or page.index(start)>=page.index(end):
            raise ValueError('Reviewed table block ambiguous, missing or reversed')
        table=page.split(start,1)[1].split(end,1)[0]
    matches=[line for line in table.splitlines() if re.search(claim['row_pattern'],line)]
    if len(matches)!=1:raise ValueError('Source row ambiguous or missing')
    encoding=claim.get('cell_encoding','inline_percent')
    if encoding=='inline_percent':
        numbers=[float(n) for n in re.findall(r'(-?\d+(?:\.\d+)?)\s*%',matches[0])]
    elif encoding=='bare_percent_values':
        # Units must be explicit in the source row; do not parse the row number.
        parts=matches[0].split('(%)')
        if len(parts)!=2 or not re.fullmatch(r'\s*-?\d+(?:\.\d+)?(?:\s+-?\d+(?:\.\d+)?)*\s*',parts[1]):
            raise ValueError('Explicit percent label and pure numeric cells required')
        numbers=[float(n) for n in parts[1].split()]
    else:raise ValueError('Unsupported source percentage encoding')
    if len(numbers)!=claim['expected_percentage_columns']:
        raise ValueError('Source percentage columns changed')
    position=claim['percentage_column']
    if not isinstance(position,int) or position<0 or position>=len(numbers):raise ValueError('Invalid reviewed column')
    value=numbers[position]
    if not number(claim.get('reported_percent')) or abs(value-claim['reported_percent'])>1e-9:
        raise ValueError('Reviewed value disagrees with reconstructed source cell')
    if not 0<value<1000:raise ValueError('Invalid regulatory percentage')
    return value/100


def regulatory_inputs(base, symbol, isin, model, as_of, max_age_days=200, expected_claims_sha256=None):
    path=base/'claims.json'
    if model!='bank' or not path.exists():return {},[]
    if expected_claims_sha256 and sha(path)!=expected_claims_sha256:raise ValueError('Regulatory review claims changed; new reviewed configuration required')
    payload=json.loads(path.read_text())
    claims=[c for c in payload['claims'] if c['symbol']==symbol]
    features={};notes=[]
    for claim in claims:
        if claim['isin']!=isin:raise ValueError('Regulatory source current identity mismatch')
        if claim['metric'] in features:raise ValueError('Duplicate current regulatory claim')
        value=reconstruct(claim,base)
        fresh=dated(claim['period_end'],as_of,max_age_days)
        kind=claim['measurement_basis']
        if kind!=('period_end' if claim['metric']=='capital_adequacy' else 'quarter_daily_average'):
            raise ValueError('Capital instant or liquidity quarter-average basis changed')
        features[claim['metric']]={'value':value if fresh else None,'reported_value':value,
            'status':'available' if fresh else 'stale','period_end':claim['period_end'],
            'freshness_kind':'quarterly','reporting_basis':claim['reporting_basis'],
            'measurement_basis':kind,'input_unit':'fraction','source':'Official issuer regulatory disclosure; visually reviewed cell',
            'source_url':claim['source_url']+'#page='+str(claim['pdf_page']),
            'source_pdf_sha256':claim['pdf']['sha256'],'source_page':claim['pdf_page'],
            'source_formula':'Reported regulatory percentage / 100; '+kind.replace('_',' '),
            'announcement_date':None,'scope_note':claim['scope_note'],
            'extraction_method':claim.get('extraction_method','native_text'),
            'reason':None if fresh else 'Regulatory reporting date is future or outside quarterly freshness window',
            'primary_cell_visually_reviewed':True}
        notes.append(claim['scope_note'])
    return features,notes
