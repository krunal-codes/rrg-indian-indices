# Live VLRT handoff for Antigravity

Updated 24-12-2026. Start with [AGENTS.md](../AGENTS.md) and the [workspace handoff](../ANTIGRAVITY_HANDOFF.md), then use this page for VLRT. VLRT is a live stock screen based on the published Valuation, Liquidity, Risk Appetite and Time framework. Quant does not publish the fund's internal ranking model, thresholds or trades in enough detail to reproduce them. The rules and scores below belong to this app. [Quant Small Cap Fund](https://www.quantmutual.com/Admin/SIDPdf/SID%20quant%20Small%20Cap%20Fund%20September%202026.pdf#page=14) · [Quant investment framework](https://quantmutual.com/about-us/investment-framework)

## Run and check

```sh
npm ci
npm run build
npm run serve
```

Open [VLRT](http://127.0.0.1:8802/?module=vlrt) with the standard launcher. The previous local session used port 8816. Check the running server before launching another. Dashboard reads come from `GET /api/strategies/vlrt`. Check the observation date and open **Entry Signal** and **Awaiting Valuation**. Use **Why it passed** for the evidence, each factor's inputs, its score and missing checks. **Export CSV** exports the current filter, including the valuation review date and financial period, when available. This workflow is live only. Use the default refresh with backtesting disabled.

## How entries work

1. **Market first.** The monthly Nifty Smallcap 250 TRI RRG-style turn from Lagging into Improving is tracked through Improving and Leading. A trigger needs a supportive confirmation from the available market and liquidity inputs. The screen shows the dates on each observation. Market risk, cash flows and FRED liquidity can have different release dates.
2. **Sector next.** Monthly sector rotation must be Improving or Leading. Positive weekly rotation or net foreign buying can confirm the sector. The card names the actual evidence used.
3. **Stock last.** Match the AMFI small-cap list to NSE equities by ISIN. Require a close and traded volume for the selected session, positive relative return over 12 completed weeks, and improving relative momentum versus Nifty Smallcap 250 TRI. Apply the valuation, liquidity, timing and fundamental safety checks in `scripts/vlrt_engine.py`. Separate lender and non-lender safety checks apply.
4. **Score and explain.** The 0–100 ranking is 25% Value, 25% Liquidity, 20% Risk Appetite and 30% Time. Value blends 60% inverse peer valuation rank and 40% inverse own-history rank, so cheaper multiples score higher. It needs at least 12 valid month-end observations for own history. Peer ranks compare P/E with P/E and P/B with P/B. Use the sector when it has at least 10 eligible stocks with the same multiple. Otherwise use the broader same-multiple AMFI small-cap lender or non-lender group. A group under 10 leaves the peer rank unavailable. The Value breakdown and CSV show the group and its count, including the stock being scored. Liquidity blends relative volume and the trading-value trend equally. Risk Appetite uses the broad market and group priority equally. Time blends 60% 12-week relative-return rank and 40% acceleration rank. Live entry requires Value ≥40, Liquidity ≥60 and Time ≥65 plus the confirmation chain and other safety checks. The combined score ranks live entries. Read the live branch of the code when editing thresholds. Older thresholds also exist for flows without live context.
5. **Handle gaps.** A stock with Liquidity and Time but missing Value appears in **Awaiting Valuation**. Its observed facts still display. Other required gaps appear under **Incomplete**. A missing factor stays blank and prevents an entry. A check date means a source attempt or saved retrieval, and a financial period is shown only from verified consolidated evidence.

The market allocation badge is a model target alongside the stock screen. Its equity/cash targets are 90/10 Risk-On, 70/30 Mild Risk-On, 50/50 Neutral and 20/80 Risk-Off. It is neither an order nor an actual position.

## Data and refresh sequence

| Input | Repository path or maintenance flow |
| --- | --- |
| AMFI small-cap classification | `data/strategies/amfi_smallcap.json` stores release date, source URL and ISINs. Use the latest published [AMFI classification](https://www.amfiindia.com/research-information/other-data/categorization-of-stocks). Maintain the source date and match approved NSE equity identities. |
| Market risk, flows and sector rotation | Refresh Market Data in the app. VLRT reads `src/data/terminalIntelligence.json`, Top-Down and `src/data/indianIndicesBootstrap.json` via `scripts/strategy_pipeline.py`. If a provider times out, keep the last successful observations and their dates. |
| Stock prices and volume | Use the existing daily stock caches. Saved final NSE cash-market ZIPs in `.runtime/vlrt-nse/YYYY-MM-DD.zip` can extend current coverage. Save the original ZIP from [NSE reports](https://www.nseindia.in/all-reports) for both the target session and its previous trading session. Validate the ZIP and internal trading date. The supplement fills missing cells by ticker and ISIN, skips ambiguous exchange series, and bridges adjusted closes only when the adjacent official closes show continuity. The payload records counts and source URLs under `liveContext.stockCoverage.exchangeUpdates`. |
| Benchmark | Use the official `NIFTY_SMALLCAP_250_TRI` column in `rrg-indian-indices/data/processed/risk_regime_tri_daily.csv.gz`, populated by `scripts/risk_regime_engine.py`. Compare the benchmark observation and stock coverage dates. [NSE Indices historical data](https://www.niftyindices.com/reports/historical-data) |
| Company fundamentals | Verified [Screener.in](https://www.screener.in/) consolidated data only. Read [FUNDAMENTALS_DATA_POLICY.md](../FUNDAMENTALS_DATA_POLICY.md). `data/business-fundamentals/cache.json` and `raw/*.html.gz` are local inputs. Keep one worker with at least six seconds between attempts and at most ten requests per rolling minute. Stop on 401, 403 or 429 and retain the provider cooldown. Do not include raw captures or local caches in a push. |

To check a few pending holdings or watchlist names, supply their symbols explicitly. The first command works through existing Screener rate limits and records progress in `data/business-fundamentals/status.json`. The second command builds the current snapshot without historical simulation.

```sh
uv run --with-requirements requirements-mcp.txt --with beautifulsoup4 python scripts/business_fundamentals.py --only-requested --collect SYMBOL1 SYMBOL2
PYTHONPATH=scripts uv run --with-requirements requirements-mcp.txt --with yfinance --with scipy --with beautifulsoup4 python -c 'from strategy_pipeline import run_strategies_refresh; print(run_strategies_refresh(run_backtest=False))'
```

For a larger run, take the symbols from `data/strategies/vlrt_snapshot.json` where `status` is `AWAITING_VALUATION`. Prioritize names with market, sector and stock confirmations and fewer missing checks. Inspect the existing status and worker before resuming. Recompute periodically as verified observations land. A full queue of 791 names needs at least 79 minutes if all names require a provider request, and may take longer or stop at a cooldown. An attempt can still leave a valuation pending if consolidated statements, a multiple, or enough history are unavailable.

## Where to make changes

- `config/vlrt_strategy.json` holds thresholds, weights and model allocation targets.
- `scripts/vlrt_live_context.py` handles market, sector and stock observations. `scripts/vlrt_allocation.py` handles allocation. `scripts/vlrt_engine.py` ranks stocks and assigns statuses. `scripts/vlrt_official_session.py` supplements recent closes and volume. `scripts/strategy_pipeline.py` assembles and saves the live snapshot.
- `src/components/VlrtStrategyView.tsx` renders the screen. `src/types/strategy.ts` types the response. `src/utils/strategyHelpers.ts` contains stock labels, currency and CSV helpers.
- Display full dates as **DD-MM-YYYY** throughout the app. Use `src/data/displayDate.ts` for visible text, titles and user-facing CSV values. Keep ISO in API fields, persisted data, filenames specified by providers, native date-control values and sort keys. A period such as “Sep 2026” remains month-only. Use INR and INR crore for amounts in VLRT.

## Verification

```sh
npm test
npm run build
PYTHONPATH=scripts uv run --with-requirements requirements-mcp.txt --with yfinance --with scipy --with beautifulsoup4 --with pytest python -m pytest -q tests/test_strategy_engines.py tests/test_vlrt_official_session.py
```

In the browser, inspect the displayed as-of date, at least one entry's **Why it passed** details and a pending stock's missing valuation reason. Compare counts and reasons with the live API payload. Check a missing valuation still has no entry and currency is shown in INR. Look at [KNOWN_ISSUES.md](../KNOWN_ISSUES.md) for provider gaps.

## Last verified checkpoint

At the 24-12-2026 close, the local screen evaluated 1,984 AMFI small caps and showed 11 entries, 174 watchlist stocks and 774 awaiting valuation. INDGN entered after another paced Screener.in refresh was applied. The stock and benchmark observations were both dated 24-12-2026. Broad market risk was still dated 21-12-2026 because the terminal refresh timed out. The confirming US liquidity observation was dated 17-12-2026.

At the checkpoint, the one-worker Screener.in run had attempted 102 of 791 queued names, with 21 failed attempts. The queue was active. Read the live status and confirm the worker before starting another. Local data, the in-flight queue and generated snapshots are outside Git, so a clean checkout can have different coverage. Rebuild after applying newly verified source data. At the checkpoint the production build, all 86 TypeScript tests, 15 targeted Python tests, and browser checks of the entry and pending states passed.

## Screener.in follow-up — 24-12-2026

Reran the live snapshot at 18:28 IST on 24-12-2026 against the prior verified list. The same 11 stocks qualified. The new counts were 178 watchlist, 768 awaiting valuation, 949 incomplete for other reasons and 78 ineligible. The price and benchmark date stayed at 24-12-2026.

| Stock | New status | Remaining entry blockers |
| --- | --- | --- |
| ARVINDFASN | Watchlist | Weak relative momentum and timing score |
| EFCIL | Watchlist | Monthly sector trend and stock momentum |
| MASTEK | Watchlist | Monthly sector trend and liquidity score |
| MEDPLUS | Ineligible | Flat quarterly profit growth, weak stock momentum, and liquidity and timing scores below their limits |
| SIYSIL | Ineligible | Quarterly profit fell, stock momentum was weak and the timing score was below its limit |
| WEL | Watchlist | Sector confirmation, Value and Liquidity |

The worker was still running when checked, with 131 of 791 symbols attempted and 24 failed attempts. 103 of the stocks that still await valuation had a Screener.in check recorded on 24-12-2026. Use the same worker and respect the existing provider pace and cooldown. The local files `.runtime/vlrt-pending-valuation-24-12-2026.csv` and `.runtime/vlrt-screener-delta-24-12-2026.json` capture the checks and exact changes. The export and snapshot date represent this rerun. The queue continued after the comparison. No backtest was run.


## Valuation peer groups — 24-12-2026

The live rerun showed 10 entries, 187 watchlist stocks and 755 awaiting valuation. INDGN moved to Watchlist as its Value score fell from 40.78 to 39.97. The old and revised peer rules gave identical scores and statuses when run on the same current data. This refresh had 332 stocks assigned P/B and zero usable current P/B multiples. The separate P/B path is covered by regression tests. No backtest was run.

The paced Screener.in worker collects and saves data in the background. It does not rebuild the live VLRT snapshot by itself. Refresh Signals or the live refresh command applies the verified data already saved when that refresh begins. The worker was still active at the follow-up check.


## Five-year P/E comparison and completed refresh — 24-12-2026

The consolidated Screener.in fundamentals worker finished all 791 attempts at 19:34 IST, with 135 failures. The live rerun retained the same 10 entry stocks and reduced Awaiting Valuation from 755 to 564. Of the 191 stocks that left Awaiting Valuation, 105 moved to Watchlist, 81 became ineligible, and five showed other missing data. The local pending CSV and completion comparison are in `.runtime`.

The Value breakdown and VLRT CSV include **Own 5-year P/E** for P/E stocks. It uses the stock’s reported consolidated Screener.in chart P/E, taking each calendar month’s last valid positive observation in the 60-month window. It needs at least 48 observed months and a latest chart reading within 45 days of the selected session. The screen shows the chart date, P/E and coverage. A higher rank means the stock was cheaper than more of its own past observations. This field is informational. The three-year comparison still supplies 40% of Value and the weights, thresholds and entry rules are unchanged.

The separate chart fetch is paced with the existing collector and request locks and the shared cooldown. It verifies the chart identity from the archived consolidated company page. To populate additional symbols, run the following from the repository root and then rebuild the live snapshot using the command above. Chart captures are stored locally in `data/business-fundamentals/vlrt-pe-charts.json`.

```sh
uv run --with-requirements requirements-mcp.txt --with beautifulsoup4 python scripts/vlrt_pe_history.py SYMBOL1 SYMBOL2
```
