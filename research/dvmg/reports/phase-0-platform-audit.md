# Phase 0 — Existing platform audit

Audit date: December 10, 2026 (India). Scope: repository, local inputs, baseline checks and browser smoke check.
No new vendor claims, historical financial coverage or backtest results have been verified in this phase.

## Finding

Reuse the existing React/TypeScript frontend and Python data generators/API. Build a separate financial
research pipeline alongside them. The repository has substantial technical analytics, but the audited
files do not supply a point-in-time financial statement database or historical index membership ledger.
The existing technical caches cannot establish an unbiased DVMG backtest by themselves.

## Architecture and reusable components

| Component | Evidence in repository | Reuse and constraints |
|---|---|---|
| Frontend | `src/App.tsx`, `src/index.css`, `src/types/terminal.ts` | React 19, TypeScript, Vite, light/dark UI. Existing modules exceed the old four-tab architecture documentation. |
| API and launcher | `scripts/api_server.py`, `scripts/launch_app.py`, `scripts/dev_api_proxy.ts` | Local threaded HTTP API, dynamic launcher ports, refresh endpoints. Add future validated score endpoints here. |
| RRG-style math | `scripts/rrg_math.py` | Reuse 10/30 SMA RS-Ratio and 9 SMA RS-Momentum; preserve independent context and short-window disclosures. |
| Stage and SMA | `scripts/generate_stage2_stocks.py`, `scripts/sma_screen.py`, `scripts/stock_trend.py` | Reuse technical feature definitions and daily 200-SMA. Stage classification has pullback retention; do not treat it as a simple crossover. |
| ATH | `scripts/generate_ath_breakouts.py`, `scripts/ath_trend.py` | Existing monthly-close breakout/consolidation logic. Available-history high is not automatically lifetime intraday ATH. |
| Volume | `scripts/volume_spikes.py` | Prior observed-session volume windows and missing-data behavior; no inference about institutional buyers. |
| Stock universe | `data/nifty500_constituents.csv`, `data/nse_expanded_constituents.csv` | Current metadata and aliases are useful starting points. Historical membership validity is absent. |
| Market cap | `scripts/market_cap.py` | Dated INR/crore snapshots; not historical market-cap series. |
| Saved stocks | `scripts/saved_stocks.py`, `src/data/savedStocks.ts` | Reuse local shortlist persistence and existing stock identity conventions. |
| Provider DVM | `scripts/dvm_cache.py`, `src/data/dvm.ts`, `src/components/DvmScores.tsx` | Keep explicitly separate from custom scores. Retrieval timestamps cannot substitute for provider observation dates. |
| MCP | `scripts/mcp_rrg_server.py`, `scripts/mcp_rrg_tools.py` | Existing interactive research interface; bulk acquisition should use reproducible source adapters. |

The `wealthlab-clone/` tree is a separate prototype; the root application is the integration target.
`ARCHITECTURE.md` and `TESTING.md` still describe four tabs and older ports; runtime state and current code
are stronger evidence for this audit. Do not rely on those documents for today's feature inventory.

## Observed local data

Counts describe files observed during this audit. See `local-input-inventory.json` for reproducible details.
File date bounds do not imply every stock has a full history.

| Input | Observation | Research implication |
|---|---|---|
| Nifty 500 metadata | 501 rows; ISIN present | Snapshot, not dated membership intervals; nominal index size differs from row count. |
| Expanded metadata | 1,362 rows; no ISIN column | Requires permanent-ID mapping and symbol/name validity intervals. |
| Expanded adjusted closes and volume | 1,362 stock columns; December 1, 2015–December 4, 2026 | Current-universe history, not survivor-safe; no full raw OHLC archive established. |
| Expanded unadjusted cache | Missing | ATH generator falls back to Nifty 500 caches because all three expanded caches are required. |
| Nifty 500 adjusted close cache | 501 stock columns; ends December 1, 2026 | Does not share the unadjusted/volume cutoff. |
| Nifty 500 unadjusted close and volume | 501 stock columns; ends December 8, 2026 | Price basis and dates must be reconciled before technical strategy research. |
| Official index closes | 106 instrument columns; January 1, 2019–December 9, 2026 | Benchmark candidates; distinguish price return from total return. |
| Regime TRI cache | 14 instrument columns; January 3, 2005–December 9, 2026 | Inspect per-instrument coverage before benchmark use. |
| Stage snapshot | December 4, 2026; 1,362 stocks | Payload label says Nifty 500 despite expanded contents; do not infer historical membership. |
| ATH snapshot | December 8, 2026; history starts December 2015 | Different date/universe path from Stage snapshot. |
| Market-cap cache | 2,580 rows; source dates December 4–9, 2026 | Broader than Stage universe; dated snapshots, not historical eligibility data. |
| Trendlyne DVM cache | 1,335 rows: 1,308 complete, 27 partial; zero provider-dated rows | Current comparison only, subject to freshness and permitted reuse. No historical score comparison. |

