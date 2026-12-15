import pytest
from scripts.industry_classification import current_industry_metadata
from scripts.industry_classification import official_classification_source
from scripts.industry_classification import admit_quote_page_classifications
from scripts.industry_classification import admit_supplemental_classifications


def test_bse_identity_reconciliation_admits_modern_label_without_legacy_inference():
    taxonomy,_,meta=official_fixture();source=official_classification_source(taxonomy,[],meta,'2026-12-14')
    row={'symbol':'EXAMPLE','identity':'(EXAMPLE | 123456 | INE000A01010)',
         'sourceUrl':'https://www.bseindia.com/stock-share-price/example-ltd/example/123456',
         'basicIndustry':'Example Services & Consulting'}
    evidence={'observedOn':'2026-12-14','records':[row]}
    admit_supplemental_classifications(source,evidence,meta,'BSE')
    assert not source['pending'] and source['stocks'][0]['classificationProvider']=='BSE'
    with pytest.raises(ValueError,match='identity/source mismatch'):
        admit_supplemental_classifications(source,dict(evidence,records=[dict(row,identity='(EXAMPLE | 123456 | INE999A01010)')]),meta,'BSE')


def test_provider_classification_requires_exact_symbol_name_and_complete_taxonomy_code_chain():
    taxonomy,_,meta=official_fixture();meta['EXAMPLE']['Company Name']='Example Limited'
    source=official_classification_source(taxonomy,[],meta,'2026-12-14')
    row={'symbol':'EXAMPLE','name':'Example Ltd','sourceUrl':'https://www.screener.in/company/EXAMPLE/',
         'exchangeUrl':'https://www.nseindia.com/get-quotes/equity?symbol=EXAMPLE',
         'classificationLinks':[dict(name='Example Services & Consulting',url='https://www.screener.in/market/IN09/IN0901/IN090101/IN090101001/')]}
    evidence={'observedOn':'2026-12-14','records':[row]}
    admit_supplemental_classifications(source,evidence,meta,'Screener')
    assert source['stocks'][0]['classificationProvider']=='Screener'
    for bad in [dict(row,name='Other Limited'),dict(row,exchangeUrl='https://www.nseindia.com/get-quotes/equity?symbol=WRONG'),
                dict(row,classificationLinks=[dict(name='Example Services & Consulting',url='https://www.screener.in/market/IN09/WRONG/IN090101/IN090101001/')])]:
        with pytest.raises(ValueError):admit_supplemental_classifications(source,dict(evidence,records=[bad]),meta,'Screener')


def test_quote_page_basic_industry_resolves_exact_official_parent_chain():
    taxonomy,_,meta=official_fixture()
    meta['EXAMPLE']['Company Name']='Example Limited'
    source=official_classification_source(taxonomy,[],meta,'2026-12-14')
    record={'symbol':'EXAMPLE','name':'Example Limited (INE000A01010)',
            'sourceUrl':'https://www.nseindia.in/get-quote/equity/EXAMPLE/Example-Limited',
            'basicIndustry':'Example Services & Consulting','quoteAsOf':'14-Dec-2026 16:00:00 IST'}
    evidence={'observedOn':'2026-12-14','records':[record]}
    result=admit_quote_page_classifications(source,evidence,meta)
    assert not result['pending']
    assert result['stocks'][0]['industryCode']=='IN090101'
    assert result['stocks'][0]['sectorCode']=='IN0901'
    assert result['stocks'][0]['sourceUrl']==record['sourceUrl']
    assert 'parent chain' in result['stocks'][0]['classificationBasis']
    for changes,message in [({'name':'Example Limited (INE001A01010)'},'ISIN mismatch'),
                            ({'name':'Different Limited'},'company name mismatch'),
                            ({'sourceUrl':'https://other.test'},'URL')]:
        with pytest.raises(ValueError,match=message):
            admit_quote_page_classifications(source,dict(evidence,records=[dict(record,**changes)]),meta)


