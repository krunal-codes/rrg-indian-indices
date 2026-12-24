from zipfile import ZipFile

import pandas as pd
import pytest

from vlrt_official_session import supplement_official_sessions


def test_nse_supplement_matches_identity_and_requires_close_continuity(tmp_path):
    sessions = pd.to_datetime(["2026-12-23", "2026-12-24"])
    header = "TradDt,TckrSymb,ISIN,SctySrs,ClsPric,PrvsClsgPric,TtlTradgVol\n"
    for day, rows in zip(sessions, [
        ["AAA,INE000000001,EQ,100,98,5", "BBB,INE000000002,EQ,100,99,6", "CCC,INE000000003,EQ,100,99,6"],
        ["AAA,INE000000001,EQ,110,100,8", "BBB,INE000000002,EQ,51,50,9", "CCC,INE999999999,EQ,105,100,2"],
    ]):
        with ZipFile(tmp_path / f"{day.date()}.zip", "w") as archive:
            archive.writestr(f"BhavCopy_NSE_CM_0_0_0_{day:%Y%m%d}_F_0000.csv", header + "\n".join(
                f"{day.date()},{row}" for row in rows
            ))
    prices = pd.DataFrame({"AAA": [90.0], "BBB": [100.0], "CCC": [100.0]}, index=sessions[:1])
    volume = pd.DataFrame({"AAA": [5.0]}, index=sessions[:1])
    benchmark = pd.Series([1100, 1110], index=sessions)
    closes, volumes, audit = supplement_official_sessions(
        prices, volume, benchmark,
        {"AAA": "INE000000001", "BBB": "INE000000002", "CCC": "INE000000003"}, tmp_path,
    )
    assert closes.loc[sessions[-1], "AAA"] == pytest.approx(99)
    assert pd.isna(closes.loc[sessions[-1], "BBB"])
    assert pd.isna(closes.loc[sessions[-1], "CCC"])
    assert list(volumes.loc[sessions[-1], ["AAA", "BBB"]]) == [8, 9]
    assert audit[0]["closesAdded"] == 1
    assert audit[0]["volumesAdded"] == 2
