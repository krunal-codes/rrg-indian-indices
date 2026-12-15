# Existing India RRG sub-industries — December 14, 2026

The India RRG sidebar already offers **Top-Down Funnel → Sub-Industries (All 94)**. It loads the existing Nifty500 sub-industry RRG builder, not official NSE industry indices. The Stock tab also offers granular sub-industry constituent drilldown.

## Observed scope and calculation

- Saved universe: 501 stock identities, 94 distinct SubIndustry labels.
- Examples: Banks - Regional (26), Auto Parts (24), Information Technology Services (19), Electrical Equipment & Parts (18), Specialty Chemicals (16).
- Each group is a derived equal-weight basket: calculate constituent daily percentage returns, average available returns each day, compound from a base of100. This is a calculated basket from observed stock prices, not an official NSE index.
- Existing chart uses the shared RRG-style10/30 SMA RS-Ratio and9 SMA RS-Momentum, with W-FRI weekly and month-end monthly periods.
- The All94 button explicitly requests NIFTY_50 (price return), minStocks=1. The builder supplies both Nifty50 and Nifty500 PR comparisons. It does not currently use the opportunity screener's Nifty50TRI benchmark.
- Selecting a sub-industry's Stocks action drills into stocks whose saved SubIndustry field matches that group. It is not an inherited sector quadrant.

## Verified examples from existing Nifty50 PR calculations

Confirmed monthly November30 and weekly December11, 2026:

| Sub-industry | Stocks | Monthly | Weekly |
| --- | --- | --- | --- |
| Banks - Regional | 26 | Leading | Lagging |
| Auto Parts | 24 | Leading | Lagging |
| Electrical Equipment & Parts | 18 | Leading | Lagging |
| Specialty Chemicals | 16 | Leading | Lagging |
| Information Technology Services | 19 | Lagging | Weakening |

The Banks - Regional basket is different from the official Nifty Bank index: different membership and equal-weight construction. Its RRG quadrant must not be substituted with Nifty Bank's quadrant.

## Coverage limitations found

- 67 groups have at least2 stocks;27 groups have only1 stock. A one-stock group's movement is company-specific, not diversified industry breadth. Keep such groups visible with an explicit one-stock label if used.
- The existing basket builder fills an all-missing average return with0. For23 groups, the constructed base100 series starts before the first available member quote. Examples: Advertising Agencies first quote2019-08-08, Business Equipment & Supplies2023-12-20, Department Stores2024-12-18 and Coking Coal2026-01-19, while their basket series begins2015-12-01.
- That flat pre-observation history is unsupported. Do not reuse it unchanged for confirmed P1–P4 decisions: start each basket at real observed coverage, leave unsupported gaps unavailable, apply real warmup/coverage checks and disclose short histories.
- Saved membership is current, not point-in-time membership. Historical signal research cannot claim survivorship-free backtest coverage.
- The index payload currently labels provider Nifty500Eq-Wt but returnBasis PR and dataStatus ok indiscriminately. Future integration should identify the adjusted-stock-price basket basis and actual coverage explicitly, without claiming an official index or certified total return.

## Recommendation

A clean **Sector / Sub-industry** mode switch can reuse this existing grouping and basket methodology. Sub-industry mode should calculate independent monthly/weekly P1–P4 priorities for each observed basket against the screener's Nifty50TRI benchmark, then apply the existing Pre/EarlyStage2 stock rules to its actual members. It does not need a separate official index for each group. The earlier suggestion that every industry requires an official index was too restrictive for this already-supported, explicitly labelled derived-basket view.

Correct basket coverage first, retain single-company groups with warnings rather than silently dropping them, and keep the source/benchmark distinction visible in help/tooltips. Do not merely assign parent-sector priorities to sub-industries.

## Routing regression

Inspection found that the earlier candlestick endpoint added a local urlsplit/parse_qs import inside do_GET. Python consequently treated these names as local throughout that handler, making normal existing GET routes fail before reaching the sub-industry endpoint. Removing the local import restores the existing module-level parser. Added actual-handler regression checks for sub-industry GET, candle GET and unknown-route JSON404. Full Python638 and JS/TS56 checks passed. Waited for the user's running RefreshAll to complete6/6, then reloaded API8801. Browser loaded all94 groups and plotted4 Leading/Improving weekly baskets. Banks-Regional monthly112.85/103.70 and weekly99.76/98.20 matched the inspected builder. Production build passed; no basket calculation changed.

Files inspected: scripts/nifty500_screener.py, scripts/sector_stocks_drilldown.py, scripts/rrg_math.py, scripts/api_server.py, src/App.tsx, src/components/RrgSidebar.tsx, data/nifty500_constituents.csv. No sub-industry calculation or opportunity-mode change made during this inspection.
