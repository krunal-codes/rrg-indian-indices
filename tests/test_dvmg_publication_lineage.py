"""Synthetic evidence cannot promote HTTP or filename clocks into publication proof."""
import copy
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_publication_lineage import assess,filename_diagnostic,metadata_pair


def metadata():
    return {'sequence_id':'181927','conservative_metadata_available_at':'2026-08-03T20:48:35+05:30',
        'xbrl_url':'https://example.invalid/FILING_1_03082026084835_WEB.xml',
        'html_url':'https://example.invalid/FILING_2_03082026204835_WEB.html'}


def test_http_dates_etags_and_repeated_bytes_never_certify_first_publication():
    source={'sha256':'a'*64,'retrieved_at':'2026-12-11T12:00:00Z',
        'response_headers':{'Last-Modified':'Mon, 03 Aug 2026 15:18:40 GMT','ETag':'W/"fixture"'}}
    old={'sha256':'a'*64,'retrieved_at':'2026-12-10T12:00:00Z'}
    result=assess(metadata(),source,old,0)
    assert result['last_modified_seconds_after_metadata_claim']==5
    assert result['current_bytes_match_prior_capture']
    assert result['http_etag_is_weak']
    assert result['certified_public_available_at'] is None and result['point_in_time_ready'] is False
    assert result['original_vintage_certified'] is False and result['historical_trade_start'] is None
    assert result['archive_capture_bytes_verified'] is False
    changed=copy.deepcopy(source);changed['sha256']='b'*64
    assert assess(metadata(),changed,old,4)['current_bytes_match_prior_capture'] is False
    assert assess(metadata(),changed,old,4)['original_vintage_certified'] is False
    naive=copy.deepcopy(source);naive['response_headers']['Last-Modified']='Mon, 03 Aug 2026 15:18:40'
    with pytest.raises(ValueError,match='timezone'):assess(metadata(),naive,old,0)


def test_filename_clock_remains_unzoned_and_is_not_silently_corrected_by_twelve_hours():
    m=metadata();xml=filename_diagnostic(m['xbrl_url'],m['conservative_metadata_available_at'])
    html=filename_diagnostic(m['html_url'],m['conservative_metadata_available_at'])
    assert xml['seconds_from_metadata_if_read_as_local_24h']==-43200
    assert html['seconds_from_metadata_if_read_as_local_24h']==0
    assert xml['timezone_certified'] is False and xml['clock_text'].endswith('08:48:35')
    assert filename_diagnostic('https://example.invalid/no-clock.xml',None)['clock_text'] is None


def raw_metadata():
    rows=[]
    for seq,label in [('181927','Original'),('181957','Revision')]:
        rows.append({'symbol':'KEI','seq_Id':seq,'consolidated':'Standalone','qe_Date':'30-JUN-2026',
            'type_Sub':label,'creation_Date':'03-Aug-2026 20:48:35','broadcast_Date':None,
            'xbrl':'https://nsearchives.nseindia.in/fixture.xml','ixbrl':None,'pdf_attach':None})
    return {'data':rows,'totalCount':2}


def test_metadata_identity_completeness_and_missing_broadcast_are_explicit():
    raw=raw_metadata();result=metadata_pair(raw)
    assert result['181957']['broadcast_at'] is None
    bad=copy.deepcopy(raw);bad['totalCount']=3
    with pytest.raises(ValueError,match='Incomplete'):metadata_pair(bad)
    bad=copy.deepcopy(raw);bad['data'][0]['seq_Id']='181957'
    with pytest.raises(ValueError):metadata_pair(bad)
    bad=copy.deepcopy(raw);bad['data'][1]['consolidated']='Consolidated'
    with pytest.raises(ValueError):metadata_pair(bad)
