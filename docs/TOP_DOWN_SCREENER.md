## Completed remaining14setupindustrymappings — December14,2026

Verified all14 requested setup identities from the supported currentNifty500export(501rows): exactNSEsymbols and all14locallyrecordedISINsmatch; classifications admitted only fromexisting127industrycatalog. Saved immutable sourcev2 `data/top-down/classification/current-industries-2026-12-14-setups.json`, previous478mappings retained; new14only,492mapped/882otheridentitiesstillunmapped. Rawexportarchived under classification/sources withSHA256; onlyidentity/classificationfields consumed, no vendorfinancialvalues admitted. Configpoints tosourcev2; sourcehashsnapshot regenerated. Engine/UIcode unchanged.

DefaultSub-industry result: **22unique qualifyingstocks across15industries:13Pre-Stage2,9EarlyStage2. Zeroqualifyingsetupsawaitmapping.** Other882unmappedstocks mustnotbeclaimedmapped; theydonotpasscurrentstockfilters. HDFCLIFE→LifeInsurance;HINDPETRO→Refineries/Petro-Products;INFY/LTM/MPHASIS/TCS→ITConsulting&Software;IOC→OilMarketing&Distribution;KFINTECH→OtherFinancialServices;MRF→AutoTyres&RubberProducts;NUVOCO/SHREECEM→Cement&CementProducts;SAGILITY→HealthcareServices;SRF→SpecialtyChemicals;TATACONSUM→Tea&Coffee. Single-stockbasketexclusionretained:all14belongtogroupswith2+savedmembers.

Verified24targetedPythonchecks/9frontendhelperchecks/productionbuild; all1374stocktechnical/fundamentalvaluesandsectorresultsidenticaltoprevioussnapshotexceptclassificationfields.120availableindustry/timeframecoordinates/datesmatchsame-inputdashboardgenerator. LiveAPI/bootstrapfingerprintmatch. Browserexpandedall15groups:exact22uniquerowsincludingall14additions,16tablesincludingonesummary(no duplicate stocktable),Earlyfilter9/reset22,min500/maxblank,unmappedsetupnoticegone,noconsoleerrors. Returnedcompacttables/firstopen; existingthemeandsaved5stockmemberships unchanged. Nohistorypurchase/backtest/providerfundamentalfallback.

Evidence [setupmappingaudit](research/top-down/setup-industry-mappings-2026-12-14.json). API8801PID33381/frontend5188PID24877running; runtimeupdated. Nojobsorrequireduserinputpending.

# Current-stock industry view

## Current stocks grouped by industry — December 14, 2026

Implemented the user's narrowed current-data scope: Top-Down Sub-industry mode now groups existing qualifying Pre-Stage2 / EarlyStage2 stocks by the verified127industry catalog, using supported export identities and existing adjusted price caches. No backtesting or paid history acquisition. ₹500Cr minimum/no maximum retained. Sector mode remains3P4sectors/1uniqueBANKBARODA; industry mode defaults Allindustries(stage-qualifiedonly), with P1–P4available as optional explicit rotation filters. Empty result groups hidden, one expandable table per industry; no duplicate stock table. Unknown marketcap inputs remain pending. Coverage sentence and collapsed unmappedsetup list avoid silent omissions.

Source admission:478/1374exact NSE-symbol matches, no known ISIN mismatches; duplicates identical and collapsed, conflicts rejected, source knowledge date enforced.896unmapped identities are not assigned old/fuzzy labels.127catalog names,110represented bycurrentstocks,86multi-stockbaskets,24single-stockgroups excluded,17emptygroups;30baskets have both fullmonthly+weeklyhistory. Current-stock equalweight baskets are not full provider industry indices. Observed returns only,2+memberreturns/80%coverage, gaprestart/freshwarmup, strictfull10/30/9history vsNifty50TRI. Insufficient history remains unavailable; stock-stage setups can still be displayed unless a rotation priority is explicitly selected.

Observed default industry results:8unique setups across7industries(5Pre,3Early);14additional stock-filterpassing setups awaitverifiedindustrymapping;8mapped candidates remainpending requireddata. Eight mapped results:APOLLOTYRE,BALKRISIND,BANKBARODA,CHOICEIN,COROMANDEL,BAJAJFINSV,CIPLA,BPCL. NoindustrycurrentlymeetsP1–P4; selectingP4correctly yieldszero and Allindustries restores8. No threshold/fundamental-source relaxation.

Verification:648Python tests,59JS/TS tests, production typecheck/build, live API/bootstrap fingerprint match,116availableindustry/timeframe coordinate+date comparisons againstsame-inputexistingdashboardgenerator. Browser existingdarktheme:7groups/8setups, expandBanks showsBANKBARODA, EarlyStage2=3, reset8/min500/maxblank, P4zero/Allrestore, Sectorback3P4/1unique, no consoleerrors. Pending-data reporting includes groups with zero passes. API8801PID31929/frontend5188PID24877 running; runtime stateupdated. Live tab left in Sub-industry mode.

