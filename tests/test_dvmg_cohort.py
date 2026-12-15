"""Synthetic fixtures for fail-closed historical cohort audits."""
import copy
import csv
import gzip
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dvmg_cohort import notice_changes, price_coverage
from audit_dvmg_transition import assemble_pages


def test_membership_validation_requires_the_requested_index():
    page={'status':'success','stale':False,'data':{
        'index_id':'nse:nifty_100','as_of':'2026-09-29','total_members':1,
        'offset':0,'count':1,'returned_rows':1,'has_more':False,'next_cursor':None,
        'page':{'rows_before':0,'number':1,'rows_after':0},
        'constituents':[{'isin':'INE000A01011','nse_symbol':'FIXTURE'}]}}
    assert len(assemble_pages([page],'2026-09-29',index_id='nse:nifty_100'))==1
    with pytest.raises(ValueError,match='Index/date/count'):
        assemble_pages([page],'2026-09-29')
    bad=copy.deepcopy(page);bad['data']['has_more']=True
    with pytest.raises(ValueError,match='pagination'):
        assemble_pages([bad],'2026-09-29',index_id='nse:nifty_100')


def test_notice_parser_preserves_page_breaks_and_excludes_other_indices():
    text='''2) Earlier index
 1 Earlier Company WRONG
3) Nifty 100
The following companies are being excluded:
 1 Fixture Company OLD
\f 2 Other Company OLDER
The following companies are being included:
 1 New Company NEW
 2 Another Company NEWER
The above replacements will also be applicable to Nifty100 Equal Weight index.
4) Nifty Midcap 150
 1 Other Company UNRELATED
'''
    assert notice_changes(text)==(['NEW','NEWER'],['OLD','OLDER'])
    with pytest.raises(ValueError,match='Incomplete notice'):
        notice_changes(text.replace('2 Other Company','3 Other Company'))
    with pytest.raises(ValueError,match='Ambiguous'):
        notice_changes(text+text)


def test_price_counts_never_fill_blanks_or_admit_nonpositive_nonfinite_values(tmp_path):
    p=tmp_path/'p.csv.gz'
    with gzip.open(p,'wt',newline='') as f:
        w=csv.writer(f);w.writerow(['Date','FIXTURE.NS'])
        for day,value in enumerate(['','0','-1','NaN','Infinity','bad','7','8'],1):
            w.writerow([f'2026-01-{day:02}',value])
    result=price_coverage(p,{'FIXTURE','ABSENT'})
    assert result['FIXTURE']=={'column_present':True,'first':'2026-01-07','last':'2026-01-08','observations':2,'invalid_cells':5}
    assert result['ABSENT']['column_present'] is False
    assert result['ABSENT']['observations']==0 and result['ABSENT']['first'] is None
    with gzip.open(p,'wt') as f:f.write('Date,FIXTURE.NS\n2026-01-02,7\n2026-01-01,8\n')
    with pytest.raises(ValueError,match='unordered'):
        price_coverage(p,{'FIXTURE'})
