# PROGRESS.md

## Completed
- **India RRG + Silver BeES + Slider Fix (`be0160f`)**: `115` INR instruments (`103` NSE indices, `Gold BeES`, `Silver BeES`, `10` `.NS` stocks) with canonical `10/30 SMA` & `9 SMA`, chronological `resolveSeriesWindow()`, directional arrowheads, and PNG/CSV exports.
- **World RRG**: `51` instruments in USD & Local FX modes, `PR`/`TR`/`FUT`/`FX` tags, 13 category watchlists.
- **New Terminal Phase 1 — Strict 4-Tab Refactor & Adapter Verification**:
  - Refactored [App.tsx](file:///Users/krunal/Downloads/RRG/src/App.tsx) & [terminal.ts](file:///Users/krunal/Downloads/RRG/src/types/terminal.ts) strictly to **4 main tabs**: `India RRG`, `World RRG`, `Macro & Flows`, `Market Risk` (removing Multi-Asset, standalone Ratios, and Portfolio/AI tabs).
  - Live-verified free endpoints for Phases 2–6: ECB Data Portal Euro M2 (`200 OK`), NSE `allIndices` live P/E & Nifty 500 A/D (`200 OK`), NSE `top-corp-info` (`200 OK`), `snapshot-capital-market-largedeal` Bulk/Block (`200 OK`), `corporates-pit` Insider PIT (`200 OK`), World Bank India GDP/CPI (`200 OK`), while flagging `quote-equity` (`403`), FRED OECD M2 cutoffs, and EPFR/WGC/consensus earnings as unavailable free.

## Next
- Awaiting user approval to begin **Phase 2: World RRG Macro Benchmarks Cleanup**.
