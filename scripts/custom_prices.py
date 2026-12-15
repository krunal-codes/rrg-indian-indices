"""Observed OHLCV cache for custom/saved symbols absent from the main stock screen."""
from pathlib import Path
import pandas as pd
from incremental_cache import cache_lock, read_frame, save_frame
from refresh_stock_prices import refresh_stock_prices

ROOT=Path(__file__).resolve().parents[1]
DIRECTORY=ROOT/'data/custom-prices'
FILES={'Adj Close':'nse_expanded_adj_daily.csv.gz','Close':'nse_expanded_unadj_daily.csv.gz','Volume':'nse_expanded_vol_daily.csv.gz'}


def load_custom_prices(tickers):
    with cache_lock(DIRECTORY/'registration.json'):
        for name in FILES.values():
            path=DIRECTORY/name
            frame=read_frame(path)
            frame=frame.reindex(columns=list(dict.fromkeys(list(frame.columns)+tickers)))
            if frame.empty:frame.index=pd.DatetimeIndex([],name='Date')
            save_frame(path,frame)
        refresh_stock_prices(proc=DIRECTORY)
        return {field:read_frame(DIRECTORY/name) for field,name in FILES.items()}