Source: `data/top-down/classification/current-industries-2026-12-14.json`; admission `scripts/industry_classification.py`; reproducible arithmetic check `scripts/audit_current_industries.py`, evidence `research/top-down/current-industry-formula-check.json`. Earlier full-universe/history feasibility blockers do not block this now-authorized partial current-stock display. Fundamentals/caps remain verified Screener consolidated only. DVMG evidence, existingSavedStocks5memberships and othermoduleclassification sources preserved.

# Top-Down Opportunity Screener

Independent section at `/?module=top-down`. Uses the existing app theme, navigation and Saved Stocks store. Existing Stage 2, ATH, India/World RRG and fundamental screeners retain their calculations. The supplied reference informs the priority cards, sector summary and expandable sector results; no illustrative numbers are imported.

## Data and architecture

- `scripts/top_down.py` reads existing expanded adjusted-close/volume caches, official sector price indices, the Nifty 50 TRI risk-regime cache and saved constituent metadata. It makes no provider calls for screening.
- Sector classification covers every Sectoral index in the existing dashboard markets.yaml (34 indices), independently of stock mapping. Verified banking memberships use NSE Indices lineage via the connected DalalOS membership-only service; broad `stage_rotation.SECTORS` industry universes remain explicitly labelled. Other unavailable memberships are reported separately, never inferred from all Financial Services stocks. One identity per symbol prevents duplication in consolidated results.
- `rrg_math.compute_rrg_style_series` is reused unchanged: 10/30 SMA RS-Ratio and 9 SMA RS-Momentum. Short-window sector results are withheld.
- `/api/india/top-down` recalculates when the calculation date or source contents change. A process lock prevents duplicate builds. Immutable dated snapshots under `data/top-down/snapshots/` contain configuration, classifications, technical inputs, source hashes and the current membership-basis disclosure. These files are separate from all DVMG evidence.
- UI polls local cached calculations once a minute and after existing app datasets change. Refresh from caches does not acquire market data; use the existing Refresh All workflow to update underlying prices. A failed API request retains the bundled snapshot with an explicit warning.
- Market cap comes only from exact-symbol, consolidated Screener MCP overview bytes in the hash-verified active source directory. No Yahoo fundamental fallback. Retrieval and quote dates later than the requested cutoff are withheld. Missing caps remain pending when the cap filter is enabled.
- The stock drawer requests adjusted Yahoo OHLC on demand, with one request per cached symbol/date and a disk cache under `data/top-down/candles/`. Candles are resampled to completed weeks and withheld if their last date or close differs from the signal cache by more than 0.5%. Candle retrieval never changes a technical signal or resistance. Provider errors leave a labelled close chart.

## Confirmed periods and priorities

Only periods ending strictly before the calculation date are used. Same-day Friday/month-end prints are conservatively admitted on the following calendar day. No incomplete weekly volume or provisional RRG classification enters confirmed results. Missing weeks remain missing rather than compressing rolling clocks.

| Priority | Monthly | Weekly |
| --- | --- | --- |
| P1 | Improving | Improving |
| P2 | Improving | Leading |
| P3 | Leading | Improving |
| P4 | Leading | Leading |

Everything else is excluded. Heading uses signed changes in RS-Ratio and RS-Momentum, independently of quadrant: Northeast, Northwest, Southeast, Southwest, East, West, North, South or Stationary. Duration counts consecutive confirmed periods and displays a lower-bound marker when the run reaches the beginning of valid RRG history.

## Independent weekly discovery rules

Versioned settings live in `config/top_down.json`. They are starting research assumptions, not optimized or validated investment rules.

1. Replay completed weeks from oldest to newest. Detect the longest preceding 8–26 week close range no deeper than 25% measured as resistance/support minus one. Require at least two local swing-high tests, separated by at least two weeks, within 3% of the ceiling. A swing high needs an already observed following week. Current breakout week is excluded from base detection. Gaps invalidate a base; a 52-week high is not used as the resistance proxy.
2. Pre-Stage 2: reliable base, price between −10% and 0% from resistance, four-week change in 30W SMA at least −0.5%. No observed confirmed breakout in the active cycle.
3. Confirm an initial breakout when a completed close exceeds prior base resistance, price exceeds the 30W SMA and its four-week slope is positive. Freeze resistance, support, base dates and the original breakout date/volume.
4. Early Stage 2: original breakout age 0–4 completed weeks, price 0–10% above frozen resistance, positive slope and close above the 30W SMA.
5. Older or extended breakouts become Established Stage 2 and are excluded. A new upper consolidation does not restart the initial breakout clock. Eight consecutive closes below the 30W SMA while its slope is below −0.5% reset the trend cycle. An eight-week advancing trend without an observed original base is conservatively treated as established.
6. A completed close below frozen support marks the breakout failed. The original breakout evidence remains retained until a genuine trend-cycle reset.

