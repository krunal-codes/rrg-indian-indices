"""Synthetic integrity fixtures; real cells have separate offline reconstruction."""
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_regulatory_inputs as regulatory


@pytest.fixture
def reviewed(tmp_path,monkeypatch):
    text=b'Synthetic Bank 2026-09-30\nStandalone Consolidated\nTotal capital ratio 19.00% 18.00%\n'
    claim={'symbol':'TEST','isin':'TESTISIN','metric':'capital_adequacy','unit':'percent',
        'review_status':'visual_table_reviewed','reporting_basis':'consolidated_regulatory',
        'scope_note':'Synthetic regulatory perimeter; no accounting-scope alias',
        'measurement_basis':'period_end','period_end':'2026-09-30','period_anchor':'2026-09-30',
        'source_url':'https://example.invalid/synthetic-unit-fixture','pdf_page':1,
        'row_pattern':r'^Total capital ratio','percentage_column':1,
        'expected_percentage_columns':2,'reported_percent':18,
        'page_guards':['Synthetic Bank','2026-09-30','Standalone Consolidated']}
    for key,raw in [('pdf',b'%PDF synthetic unit fixture'),('text',text),('render',b'synthetic reviewed rendering')]:
        filename='fixture.'+key;(tmp_path/filename).write_bytes(raw)
        claim[key]={'path':filename,'sha256':hashlib.sha256(raw).hexdigest()}
    monkeypatch.setattr(regulatory.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=text))
    return tmp_path,claim


def test_reconstruct_preserves_reviewed_consolidated_column_and_units(reviewed):
    base,claim=reviewed
    assert regulatory.reconstruct(claim,base)==.18


@pytest.mark.parametrize('key',['pdf','text','render'])
def test_changed_review_inputs_never_reach_scoring(reviewed,key):
    base,claim=reviewed;(base/claim[key]['path']).write_bytes(b'changed')
    with pytest.raises(ValueError,match='changed'):regulatory.reconstruct(claim,base)


@pytest.mark.parametrize('field,value',[
    ('review_status','pending'),('unit','fraction'),('reporting_basis','consolidated'),
    ('scope_note',''),('metric','tier1'),('percentage_column',0),
    ('expected_percentage_columns',1),('reported_percent',19),('pdf_page',2),
    ('period_end','2026-06-30'),('period_anchor','2027-03-31'),('page_guards',['2027-03-31']),('row_pattern','missing row')])
def test_unsupported_or_conflicting_claim_is_rejected(reviewed,field,value):
    base,claim=reviewed;claim[field]=value
    with pytest.raises(ValueError):regulatory.reconstruct(claim,base)


def test_regenerated_text_must_match_saved_review(reviewed,monkeypatch):
    base,claim=reviewed
    monkeypatch.setattr(regulatory.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=b'different extraction'))
    with pytest.raises(ValueError,match='reconstruction changed'):regulatory.reconstruct(claim,base)


def test_period_freshness_identity_basis_and_duplicates(reviewed):
    base,claim=reviewed
    def save(items):
        (base/'claims.json').write_text(json.dumps({'claims':items}))
    save([claim])
    with pytest.raises(ValueError,match='claims changed'):regulatory.regulatory_inputs(base,'TEST','TESTISIN','bank','2026-12-12',expected_claims_sha256='wrong')
    f,_=regulatory.regulatory_inputs(base,'TEST','TESTISIN','bank','2026-12-12')
    assert f['capital_adequacy']['value']==.18
    stale,_=regulatory.regulatory_inputs(base,'TEST','TESTISIN','bank','2027-12-12')
    assert stale['capital_adequacy']['value'] is None and stale['capital_adequacy']['reported_value']==.18
    with pytest.raises(ValueError,match='identity'):regulatory.regulatory_inputs(base,'TEST','WRONG','bank','2026-12-12')
    claim['measurement_basis']='quarter_daily_average';save([claim])
    with pytest.raises(ValueError,match='basis changed'):regulatory.regulatory_inputs(base,'TEST','TESTISIN','bank','2026-12-12')
    claim['measurement_basis']='period_end';save([claim,copy.deepcopy(claim)])
    with pytest.raises(ValueError,match='Duplicate'):regulatory.regulatory_inputs(base,'TEST','TESTISIN','bank','2026-12-12')
    assert regulatory.regulatory_inputs(base,'TEST','TESTISIN','nbfc','2026-12-12')==({},[])


def replace_fixture_text(base,claim,monkeypatch,text):
    raw=text.encode();(base/claim['text']['path']).write_bytes(raw)
    claim['text']['sha256']=hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(regulatory.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=raw))


@pytest.mark.parametrize('anchor',['30.09.2026','30th September,2026','30-Sep-2026','30th Sept 2026'])
def test_source_date_formats_require_exact_date(reviewed,monkeypatch,anchor):
    base,claim=reviewed
    replace_fixture_text(base,claim,monkeypatch,anchor+'\nStandalone Consolidated\nTotal capital ratio 19.00% 18.00%\n')
    claim['period_anchor']=anchor;claim['page_guards']=['Standalone Consolidated']
    assert regulatory.reconstruct(claim,base)==.18
    claim['period_end']='2026-06-30'
    with pytest.raises(ValueError,match='disagrees'):regulatory.reconstruct(claim,base)


