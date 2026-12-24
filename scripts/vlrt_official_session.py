"""Supplement live VLRT with saved NSE closing reports and verified price continuity."""
from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import pandas as pd


NSE_ARCHIVE_URL = "https://archives.nseindia.com/content/cm/"


def _bhavcopy(directory: Path, session: pd.Timestamp) -> pd.DataFrame | None:
    path = directory / f"{session.date()}.zip"
    if not path.is_file():
        return None
    filename = f"BhavCopy_NSE_CM_0_0_0_{session:%Y%m%d}_F_0000.csv"
    with ZipFile(path) as archive, archive.open(filename) as handle:
        frame = pd.read_csv(handle, usecols=[
            "TradDt", "TckrSymb", "ISIN", "SctySrs", "ClsPric", "PrvsClsgPric", "TtlTradgVol",
        ])
    if frame.empty or not frame["TradDt"].eq(str(session.date())).all():
        raise ValueError(f"Invalid date in NSE VLRT closing report {path.name}")
    frame = frame[frame["SctySrs"].isin(["EQ", "BE", "BZ", "SM", "ST"])]
    # Drop ambiguous exchange series rather than guessing the traded line.
    return frame.drop_duplicates(["TckrSymb", "ISIN"], keep=False).set_index(["TckrSymb", "ISIN"])


def supplement_official_sessions(prices, volumes, benchmark, isin_by_symbol, directory):
    """Extend adjusted data only when two official closes agree across sessions."""
    sessions = benchmark.dropna().sort_index().index[-6:]
    if len(sessions) < 2 or not directory.is_dir():
        return prices, volumes, []
    stocks = [symbol for symbol in prices.columns if symbol in isin_by_symbol]
    prices = prices.reindex(index=prices.index.union(sessions))
    volumes = volumes.reindex(index=volumes.index.union(sessions), columns=volumes.columns.union(stocks))
    identities = pd.MultiIndex.from_tuples([(symbol, isin_by_symbol[symbol]) for symbol in stocks])
    if not stocks:
        return prices, volumes, []
    audit = []
    prior = _bhavcopy(directory, sessions[0])
    for previous, session in zip(sessions, sessions[1:]):
        current = _bhavcopy(directory, session)
        if current is not None and prior is not None:
            official = current.reindex(identities).set_axis(stocks)
            official_prior = prior["ClsPric"].reindex(identities).set_axis(stocks)
            adjusted_prior = prices.loc[previous, stocks]
            old_closes = prices.loc[session, stocks]
            unchanged_basis = (official["PrvsClsgPric"] - official_prior).abs().le(.005) & official_prior.gt(0)
            # Require a plausible adjustment reference and never bridge a corporate-action discontinuity.
            same_scale = adjusted_prior.div(official_prior).between(.5, 1.5)
            traded = official["TtlTradgVol"].gt(0) & official["ClsPric"].gt(0)
            use_close = old_closes.isna() & unchanged_basis & same_scale & traded
            prices.loc[session, stocks] = old_closes.where(
                ~use_close, adjusted_prior * official["ClsPric"].div(official_prior),
            )
            old_volume = volumes.loc[session, stocks]
            use_volume = old_volume.isna() & traded
            volumes.loc[session, stocks] = old_volume.where(~use_volume, official["TtlTradgVol"])
            if use_close.any() or use_volume.any():
                audit.append({
                    "date": str(session.date()),
                    "closesAdded": int(use_close.sum()),
                    "volumesAdded": int(use_volume.sum()),
                    "sourceUrl": f"{NSE_ARCHIVE_URL}BhavCopy_NSE_CM_0_0_0_{session:%Y%m%d}_F_0000.csv.zip",
                })
        prior = current
    return prices, volumes, audit
