# Scope update: current-stock grouping activated

User subsequently narrowed scope to existing stocks, only qualifyingPre/EarlyStage2, with no backtesting or paid history. Current-stock classification grouping is now activated using478verified identities under127catalog names;896unmappedstockidentities remain explicit. Baskets use existingprices vsNifty50TRI and are labelled current-stockderivedbaskets. Full-provider-universe migration and historicalindex access discussed below are separate and unimplemented. See current-industry-formula-check.json and docs/TOP_DOWN_SCREENER.md.

# Trendlyne industry feasibility — December 14, 2026

## Verified result after account verification

Constituent export works. Conditional replacement has NOT been activated: complete mapping and usable historical access have not passed acceptance.

- Exported the industry dashboard through its CSV control: **127 unique industry names**, saved as identity/sector/reported-count fields in `trendlyne-access-2026-12-14.json`.
- Downloaded Waste Management via supported Stock Data Downloader, Price and Volume metric list. File contains **11 stock identities** with NSE/BSE codes, ISIN, industry and sector. This agrees with its constituent table; dashboard/summary's10company count is not an authoritative identity count.
- Broad supported export downloaded successfully but explicitly says: “The results has been curtailed to2000rows. Please subscribe toSTRATQ to access10000rows.” It contains **2000rows and128industry strings**, including identifiers outside the127-row dashboard. It is not a verified full-industry membership universe.
- Exact NSE-symbol overlap with our saved1374stock identities: **478 matched / 896 unmatched**. Do not silently classify those896, use fuzzy business-name guesses, or relabel this sample as all-stock coverage.
- Stock Data Downloader export fields are current prices, volume, highs/lows and return windows. They do not supply a dated daily industry time series. No fundamentals/caps from these exports were admitted to the engine; only stock-identification and classification fields were inspected/retained in the research artifact.
- Market Snapshot Downloader explicitly restricts historical exports to **StratQ / Pro Plus** and says history is available **after30October2024**. As ofDecember2026 this is too short for a full39-completed-month RRG-style warmup. This is stock-snapshot availability, not proof of provider-certified industry indices or TRI histories.
- Actual latest all-stock snapshot download redirected to subscription/plans with the message “This feature requires a StratQ subscription.” No upgrade, payment, subscription change or access workaround performed.
- The prior WhatsApp/OTP verification blocker is resolved; it must not be reported as still pending.

## Decision

The catalog is usable as a researched classification reference. **Our currently verified access is insufficient for replacing production with complete127industry baskets.** Keep current groups/layout. Do not treat2000alphabetical rows as a representative or complete universe. Do not reconstruct daily history from overlapping return snapshots.

Our existing observed adjusted stock prices could support independently calculated equal-weight baskets againstNifty50TRI if a complete, reconciled constituent mapping is obtained through supported access. That would be our derived industry baskets, not Trendlyne's market-cap-weighted industry performance. Current memberships are not point-in-time historical memberships; no backtest certification implied.

Required before activation: complete reconciled stock-to-industry identities covering the desired universe; explicit disposition of dashboard/export taxonomy differences and non-equity/BSE-only/SME identifiers; verified own-price coverage/history by industry; at least2observed member returns,80%coverage, freshwarmup aftergaps and singletonexclusion; strict completed-period RRG math; test/build/browser acceptance. No purchase is recommended solely for the historical snapshots because the advertised history is itself too short for our monthly requirement.

Evidence: `trendlyne-access-2026-12-14.json` records127directoryidentities, partial2000classificationrows, fileSHA256s, coverage counts and896unmatched saved identities. Original supported downloads remain in Downloads; research artifact excludes numerical market/fundamental fields. Previous source snapshots remain unchanged.

Source pages: https://trendlyne.com/equity/sector-industry-analysis/industry/day/ ; https://trendlyne.com/equity/industry/282/waste-management/ ; https://trendlyne.com/tools/data-downloader/stock-data-downloader/ ; https://trendlyne.com/tools/data-downloader/market-snapshot-downloader/ .