def test_bare_percentage_cells_exclude_ordinal_and_require_explicit_unit(reviewed,monkeypatch):
    base,claim=reviewed
    text='Synthetic Bank 2026-09-30\nStandalone Consolidated\n15 Total capital ratio (%) 19.00 18.00\n'
    replace_fixture_text(base,claim,monkeypatch,text)
    claim.update(row_pattern=r'^15 Total capital ratio',cell_encoding='bare_percent_values')
    assert regulatory.reconstruct(claim,base)==.18
    for invalid in [text.replace('(%)',''),text.replace('19.00 18.00','19.00 missing 18.00')]:
        replace_fixture_text(base,claim,monkeypatch,invalid)
        with pytest.raises(ValueError,match='percent label'):regulatory.reconstruct(claim,base)


def test_reviewed_block_disambiguates_repeated_scope_rows(reviewed,monkeypatch):
    base,claim=reviewed
    text='Synthetic Bank 2026-09-30\nStandalone Consolidated\nGroup CRAR\nTotal capital ratio 19.00% 18.00%\nParent CRAR\nTotal capital ratio 17.00% 16.00%\n'
    replace_fixture_text(base,claim,monkeypatch,text)
    with pytest.raises(ValueError,match='ambiguous'):regulatory.reconstruct(claim,base)
    claim['table_block']={'start':'Group CRAR','end':'Parent CRAR'}
    assert regulatory.reconstruct(claim,base)==.18
    for block in [{'start':'missing','end':'Parent CRAR'},{'start':'Parent CRAR','end':'Group CRAR'}]:
        claim['table_block']=block
        with pytest.raises(ValueError,match='block'):regulatory.reconstruct(claim,base)


@pytest.fixture
def ocr_review(reviewed,monkeypatch):
    base,claim=reviewed
    native=b'\f\f';ocr=b'Synthetic Bank 2026-09-30\nStandalone Consolidated\nTotal capital ratio 19.00% 18.00%\n'
    replace_fixture_text(base,claim,monkeypatch,native.decode())
    def desc(name,raw):
        (base/name).write_bytes(raw)
        return {'path':name,'sha256':hashlib.sha256(raw).hexdigest()}
    dictionary=base/'eng.traineddata';dictionary.write_bytes(b'synthetic language data')
    claim['extraction_method']='reviewed_page_ocr'
    claim['ocr']={'language':'eng','psm':6,'scale_to':2200,'engine_version':'tesseract test','renderer_version':'pdftoppm test',
        'traineddata_path':str(dictionary),'traineddata_sha256':regulatory.sha(dictionary),
        'pages':[{'pdf_page':1,'render':desc('ocr.png',b'ocr rendering'),'text':desc('ocr.txt',ocr)}]}
    def run(args,**kwargs):
        if args[0]=='pdftotext':return SimpleNamespace(stdout=native)
        if args==['tesseract','--version']:return SimpleNamespace(stdout=b'tesseract test\n')
        if args==['pdftoppm','-v']:return SimpleNamespace(stderr=b'pdftoppm test\n')
        if args[0]=='pdftoppm':Path(args[-1]+'.png').write_bytes(b'ocr rendering');return SimpleNamespace(stdout=b'')
        return SimpleNamespace(stdout=ocr)
    monkeypatch.setattr(regulatory.subprocess,'run',run)
    return base,claim


def test_ocr_requires_reproducible_render_text_tool_data_and_date_pages(ocr_review):
    base,claim=ocr_review
    assert regulatory.reconstruct(claim,base)==.18
    for field,value in [('engine_version','different'),('renderer_version','different'),('traineddata_sha256','wrong')]:
        changed=copy.deepcopy(claim);changed['ocr'][field]=value
        with pytest.raises(ValueError,match='tool or language'):regulatory.reconstruct(changed,base)
    changed=copy.deepcopy(claim);changed['period_page']=2
    with pytest.raises(ValueError,match='reporting-date OCR'):regulatory.reconstruct(changed,base)
    changed=copy.deepcopy(claim);changed['ocr']['pages']*=2
    with pytest.raises(ValueError,match='duplicate'):regulatory.reconstruct(changed,base)
    for key,raw in [('render',b'changed rendering'),('text',b'changed OCR')]:
        changed=copy.deepcopy(claim);entry=changed['ocr']['pages'][0][key]
        (base/entry['path']).write_bytes(raw);entry['sha256']=hashlib.sha256(raw).hexdigest()
        with pytest.raises(ValueError,match='changed'):regulatory.reconstruct(changed,base)
        (base/entry['path']).write_bytes(b'ocr rendering' if key=='render' else b'Synthetic Bank 2026-09-30\nStandalone Consolidated\nTotal capital ratio 19.00% 18.00%\n')


def test_context_pages_and_source_root_cannot_be_substituted(reviewed):
    base,claim=reviewed
    claim['context_reviews']=[{'pdf_page':1,'render':claim['render'],'guards':['Consolidated']}]
    assert regulatory.reconstruct(claim,base)==.18
    claim['context_reviews'][0]['guards']=['missing heading']
    with pytest.raises(ValueError,match='context heading'):regulatory.reconstruct(claim,base)
    claim['pdf']['path']='../outside.pdf'
    with pytest.raises(ValueError,match='outside'):regulatory.reconstruct(claim,base)
