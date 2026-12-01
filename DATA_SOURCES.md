# DATA_SOURCES.md

## Active Free Data Sources (\$0 / month)
- **NSE Indices (`niftyindices.com`)**: `103` Indian equity index daily closes (`PR`, INR, `2019-01-01+`) + official constituent lists (`ind_nifty500list.csv`, `ind_nifty50list.csv`, `ind_niftymidcap150list.csv`, `ind_niftysmallcap250list.csv`).
- **NSDL FPI Portal (`fpi.nsdl.co.in`, `curl-cffi` + `BeautifulSoup`)**:
  - `Fortnightly_Sector_wise_FII_Investment_Data/FIIInvestSector_{Mon}{Day}{Year}.html` (`200 OK`): Automated 1-year archive (`23` fortnights, `24` NSDL equity sectors) with Equity Net Flow (`INR Cr`) and AUC (`INR Cr`), cached incrementally in `data/nsdl_sector_fpi_history.csv`.
  - `Reports/Yearwise.aspx?RptType=6` & `Reports/Monthly.aspx` (`200 OK`): Confirmed 2026 monthly FPI Equity net flows and current-month daily FPI custodian flows.
- **NSE Live API (`nseindia.com/api/`)**:
  - `fiidiiTradeReact` (`200 OK`): Daily FII/FPI & DII cash net flows.
  - `allIndices` (`200 OK`): Live `pe`/`pb`/`dy` & Advances/Declines for Nifty 50, Nifty Midcap 150, Nifty Smallcap 250, Nifty 500, India VIX.
  - *Blocked (`403`)*: `quote-equity` (Delivery %); *individual stock Bulk/Block Deals intentionally omitted — check Trendlyne/Sharpely*.
- **Yahoo Finance (`yfinance`, `auto_adjust=True`)**: `GOLDBEES.NS`, `SILVERBEES.NS`, `10` `.NS` stocks, `500/501` Nifty 500 `.NS` constituents (cached `11y` daily closes `2015–2026` for 10Y 200-DMA breadth), `51` global instruments, 14 FX pairs, global macro proxies (`^VIX`, `^INDIAVIX`, `BZ=F`, `DX-Y.NYB`, `INR=X`).
- **FRED (`fredgraph.csv`)**: `WALCL`, `M2SL`, `WTREGEN`, `RRPONTSYD`, `FEDFUNDS` (crisis replay), `DGS10`, `DFII10`, `T10Y2Y`, `BAMLH0A0HYM2`, `NFCI`, `CPIAUCSL`, `IRSTCI01INM156N`, `CRDQINAPABIS`, `INDCPIALLMINMEI`. (`INDCPIALLMINMEI` lagged at `2025-03`; OECD M2/M3 discontinued `2017–2023`; `INDGDPRQDSMEI` `404`).
- **World Bank API (`api.worldbank.org/v2`)**: Annual India GDP growth & CPI (`200 OK`).
- **AMFI / EPFR / WGC / S&P PMI**: Require commercial licenses or manual PDF parsing; disclosed explicitly where unavailable free.
