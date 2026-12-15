"""Do not drop dummy members or turn truncated pages into historical universes."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_dvmg_transition import assemble_pages, extract_uti_table, reconcile


def pages():
    result = []
    # Synthetic pagination records; deliberately three members for test isolation.
    for n, rows in enumerate([[{'isin':'INE372A01015','nse_symbol':'A'}, {'isin':'INE0Y9J01020','nse_symbol':'DUMMY'}],
                              [{'isin':'INE738I01010','nse_symbol':'B'}]], 1):
        result.append({'status':'success','stale':False,'data':dict(index_id='nse:nifty_500',as_of='2026-09-29',
            total_members=3,offset=0 if n==1 else 2,count=len(rows),returned_rows=len(rows),constituents=rows,
            has_more=n==1,next_cursor='continuation' if n==1 else None,
            page=dict(number=n,rows_before=0 if n==1 else 2,rows_after=1 if n==1 else 0))})
    return result


def test_complete_pagination_retains_extra_members_and_rejects_partial_or_mixed_dates():
    p = pages()
    assert len(assemble_pages(p, '2026-09-29')) == 3
    for mutate in ['partial', 'date', 'overlap', 'duplicate']:
        bad = deepcopy(p)
        if mutate == 'partial': bad.pop()
        elif mutate == 'date': bad[1]['data']['as_of'] = '2026-09-30'
        elif mutate == 'overlap': bad[1]['data']['offset'] = 1
        else: bad[1]['data']['constituents'][0] = bad[0]['data']['constituents'][0]
        with pytest.raises(ValueError): assemble_pages(bad, '2026-09-29')


def test_transition_uses_identifiers_and_exposes_unexplained_residuals():
    pre = assemble_pages(pages(), '2026-09-29')
    after = [pre[0], pre[1], {'isin':'INE467B01029','nse_symbol':'C'}]
    assert reconcile(pre, after, ['C'], ['B'])['membership_transition_matches']
    missing_dummy = [r for r in after if r['nse_symbol'] != 'DUMMY']
    result = reconcile(pre, missing_dummy, ['C'], ['B'])
    assert not result['membership_transition_matches']
    assert result['unexpected_removals'] == ['DUMMY']


def test_candidate_table_preserves_name_fragments_and_refuses_truncated_boundaries():
    text = ('The constituents of the Nifty 500 Index as on June 30, 2026 are;\n'
            'NAME FRAGMENT  0.01%\n\fHEG Advanced Materials Limited  0.02%\n'
            'Reconstitution & Rebalancing criteria')
    rows = extract_uti_table(text)
    assert rows[1]['pdf_page_1_based'] == 2
    assert rows[0]['name_raw'] == 'NAME FRAGMENT'
    assert 'isin' not in rows[0]
    for bad in [text.replace('Reconstitution & Rebalancing criteria',''), text.replace('0.01%', 'missing%')]:
        with pytest.raises(ValueError): extract_uti_table(bad)
