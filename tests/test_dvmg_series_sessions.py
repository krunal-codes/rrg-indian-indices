"""Synthetic fixtures for exact-session identity evidence and absence handling."""
import csv
import io
import json
from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_series_sessions import ISIN,session_identity,session_view,listing_identity
from dvmg_store import EvidenceStore

DAY='2026-06-30'
FIRST='2026-12-11T09:00:00Z'
LATER='2026-12-12T09:00:00Z'


def archive(rows,day=DAY,member=None):
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=['TradDt','BizDt','Sgmt','Src','FinInstrmTp','ISIN','TckrSymb','SctySrs','TtlTradgVol','TtlNbOfTxsExctd'])
    w.writeheader();w.writerows(rows)
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:z.writestr(member or f"BhavCopy_NSE_CM_0_0_0_{day.replace('-','')}_F_0000.csv",f.getvalue())
    return data.getvalue()


def row(**changes):
    r=dict(TradDt=DAY,BizDt=DAY,Sgmt='CM',Src='NSE',FinInstrmTp='STK',ISIN=ISIN,TckrSymb='VAML',SctySrs='EQ',TtlTradgVol='10',TtlNbOfTxsExctd='2')
    return {**r,**changes}


def test_exact_row_or_received_file_absence_never_implies_continuous_validity():
    result=session_identity(archive([row()]),DAY)
    assert result['series']=='EQ' and result['observed_rows'][0]['trades_reported']
    assert result['validity_interval_certified'] is False and result['executable_fill_allowed'] is False
    absent=session_identity(archive([row(ISIN='INE000A01011',TckrSymb='FIXTURE')]),DAY)
    assert absent['series'] is None and absent['observation_status']=='not_observed_in_received_cm_file'
    with pytest.raises(ValueError,match='Empty'):session_identity(archive([]),DAY)


def test_wrong_day_identity_debt_duplicates_and_malformed_rows_fail_closed():
    for rows in [[row(TradDt='2026-06-29')],[row(ISIN='INE000A01011')],[row(FinInstrmTp='BOND')],
        [row(),row()],[row(TtlTradgVol='-1')]]:
        with pytest.raises(ValueError):session_identity(archive(rows),DAY)
    with pytest.raises(ValueError,match='member'):session_identity(archive([row()],member='wrong.csv'),DAY)


def test_listing_notice_requires_original_reference_series_and_isin():
    text='NSE/CML/74659 June 11, 2026 June 15, 2026 Vedanta Aluminium Metal Limited\nSymbol VAML\nINE1CDF01017 BE - Trade for Trade May 01, 2026'
    claim=listing_identity(text)
    assert claim['claimed_isin']==ISIN and claim['series_after']=='BE'
    with pytest.raises(ValueError):listing_identity(text.replace(ISIN,'INE000A01011'))
    with pytest.raises(ValueError):listing_identity(text.replace('BE - Trade for Trade','EQ'))


def test_session_view_respects_knowledge_cutoff_and_never_interpolates_or_resolves_conflicts(tmp_path):
    p=tmp_path/'raw.txt';p.write_text('Synthetic primary evidence')
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        src=s.source('fixture',{},artifact_sha=s.artifact(p.name))
        f=session_identity(archive([row()]),DAY)
        s.observe('event','pilot:VAML','fixture',f,links=[(src,'original')],quality=[])
    assert session_view(s,'2026-12-11T08:59:59Z',DAY)['status']=='unavailable'
    assert session_view(s,LATER,'2026-06-29')['status']=='unavailable'
    assert session_view(s,LATER,DAY)['selected_series']=='EQ'
    assert session_view(s,LATER,DAY,mode='original-vintage')['status']=='unavailable'
    with s.db:
        f['series']='BE';f['observed_rows'][0]['series']='BE'
        s.observe('event','pilot:VAML','conflicting-fixture',f,links=[(src,'original')],quality=[])
    view=session_view(s,LATER,DAY)
    assert view['status']=='conflict' and view['selected_series'] is None
    assert view['allow_historical_join'] is False
    s.close()
