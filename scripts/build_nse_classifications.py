"""Build the current classification artifact from saved primary NSE evidence."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import hashlib
import json
from industry_classification import official_classification_source, classification_key, admit_quote_page_classifications, admit_supplemental_classifications

ROOT=Path(__file__).resolve().parents[1]


def correct_split_taxonomy_rows(taxonomy):
    # Official PDF page 15 ends this cell after "Tractors,"; page 16 continues it.
    for row in taxonomy['rows']:
        if row['basicIndustryCode']=='IN070202004':
            row['basicIndustry']='Dealers–Commercial Vehicles, Tractors, Construction Vehicles'
    taxonomy['extractionCorrections']=[{'basicIndustryCode':'IN070202004','pages':[15,16],
        'reason':'Basic Industry cell continues across the PDF page boundary'}]


def use_observed_exchange_labels(source, observations):
    """Use current quote spelling for admitted codes, avoiding PDF line-wrap spaces."""
    raw={row['requestedSymbol']:row for row in observations if not row.get('error')}
    levels=[('macroCode','macro','macro','macro'),('sectorCode','sector','sector','sector'),
            ('industryCode','nseIndustry','industry','industry'),('basicIndustryCode','industry','basicIndustry','basicIndustry')]
    labels=defaultdict(Counter)
    for stock in source['stocks']:
        observed=raw.get(stock['symbol'],{})
        for code,key,api_key,_ in levels:
            value=observed.get(api_key)
            if value and '\ufffd' not in value and classification_key(value)==classification_key(stock[key]):
                labels[stock[code]][value]+=1
    preferred={code:counts.most_common(1)[0][0] for code,counts in labels.items()}
    for stock in source['stocks']:
        for code,key,_,_ in levels:
            stock[key]=preferred.get(stock[code],stock[key])
    for row in source['catalog']:
        for code,_,_,key in levels:
            row[key]=preferred.get(row[code],row[key])
        row['name']=row['basicIndustry']


def build():
    from nse_universe import UNIVERSE,SOURCES,build_universe
    directory=ROOT/'data/top-down/classification/sources/official-2026-12-14'
    taxonomy=json.loads((directory/'taxonomy.json').read_text())
    correct_split_taxonomy_rows(taxonomy)
    universe=build_universe()
    metadata={row['Symbol']:row for row in universe['stocks']}
    master={row['SYMBOL'].strip():{k.strip():v.strip() for k,v in row.items()} for row in csv.DictReader((directory/'EQUITY_L.csv').open())}
    for symbol,row in metadata.items():
        if symbol in master:
            isin=master[symbol]['ISIN NUMBER']
            if row.get('ISIN Code') and row['ISIN Code'] != isin:
                raise ValueError('Conflicting NSE security-master ISIN: '+symbol)
            row['ISIN Code']=isin
    # NSE/CML/77724 explicitly links this old cache key to the current symbol.
    rename=json.loads((directory/'renames.json').read_text())
    for row in rename:
        if row['effectiveOn'] <= '2026-12-14' and row['oldSymbol'] in metadata:
            if row['sourceUrl']!='https://nsearchives.nseindia.com/content/circulars/CML77724.pdf':
                raise ValueError('Unreviewed rename source')
            metadata[row['oldSymbol']]['ISIN Code']=master[row['newSymbol']]['ISIN NUMBER']
    paths=sorted((directory/'quotes').rglob('*.json'))+sorted((SOURCES/'quotes').glob('*.json'))
    observations=[json.loads(p.read_text()) for p in paths]
    for row in observations:
        current=row.get('symbol')
        if current in metadata and metadata[current]['ISIN Code']==row.get('isin'):
            row['requestedSymbol']=current
    source=official_classification_source(taxonomy,observations,metadata,'2026-12-14')
    page_rechecks=SOURCES/'quote-page-rechecks.json'
    if page_rechecks.exists():
        admit_quote_page_classifications(source,json.loads(page_rechecks.read_text()),metadata)
    supplements=[(SOURCES/'bse-quote-page-rechecks.json','BSE'),(SOURCES/'screener-classification-rechecks.json','Screener')]
    for path,provider in supplements:
        if path.exists():admit_supplemental_classifications(source,json.loads(path.read_text()),metadata,provider)
    for row in source['stocks']:row.setdefault('classificationProvider','NSE')
    source['mappingSources']=dict(Counter(row['classificationProvider'] for row in source['stocks']))
    source['source']='Official NSE taxonomy · NSE/BSE exchange assignments and explicitly labelled Screener classification codes'
    use_observed_exchange_labels(source,observations)
    source['universe']=universe['stocks']
    source['evidence']=[{'path':str(p.relative_to(ROOT)), 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [directory/'taxonomy.json',directory/'nse-industry-structure-2023-07.pdf',directory/'EQUITY_L.csv',directory/'renames.json',directory/'CML77724.pdf',*paths]]
    source['evidence'] += [{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [UNIVERSE,SOURCES/'EQUITY_L.csv',SOURCES/'SME_EQUITY_L.csv',SOURCES/'NSE_TRUSTS.csv',SOURCES/'INVITS_L.csv',SOURCES/'REITS_L.csv',SOURCES/'identity-renames.json',SOURCES/'CML64913.pdf',page_rechecks] if p.exists()]
    source['evidence'] += [{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p,_ in supplements if p.exists()]
    target=ROOT/'data/india-rrg/classification/nse-universe-2026-12-14.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary=target.with_suffix('.tmp');temporary.write_text(json.dumps(source,indent=2)+'\n');temporary.replace(target)
    catalog={}
    for level,code_key,name_key,prefix in [('sector','sectorCode','sector','nse-sector:'),('industry','industryCode','industry','nse-industry:'),('basic','basicIndustryCode','basicIndustry','nse-basic:')]:
        groups={row[code_key]:row[name_key] for row in source['catalog']}
        catalog[level]=[dict(id=prefix+code,code=code,name=name,count=sum(stock[code_key]==code for stock in source['stocks']),
                            label=f"{name} ({sum(stock[code_key]==code for stock in source['stocks'])})") for code,name in groups.items()]
    catalog['unmapped']=[dict(**row,name=metadata[row['symbol']]['Company Name']) for row in source['pending']]
    catalog['mappingSources']=source['mappingSources']
    target=ROOT/'src/data/nseClassificationCatalog.json'
    temporary=target.with_suffix('.tmp');temporary.write_text(json.dumps(catalog,indent=2)+'\n');temporary.replace(target)
    print(json.dumps({'mapped':len(source['stocks']),'pending':len(source['pending']),'catalog':len(source['catalog'])}))


if __name__=='__main__':
    build()
