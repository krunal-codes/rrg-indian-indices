"""Synthetic renamed-issuer cases; no current-name backfill or name-only joins."""
import csv
import io
from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dvmg_renamed_issuer import ISIN,name_view,parse_name_claim
from dvmg_series_sessions import session_identity
from dvmg_store import EvidenceStore

FIRST='2026-12-11T11:00:00Z';LATER='2026-12-12T11:00:00Z'


def raw(day,name):
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=['TradDt','BizDt','Sgmt','Src','FinInstrmTp','ISIN','TckrSymb','SctySrs','TtlTradgVol','TtlNbOfTxsExctd','FinInstrmNm'])
    w.writeheader();w.writerow(dict(TradDt=day,BizDt=day,Sgmt='CM',Src='NSE',FinInstrmTp='STK',ISIN=ISIN,TckrSymb='LODHA',SctySrs='EQ',TtlTradgVol='10',TtlNbOfTxsExctd='1',FinInstrmNm=name))
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:z.writestr(f"BhavCopy_NSE_CM_0_0_0_{day.replace('-','')}_F_0000.csv",f.getvalue())
    return data.getvalue()


def test_generalized_session_parser_preserves_original_name_and_exact_identity():
    day='2025-07-10'
    p=session_identity(raw(day,'SYNTHETIC OLD LTD'),day,symbol='LODHA',isin=ISIN,include_name=True)
    assert p['observed_rows'][0]['source_name']=='SYNTHETIC OLD LTD'
    assert p['symbol']=='LODHA' and p['isin']==ISIN
    assert session_identity(raw(day,'SYNTHETIC OLD LTD'),day)['observed_rows']==[]
    with pytest.raises(ValueError,match='name'):session_identity(raw(day,''),day,symbol='LODHA',isin=ISIN,include_name=True)


def test_legal_and_exchange_dates_are_separate_claim_domains():
    base='Macrotech Developers Limited Lodha Developers Limited'
    issuer=parse_name_claim(base+' with effect from June 16, 2025 Registrar of Companies Trading Symbol: LODHA 543287','legal_name_issuer_assertion')
    exchange=parse_name_claim(base+' NSE/CML/68976 July 07, 2025 effective from July 11, 2025 1 LODHA Macrotech Developers Limited Lodha Developers Limited','exchange_display_name')
    assert issuer['claimed_effective_date']=='2025-06-16'
    assert exchange['claimed_effective_date']=='2025-07-11'
    assert issuer['name_domain']!=exchange['name_domain']
    assert issuer['claimed_isin'] is None and exchange['claimed_isin'] is None
    with pytest.raises(ValueError):parse_name_claim(base,'exchange_display_name')
    with pytest.raises(ValueError):parse_name_claim(base+' June 16, 2025 Registrar of Companies Trading Symbol: LODHA 543287 with effect from June 17, 2025','legal_name_issuer_assertion')


def test_exact_session_name_is_never_rewritten_by_later_claim_or_current_name(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    p=tmp_path/'raw.txt';p.write_text('Synthetic source')
    with s.db:
        src=s.source('fixture',{},artifact_sha=s.artifact(p.name))
        for day,name in [('2025-07-10','SYNTHETIC OLD LTD'),('2025-07-11','SYNTHETIC NEW LTD')]:
            f=session_identity(raw(day,name),day,symbol='LODHA',isin=ISIN,include_name=True)
            s.observe('event','pilot:LODHA',day,f,links=[(src,'original')],quality=[])
    assert name_view(s,LATER,'2025-07-10')['source_name_exact']=='SYNTHETIC OLD LTD'
    assert name_view(s,LATER,'2025-07-11')['source_name_exact']=='SYNTHETIC NEW LTD'
    assert name_view(s,LATER,'2025-07-09')['source_name_exact'] is None
    assert name_view(s,'2026-12-11T10:59:59Z','2025-07-10')['source_name_exact'] is None
    assert name_view(s,LATER,'2025-07-11')['name_only_join_allowed'] is False
    with s.db:
        conflicting=session_identity(raw('2025-07-10','SYNTHETIC CONFLICT LTD'),'2025-07-10',symbol='LODHA',isin=ISIN,include_name=True)
        s.observe('event','pilot:LODHA','conflict',conflicting,links=[(src,'original')],quality=[])
    assert name_view(s,LATER,'2025-07-10')['status']=='conflict'
    assert name_view(s,LATER,'2025-07-10')['source_name_exact'] is None
    s.close()