A qualifying setup does not require positive/improving Mansfield RS, a 200 DMA pass or a relative-volume threshold unless the user enables that optional filter. Insufficient classification history is distinct from a valid No setup/Established/Failed result.

## Indicators

| Indicator | Calculation / interpretation |
| --- | --- |
| Resistance distance | `(completed weekly close / frozen or candidate resistance − 1) × 100`; actual level shown |
| Breakout age | Calendar completed-week positions since original confirmation; confirmation week is 0 |
| Mansfield RS | `((weekly stock close / weekly Nifty 50 TRI) / 52W SMA of that ratio − 1) × 100`; current, four weeks earlier, difference, four-week zero-line crossing and sparkline |
| Mansfield direction | Negative/rising Recovering; positive/rising Strengthening; negative/falling Weakening; positive/falling Deteriorating; unchanged Flat |
| 30W slope | `(30W SMA / 30W SMA four weeks earlier − 1) × 100`; ±0.5% is Flat by default |
| Relative volume | Latest completed week's total / mean of previous ten completed weeks; missing source sessions invalidate that week's volume; zero/unknown baseline stays unavailable |
| Base | Observed preceding close-based consolidation dates, weeks, support and resistance; never fabricated when absent |
| 30W distance | `(weekly close / 30W SMA − 1) × 100` |
| History-high distance | `(weekly close / available adjusted daily closing high through that week − 1) × 100`; closing-high status shown, never claimed as intraday ATH |
| 200 DMA | Exactly 200 daily adjusted closes, sampled at completed week end; separate from the 30W SMA |
| Breadth | Eligible selected-universe sector stocks strictly above 200 DMA / eligible stocks with valid DMA. Enabled cap range defines cap eligibility; missing caps are reported separately. Discovery-stage/search/technical filters do not alter breadth. Valid-DMA coverage and universe stock total remain separate. |

## UI and reconciliation

All priorities are selected initially. Priority and sector selections support multiple values. Stage, universe, search, editable/disabled cap bounds and optional technical ranges feed a single filtering function. A known failed enabled criterion takes precedence over missing inputs; otherwise missing required enabled inputs stay in the insufficient-data group.

Priority cards, sector rows and expanded stock tables use the same filtered results. Individual index memberships can overlap; consolidated results and per-priority totals deduplicate by ticker. A separate consolidated table shows each company once, and sector drilldowns retain its legitimate memberships. Each sector's total equals Pre plus Early; consolidated stock count contains one row per symbol. Sector breadth has a separate eligibility denominator. Default ordering is P1–P4, then Early before Pre, Mansfield improvement, absolute distance from resistance, relative volume and symbol. No composite score or weights.

Stock name and table headers are sticky, other columns can be hidden, and users can choose alternative numerical sorts. Stock drawers include weekly candles when available, three price/MA series, observed base shading, resistance/support, original breakout date, volume, Mansfield zero line, explanations, independent saved DVMG evidence, consolidated Screener links, the existing Saved Stocks action and a user-submitted ChatGPT research prompt. The app does not send a prompt or use a paid AI API.

## Limitations and historical readiness

- Sector numerators are existing official **price-return** indices against Nifty 50 **TRI**, explicitly labelled. Sector TRI histories are incomplete; no silent PR benchmark substitution is made.
- Provider-adjusted stock closes are not certified total-return series. Back-adjustment revisions can change later source vintages. Source hashes/signal snapshots preserve current observations but do not establish historical data availability.
- Bases and resistance use closing prices, not intraday highs. A closing-high measure cannot certify an intraday ATH. Candles are a separately dated visual source.
- Current saved industry membership is not a historical membership database. Historical replay is useful for causal technical verification only, not survivorship-free strategy certification. Historical constituents, delisted securities, contemporaneous adjustment vintages and complete first-knowledge fundamentals are still required for backtesting.
- Consolidated Screener cap coverage is narrower than the expanded price universe. Unknown cap does not mean the company is too small. Source dates are visible; thresholds can be disabled explicitly.
- The cycle reset, base range/test tolerances, early age/proximity, MA flat tolerance and optional filters all require future sensitivity and recall testing. No multibagger probability, performance or optimality claim is made.

## Files and verification

New engine/config: `scripts/top_down.py`, `config/top_down.json`.
New UI/helpers/types: `src/components/TopDownView.tsx`, `src/components/TopDownView.css`, `src/data/topDown.ts`, `src/types/topDown.ts`, `src/vite-env.d.ts`.
Generated bootstrap: `src/data/topDown.json`. Existing integration points: `src/App.tsx`, `src/types/terminal.ts`, `scripts/api_server.py`.
Tests: `tests/test_top_down.py`, `tests/topDown.test.ts`. Root progress/issues and the continuation checkpoint record acceptance evidence.

