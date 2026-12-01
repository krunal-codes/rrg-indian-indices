# DATA_SOURCES.md

## Active Free Data Sources (\$0 / month)
- **NSE Indices (`niftyindices.com`)**: `103` Indian equity index daily closes (`PR`, INR, `2019-01-01+`) + `ind_nifty500list.csv` (`501` current Nifty 500 constituents).
- **NSE Live API (`nseindia.com/api/`)**:
  - `fiidiiTradeReact` (`200 OK`): Daily FII/FPI & DII cash net flows.
  - `allIndices` (`200 OK`): Live `pe`/`pb`/`dy` & Advances/Declines for Nifty 50, Nifty Midcap 150, Nifty Smallcap 250, Nifty 500, India VIX.
  - `snapshot-capital-market-largedeal`, `corporates-pit`, `top-corp-info` (`200 OK`): Daily Bulk/Block deals, Promoter/Insider trades, quarterly Promoter/Public shares.
  - *Blocked (`403`)*: `quote-equity` (Delivery %); *external to Trendlyne/Sharpely*.
- **Yahoo Finance (`yfinance`, `auto_adjust=True`)**: `GOLDBEES.NS`, `SILVERBEES.NS`, `10` `.NS` stocks, `500/501` Nifty 500 `.NS` constituents (cached `3y` daily closes for 200-DMA breadth), `51` global instruments, 14 FX pairs, global macro proxies (`^VIX`, `^INDIAVIX`, `BZ=F`, `DX-Y.NYB`, `INR=X`).
- **FRED (`fredgraph.csv`)**: `WALCL`, `ECBASSETSW`, `JPNASSETS`, `M2SL`, `WTREGEN`, `RRPONTSYD`, `FEDFUNDS`, `DGS2`, `DGS10`, `DGS30`, `DFII10`, `T10Y2Y`, `BAMLH0A0HYM2`, `NFCI`, `CPIAUCSL`, `CPILFESL`, `INDPRO`, `IRSTCI01INM156N`, `CRDQINAPABIS`. (`INDCPIALLMINMEI` lagged at `2025-03`; OECD M2/M3 discontinued `2017–2023`; `INDGDPRQDSMEI` `404`).
- **ECB Data Portal (`data-api.ecb.europa.eu`)**: Official Eurozone M2 (`200 OK` CSV).
- **World Bank API (`api.worldbank.org/v2`)**: Annual India GDP growth & CPI (`200 OK`).
- **CDSL / AMFI Portals (`200 OK` HTML)**: Require fortnightly/monthly link/report parsing; EPFR, WGC, PMI, and consensus earnings revisions are paid/unavailable free.