@pytest.mark.parametrize('basic,asof',[('Example Services',True),('-',True),('Example Services & Consulting',False)])
def test_quote_page_never_infers_legacy_or_unavailable_classifications(basic,asof):
    taxonomy,_,meta=official_fixture();meta['EXAMPLE']['Company Name']='Example Limited'
    source=official_classification_source(taxonomy,[],meta,'2026-12-14')
    row={'symbol':'EXAMPLE','name':'Example Limited','sourceUrl':'https://www.nseindia.in/get-quote/equity/EXAMPLE/Example-Limited',
         'basicIndustry':basic,'quoteAsOf':'14-Dec-2026' if asof else None}
    result=admit_quote_page_classifications(source,{'observedOn':'2026-12-14','records':[row]},meta)
    assert not result['stocks'] and len(result['pending'])==1


def test_only_verified_current_identities_are_admitted_without_name_inference():
    source={'observedOn':'2026-12-14','catalog':[{'name':'Parts'}], 'stocks':[
        {'symbol':'A','isin':'ISIN-A','industry':'Parts'},
        {'symbol':'A','isin':'ISIN-A','industry':'Parts'},
        {'symbol':'B','isin':'WRONG','industry':'Parts'},
        {'symbol':'C','isin':'ISIN-C','industry':'Unknown'},
        {'symbol':'OUTSIDE','industry':'Parts'}]}
    meta={'A':{'ISIN Code':'ISIN-A'},'B':{'ISIN Code':'ISIN-B'},'C':{},'UNMAPPED':{}}
    assert list(current_industry_metadata(source,meta,'2026-12-14'))==['A']
    assert current_industry_metadata(source,meta,'2026-12-13')=={}


def test_conflicting_classification_cannot_silently_overwrite_an_identity():
    source={'observedOn':'2026-12-14','catalog':[{'name':'Parts'},{'name':'Banks'}],
            'stocks':[{'symbol':'A','industry':'Parts'},{'symbol':'A','industry':'Banks'}]}
    with pytest.raises(ValueError,match='Conflicting industry'):
        current_industry_metadata(source,{'A':{}},'2026-12-14')


def official_fixture():
    taxonomy={'rows':[{'macro':'Services','macroCode':'IN09','sector':'Services','sectorCode':'IN0901',
        'industry':'Other Services','industryCode':'IN090101','basicIndustry':'Example, Services & Consulting','basicIndustryCode':'IN090101001'}]}
    quote={'requestedSymbol':'EXAMPLE','symbol':'EXAMPLE','isin':'INE000A01010','macro':'Services','sector':'Services',
           'industry':'Other Services','basicIndustry':'Example Services & Consulting'}
    return taxonomy,quote,{'EXAMPLE':{'ISIN Code':'INE000A01010'}}


def test_official_admission_joins_all_four_levels_and_preserves_codes():
    taxonomy,row,meta=official_fixture()
    result=official_classification_source(taxonomy,[row],meta,'2026-12-14')
    admitted=result['stocks'][0]
    assert admitted['industry']=='Example, Services & Consulting'
    assert admitted['basicIndustryCode']=='IN090101001'
    assert admitted['nseIndustry']=='Other Services'
    assert result['pending']==[]
    assert current_industry_metadata(result,meta,'2026-12-13')=={}
    for update in ({'isin':'INE111A01010'},{'sector':'Other'},{'basicIndustry':'Example Services'},{'error':'No response'}):
        rejected=official_classification_source(taxonomy,[{**row,**update}],meta,'2026-12-14')
        assert rejected['stocks']==[] and len(rejected['pending'])==1


def test_official_rename_requires_matching_saved_isin_and_keeps_original_cache_key():
    taxonomy,row,meta=official_fixture()
    row['symbol']='RENAMED'
    result=official_classification_source(taxonomy,[{'requestedSymbol':'EXAMPLE','error':'Old symbol unavailable'},row],meta,'2026-12-14')
    assert result['stocks'][0]['symbol']=='EXAMPLE'
    assert result['stocks'][0]['exchangeSymbol']=='RENAMED'
    assert result['pending']==[]
    assert official_classification_source(taxonomy,[row],{'EXAMPLE':{}},'2026-12-14')['stocks']==[]


def test_ambiguous_official_hierarchy_is_rejected():
    taxonomy,row,meta=official_fixture()
    taxonomy['rows'].append(dict(taxonomy['rows'][0]))
    with pytest.raises(ValueError,match='Ambiguous official'):
        official_classification_source(taxonomy,[row],meta,'2026-12-14')
