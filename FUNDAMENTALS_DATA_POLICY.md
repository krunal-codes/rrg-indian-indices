# Fundamentals data policy

User instruction recorded December 13, 2026: **only use Screener.in data for fundamentals.**

- Company financial statements, growth, margins, returns on capital, debt and other fundamental metrics must originate from Screener.in. Use the connected Screener tools or verified Screener pages; a user-provided Screener screenshot is valid evidence when explicitly recorded as such.
- Display Screener's reported Sales growth / Profit growth ratios directly. Do not replace them with sums of rounded quarterly observations or another provider's definition. Preserve displayed precision; do not invent decimal places.
- TTM growth must use Screener's TTM metric, with the latest financial quarter identified. Annual ROCE or quarterly margin comparisons must carry their own periods; never label them TTM.
- Show only positive business highlights for this shortlisting panel. Do not force three or four highlights when supporting data is missing. Missing or inaccessible Screener ratios remain unavailable; no alternate-provider or AI fallback.
- Use verified consolidated fundamentals only. Never fall back to standalone, including on HTTP 404 or a redirect to a standalone page. Existing standalone cache entries are withheld from display, coverage and analysis highlights. Retain source URL, observed date, consolidated basis and provenance. A snapshot is not live collection; Refresh All starts or resumes background Screener collection without reloading the dashboard. Source dates update independently from market prices; provider cooldowns and missing/old data remain explicit.
- Selection may use transparent rules. AI must not invent values, infer unsupported business improvements or claim fundamentals caused technical Stage 2 entry.

## Preserved pilot evidence

- Force Motors: Sales growth 16.4% and Profit growth 27.2% are directly transcribed from the user's Screener summary screenshot. The public Profit & Loss growth tables show rounded equivalents. ROCE 30% → 36% is from Screener's consolidated March 2025 → March 2026 Ratios table. No reconstructed 11% PAT growth is displayed.
- CGCL: source-displayed TTM sales/revenue growth 53% and profit growth 83%; quarterly financing margin 30% → 33% for September 2025 → September 2026. These replace the independently calculated TTM figures in the earlier pilot.
- Original quarterly snapshots remain preserved as source evidence but no longer drive displayed growth calculations.

## Scope boundary

This governs company fundamentals and future fundamental implementation. Market prices, volume, moving averages, RRG-style technical calculations and existing explicitly attributed Trendlyne DVM scores are separate data products. It does not authorize replacing historical evidence or silently changing the separate DVMG engine; any source migration there must preserve its evidence and follow its project instructions.

## Provider request limits — user instruction, December 13, 2026

- Never scrape quickly. Enforce an internal ceiling of 10 Screener HTTP requests per rolling minute and at least 6 seconds between starts, persisted across workers and restarts.
- Count every HTTP attempt, including redirects; standalone fallback is prohibited. One collector only; cache reads and UI polling make no provider requests.
- Respect provider limits and Retry-After; stop on 401/403/429. A rate/access response pauses collection for at least one hour (longer if requested by the provider), without parallel retries, account/proxy switching or bypass.
- Refresh All resumes only eligible missing/old source collection after cooldown. Show partial coverage and source dates while waiting; never claim every fundamental has refreshed.

## All-stock Stage 2 implementation

Saved Stocks also supports a user-submitted ChatGPT review using the connected Screener.in MCP. This separate review includes red flags as explicitly requested by the user; it is not restricted to the shortlisting panel's positives. See [SAVED_STOCK_ANALYSIS.md](SAVED_STOCK_ANALYSIS.md). Fundamental sources and reported TTM growth rules remain unchanged.

- Applies to every Stage 2 result, including custom imported stocks. The default background queue covers current Stage 2 matches; viewing an uncached stock enqueues it as well. Cached snapshots are fetched at most once per day; failed rows may be retried after provider cooldown. No page reload or extra refresh button is required.
- At most four verified positives: source-reported TTM sales/revenue and profit growth above zero; quarterly YoY operating/financing margin expansion of at least 0.5 percentage point; annual ROCE improvement of at least 2 percentage points (non-lenders); source-reported borrowings falling at least 10% (non-lenders); or lower YoY gross NPA for lenders. Source values are copied, not reconstructed growth or estimated TTM returns. These selection thresholds are transparent shortlisting rules, not investment evidence.
- Every comparison displays actual source periods. Missing TTM fields are omitted; no annual growth substitution. Mixed standalone/consolidated quarter headers are withheld rather than relabelled. Consolidated is mandatory; when Screener serves standalone, show consolidated data unavailable.
- Archived public source pages and hashes are retained locally under data/business-fundamentals, separate from DVMG historical evidence. API cache polling never contacts Screener. A stock can have zero qualifying positives; unavailable source data is distinct from verified absence of a qualifying positive.
- Public Screener growth tables may show whole-percent precision. Force Motors’ previously verified screenshot precision is retained only for the same September 2026 consolidated period and only when consistent with the rounded public value; it is never carried into a new quarter.
