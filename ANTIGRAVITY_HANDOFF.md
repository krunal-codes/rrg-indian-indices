# Antigravity continuation handoff — December 15, 2026

Start here, then read `AGENTS.md`, `FUNDAMENTALS_DATA_POLICY.md` and the newest entries in `research/dvmg/CONTINUATION.md`. This is the current React/Python Relative Strength Terminal at the repository root. The older `wealthlab-clone/` is a separate prototype; do not replace production analytics with its fixtures.

## Current VLRT work — 24-12-2026

Use the [live VLRT handoff](docs/VLRT_LIVE_HANDOFF.md) to continue the stock screen. It covers current signal rules, source updates, missing valuations, verification and the app-wide DD-MM-YYYY display convention. The [latest Screener.in follow-up](docs/VLRT_LIVE_HANDOFF.md#screenerin-follow-up--24-12-2026) records the rerun and six valuation changes. The India RRG handoff below records the separate 15-12-2026 work.

## Run the current app

Requirements: Node/npm, Python and uv (free); no new paid service is required.

```sh
npm ci
npm run build
npm run serve
```

Open `http://127.0.0.1:8802/?module=india`. Production serving includes the API on the same loopback port. An alternative development setup uses two terminals:

```sh
RRG_API_PORT=8801 uv run --with-requirements requirements-mcp.txt --with yfinance --with scipy --with beautifulsoup4 python scripts/api_server.py
npm run dev -- --host 127.0.0.1 --port 5188
```

If existing local servers are running, inspect their processes/ports and `.runtime/services.json` before starting duplicates. PID notes in older checkpoint entries are local historical details, not portable configuration. There is no request to start a bulk refresh merely because this checkout is opened.

## What is built and verified

- India and World RRG default to Monthly, tail 6; calculations are labelled **RRG-style**, 10/30 SMA RS-Ratio and 9 SMA RS-Momentum.
- India classification catalog: **22 NSE Sectors → 59 Industries → 197 Basic Industries**. Independently configured by `config/india_rrg.json`, including the expanded NSE main-board, SME and published REIT/InvIT identities. Current saved universe: **3,273 mapped**, **2,965 with observed prices**, **308 unpriced**. No default market-cap import restriction.
- Top-Down Opportunities: the same three-level selector and P1–P4 layout, expandable group stock tables, no duplicate flat table. Optional cap filter starts at ₹500 crore with no upper bound and is currently **off by default**. Only qualifying Pre-Stage 2 / Early Stage 2 stocks appear.
- Last review: exact memberships and **377 monthly/weekly coordinate, quadrant and date checks** match India RRG. Monthly-ready groups **18 / 43 / 94**, weekly **21 / 54 / 147**. Catalog counts and signal availability are separate concepts.
- Current sector priorities: none; industry IT - Services P2 (SAGILITY Pre-Stage 2); basic IT Enabled Services P2 (SAGILITY), Exchange and Data Platform P4 (no setup), Public Sector Bank P4 (BANKBARODA Early Stage 2). These are dated observations, not guaranteed current or future results.
- Market Overview rendering, separate Market Data and Fundamentals & Scores refresh controls, individual progress/last-success times, and Refresh Everything in the menu. Everything runs the market stage first and paced fundamental/DVM sources afterwards.
- Incremental refresh preserves saved history, skips current series, requests missing dates with a short correction overlap, and verifies full ranges only for new symbols or adjusted-price revision repair. Failed responses do not erase old observations. Details: `docs/INCREMENTAL_REFRESH.md`.
- Review fixes: restrict benchmark labels to actually computed series; align stock/benchmark actual period endpoints; preserve Index/Stock selections; exclude unavailable points from timeframe counts; validate filter bounds; repair history stepping after group loads; fix mobile overflow and simplify help. See `docs/reviews/INDIA_RRG_TOP_DOWN_2026-12-15.md`.

## Latest task and exact next work

The user asked to find correct NSE constituents for **Public Services** (industry) and these empty basic industries: **Development Authority, Emergency Services, Food Storage Facilities, Multi Utilities, Other Insurance Companies, Other Utilities, Railways, Securitisation, Urban Local Bodies**.

No supported constituent was added. All 3,302 archived classification evidence hashes match; existing 3,273 identities have complete mappings. Live NSE confirms IRCTC belongs to Tour Travel Related Services and GICRE to General Insurance. Do not put railway-themed or insurance stocks into different categories simply to make all buckets nonempty. Municipal/debt issuers and BSE-only candidates are outside the requested NSE equity/REIT/InvIT universe.

A fresh December 15 main-board CSV has **2,651 rows** and identifies **MEHTAHITEC (INE1FZX01016)** and **MILEGEARS (INE1V5E01021)** as new December 15 listings missing from the saved universe. Their official category assignments are **not yet verified/admitted**. Fresh SME/REIT/InvIT downloads timed out; their saved December 14 masters were checked instead. Do not claim this is a fully refreshed December 15 universe.

Next steps, in order:

1. Retry official SME/REIT/InvIT downloads when available; compare ISINs against the saved universe. Retain source bytes, dates and hashes.
2. Verify official NSE identity and all four classification labels for new listings; add only supported assignments to India RRG. Keep unpriced/unclassified identities explicit. No company-name inference or invented history.
3. **Current scope constraint:** India RRG classification replacements/refreshes must not change Top-Down or other modules unless the user requests that. The existing implementation shares India RRG inputs with Top-Down, so inspect/freeze or decouple Top-Down’s input configuration before changing active India classification source/overlay. Existing matching snapshots may be preserved; do not silently propagate a new universe. This handoff has not claimed that the historical shared-input design already enforces full isolation.
4. Verify catalog, memberships, available-history reasons, date alignment and UI. Update the review report, progress and continuation checkpoint. No backtest is requested.

Details: `docs/reviews/NSE_EMPTY_CATEGORIES_2026-12-15.md` and `research/india-rrg/empty-categories-2026-12-15/audit.json`.

## Verification commands

```sh
npm test
npm run build
uv run --with-requirements requirements-mcp.txt --with yfinance --with scipy --with beautifulsoup4 --with pytest python -m pytest -q
```

Verified from a clean checkout of this handoff: **726 Python tests passed**, **77 frontend tests passed**, production build passed. All 3,302 official classification evidence hashes match after checkout. The preceding live browser review also passed. Latest category-specific Python checks: **30 passed**. Some deeper evidence-dependent research checks may require local-only artifacts described below; do not fabricate them to satisfy a test. Filesystem watcher tests need normal host filesystem event access.

## Data and policy boundaries

- Company fundamentals/business panels: **verified Screener.in consolidated only**. No standalone, Yahoo/Trendlyne/AI fallback. Preserve reported ratios, precision, financial basis and periods. Separately labelled Trendlyne DVM scores are distinct.
- Screener: one worker, at least 6 seconds between requests, maximum 10 per rolling minute; honor Retry-After and stop on 401/403/429. No login/session bypass. Trendlyne import was stopped; do not restart it without a request.
- DVMG: four independent D/V/M/G factors, never a combined score. Read `DVMG_PROJECT_PROMPT.md` before DVMG work; current-data implementation takes priority over deferred historical backtesting. Preserve original evidence and first-knowledge clocks.
- Current observed analytics, official mapping evidence and canonical compressed price inputs are included so India RRG can be continued without downloading every old price again. Dates/stale warnings must remain visible.
- Excluded local artifacts: `.env.local`, credentials/browser profiles, personal watchlists, `.runtime`, `data/dvmg/`, `data/business-fundamentals/`, private Trendlyne imports, provider HTTP caches and rebuildable Top-Down snapshot/archive caches. Historical raw DVMG evidence remains local by policy. Missing local fundamentals/scores must display unavailable; this GitHub snapshot is not a complete portable historical evidence database.
- Do not claim production subscription readiness: this remains an internal single-user local tool, without customer authentication, tenancy or billing.