`scripts/build_expanded_nse_cache.py` selects present-day Nifty 500/Total Market members plus other NSE
equities using latest turnover/price and minimum history. This is a current screening universe; its past
price columns are not evidence of past eligibility. The phrase “Nifty 750” must be resolved to the intended
official index/universe in Phase 1; the code currently fetches the Nifty Total Market constituent list.

## Data integrity risks before reuse

1. No financial statement ingestion/version ledger was found in the audited pipeline: original values,
   publication timestamps, consolidated/standalone scope, periods, revisions and source records are needed.
2. No dated membership additions/removals, delisting proceeds or merger/symbol lineage store was found.
   Current symbols and ISINs alone do not solve historical identity changes.
3. Existing generators use limited forward fills; ATH paths also replace missing volume with zero.
   Synthetic equal-weight sector returns use zero when no constituent return is available. These policies
   must not silently enter the new financial research engine. Preserve raw missingness and availability masks.
4. Yahoo adjusted prices are current-vintage adjusted histories. Corporate-action correctness, dividends,
   delistings and calendar gaps need source-level checks before performance claims.
5. Financial/governance features have no verified local coverage. Unknown must remain unknown, not pass.
6. Existing regime research and technical logic do not constitute validation of independent D/V/M/G features.

## Proposed architecture, subject to data feasibility

Keep Python, NumPy/pandas and the current API/UI. Start research with local immutable source files and
Parquet/DuckDB only if Phase 1 establishes appropriate coverage and storage rights. No database dependency
or paid service is introduced in Phase 0.

Separate layers:

1. Raw source artifacts with URL, retrieval time, hash and provider/filing reference.
2. Permanent security identifiers, symbol intervals and index membership effective dates.
3. Financial facts by period, scope, unit and publication/version timestamp. Preserve originals and revisions.
4. Price/corporate-action data with observed calendars, adjustment basis and explicit availability flags.
5. As-of feature snapshots with source lineage and first eligible execution session.
6. Fixed, versioned percentile reference universes; dashboard market-cap filters do not change scores.
7. Independent D/V/M/G research, feature contributions and separate confidence/governance indicators.
8. Chronological experiments and reports; integrate validated score outputs into the current dashboard last.

For point-in-time selection, distinguish original exchange publication from provider first-seen/ingestion
times. Historical reconstruction from original filings and a simulation of when a vendor actually delivered
data are different experiments. Revisions cannot be backdated. After-hours filings become tradable no earlier
than the next eligible session. Financial entities require structurally appropriate feature definitions.

## Phase 1 work plan and acceptance criteria

Phase 1 is proposed, not performed by this audit.

| Work | Evidence required to complete |
|---|---|
| DalalOS documentation/pricing | Dated official links, exact plan/credit rules, history limits and pricing inconsistencies; separate published claims from API-tested behavior. |
| Access and licensing | Permitted automated access, local storage/retention, derived scores and redistribution terms; unresolved terms stay unresolved. |
| Original filings/revisions | Real examples tying original values and revisions to exchange timestamps; determine whether deltas can reconstruct complete versions. |
| Historical universe | Earliest verified dated Nifty 500 and intended 750-stock universe records, change history and removed/delisted coverage. |
| Free exchange sources | Accessible metadata, original XBRL/PDF samples, date/version fidelity, coverage gaps and source restrictions. |
| Pilot design | Ten representative companies from the brief, fields/windows/endpoints, validation checklist, credit estimate and failure handling. |

Use public documentation and free samples first. If authentication is essential, request only the necessary
server-side credential configuration; do not expose secrets. No purchase without authorization. Do not
interpret successful metadata retrieval as proof of historical financial coverage.

Phase 2 should acquire and validate the pilot only after Phase 1 review. Subsequent phases follow the
saved brief: historical database, feature engineering, individual feature research, redundancy analysis,
alternative scoring experiments, capture trade-offs, wealth destruction, out-of-sample validation,
technical strategy evaluation, UI integration and maintenance. Feature weights remain provisional until then.

## Baseline verification

- Python: `uv run --with-requirements requirements-api.txt --with pytest pytest -q` — 129 passed,
  271 existing pandas deprecation warnings.
- JavaScript/TypeScript: `node --experimental-strip-types --test tests/*.test.ts tests/*.test.mjs` — 41 passed.
  Initial sandbox runs could not bind local sockets/watch files; normal-permission rerun passed.
- Production: `npm run build` — passed; single-file output approximately 28.6 MB before gzip.
- Local service probes: frontend port 5183 HTTP 200 and API port 8795 `/api/health` returned `ok: true`.
- Browser: the in-app browser initially showed a blank page at the existing dev URL with no captured errors.
  A successful visual smoke check is not established by HTTP health or the build. See progress for follow-up.

No production analytics, score formulas, source caches or subscriptions were changed for this audit.
