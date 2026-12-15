# Incremental refresh

Saved observations are retained. Refresh uses the latest saved date for each series, rather than restarting the entire dataset when one ticker or field is missing. Calculations read the merged local history.

| Source | Refresh behavior |
| --- | --- |
| India official indices | Current series are skipped. Behind series request a recent date window and merge into saved history. |
| India starter stocks / ETFs | Persistent per-ticker cache; only behind/new series need network requests. |
| World prices / FX | Per-ticker windows; a new ticker or a recent IPO does not trigger history downloads for other tickers. |
| Stock screens / India RRG baskets | Incremental adjusted-close, close and volume caches, including the separate expanded India RRG overlay. Already checked/current symbols are skipped on repeated same-session refreshes. |
| Custom and saved stocks | OHLCV is stored permanently after the initial fetch and reused on subsequent analysis. |
| Market Overview prices | One shared saved price history feeds daily panels and historical crisis calculations. Its initial raw-history cache is now initialized. |
| FRED | Saved raw observations plus a 90-day correction window; recent checks are reused. |
| World Bank | Saved observations plus recent years, rather than requesting the complete history each time. |
| Public macro/report pages | One-hour response cache and conditional ETag/Last-Modified requests where supported. Provider Retry-After and transport-failure cooldowns are retained. Some report endpoints only provide complete snapshots. No cookies or credentials are stored in this cache. |
| Screener fundamentals | Verified consolidated observations are retained. Successful or failed same-day checks are not repeated. Existing one-worker pacing, rolling quota and access cooldowns remain unchanged. Provider company pages are snapshots, not a historical delta API. |

A short five-day overlap checks price corrections. A new series needs one initial history fetch. If overlapping adjusted prices change, only that symbol's history is requested for verification; an unverified revision does not overwrite the saved history. Missing provider data never becomes a filled observation. Unchanged CSV values leave the original file bytes and modification time intact.

Cross-process cache locks prevent duplicate updates to the same cache. Source request windows and outcomes are recorded in cache sidecars and `.runtime/stock-refresh-report.json`. Interrupted macro price initialization preserves completed tickers. Adding newly collected stock files to the India RRG overlay cannot replace newer daily updates with an older archive.

Verification on December 15, 2026: current India/World/Risk sources made zero price downloads and retained identical cache bytes. The first stock update requested 1,606 behind symbols and reused 1,362 current symbols. A subsequent stock/macro/FRED/World Bank check made zero provider requests and preserved all seven checked price-cache files. Market Overview, India RRG and Top-Down were browser verified; all 377 shared confirmed signals still match. Evidence: `research/india-rrg/incremental-refresh-2026-12-15/`.
