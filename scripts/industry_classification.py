"""Admit exact-symbol current-stock industry identities; never infer missing labels."""
from __future__ import annotations
import re
from urllib.parse import quote
from urllib.parse import urlparse, parse_qs


def classification_key(value):
    """NSE's JSON omits punctuation present in the published classification PDF."""
    return re.sub(r'[^a-z0-9]', '', str(value or '').lower())


def official_classification_source(taxonomy, observations, metadata, observed_on):
    """Join all four exchange labels uniquely; never fuzzy-match business names."""
    levels = ('macro', 'sector', 'industry', 'basicIndustry')
    hierarchy = {}
    for row in taxonomy['rows']:
        key = tuple(classification_key(row[level]) for level in levels)
        if key in hierarchy:
            raise ValueError('Ambiguous official hierarchy')
        hierarchy[key] = row
    accepted, pending = {}, {}
    for row in observations:
        symbol = row['requestedSymbol']
        if symbol not in metadata:
            continue
        reason = row.get('error')
        isin = row.get('isin', '')
        known_isin = metadata[symbol].get('ISIN Code')
        if not reason and (not re.fullmatch(r'IN[A-Z0-9]{10}', isin) or (known_isin and known_isin != isin)):
            reason = 'Exchange ISIN does not match the saved identity'
        if not reason and row.get('symbol') != symbol:
            # A rename is admitted only when the saved ISIN establishes identity.
            if not known_isin or known_isin != isin:
                reason = 'Changed symbol requires a verified matching ISIN'
        match = hierarchy.get(tuple(classification_key(row.get(level)) for level in levels))
        if not reason and not match:
            reason = 'Exchange hierarchy differs from the published taxonomy; review required'
        if reason:
            pending[symbol] = {'symbol':symbol, 'reason':reason}
            continue
        record = dict(symbol=symbol, exchangeSymbol=row['symbol'], isin=isin,
                      industry=match['basicIndustry'], basicIndustryCode=match['basicIndustryCode'],
                      nseIndustry=match['industry'], industryCode=match['industryCode'],
                      sector=match['sector'], sectorCode=match['sectorCode'],
                      macro=match['macro'], macroCode=match['macroCode'],
                      exchangeUpdatedAt=row.get('exchangeUpdatedAt'),
                      sourceUrl='https://www.nseindia.com/api/NextApi/apiClient/GetQuoteApi?functionName=getSymbolData&marketType=N&series='+quote(row.get('tradingSeries','EQ'),safe='')+'&symbol='+quote(row['symbol'],safe=''))
        if symbol in accepted and accepted[symbol] != record:
            raise ValueError('Conflicting official classification identity')
        accepted[symbol] = record
        pending.pop(symbol, None)
    for symbol in set(metadata)-set(accepted)-set(pending):
        pending[symbol] = {'symbol':symbol, 'reason':'Exchange classification not yet available'}
    pending = {symbol:row for symbol,row in pending.items() if symbol not in accepted}
    return dict(version='nse-classification-1', source='NSE official company quote classifications',
                sourceUrl='https://www.nseindia.com/', observedOn=observed_on,
                classificationLevel='Basic Industry', taxonomy=taxonomy,
                catalog=[dict(name=row['basicIndustry'], code=row['basicIndustryCode'], **row) for row in taxonomy['rows']],
                stocks=sorted(accepted.values(),key=lambda row:row['symbol']),
                pending=sorted(pending.values(),key=lambda row:row['symbol']))


def admit_quote_page_classifications(source, evidence, metadata):
    """Resolve a displayed basic industry through its unique official parent chain.

    The quote page does not display the other three tiers. Those labels/codes
    come from the official taxonomy, never a business-name similarity mapping.
    ISIN is checked when displayed; otherwise the exact symbol AND company name
    must agree with the official securities master.
    """
    if evidence['observedOn']!=source['observedOn']:
        raise ValueError('Quote-page observation date differs')
    catalog={}
    for row in source['catalog']:
        key=classification_key(row['basicIndustry'])
        if key in catalog:raise ValueError('Ambiguous basic-industry label')
        catalog[key]=row
    accepted={r['symbol']:r for r in source['stocks']}
    pending={r['symbol']:r for r in source['pending']}
    for observed in evidence['records']:
        symbol=observed['symbol']
        if symbol not in metadata:raise ValueError('Unknown NSE quote-page identity')
        expected=metadata[symbol]
        url=observed['sourceUrl']
        if not url.startswith('https://www.nseindia.in/get-quote/equity/'+symbol+'/'):
            raise ValueError('Unverified NSE quote-page URL')
        name=observed.get('name','')
        shown_isin=re.search(r'\((IN[A-Z0-9]{10})\)$',name)
        if shown_isin:
            if shown_isin.group(1)!=expected['ISIN Code']:raise ValueError('Quote-page ISIN mismatch')
            name=name[:shown_isin.start()].strip()
        if classification_key(name)!=classification_key(expected['Company Name']):
            raise ValueError('Quote-page company name mismatch: '+symbol)
        match=catalog.get(classification_key(observed.get('basicIndustry')))
        reason=None
        if not observed.get('basicIndustry') or observed['basicIndustry']=='-' or not observed.get('quoteAsOf'):
            reason='NSE quote page does not provide a current basic industry'
        elif match is None:
            reason='NSE quote page reports legacy label '+repr(observed['basicIndustry'])+' outside the current official taxonomy'
        if reason:
            if symbol not in accepted:pending[symbol]={'symbol':symbol,'reason':reason}
            continue
        if symbol in accepted:
            if accepted[symbol]['basicIndustryCode']!=match['basicIndustryCode']:
                raise ValueError('Conflicting primary classifications: '+symbol)
            continue
        accepted[symbol]=dict(symbol=symbol,exchangeSymbol=symbol,isin=expected['ISIN Code'],
            industry=match['basicIndustry'],basicIndustryCode=match['basicIndustryCode'],
            nseIndustry=match['industry'],industryCode=match['industryCode'],sector=match['sector'],sectorCode=match['sectorCode'],
            macro=match['macro'],macroCode=match['macroCode'],sourceUrl=url,exchangeUpdatedAt=observed['quoteAsOf'],
            classificationBasis='NSE quote-page basic industry; parent chain from official NSE taxonomy',
            identityBasis='Displayed ISIN and official master' if shown_isin else 'Exact displayed company name and symbol matched to official master')
        pending.pop(symbol,None)
    source['stocks']=sorted(accepted.values(),key=lambda row:row['symbol'])
    source['pending']=sorted(pending.values(),key=lambda row:row['symbol'])
    return source


