# DATA_SOURCES.md

## Active Free Data Providers

| Dataset | Provider | Basis / Freq | Currency | Output / Cache | Notes / Limitations |
| --- | --- | --- | --- | --- | --- |
| 103 NSE Equity & Thematic Indices | NSE Indices (`niftyindices.com`) | Price Return (`PR`), Daily | INR | `rrg-indian-indices/data/processed/official_daily_prices.csv.gz` | Unofficial web endpoint; excludes dividends. |
| Indian Stocks, `GOLDBEES.NS`, `SILVERBEES.NS` | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Total Return (`TR`), Daily | INR | `official_daily_prices.csv.gz` / `india_stocks_daily.csv.gz` | Split/dividend adjusted. |
| 51 Global World RRG & 15 Global Multi-Asset Instruments | Yahoo Finance (`yfinance`, `auto_adjust=True`) | Mixed (`TR`/`PR`/`ETF`/`FUT`/`FX`), Daily | USD-normalized & Local | `world-rrg/data/processed/world_daily_prices.csv.gz` | Incremental tail caching + `ffill(limit=5)`. |
| AMFI Mutual Fund Proxies (`143269` PPFAS Liquid, `118987` HDFC Corp Bond) | AMFI (`api.mfapi.in`) | Total Return (`TR` Direct Growth NAV), Daily | INR | `src/data/multiAssetBootstrap.json` | Avoids `LIQUIDBEES.NS` daily IDCW flat-price artifact. |
| Macro & Stress Time Series (`FEDFUNDS`, `DGS10`, `BAMLH0A0HYM2`, `WALCL`, `INDCPIALLMINMEI`, etc.) | FRED (`fred.stlouisfed.org/graph/fredgraph.csv`) + Yahoo Finance | Daily / Weekly / Monthly | Mixed | `src/data/terminalIntelligence.json` | API-key-free CSV downloads; lagged series tagged `Delayed`. |
| India Institutional Cash Activity (FII/FPI & DII) | NSE India (`nseindia.com/api/fiidiiTradeReact`) | Daily Cash Net INR Cr | INR | `src/data/terminalIntelligence.json` | Requires cookie session pre-warm on `nseindia.com`. |
| ETF Turnover Intensity | Yahoo Finance (`SPY`, `GLD`, `EEM`, `NIFTYBEES.NS`, `GOLDBEES.NS`) | Derived 20D/60D Avg Price × Volume | USD / INR | `src/data/terminalIntelligence.json` | Explicitly distinguished from net creation/redemption flows. |

## Cost
- **\$0 / month** recurring data infrastructure cost. Optional `/api/ai/analyze` LLM calls occur only when the user manually supplies an API key and submits a prompt.
