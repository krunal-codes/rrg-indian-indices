# KNOWN_ISSUES.md

1. **NSE Indices Price Return (`PR`) vs Total Return (`TR`)**: `niftyindices.com` historical table endpoint supplies Price Return closes for Indian indices; dividends are omitted on benchmark comparisons vs ETFs (`GOLDBEES.NS`, AMFI mutual funds).
2. **Mixed World Return Bases & Futures**: World RRG mixes `TR` (`ACWI`, `^GDAXI`), `PR` (`^GSPC`, `^NSEI`), `ETF` (`GLD`, `TLT`, `SGOV`), `FX` (`DX-Y.NYB`), and continuous front-month `FUT` (`HG=F`, `BZ=F`, `CL=F`, `NG=F`), tagged explicitly in table badges.
3. **Unavailable Free Daily Proxies**: Base metals (Zinc, Nickel, Iron Ore), proprietary global PMI diffusion surveys, EPFR mutual fund flow aggregates, and RBI high-frequency FX intervention reserves are marked `Unavailable` in `MacroFlowsDashboard` rather than fabricated.
4. **Lagged International Macro Series**: FRED India CPI (`INDCPIALLMINMEI`) carries publication lag (`2025-03-01` latest available) and is explicitly labeled `Delayed` in the UI. India M3 reserves (`TRESEGINDM052N`) returns HTTP 404 on FRED and is listed under `Unavailable Macro Feeds`.
5. **Short-History Indices & Pre-ETF Crisis Coverage**: `NIFTY_AI_CATALYSTS` has `< 39` monthly observations (`<39p` badge). Early crisis replays (`1997_asian_crisis`, `2000_dotcom`) have empty or partial point-in-time RRG snapshots because several ETFs launched after 2002–2006.
6. **AMFI & NSE Live Scrape Fragility**: `api.mfapi.in` and `nseindia.com/api/fiidiiTradeReact` depend on upstream availability; failed refreshes fall back cleanly to the last cached JSON snapshot.