Run `python3 scripts/top_down.py` to rebuild the offline bootstrap. `--as-of YYYY-MM-DD` replays the available technical vintage with explicit current-membership limits. It is not a historical certification command.

Final verification on December 14, 2026: **633 Python tests, 55 JS/TS tests and production build passed**. Browser checks covered existing-theme layout, filters/reset, APOLLOTYRE adjusted candles, technical evidence, research prompt, save/unsave (original five saved memberships restored), and existing standalone stock screener results. Live API matches the generated snapshot fingerprint. The initial zero-sector conclusion was a coverage defect: 17 dashboard sector indices were omitted. Corrected monthly November30 / weekly December11 data yields **3 P4 sectors: Nifty Bank, Nifty Private Bank and Nifty PSU Bank**. The visible complete audit covers all34 indices. All68 sector/timeframe points match independent arithmetic and the dashboard generator when supplied the same TRI inputs. Original dashboard PR coordinates also reproduce exactly; Bank weekly is Weakening against PR and Leading against TRI. Across the saved universe, 696/1,374 identities have verified sector mappings and 470 have accepted consolidated Screener caps; unknown inputs remain explicit.

## December 14 verification correction

The original broad industry mapping was incorrectly used as the sector-index universe. That excluded banking subindices and made the earlier zero-sector claim too broad. Classification now reads the complete configured dashboard Sectoral universe. Historical snapshots retain their original bytes; the [verification report](../research/top-down/sector-verification-2026-12-14.md) supersedes the initial coverage conclusion.

The existing India dashboard remains on its existing selectable price-return benchmarks. Its formula is unchanged. The new all-sector table explicitly shows TRI coordinates/quadrants, existing Nifty 50 PR quadrants, membership provenance and same-input formula parity. No PR benchmark substitution is made in discovery.

Banking membership source snapshots: `data/top-down/memberships/NIFTY_BANK.json` (14), `NIFTY_PRIVATE_BANK.json` (10), `NIFTY_PSU_BANK.json` (12), source membership date December13 / local observation December14. No financial values were taken from this service. Market caps remain consolidated Screener only. These are current memberships, not a historical membership certification.

With the default ₹500–₹50,000 Cr range, there are three qualifying sectors and zero qualifying stocks. Disabling only the cap filter reveals one unique Early Stage 2 setup, BANKBARODA (Screener cap ₹1,55,529 Cr), belonging to Bank and PSU Bank. The UI explains this active filter exclusion and preserves the default bounds. Missing memberships are labelled unavailable, with stock counts withheld.

Correction verification: **635 Python tests / 56 JS/TS tests / production build passed**. Browser checks confirmed three P4 sectors, full34-row audit, cap-filter explanation, unique consolidated BANKBARODA, legitimate Bank/PSU drilldowns and filter reset.

## Updated default market-cap range — December 14, 2026

Latest user instruction supersedes the earlier ₹50,000 Cr default ceiling. Defaults and Reset filters now apply **₹500 Cr minimum and no maximum**, with market-cap filtering enabled. A blank maximum means unlimited; users may still enter an optional upper limit. Configuration stores `default_market_cap_max_cr: null`. The default result is now **3 P4 sectors / 1 unique BANKBARODA Early Stage2 stock**, without disabling the minimum. Unknown caps remain insufficient data. Browser/reset, filter boundaries, six TS helper checks,14 Python engine checks and production build verified.

## Simplified UI — December 14, 2026

At the user's request, the full34-index classification/comparison table, duplicate excluded-sector diagnostic lists and raw config dump are removed from the main screen. Priority overview, selected sector summary, filters and qualifying stock results remain. Missing-data details appear only when there are pending stocks. A small How it works action holds concise methodology/source limitations. The stock drawer shows readable independent DVMG values instead of raw JSON. Detailed verification evidence remains in the saved research report and script. Calculations and ₹500Cr-minimum/no-maximum defaults are unchanged.

## Approved reference layout — December 14, 2026

The latest layout supersedes the separate consolidated results table: compact priority selectors sit beside a concise sector summary, followed by one filter bar and expandable sector-wise stock tables only. The first sector with matches opens initially. Aggregate stock counts remain deduplicated across overlapping index memberships. No duplicated stock-table presentation, right-hand indicator legend or E/H badges.

Essential stock columns and relative volume are initially visible; extra columns are optional and all indicators remain in the stock drawer. Confirmed dates, sector heading/duration and source coverage details remain available through relevant tooltips. Existing theme colors/surfaces are preserved. Desktop and narrow layouts, group interactions, six TS helper checks,14 Python engine checks and production build verified. Current defaults remain ₹500Cr minimum/no maximum.
