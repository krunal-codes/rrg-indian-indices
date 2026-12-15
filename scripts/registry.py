#!/usr/bin/env python3
"""Central instrument registry and incremental Yahoo Finance cache helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pandas as pd


@dataclass(frozen=True)
class InstrumentSpec:
    ticker: str
    id: str
    name: str
    short_code: str
    asset_type: str  # 'Index' | 'ETF' | 'Stock'
    region: str
    categories: tuple[str, ...]
    flag: str
    currency: str
    fx_ticker: str | None
    fx_quote: str  # 'USD' | 'USD_PER_LOCAL' | 'LOCAL_PER_USD'
    return_basis: str  # 'TR' | 'PR' | 'ETF' | 'FUT' | 'FX'
    provider: str = "Yahoo Finance"


WORLD_SPECS: tuple[InstrumentSpec, ...] = (
    # Global & Regional Equity Markets
    InstrumentSpec("ACWI", "ACWI", "Global Equities (MSCI ACWI ETF)", "ACWI", "ETF", "Global", ("Global Equities", "Risk Assets"), "🌐", "USD", None, "USD", "TR"),
    InstrumentSpec("URTH", "URTH", "Developed Markets (MSCI World ETF)", "URTH", "ETF", "Global", ("Global Equities", "Risk Assets"), "🌍", "USD", None, "USD", "TR"),
    InstrumentSpec("EEM", "EEM", "Emerging Markets (MSCI EM ETF)", "EEM", "ETF", "Emerging Markets", ("Global Macro Proxies", "Emerging Markets", "Risk Assets"), "🌏", "USD", None, "USD", "TR"),
    InstrumentSpec("^GSPC", "GSPC", "United States (S&P 500)", "S&P 500", "Index", "Americas", ("Americas", "Risk Assets"), "🇺🇸", "USD", None, "USD", "PR"),
    InstrumentSpec("QQQ", "QQQ", "US Technology (Nasdaq 100 ETF)", "NASDAQ 100", "ETF", "Americas", ("Americas", "Risk Assets"), "🇺🇸", "USD", None, "USD", "TR"),
    InstrumentSpec("IWM", "IWM", "US Small Caps (Russell 2000 ETF)", "RUSSELL 2000", "ETF", "Americas", ("Americas", "Risk Assets"), "🇺🇸", "USD", None, "USD", "TR"),
    InstrumentSpec("^GSPTSE", "GSPTSE", "Canada (TSX Composite)", "TSX", "Index", "Americas", ("Americas", "Risk Assets"), "🇨🇦", "CAD", "CAD=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^BVSP", "BVSP", "Brazil (Bovespa)", "BOVESPA", "Index", "Americas", ("Americas", "Emerging Markets", "Risk Assets"), "🇧🇷", "BRL", "BRL=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^MXX", "MXX", "Mexico (IPC)", "IPC", "Index", "Americas", ("Americas", "Emerging Markets", "Risk Assets"), "🇲🇽", "MXN", "MXN=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^GDAXI", "GDAXI", "Germany (DAX)", "DAX", "Index", "Europe", ("Europe", "Risk Assets"), "🇩🇪", "EUR", "EURUSD=X", "USD_PER_LOCAL", "TR"),
    InstrumentSpec("^FTSE", "FTSE", "United Kingdom (FTSE 100)", "FTSE 100", "Index", "Europe", ("Europe", "Risk Assets"), "🇬🇧", "GBP", "GBPUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("^FCHI", "FCHI", "France (CAC 40)", "CAC 40", "Index", "Europe", ("Europe", "Risk Assets"), "🇫🇷", "EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("^SSMI", "SSMI", "Switzerland (SMI)", "SMI", "Index", "Europe", ("Europe", "Defensive Assets"), "🇨🇭", "CHF", "CHF=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^AEX", "AEX", "Netherlands (AEX)", "AEX", "Index", "Europe", ("Europe", "Risk Assets"), "🇳🇱", "EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("FTSEMIB.MI", "FTSEMIB_MI", "Italy (FTSE MIB)", "FTSE MIB", "Index", "Europe", ("Europe", "Risk Assets"), "🇮🇹", "EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("^IBEX", "IBEX", "Spain (IBEX 35)", "IBEX 35", "Index", "Europe", ("Europe", "Risk Assets"), "🇪🇸", "EUR", "EURUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("^NSEI", "NSEI", "India (Nifty 50)", "NIFTY 50", "Index", "Asia-Pacific", ("Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇮🇳", "INR", "INR=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^N225", "N225", "Japan (Nikkei 225)", "NIKKEI 225", "Index", "Asia-Pacific", ("Asia-Pacific", "Risk Assets"), "🇯🇵", "JPY", "JPY=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("1306.T", "1306_T", "Japan (TOPIX ETF Proxy)", "TOPIX ETF", "ETF", "Asia-Pacific", ("Asia-Pacific", "Risk Assets"), "🇯🇵", "JPY", "JPY=X", "LOCAL_PER_USD", "TR"),
    InstrumentSpec("^HSI", "HSI", "Hong Kong (Hang Seng)", "HANG SENG", "Index", "Asia-Pacific", ("Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇭🇰", "HKD", "HKD=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("000001.SS", "000001_SS", "China (Shanghai Composite)", "SHANGHAI", "Index", "Asia-Pacific", ("Global Macro Proxies", "Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇨🇳", "CNY", "CNY=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("ASHR", "ASHR", "Mainland China (CSI 300 ETF Proxy)", "CSI 300 ETF", "ETF", "Asia-Pacific", ("Global Macro Proxies", "Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇨🇳", "USD", None, "USD", "TR"),
    InstrumentSpec("^KS11", "KS11", "South Korea (KOSPI)", "KOSPI", "Index", "Asia-Pacific", ("Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇰🇷", "KRW", "KRW=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^TWII", "TWII", "Taiwan (TAIEX)", "TAIEX", "Index", "Asia-Pacific", ("Asia-Pacific", "Emerging Markets", "Risk Assets"), "🇹🇼", "TWD", "TWD=X", "LOCAL_PER_USD", "PR"),
    InstrumentSpec("^AXJO", "AXJO", "Australia (ASX 200)", "ASX 200", "Index", "Asia-Pacific", ("Asia-Pacific", "Risk Assets"), "🇦🇺", "AUD", "AUDUSD=X", "USD_PER_LOCAL", "PR"),
    InstrumentSpec("^STI", "STI", "Singapore (STI)", "STI", "Index", "Asia-Pacific", ("Asia-Pacific", "Risk Assets"), "🇸🇬", "SGD", "SGD=X", "LOCAL_PER_USD", "PR"),
    # Precious Metals
    InstrumentSpec("GLD", "GLD", "Gold (SPDR Gold Shares)", "GOLD", "ETF", "Precious Metals", ("Global Macro Proxies", "Precious Metals", "Defensive Assets"), "🥇", "USD", None, "USD", "ETF"),
    InstrumentSpec("SLV", "SLV", "Silver (iShares Silver Trust)", "SILVER", "ETF", "Precious Metals", ("Global Macro Proxies", "Precious Metals", "Industrial Commodities"), "🥈", "USD", None, "USD", "ETF"),
    InstrumentSpec("PPLT", "PPLT", "Platinum (abrdn Platinum ETF)", "PLATINUM", "ETF", "Precious Metals", ("Precious Metals",), "⚪", "USD", None, "USD", "ETF"),
    InstrumentSpec("PALL", "PALL", "Palladium (abrdn Palladium ETF)", "PALLADIUM", "ETF", "Precious Metals", ("Precious Metals", "Industrial Commodities"), "🔘", "USD", None, "USD", "ETF"),
    # Industrial Commodities & Energy (Futures = price-return continuous front-month)
    InstrumentSpec("HG=F", "HG_F", "Copper Futures (Front-Month)", "COPPER", "ETF", "Industrial Commodities", ("Global Macro Proxies", "Industrial Commodities", "Risk Assets"), "🟠", "USD", None, "USD", "FUT"),
    InstrumentSpec("ALI=F", "ALI_F", "Aluminium Futures (Front-Month)", "ALUMINIUM", "ETF", "Industrial Commodities", ("Industrial Commodities",), "🔩", "USD", None, "USD", "FUT"),
    InstrumentSpec("DBB", "DBB", "Base Metals ETF (Copper/Al/Zinc)", "BASE METALS", "ETF", "Industrial Commodities", ("Industrial Commodities", "Risk Assets"), "🏗️", "USD", None, "USD", "TR"),
    InstrumentSpec("BZ=F", "BZ_F", "Brent Crude Oil Futures", "BRENT", "ETF", "Energy", ("Global Macro Proxies", "Energy",), "🛢️", "USD", None, "USD", "FUT"),
    InstrumentSpec("CL=F", "CL_F", "WTI Crude Oil Futures", "WTI", "ETF", "Energy", ("Energy",), "⛽", "USD", None, "USD", "FUT"),
    InstrumentSpec("NG=F", "NG_F", "Natural Gas Futures", "NATGAS", "ETF", "Energy", ("Energy",), "🔥", "USD", None, "USD", "FUT"),
    # Global Fixed Income
    InstrumentSpec("SGOV", "SGOV", "US 0-3M Treasury Bills (SGOV)", "US TBILLS", "ETF", "Government Bonds", ("Government Bonds", "Defensive Assets"), "💵", "USD", None, "USD", "TR"),
    InstrumentSpec("IEF", "IEF", "US 7-10Y Treasury Bonds (IEF)", "US 10YUST", "ETF", "Government Bonds", ("Global Macro Proxies", "Government Bonds", "Defensive Assets"), "🏛️", "USD", None, "USD", "TR"),
    InstrumentSpec("TLT", "TLT", "US 20+Y Treasury Bonds (TLT)", "US 20YUST", "ETF", "Government Bonds", ("Global Macro Proxies", "Government Bonds", "Defensive Assets"), "📜", "USD", None, "USD", "TR"),
    InstrumentSpec("TIP", "TIP", "US TIPS Inflation-Protected (TIP)", "US TIPS", "ETF", "Government Bonds", ("Government Bonds", "Defensive Assets"), "🛡️", "USD", None, "USD", "TR"),
    InstrumentSpec("LQD", "LQD", "US Investment-Grade Corp (LQD)", "IG CORP", "ETF", "Corporate Bonds", ("Corporate Bonds", "Defensive Assets"), "🏦", "USD", None, "USD", "TR"),
    InstrumentSpec("HYG", "HYG", "US High-Yield Corp (HYG)", "HY CORP", "ETF", "Corporate Bonds", ("Global Macro Proxies", "Corporate Bonds", "Risk Assets"), "📈", "USD", None, "USD", "TR"),
    InstrumentSpec("EMB", "EMB", "Emerging Market USD Bonds (EMB)", "EM BONDS", "ETF", "Corporate Bonds", ("Corporate Bonds", "Emerging Markets"), "🌐", "USD", None, "USD", "TR"),
    # Currencies (quote direction explicitly labeled; FX appreciation != inflows)
    InstrumentSpec("DX-Y.NYB", "DX_Y_NYB", "US Dollar Index (DXY, USD vs Basket)", "DXY", "Index", "Currencies", ("Global Macro Proxies", "Currencies", "Defensive Assets"), "💲", "USD", None, "USD", "FX"),
    InstrumentSpec("INR=X", "INR_X", "USD/INR (INR per 1 USD, ↑=INR weak)", "USD/INR", "Index", "Currencies", ("Currencies",), "🇮🇳", "USD", None, "USD", "FX"),
    InstrumentSpec("JPY=X", "JPY_X", "USD/JPY (JPY per 1 USD, ↑=JPY weak)", "USD/JPY", "Index", "Currencies", ("Currencies",), "🇯🇵", "USD", None, "USD", "FX"),
    InstrumentSpec("CNY=X", "CNY_X", "USD/CNY (CNY per 1 USD, ↑=CNY weak)", "USD/CNY", "Index", "Currencies", ("Currencies",), "🇨🇳", "USD", None, "USD", "FX"),
    InstrumentSpec("EURUSD=X", "EURUSD_X", "EUR/USD (USD per 1 EUR, ↑=EUR strong)", "EUR/USD", "Index", "Currencies", ("Currencies",), "🇪🇺", "USD", None, "USD", "FX"),
    # Alternatives
    InstrumentSpec("BTC-USD", "BTC_USD", "Bitcoin (BTC-USD)", "BITCOIN", "ETF", "Alternatives", ("Risk Assets",), "₿", "USD", None, "USD", "PR"),
    InstrumentSpec("VNQ", "VNQ", "US Listed Real Estate (VNQ)", "US REIT", "ETF", "Alternatives", ("Risk Assets",), "🏢", "USD", None, "USD", "TR"),
    InstrumentSpec("VNQI", "VNQI", "Global Ex-US Real Estate (VNQI)", "GLOBAL REIT", "ETF", "Alternatives", ("Risk Assets",), "🏙️", "USD", None, "USD", "TR"),
)

FX_TICKERS: tuple[str, ...] = tuple(
    sorted({spec.fx_ticker for spec in WORLD_SPECS if spec.fx_ticker is not None})
)


def fetch_yfinance_incremental(
    tickers: list[str], cache_path: Path, start_date: str = "2020-01-01",
    cache_dir: Path | None = None, india: bool = False,
) -> tuple[pd.DataFrame, list[str]]:
    """Per-symbol deltas; new symbols and detected price revisions alone need history."""
    import yfinance as yf
    import json
    from incremental_cache import cache_lock, read_frame, save_frame, settled_session, update_start, merge_observed
    if cache_dir is not None:yf.set_tz_cache_location(str(cache_dir))
    warnings=[]
    requests_log=[]
    target=settled_session(india=india)
    state_path=cache_path.with_suffix('.fetch-status.json')
    with cache_lock(cache_path):
        existing=read_frame(cache_path)
        try:attempts=json.loads(state_path.read_text())
        except (OSError,ValueError):attempts={}
        combined=existing.copy()
        for ticker in dict.fromkeys(tickers):
            old=existing[ticker].dropna() if ticker in existing else pd.Series(dtype=float)
            start=update_start(old,start_date,target)
            if start is None:continue
            if attempts.get(ticker,{}).get('target')==str(target.date()):
                if attempts[ticker].get('error'):warnings.append(f"{ticker}: retained cache; {attempts[ticker]['error']}")
                continue
            try:
                requests_log.append({'ticker':ticker,'start':str(start.date()),'mode':'initial' if old.empty else 'delta'})
                raw=yf.download(ticker,start=str(start.date()),end=str((target+pd.Timedelta(days=1)).date()),interval='1d',auto_adjust=True,progress=False,threads=False,timeout=25)
                if raw.empty:raise ValueError('No new observed closes returned')
                close=raw['Close']
                if isinstance(close,pd.DataFrame):close=close[ticker] if ticker in close else close.iloc[:,0]
                close.index=pd.to_datetime(close.index).tz_localize(None).normalize()
                close=close.loc[~close.index.duplicated(keep='last')].sort_index().loc[:target]
                close=pd.to_numeric(close,errors='coerce').where(lambda x:(x>0)&(x<float('inf'))).dropna()
                if close.empty:raise ValueError('No settled observed closes returned')
                common=old.index.intersection(close.index)
                revised=not common.empty and ((old.loc[common]-close.loc[common]).abs()>old.loc[common].abs().clip(lower=1)*.00001).any()
                if revised:
                    # Never join newly adjusted prices to a different historical adjustment basis.
                    requests_log.append({'ticker':ticker,'start':str(min(pd.Timestamp(start_date),old.index.min()).date()),'mode':'revision'})
                    raw=yf.download(ticker,start=str(min(pd.Timestamp(start_date),old.index.min()).date()),end=str((target+pd.Timedelta(days=1)).date()),interval='1d',auto_adjust=True,progress=False,threads=False,timeout=25)
                    full=raw['Close']
                    if isinstance(full,pd.DataFrame):full=full[ticker] if ticker in full else full.iloc[:,0]
                    full.index=pd.to_datetime(full.index).tz_localize(None).normalize()
                    full=pd.to_numeric(full,errors='coerce').where(lambda x:(x>0)&(x<float('inf'))).dropna().loc[:target]
                    if not old.index.isin(full.index).all():raise ValueError('Historical revision could not be verified; original prices retained')
                    close=full
                combined=merge_observed(combined,close.rename(ticker).to_frame())
                attempts[ticker]={'target':str(target.date())}
                combined.index.name='date';save_frame(cache_path,combined)
            except Exception as exc:
                warnings.append(f'{ticker}: {exc}')
                attempts[ticker]={'target':str(target.date()),'error':str(exc)}
            state_path.write_text(json.dumps(attempts))
        combined.index.name='date'
        if not combined.empty:save_frame(cache_path,combined)
        state_path.write_text(json.dumps(attempts))
    cache_path.with_suffix('.refresh-report.json').write_text(json.dumps({'targetSession':str(target.date()),'universeSymbols':len(set(tickers)),'requests':requests_log}))
    return combined,warnings
