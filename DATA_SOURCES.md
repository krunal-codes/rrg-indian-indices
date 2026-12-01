# DATA_SOURCES.md

## Active Free Data Providers

| Asset Group | Provider | Basis | Currency | Cache File | Notes / Limitations |
| --- | --- | --- | --- | --- | --- |
| 103 NSE Equity Indices | NSE Indices (`niftyindices.com`) | Price Return (`PR`) | INR | `rrg-indian-indices/data/processed/official_daily_prices.csv.gz` | Unofficial web endpoint; excludes dividends (`TRI` not yet integrated). |
| `GOLDBEES.NS` | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Total Return (`TR`) | INR | `official_daily_prices.csv.gz` | Falls back to `fast_info.lastPrice` only if latest NSE day returns `NaN`. |
| 10 Starter Nifty 50 Stocks (`.NS`) | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Total Return (`TR`) | INR | `rrg-indian-indices/data/processed/india_stocks_daily.csv.gz` | Split and dividend adjusted. |
| 19 Global Indices + `ACWI` + `GLD` | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Mixed (`TR` for `ACWI`/`^GDAXI`, `PR` for others, `ETF` for `GLD`) | USD-normalized (default) & Local | `world-rrg/data/processed/world_daily_prices.csv.gz` | Uses `ffill(limit=5)` for cross-exchange holiday gaps. |
| 14 FX Pairs (`INR=X`, `EURUSD=X`, etc.) | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Spot FX | Quote-aware (`LOCAL_PER_USD` / `USD_PER_LOCAL`) | `world_daily_prices.csv.gz` | Applied daily prior to weekly/monthly resampling. |

## Cost
- **\$0 / month** recurring cost (all local caching and free endpoints).