def admit_supplemental_classifications(source, evidence, metadata, provider):
    """Explicit BSE ISIN / Screener taxonomy-code evidence, never inferred labels."""
    if provider not in ('BSE','Screener') or evidence['observedOn']!=source['observedOn']:
        raise ValueError('Unreviewed classification source/date')
    catalog={r['basicIndustryCode']:r for r in source['catalog']}
    labels={classification_key(r['basicIndustry']):r for r in catalog.values()}
    accepted={r['symbol']:r for r in source['stocks']}
    pending={r['symbol']:r for r in source['pending']}
    for row in evidence['records']:
        symbol=row['symbol'];known=metadata[symbol];url=row['sourceUrl']
        if provider=='BSE':
            identity=re.fullmatch(r'\(([^|]+)\s*\|\s*(\d+)\s*\|\s*(IN[A-Z0-9]{10})(?:\s*\|[^)]*)?\s*\)',row['identity'])
            parsed=urlparse(url)
            if (not identity or identity.group(3)!=known['ISIN Code'] or parsed.scheme!='https'
                or parsed.netloc!='www.bseindia.com' or not parsed.path.startswith('/stock-share-price/')
                or parsed.path.rstrip('/').split('/')[-1]!=identity.group(2)):
                raise ValueError('BSE classification identity/source mismatch: '+symbol)
            match=labels.get(classification_key(row['basicIndustry']))
            identity_basis='Exact displayed BSE ISIN matched to official NSE securities master'
        else:
            parsed=urlparse(url);exchange=urlparse(row['exchangeUrl'])
            name=lambda v:classification_key(re.sub(r'\b(?:Limited|Ltd)\.?$', '',v,flags=re.I).strip())
            if (parsed.scheme!='https' or parsed.netloc!='www.screener.in' or parsed.path not in (f'/company/{symbol}/',f'/company/{symbol}/consolidated/')
                or exchange.scheme!='https' or exchange.netloc!='www.nseindia.com' or exchange.path!='/get-quotes/equity'
                or parse_qs(exchange.query).get('symbol')!=[symbol] or name(row['name'])!=name(known['Company Name'])):
                raise ValueError('Screener classification identity/source mismatch: '+symbol)
            links=[]
            for link in row['classificationLinks']:
                path=urlparse(link['url'])
                if path.scheme!='https' or path.netloc!='www.screener.in':raise ValueError('Untrusted taxonomy link')
                codes=path.path.strip('/').split('/')
                if len(codes)==5 and codes[0]=='market':links.append((link,codes[1:]))
            if len(links)!=1:raise ValueError('Missing unique basic-industry code')
            link,codes=links[0];match=catalog.get(codes[-1])
            if not match or codes!=[match[k] for k in ('macroCode','sectorCode','industryCode','basicIndustryCode')] or classification_key(link['name'])!=classification_key(match['basicIndustry']):
                raise ValueError('Screener codes disagree with official NSE taxonomy')
            identity_basis='Exact NSE symbol link and company name matched to official master; classification provider reported'
        if not match:raise ValueError('Classification outside official taxonomy: '+symbol)
        if symbol in accepted:
            if accepted[symbol]['basicIndustryCode']!=match['basicIndustryCode']:raise ValueError('Conflicting admitted classification: '+symbol)
            continue
        accepted[symbol]=dict(symbol=symbol,exchangeSymbol=symbol,isin=known['ISIN Code'],industry=match['basicIndustry'],
            basicIndustryCode=match['basicIndustryCode'],nseIndustry=match['industry'],industryCode=match['industryCode'],
            sector=match['sector'],sectorCode=match['sectorCode'],macro=match['macro'],macroCode=match['macroCode'],sourceUrl=url,
            classificationProvider=provider,classificationObservedOn=evidence['observedOn'],
            classificationBasis=provider+' published basic industry; parent chain from official NSE taxonomy',identityBasis=identity_basis)
        pending.pop(symbol,None)
    source['stocks']=sorted(accepted.values(),key=lambda r:r['symbol'])
    source['pending']=sorted(pending.values(),key=lambda r:r['symbol'])
    return source


def current_industry_metadata(source, metadata, as_of):
    names = {row['name'] for row in source['catalog']}
    if len(names) != len(source['catalog']):
        raise ValueError('Duplicate industry catalog identity')
    accepted = {}
    if source['observedOn'] > as_of:
        return accepted
    for row in source['stocks']:
        symbol = row['symbol']
        if symbol not in metadata or row['industry'] not in names:
            continue
        known_isin = metadata[symbol].get('ISIN Code')
        if known_isin and known_isin != row.get('isin'):
            continue
        if symbol in accepted and accepted[symbol] != row:
            raise ValueError(f'Conflicting industry identities for {symbol}')
        accepted[symbol] = row
    return accepted
