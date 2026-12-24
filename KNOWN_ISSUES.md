# Empty NSE categories checked; no verified additions — December 15, 2026

User requested correct NSE constituents for Public Services and nine empty basic industries. No supported eligible constituent was found to admit. Verified all3302 archived evidence hashes and3273 saved mappings; liveNSEIRCTC→TourTravelRelatedServices,GICRE→GeneralInsurance confirm no name-based reassignment. Freshmainboard2651 contains2newDec15identities(MEHTAHITEC/MILEGEARS),officialclassificationsnotyetverified,notadmitted. SME587/staticInvIT5/REIT3 savedDec14mastersallcovered;freshdownloads timeout,so currentfulluniverseverification remainslimited. NoIndiaRRGconfig/classification/priceorTopDownmodulechange. Evidence research/india-rrg/empty-categories-2026-12-15/audit.json; explanation docs/reviews/NSE_EMPTY_CATEGORIES_2026-12-15.md. Targeted30Python/77frontend/build andofficialbrowserchecks passed. Nextifcontinuing:whenofficialdownloadsavailable,fetchfreshSME/InvIT/REIT andverifyofficialclassificationofnewmainboardidentities;do not invent categorymembersorimportBSE-only/debtissuersintoNSEequityscope. No collection remains running.

# India RRG / Top-Down review status — December 15, 2026

Confirmed UI/data-flow defects from this review are fixed and tested (726 Python / 77 frontend / build / browser). Remaining 308 unpriced stocks and short/singleton/coverage-limited groups are provider/history availability limits, explicitly labelled. Full catalog22/59/197 remains intact; monthly18/43/94 and 377 matching shared signals. Three provider-reported Screener mappings retain their provenance and are not labelled exchange-verified. See docs/reviews/INDIA_RRG_TOP_DOWN_2026-12-15.md.

# Incremental refresh behavior and provider limits — December15,2026

Incremental caches are active and validated (724Python/67frontend/build/browser). Current saved prices skipdownloads, and repeatedstock/macrochecksuse0providerrequests with7unchangedCSVfiles. Somepublicreport/company-pageprovidersreturncomplete snapshots;cachedresponses/conditionalvalidationorsame-daychecksareusedratherthanclaimingunsupportedremote deltas. A newseriesrequiresoneinitialhistoryfetch;detectedadjustmentchangesrequirethatseriesonlytobeverified. No savedhistoryisdiscardedonmissingresponses.

The expanded IndiaRRGoverlay is now included in daily stockrefresh. Latestattemptrequested1606behind symbols,reused1362current;1596/2968cachedprovideridentitiesstilllackalatestDec14quoteand7revisedhistoriesremainunverified. Oldobservationsretained,notlabelledcurrent. Thiswidercoverageauditexposesmoregaps than theprevious1374-onlystockreport;itdoesnotmean1596historiesweredeleted.308NSEstocksremainwithoutanyobservedprices. Two macroreleasesremainstale(IndiaPrivateCreditApr2026,OECDIndiaCPIMar2025). DataavailabilitylimitsdonotblockusingthelastverifiedRRGsnapshot. Fullsourcebehavior:docs/INCREMENTAL_REFRESH.md.

# Remaining observed-price availability — December15,2026

The pending314pricegapwasretriedonce:6stocksnowhave1–3dailyobservations,308stillhavenoproviderhistory. Current2965priced/3273mapped. NewquotesdonotcreatesufficientRRGhistoryorstocksetups. Providerunavailableisnotarunningjob;all6rawadjustedhistoriesretainedunderdata/india-rrg/prices. Actualmissinglistinresearch/india-rrg/pending-price-retry-2026-12-15/result.json. Updatingstatusnowpolls3secwhileworkrunsandclearsaftercompletion;liveAPI/frontendmatched377signals18/43/94monthly. Oldscreenshot2/11/37/272issuperseded.

# Partial latest-session coverage no longer hides historical charts — December15,2026

FixedmidnightcutoffthatdiscardedNSEbasketswhenDec14partial1358quoteswereincluded. Retainedobservedcontiguoushistoryis datedDec11withvisiblecoveragewarning;confirmedmonthly18/43/94andweekly21/54/147restored,fullcatalog22/59/197unchanged. Endpointalignmentpreventsusinglaterbenchmarkcloseswithtruncatedbaskets;oldercompletedperiodscannotreceivecurrentpriorities. Actualmissinghistoryremainsunavailable:Media/Services/Utilities33months,Diversified4,below39minimum. FullcategoryreasonCSVresearch/india-rrg/missing-categories-2026-12-15/all-categories.csv. Tail6isdisplaypreference,not6-monthcalculation. No newquotesfabricatedorproviderrefreshstarted.

# Current refresh and India RRG source limits — December 14, 2026

The previous monthly-readiness figures2/11/37 are superseded by the corrected NSE equity-session calendar: **18/43/94 monthly-ready**,21/54/147 weekly-ready. Full22/59/197 taxonomy and3273/3273 mappings remain present.314 stocks still have no observed prices; empty/single-member/short-history/return-coverage-limited groups cannot receive invented RRG coordinates or priorities. Mapping provenance remains NSE3259/BSE11/Screener3; the3provider-reported assignments are labelled.

Two independent background refresh controls now expose progress and last successful updates; Refresh Everything is in the menu, market first. The live market job completed7/7 including the shared Top-Down publication gate; a successful refresh attempt does not imply every source observation is current. Stock cards no longer start provider collection automatically. Latest live run retains12 older/missing stock quotes,7 unverified revised price histories, partial consolidated market-cap coverage and stale macro releases explicitly. Source job finished partial:47 consolidated Screener requests unavailable (mixed/standalone or missing acceptable source basis),427 saved fundamentals remain available. Trendlyne collector is waiting for sign-in in its existing browser; the tool does not bypass access controls. Failed attempts do not advance successful source timestamps. These are data/access limits rather than silently substituted fundamentals.

# Current India RRG / Top-Down coverage — December14,2026

All14remaining classification gaps resolved. **3273/3273 mapped,0pending**; sourcesNSE3259,BSE11,Screener3. The3SMEassignments are explicitprovider-reported classificationcodes, notexchange-verified. ResolutionCSV: `research/india-rrg/resolved-classifications-2026-12-14.csv`. Prior14pending notes below are superseded.

Fullcatalog22/59/197; represented22/58/188. **314stocks lack observedpricehistory**. Weeklyready21/54/147,monthly2/11/37. Ninebasiccategories andoneindustry havenomappedcurrentmembers; singleton/warmup/returncoveragealso withholdbaskets. Fullcatalogisvisible; donotfabricatepointstopopulateit. RuntimepublicationgateandDataCoverageexposeexactsharedmembership/signals, readinessandsourceprovenance.

Userclarifiedpersonal/internaluse; earliercommercialMCPblockis superseded. OfficialMCPworksandread-onlypacedclientisavailable. ItsrawunadjustedhistoryremainsseparatefromadjustedRRGandNifty50TRI. Existingcompanyfundamentalpoliciesunchanged.

# Current NSE constituent gaps — December 14, 2026

Full official NSE catalog22/59/197 is present in India RRG and Top-Down. Verified membership3259/3273;14remainpending after rechecking all35original gaps. Nine primary quote pages still display legacy labels outside the current taxonomy and five expose no current basicindustry. Exact unresolved names/reasons are in `data/india-rrg/classification/nse-universe-2026-12-14.json` pending. Complete membership equality is not certified. BothOSEINTRUST andINTERISE(formerINDINFR)areincluded/classified buthave noobservedprices. Represented22/58/188;weeklyready21/54/148,monthlyready2/11/37; fewer charts/priorities do not mean missingcatalogentries.

Official free NSE MCP data excludes commercialuse and hasunadjustedhistory; noMCPintegration wasinstalled. Open-sourceclientcode licenses do not establish data rights. See `research/india-rrg/free-nse-mcp-review-2026-12-14.md`.

# Monthly RRG defaults and fresh official NSE comparison — December 14, 2026

India and World RRG now default to Monthly on startup and when reopening either module; manual Weekly remains available. Fixed a related navigation race: an aborted first NSE load previously marked the requested hierarchy as already loaded, so returning to India could leave the old published-index selection visible. Track a confirmed successful hierarchy separately and retry an uncompleted selection on return. Browser verified IndiaMonthly, WorldMonthly, manually changing WorldWeekly then reentering India/World resets toMonthly, rapid navigation eventually loads the real NSE classifications rather than the old index presets. No consoleerrors.

Rechecked current official NSE industry-classification page and downloaded its linked structure PDF, main-board, SME, InvIT and REIT CSVs once. Fresh official structure PDF SHA256 exactly matches the imported July2023document. Every sector/industry/basic code set matches the fresh PDF: **22 /59 /197**. Main-board2661 and SME587 symbols/ISINs match the app exactly with no missing/extra identities or symbol conflicts. Taxonomy is a classification system, not a published index/constituent portfolio for every category.

Current saved3271 identities:3236verified assignments,35unclassified. Representedgroups **22/58/188**. Weekly-ready baskets **21/54/148**; Monthly-ready **2/11/37**. Basic12single-membergroups cannot form the diversified baskets; return coverage/gaps and39confirmedperiodfullwarmup also withhold groups. Initial chart selection prefersLeading/Improving and plots at most20; a lower plotted count is not the full official catalog count. Public Services has no verified mapped stock;9basic categories have none (names in audit). Do not claim these categories have no NSE stocks—only no admitted members in this snapshot.

Fresh static trust-list reconciliation found **OSEINTRUST and INDINFR** ISINs absent from the app. Staticdownloads include5InvITs/3REITs, while archived officialmarketexport supports17InvITs/6REITsinapp; app has14otherInvITs/3otherREITs not listed in those static downloads. Trust sources differ, so full constituent equality is **not certified**. These2were reported, not silently imported/classified during this requested comparison. Previously admitted trust evidence remains preserved.

Stock selector now exposes all22/59/197catalog entries; zero-verified-member categories are labelled and disabled rather than hidden. Added collapsed Coverage explanation under NSE controls, retaining clean layout and honest unpriced/unclassified data. No market/fundamental collection, basketmath/threshold, TopDown or DVMG changes.

Verified670Pythonchecks,65frontendchecks,productionbuild and browser defaults/fullcatalog counts. Reproducible evidence: `scripts/audit_nse_official_coverage.py`, `research/india-rrg/nse-official-check-2026-12-14/comparison.json` (every group/member list/reason), `group-coverage.csv`, and fresh rawdownload manifest. Current official source https://www.niftyindices.com/resources/industry-classification and https://www.nseindia.in/static/market-data/securities-available-for-trading .

# Post-refresh Top-Down verification and status correction — December 14, 2026

Verified Top-Down against current saved inputs after the live market refresh. Served fingerprint `b591915d073645e4e431ec10d3bda38dea5c1a6b7dc75452475c9145a932a302` equals the complete current input manifest; generated16:51:26IST, confirmed weekly data throughDecember11. All273confirmed coordinate/date/quadrant checks and complete group memberships match India RRG. Current priorities:Sector0,Industry0,Basic2P4groups(Exchange and Data Platform;Public Sector Bank),one qualifyingBANKBARODA EarlyStage2 stock. Zero sector/industry matches are valid under current history/quadrant rules.

Found/fixed persistent-looking Updating calculations status: the service previously started a cached check every poll regardless of input changes. It now compares input file signatures plus the India date and only starts a worker for changed/unverified inputs; records a stable signature after successful calculation and rechecks if inputs change during the build. Background single-worker scheduling, retry spacing, explicit errors and retained real snapshot behavior preserved. Browser now settles to Updated16:51:26; no calculation/error alert. No analytical math or provider acquisition changed.

Browser verified all3mode switches/4cards;P4toggle to0 andrestore1;stagePre0/Early1;search0;optionalcap200000excludes/resetrestoresoff,min500,nomax;one expandable stockgroup/one row;BANKBARODA drawer with3evidencecharts andadjustedcandles. No browser consoleerrors/alerts. Verified670Pythonchecks,65frontendchecks,productionbuild. Evidence:research/app-audit/top-down-post-refresh-2026-12-14.json; parityreportresearch/top-down/nse-shared-parity-2026-12-14.json. No extra RefreshAll/provider collector started. Existing Yahoo/Screener source gaps remain explicit.

# Live Refresh All and post-refresh Overview verified — December 14, 2026

User explicitly requested a real Refresh All and post-refresh browser verification, with paced sources last. Clicked the compiled8802 Refresh All once and monitored the same run through completion; no extra refresh initiated for verification. All six market step processes completed in **395seconds**, with **10source/data warnings**. Live chronology retained phase=market/pacedSources=waiting and the previous completed Screener worker throughout market processing; phase switched to paced only after completed6/6.

Screener worker59995 then ran47targets, 2026-12-14T16:48:46.867469+05:30 to 2026-12-14T16:53:23.362149+05:30. Observed47request starts, minimum separation **6.000249seconds**, maximum **10requests per rolling minute**. Worker completed47/47attempts, all47without a usable new consolidated update; observed reasons are predominantly recent quarters marked standalone/mixed basis, plus unavailable reported quarter. Consolidated-only policy preserved, no fallback/invented values. Yahoo also returned rate-limit errors during stock refresh; older cached quotes/source dates and missing coverage remain explicit. Completing a refresh step does not mean every underlying stock/source updated successfully. No immediate retry or rate-limit bypass performed.

After returned payloads applied, Market Overview browser check passed: headline/date2026-12-14,14SVGcharts,no error alerts or consoleerrors;1Yrange,2020-03-31historicaldate,Weekly(Tactical),Latest reset and Resources dialog open/close all work. Final browser left on working Market Overview in tab25. Dataset integrity audit passed for all seven saved payloads (finite values, unique identities/series dates, Screener-only caps). No code changes or additional automated test run required in this action-only verification.

Evidence: `research/app-audit/live-refresh-2026-12-14.json`, `live-paced-source-2026-12-14.json`, `live-refresh-result-2026-12-14.json`. Both local APIs now report running=false and no refresh_step/Screener collection process remains. Source warnings remain genuine limitations, not silently suppressed.

# Market Overview recovery and ordered Refresh All — December 14, 2026

Reproduced the reported overview error at original Vite5188: dynamic MarketOverview module import failed; compiled8802 rendered successfully. Isolated live dependency optimization in `.runtime/vite-cache`, pre-optimized React/lucide runtime dependencies, and gave proxy integration tests their own temporary Vite cache instead of sharing the interactive server cache. After full frontend tests, a fresh reload opens overview at both5188and8802 with14SVGs/no alerts. Verified1Yrange,2020-03-31historical date,Weekly(Tactical),LatestresetandResourcesopen/close; no new compiled-page consoleerrors. Added an explicit unavailable-history state instead of dereferencing empty risk timelines.

Refresh All explicitly runs **market phase → paced phase**. Six market feed/calculation steps finish/attempt first; stock download still precedes breadth. Then Screener starts/resumes in background with existing10requests/minute,6secondspacing,cooldowns andsingleworker unchanged. Visible-stock Screener requests arriving during the market phase persist in the pending queue instead of starting another worker. Pending targets participate in later start eligibility, including when all standard Stage2 targets are already fresh. Progress/status/response exposes phase/order, and UI describes market-first/paced-next. Market providers may still throttle; no provider is treated as permission for unlimited requests. Existing standalone DVM collection remains separate; no industry import re-enabled.

Verified **668 Python tests,65frontend tests,production build**, ordered continuation after market feed failure, blocked-provider cooldown preservation, and queued visible-stock requests without early provider start. Both live APIs expose refreshOrder[market,paced]. Existing user-triggered market refresh completed6/6(342seconds,10datawarnings) before restarting services; its separately running paced Screener worker was preserved. No duplicate full refresh was launched just to test. Evidence:research/app-audit/overview-refresh-fix-2026-12-14.json. No fabricated analytics, source-policy or DVMG changes.

# Whole-app audit and subscription-quality hardening — December 14, 2026

User asked to test all data/functionality/UI/UX, remove redundant information and target a ₹1,000–₹2,000/month experience. Completed an app-wide audit and concrete hardening increment; **not certified for a paid multi-customer launch**. See `docs/PRODUCTION_READINESS.md` and `research/app-audit/verification-2026-12-14.json`.

Verified **665 Python checks, 65 frontend checks, production typecheck/build, 13 live production API responses**, zero published npm audit vulnerabilities, dataset finite values/identity and date uniqueness, and 273 actual India/Top-Down confirmed point/date/quadrant comparisons. Browser exercised all nine modules at desktop and 390px phone width with no page overflow or final-path console errors; tested search, stage/priority filters, pagination, native freshness dialog focus/Escape, reload/deep links, currency mode, factor evidence drawer and filtered research CSV. Saved BANKBARODA, verified persistence across reload, removed it, and restored original five saved members; exported five unique saved rows/35 columns and one filtered DVMG row.

Fixed blank-app failure recovery at startup/module boundaries; URL/history workspace navigation; mobile workspace selector; stale async India group responses overriding newer choices or leaking notices onto other modules; confirmed observation freshness rather than payload generation dates. Top-Down returns the last observed snapshot while one background worker calculates, labels it and preserves old values on failure. Measured production response 0.099s vs baseline >90s wait. No synchronous replay per UI request.

Removed default singlefile delivery: separate hashed code/data assets, compressed local production API/assets, private API ETags, bounded JSON bodies, restricted local origins/hosts, private-path denial, security response headers. Added same-origin compiled local delivery via `npm run build && npm run serve` (loopback8802). HTML0.79KB, main React runtime217.77KB and App111.02KB; historical JSON remains a sizeable43MB raw and explicitly documented. No misleading claim that total data transfer shrank to code-only sizes.

Cleaned empty Top-Down stock groups while retaining priority summary counts; collapsed source/collector controls and optional published-index rotation, removed stale command-search terminology, added missing Top-Down search entry, simplified classification notices. Preserved essential unavailable/provisional/source labels and existing theme. Market caps in current stock screens and Saved Stocks now use verified consolidated Screener only:460/1362 current stock records have verified caps; others unavailable. Technical fields unchanged; original Yahoo cap cache hash preserved (`c31bffeefe682f11899367e3ef60923d12c62180f0e4bd303c4bfa82857d8cc8`). DVMG historical evidence/methodology untouched. No new provider collection initiated by this audit. Existing user-started Refresh All finished6/6; its paced Screener background worker remains independently active.

Remaining commercial blockers: no authentication/tenant isolation (local saved stocks and provider operations remain shared), billing/entitlements, commercial provider permissions, managed public hosting/TLS/backup/monitoring/capacity testing. **12 live data-gap rows** remain explicit, including stale macro data, unsupported/revised stock histories, partial Screener coverage and missing verified caps. Official NSE35 unclassified identities and unavailable price/volume histories are retained; no invented fixes or backtests. Python suite retains382 existing Pandas deprecation warnings; no failing tests. No public deployment, payment product, paid infrastructure or source licensing agreement created.

# Shared NSE hierarchy and priorities in Top-Down — December 14, 2026

Top-Down now offers **NSE Sectors / NSE Industries / NSE Basic Industries** with the same P1–P4 cards, priority filters, summary, breadth, stock counts and expandable stock tables at all three levels. Existing theme/layout retained; no duplicate stock table. Market-cap filter remains off by default, optional minimum ₹500 Cr/no maximum. Only Pre-Stage 2 / Early Stage 2 setups pass stock screening.

Uses India RRG’s canonical input loader/config, 3,271 identities, 3,236 verified memberships (35 pending), separate observed adjusted-price overlay, official-session alignment, equal-weight basket policy and Nifty 50 TRI. Stable group IDs and full member sets match across modules. Represented groups: 22 sectors / 58 industries / 188 basic industries; the complete official taxonomy remains 22 / 59 / 197, with no invented members for empty categories. Stock indicators include newly priced stocks; unavailable volume and consolidated Screener market caps remain explicitly missing. No provider collection, fundamental snapshot changes or DVMG evidence changes.

All levels independently require both confirmed monthly/weekly quadrants: P1 Improving/Improving; P2 Improving/Leading; P3 Leading/Improving; P4 Leading/Leading. Empty priority selection means no priorities, consistently at every level. Singleton/history-short baskets retain explicit reasons and no fabricated priority. Currently 0 sector / 0 industry / 2 basic-industry P4 groups (Exchange and Data Platform; Public Sector Bank), one qualifying BANKBARODA Early Stage 2 setup. Twenty sectors and 47 industries lack full monthly windows; remaining confirmed groups fail the weekly priority combination. Expanded-universe baskets legitimately differ from the previous published Nifty sectoral indices.

Verification: **658 Python tests, 61 JS/TS tests, production build**, all member sets reconciled and **273 confirmed coordinate/quadrant/date parity checks**. Browser verified three switches, four cards at every level, P4 toggling to zero and restoring the one setup, expandable BANKBARODA table, and unchanged optional cap defaults. Audit: `research/top-down/nse-shared-parity-2026-12-14.json`. Snapshot fingerprint `ddb9010e4ce5f1ece6e870ec14b5e36661a60d12d60010186bc198f63c63f502`.

## Expanded NSE universe imported in India RRG only — December 14, 2026

Imported the broader published NSE universe: **3,271 unique identities / ISINs**, comprising **2,661 main-board equities, 587 SME equities, six REITs and 17 InvITs**. Official current main/SME CSVs and the NSE All REIT/InvIT market export are archived under `data/india-rrg/sources/2026-12-14/`. Retrieved 1,879 additional main/SME classification responses plus the trust responses, reusing exact current-symbol/ISIN matches from previous evidence. No market-cap restriction or fundamental-provider request.

**3,236 securities admitted** to verified official Sector / Industry / Basic Industry assignments. **35 remain explicitly unclassified**: NSE returns no company/classification data or a hierarchy inconsistent with the published taxonomy; KOVAI remains among these. BAGMANE/BIRET/EMBASSY are resolved using their official RR series. Verified the dealer Basic Industry cell across PDF pages 15–16 and repaired that extraction before exact admission, resolving JKIPL/KALYANI without fuzzy mapping. Malformed quote spellings do not replace the complete official PDF label.

Represented memberships now span **22 sectors, 58 industries and 188 basic industries** (full official 22/59/197 catalog retained). Every admitted stock belongs to exactly one group at each level; aggregate member counts reconcile to 3,236. India RRG stock drilldown now provides a searchable, expandable full constituent directory, including stocks with unavailable prices and their three classification labels. A Classification pending entry exposes all 35 unresolved identities and reasons. Browser verified all six REIT members (two have unavailable histories), newly imported 20MICRONS → Metals & Mining / Minerals & Mining / Industrial Minerals (11 members), and pending KOVAI without inferred labels.

Added **1,599 actual adjusted-close histories** in a separate India RRG price overlay; original shared stock caches remain unchanged. **2,932 mapped stocks** have observed price history. Raw unsupported/stale observations remain explicit. Vendor-only dates without an observed official NSE session are excluded from basket calculations; raw files are retained. This fixes a vendor holiday-only quote that restarted all group warmups, while missing member returns on genuine NSE sessions remain missing. No backtesting or reconstructed prices. Price provenance is saved in `data/india-rrg/price-import-manifest-2026-12-14.json`.

Weekly-ready baskets are **21 sectors / 54 industries / 148 basic industries**; singleton exclusions and coverage/warmup gaps remain explicit (one sector, four industries and 28 additional multi-stock basic industries await usable history; 12 basic industries are singletons). All use Nifty 50 TRI and full confirmed 10/30/9 windows. Current membership expansion legitimately changes India RRG basket values; the earlier same-membership parity audit is superseded by the expanded-universe audit.

Verified **657 Python checks, 61 JS/TS checks, production build**, **273 independent confirmed coordinate/date reconstructions**, full identity uniqueness and membership reconciliation. Browser verified coverage, full member directory, missing prices, unclassified search, TRI and clean reload with no new errors. **Top-Down unchanged**, fingerprint `3b5a9748041fe4ff0c69e2f9e67c3e2762f60d37f41964e239194883f032830e`; no other module, fundamental snapshot, DVMG evidence or shared price cache was changed by the import.

Active configuration: `config/india_rrg.json` points to `data/india-rrg/classification/nse-universe-2026-12-14.json` plus `data/india-rrg/adjusted-daily.csv.gz`. Universe builder and collector are India-only; no Top-Down dependency. Evidence: `research/india-rrg/nse-universe-audit-2026-12-14.json`. API8801 PID50672/session33665, frontend5188 PID24877/session7274. Collection workers are stopped, no acquisition or verification command pending. Classification and extra-stock price imports are dated snapshots; no recurring acquisition is scheduled.

## India RRG classification replacement only — December 14, 2026

User clarified that the old India RRG sector/industry/sub-industry grouping must be replaced by the current official NSE **Sector → Industry → Basic Industry** hierarchy, in **India RRG only**. Implemented a separate `config/india_rrg.json` and immutable India source `data/india-rrg/classification/nse-current-2026-12-14.json`; India no longer reads the Top-Down configuration. The NSE builder now updates the India artifact and catalog only. Current observed exchange spellings replace PDF line-wrap artifacts after verified code/hierarchy admission; original taxonomy/evidence remains intact.

India RRG opens with 22 NSE Sector baskets and offers three replacement controls: NSE Sectors, NSE Industries, NSE Basic Industries. Old classification dropdown entries and mixed sector/broad-industry shortcuts are removed from the India classification selector; represented stock groups use official stable codes. Selecting a level replaces prior classification instruments. Refresh All reloads the selected classification level from current cached inputs. Constituent drilldowns and every new basket use Nifty 50 TRI. General published-index families remain separate price-series features.

Full catalog: 22 sectors / 59 industries / 197 basic industries. Current saved-universe coverage: 1,370 / 1,374 mapped identities; 22 / 55 / 141 weekly-ready baskets. Industry singleton/history exclusions 2/1; Basic Industry exclusions 26/2. Empty groups and insufficient full monthly windows are not fabricated. Source observations dated December 14; published official structure remains July 2023, rechecked against the current official NSE classification page. Four unresolved records remain documented (BAGMANE/BIRET/EMBASSY/KOVAI).

Verified 653 Python checks, 61 JS/TS checks, production build, 204 direct confirmed-coordinate/date comparisons, and live API coverage. Browser verified automatic Sector startup, all three levels, clean Telecommunication label, TRI selection, Sector Information Technology drilldown (71 priced stocks), and only official taxonomy optgroups. Fresh reload produces no new browser errors. **Top-Down unchanged**: fingerprint `3b5a9748041fe4ff0c69e2f9e67c3e2762f60d37f41964e239194883f032830e`; no Top-Down source/config/bootstrap or fundamental changes in this increment.

Evidence: `research/india-rrg/classification-replacement-2026-12-14.json`. API8801 PID41303/session27595; frontend5188 PID24877/session7274. No provider collection or unfinished implementation work.

## Current official NSE classification limits — December 14, 2026

Supersedes earlier active Trendlyne coverage notes: the production mapping is now official NSE, **1,370 / 1,374 saved identities**. Four records are withheld: BAGMANE, BIRET, EMBASSY have no usable EQ response and are absent from the downloaded equity security master; KOVAI returns a hierarchy that does not match the published July 2023 taxonomy. No fuzzy/vendor fallback. All 34 current stage setups are mapped.

The full official 59-industry / 197-basic-industry catalog is retained, but our saved universe represents fewer groups and some lack multi-stock/full-window price history. India RRG currently plots 55 Industry / 141 Basic Industry baskets; monthly histories can remain unavailable even with a weekly series. Baskets use saved adjusted closes and observed returns, not full NSE market constituents or official industry index prices. Classification observations are dated December 14 and are locally cached; the public quote endpoint may change, and daily classification acquisition is not scheduled. Some constituent drilldowns have fewer priced stocks than the classification count. The clean Top-Down stage tables contain all current qualifying stocks.

The cancelled expanded Trendlyne source is archived and inactive. Fundamentals remain verified consolidated Screener.in only; no vendor financial values were imported with these classifications.

## Expanded Trendlyne import cancelled — December14,2026

User explicitly stopped import. Full5561constituent source/downloads are archived but inactive; restoredconfigtoverifiedtop-down-3/sourcev2. LiveAPI fingerprint be0bdf6d3a77 matchesprior1374stocks/492mapped/22qualifying/15industries. Noengine/UIeditsforcancelledincrement, noTrendlyneacquisition/rebuildpending. API8801PID36487restored/frontend5188retained. NewNSEclassificationquestion is read-only; noNSEmigrationperformed.

## Completed remaining14setupindustrymappings — December14,2026

Verified all14 requested setup identities from the supported currentNifty500export(501rows): exactNSEsymbols and all14locallyrecordedISINsmatch; classifications admitted only fromexisting127industrycatalog. Saved immutable sourcev2 `data/top-down/classification/current-industries-2026-12-14-setups.json`, previous478mappings retained; new14only,492mapped/882otheridentitiesstillunmapped. Rawexportarchived under classification/sources withSHA256; onlyidentity/classificationfields consumed, no vendorfinancialvalues admitted. Configpoints tosourcev2; sourcehashsnapshot regenerated. Engine/UIcode unchanged.

DefaultSub-industry result: **22unique qualifyingstocks across15industries:13Pre-Stage2,9EarlyStage2. Zeroqualifyingsetupsawaitmapping.** Other882unmappedstocks mustnotbeclaimedmapped; theydonotpasscurrentstockfilters. HDFCLIFE→LifeInsurance;HINDPETRO→Refineries/Petro-Products;INFY/LTM/MPHASIS/TCS→ITConsulting&Software;IOC→OilMarketing&Distribution;KFINTECH→OtherFinancialServices;MRF→AutoTyres&RubberProducts;NUVOCO/SHREECEM→Cement&CementProducts;SAGILITY→HealthcareServices;SRF→SpecialtyChemicals;TATACONSUM→Tea&Coffee. Single-stockbasketexclusionretained:all14belongtogroupswith2+savedmembers.

Verified24targetedPythonchecks/9frontendhelperchecks/productionbuild; all1374stocktechnical/fundamentalvaluesandsectorresultsidenticaltoprevioussnapshotexceptclassificationfields.120availableindustry/timeframecoordinates/datesmatchsame-inputdashboardgenerator. LiveAPI/bootstrapfingerprintmatch. Browserexpandedall15groups:exact22uniquerowsincludingall14additions,16tablesincludingonesummary(no duplicate stocktable),Earlyfilter9/reset22,min500/maxblank,unmappedsetupnoticegone,noconsoleerrors. Returnedcompacttables/firstopen; existingthemeandsaved5stockmemberships unchanged. Nohistorypurchase/backtest/providerfundamentalfallback.

Evidence [setupmappingaudit](research/top-down/setup-industry-mappings-2026-12-14.json). API8801PID33381/frontend5188PID24877running; runtimeupdated. Nojobsorrequireduserinputpending.

## Current stocks grouped by industry — December 14, 2026

Implemented the user's narrowed current-data scope: Top-Down Sub-industry mode now groups existing qualifying Pre-Stage2 / EarlyStage2 stocks by the verified127industry catalog, using supported export identities and existing adjusted price caches. No backtesting or paid history acquisition. ₹500Cr minimum/no maximum retained. Sector mode remains3P4sectors/1uniqueBANKBARODA; industry mode defaults Allindustries(stage-qualifiedonly), with P1–P4available as optional explicit rotation filters. Empty result groups hidden, one expandable table per industry; no duplicate stock table. Unknown marketcap inputs remain pending. Coverage sentence and collapsed unmappedsetup list avoid silent omissions.

Source admission:478/1374exact NSE-symbol matches, no known ISIN mismatches; duplicates identical and collapsed, conflicts rejected, source knowledge date enforced.896unmapped identities are not assigned old/fuzzy labels.127catalog names,110represented bycurrentstocks,86multi-stockbaskets,24single-stockgroups excluded,17emptygroups;30baskets have both fullmonthly+weeklyhistory. Current-stock equalweight baskets are not full provider industry indices. Observed returns only,2+memberreturns/80%coverage, gaprestart/freshwarmup, strictfull10/30/9history vsNifty50TRI. Insufficient history remains unavailable; stock-stage setups can still be displayed unless a rotation priority is explicitly selected.

Observed default industry results:8unique setups across7industries(5Pre,3Early);14additional stock-filterpassing setups awaitverifiedindustrymapping;8mapped candidates remainpending requireddata. Eight mapped results:APOLLOTYRE,BALKRISIND,BANKBARODA,CHOICEIN,COROMANDEL,BAJAJFINSV,CIPLA,BPCL. NoindustrycurrentlymeetsP1–P4; selectingP4correctly yieldszero and Allindustries restores8. No threshold/fundamental-source relaxation.

Verification:648Python tests,59JS/TS tests, production typecheck/build, live API/bootstrap fingerprint match,116availableindustry/timeframe coordinate+date comparisons againstsame-inputexistingdashboardgenerator. Browser existingdarktheme:7groups/8setups, expandBanks showsBANKBARODA, EarlyStage2=3, reset8/min500/maxblank, P4zero/Allrestore, Sectorback3P4/1unique, no consoleerrors. Pending-data reporting includes groups with zero passes. API8801PID31929/frontend5188PID24877 running; runtime stateupdated. Live tab left in Sub-industry mode.

Source: `data/top-down/classification/current-industries-2026-12-14.json`; admission `scripts/industry_classification.py`; reproducible arithmetic check `scripts/audit_current_industries.py`, evidence `research/top-down/current-industry-formula-check.json`. Earlier full-universe/history feasibility blockers do not block this now-authorized partial current-stock display. Fundamentals/caps remain verified Screener consolidated only. DVMG evidence, existingSavedStocks5memberships and othermoduleclassification sources preserved.

## Trendlyne access rechecked after verification — December 14, 2026

OTP resolved; authenticated constituent exports work. Exported127unique directory names and11WasteManagementidentities. Broad export explicitly curtailed2000rows:478/1374saved symbols matched,896unmatched. Complete latest snapshot redirects toStratQupgrade; historical snapshot requiresStratQ/ProPlus and startsafter2024-10-30(too short for39completedmonthlywarmup). No127migration activated, no paid action; clean layout/current groups retained. Research-only identity/classification artifact and source hashes: [feasibility report](research/top-down/TRENDLYNE_FEASIBILITY.md), [access audit](research/top-down/trendlyne-access-2026-12-14.json). Prior OTP-blocker notes superseded. No production code change; structural source count/identity/overlap assertions passed.

## Trendlyne industry replacement — December 14, 2026

Conditional migration pending access verification:127dashboard rows verified; example constituent table11vs summary10needs reconciliation. Connector code1009and website WhatsApp/OTP verification block supported export. Daily industry price-history access unverified. Current groups retained; see [feasibility report](research/top-down/TRENDLYNE_FEASIBILITY.md). No app/data change for this check.

# December 14, 2026 — Sub-industry inspection findings

- Fixed: candlestick-route local imports shadowed global query parsers inside do_GET, breaking existing sub-industry and other GET routes. Parser regression coverage added; live All94 view verified after waiting for RefreshAll completion.
- Open: existing equal-weight sub-industry baskets zero-fill all-missing average returns, giving23groups flat synthetic history before their first observed member quote. Start at genuine observed coverage and preserve unavailable gaps before using for confirmed Top-Down P1–P4 signals.
-27 of94 saved sub-industries contain one stock. They should be marked company-specific, not diversified industry breadth. The current groups cover the saved501universe, not all1374expanded stock classifications.
- Existing sub-industry chart uses Nifty50PR, not the opportunity screener's TRI benchmark. Derived baskets and official sector indices have different membership/weighting and cannot exchange quadrants. Details research/top-down/SUB_INDUSTRY_INSPECTION.md.

# December 14, 2026 — Single sector-wise results layout

The duplicate consolidated stock table is removed at the user's request. Qualifying results now appear only under expandable sector headers; the header's aggregate count still deduplicates shared index memberships. Extra indicators remain in column controls and the stock drawer. The large diagnostic sector audit remains outside the main UI. No calculation or market-cap-default change.

# December 14, 2026 — Diagnostic UI intentionally removed

The34-sector comparison table, excluded-sector audit lists and raw config JSON are intentionally removed from the main Top-Down view at the user's request. The full audit remains in research/top-down/sector-verification-2026-12-14.md/.json. Source/limitation notes remain available via How it works, tooltips and stock detail. No calculations, sector coverage or source-policy change.

# December 14, 2026 — Previous cap exclusion superseded

The Top-Down default maximum is now unlimited at the user's request; the ₹500 Cr minimum remains enabled. Earlier notes about BANKBARODA being excluded by the default ₹50,000 Cr ceiling describe the prior defaults. Current default results include one unique BANKBARODA Early Stage2 setup across Bank/PSU memberships. Unknown consolidated Screener caps remain pending under the minimum filter. No new data-provider gap or blocker introduced.

# December 14, 2026 — Top-Down zero-sector defect corrected

The earlier claim of zero qualifying sectors below is superseded. It resulted from using17 broad industry mappings instead of the34 configured Sectoral indices. All34 are now classified; Nifty Bank / Private Bank / PSU Bank are P4. Existing India RRG uses Nifty50PR while this screener uses TRI; Bank weekly crosses the100 momentum boundary between those benchmarks. This is disclosed in the full comparison table.

Zero stock results with default ₹500–50,000 Cr bounds are still correct: the one qualifying technical setup BANKBARODA has consolidated Screener cap₹155529 Cr. Disable or widen the cap filter explicitly to include it. Broader industry universes are labelled as such;14 remaining subindex memberships are unavailable, not guessed. Verified current bank memberships use NSE Indices lineage via DalalOS; point-in-time historical membership is still not certified. Full evidence: research/top-down/sector-verification-2026-12-14.md.

# December 14, 2026 — Top-Down Screener data boundaries

- Current confirmed monthly/weekly combinations yield zero P1–P4 sectors against Nifty 50 TRI. This is an observed empty result, not a loading failure. Excluded combinations and technical setups are inspectable in Coverage & insufficient data.
- Sector price-return indices are compared with Nifty 50 TRI and explicitly labelled. Do not silently replace the benchmark with Nifty 50 PR to increase matches.
- Bases/resistance use adjusted closes and observed swing tests. Available-history closing highs are not certified intraday ATHs. Candles are fetched separately and withheld on source/date mismatch or provider failure.
- Consolidated Screener market-cap coverage is narrower than the expanded stock-price universe. Missing enabled cap inputs stay pending; disabling bounds is explicit. No Yahoo or standalone fundamental fallback.
- Current saved sector mapping is not point-in-time historical membership. Source-vintage hashes and causal replay do not certify survivorship-free backtests or historical fundamental availability. Thresholds/cycle reset rules require future sensitivity/recall validation.
- Refresh from caches recomputes local observations; new price acquisition remains in existing Refresh All. Stock quotes older than the corresponding completed benchmark session are marked insufficient/stale and withheld from current breadth.

# KNOWN_ISSUES.md

1. **NSE Indices Price Return (`PR`) vs Total Return (`TR`)**: `niftyindices.com` historical table endpoint supplies Price Return closes for Indian indices; dividends are omitted on benchmark comparisons vs ETFs (`GOLDBEES.NS`, AMFI mutual funds).
2. **Mixed World Return Bases & Futures**: World RRG mixes `TR` (`ACWI`, `^GDAXI`), `PR` (`^GSPC`, `^NSEI`), `ETF` (`GLD`, `TLT`, `SGOV`), `FX` (`DX-Y.NYB`), and continuous front-month `FUT` (`HG=F`, `BZ=F`, `CL=F`, `NG=F`), tagged explicitly in table badges.
3. **Unavailable Free Daily Proxies**: Base metals (Zinc, Nickel, Iron Ore), proprietary global PMI diffusion surveys, EPFR mutual fund flow aggregates, and RBI high-frequency FX intervention reserves are marked `Unavailable` in `MacroFlowsDashboard` rather than fabricated.
4. **Lagged International Macro Series**: FRED India CPI (`INDCPIALLMINMEI`) carries publication lag (`2025-03-01` latest available) and is explicitly labeled `Delayed` in the UI. India M3 reserves (`TRESEGINDM052N`) returns HTTP 404 on FRED and is listed under `Unavailable Macro Feeds`.
5. **Short-History Indices & Pre-ETF Crisis Coverage**: `NIFTY_AI_CATALYSTS` has `< 39` monthly observations (`<39p` badge). Early crisis replays (`1997_asian_crisis`, `2000_dotcom`) have empty or partial point-in-time RRG snapshots because several ETFs launched after 2002–2006.
6. **AMFI & NSE Live Scrape Fragility**: `api.mfapi.in` and `nseindia.com/api/fiidiiTradeReact` depend on upstream availability; failed refreshes fall back cleanly to the last cached JSON snapshot.
7. **Risk Regime Historical Span & Back-Calculated TRI Notes**: Confirmed 4-instrument Monthly Risk Regime starts **30th Apr 2010** (after **Mar 2007** common base and 38–39 month `10/30/9` SMA warmup), so the **2008 GFC** is excluded without proxy substitution. Official NSE TRIs include pre-launch back-calculated series (`Nifty Midcap 150` pre-Apr 2016, `Nifty100 Low Volatility 30` pre-Jul 2016, `Nifty India Manufacturing` pre-Aug 2021, `Nifty Capital Goods` pre-Jun 2026), and `Nifty India Manufacturing` (`15%`) carries `0.866` monthly correlation with `Nifty Capital Goods` (`15%`).

8. **Fresh-checkout screener cache dependency (resolved locally 2026-12-07)**: Reused the verified local expanded/500-stock adjusted caches and official index cache from the Downloads checkout. All 42 Python tests now pass locally, including the six previously blocked screeners. These large caches remain untracked, so a fresh checkout still needs cache setup. A prior refresh without them removed breadth data; missing dated histories/sector breadth were recovered from the verified snapshot and real cached closes. The current launcher preview at :5175 targets its own API at :8788 rather than another checkout.

9. **Combined Market Overview history coverage**: The shared date filters price, breadth and rotation observations on or before the selected day; dates can differ because monthly, weekly and daily series have different observation schedules. Nifty 500 price history begins October 2016 and breadth history begins September 2016; earlier dates show unavailable states. Stress and valuations retain their latest snapshot and are explicitly labeled because historical snapshots are not supplied. Full-sample backtest statistics are research results, not reconstructed point-in-time validation.

10. **Connected flow frequency**: Overview cash-flow bars use paired provisional FII/DII cash-market monthly totals from Moneycontrol, not daily cumulative flows reconstructed as of the hover date. The app now includes ten years (December 2016–December 2026 MTD in the current snapshot), with source/coverage in Resources and a dated local cache. Values can be revised by the source; NSDL equity-investment totals have a different scope and are not substituted. Missing months remain unavailable. RRG uses its latest weekly/monthly observation on or before the shared daily cursor, so its labeled observation date can precede the cursor date.

11. **Overview on narrow screens**: The single-screen chart layout applies at desktop widths of 960px and above. Narrower windows retain stacked charts and vertical scrolling for legibility; Resources opens separately in a dialog at all widths.

12. **ATH result capacity**: The screener has up to 56 results in one bucket. Results use height-aware pages so columns/fields stay readable without table scrollbars; the page count adjusts to window size. The CSV export still includes all matching stocks.

13. **Desktop launcher location**: `~/Desktop/RRG.command` links to this checkout's `Launch RRG.command`. Moving/deleting the project requires updating that link. Service startup logs and current ports are stored in the ignored `.runtime/` directory. The launcher opens the default browser and keeps local services running after its Terminal window is closed.

14. **Compact screener chart scope**: Stage mini charts display weekly endpoints of observed daily prices with a true daily 200-SMA; stage rules still use adjusted daily data. ATH charts use unadjusted monthly endpoints plus the actual latest daily quote; "prior ATH" is the prior monthly-close high in available history (currently since 2015), not an intraday lifetime high. Earlier/short histories remain explicitly unavailable rather than extended synthetically.

15. **Market-cap coverage and frequency**: Yahoo Finance supplied verified INR market caps for 1,353/1,362 Stage screener stocks on December 7, 2026. The other nine are unavailable, not zero. Market cap is a current dated snapshot rather than a historical reconstruction at the price-chart cutoff. Cached source dates survive refresh failures and values older than seven days display Delayed. Numeric filter ranges are not official market-cap rank classifications.
16. **External stock chart destinations**: Stage 2 links select the stock on TradingView or Screener. External chart indicators/time ranges follow the provider's settings; local 200-SMA settings are not transferred. Uncommon symbols may have provider-specific aliases.

17. **Stage mini chart colors**: Exact Screener theme tokens identify price (violet) and the reference (teal) consistently across Stage 2 and ATH. The teal reference is the daily 200-SMA in Stage 2 and the prior ATH in ATH; these are distinct metrics. Colors do not encode a buy/sell signal.

18. **Stage 2 column reorder validation (2026-12-07)**: No new known issues from moving Price before the mini chart; Market cap and Days in Stage 2 now follow Sector.

19. **Stage 2 entry scope (2026-12-07)**: The two 52-week entry gates are removed. This is the app's four-moving-average classification with existing pullback retention, not an official standard or simply a price/200-SMA crossover. Days in Stage 2 count consecutive qualifying trading sessions and can still start after a crossover; current Force Motors remains at 1 day. Cached snapshot remains through December 4, 2026.

20. **Above 200-day SMA scope and dates**: The new mode screens the existing covered universe and imported lists using adjusted daily closes; it is independent of Stage 2 and does not identify institutional buyers. Latest snapshot is through December 4, 2026. Counts refer to observed trading sessions, not calendar days. A ≥ count is a lower bound when the crossing predates available valid SMA history; exact crossing is not claimed. Public Screener imports retrieve current membership and do not reconstruct what a fundamental screen would have returned on a past date. Existing custom analysis still requires its normal 252-session history; unsupported/short-history symbols follow its existing missing-symbol handling. Mini charts retain their existing labeled price basis, which can differ from adjusted signal calculations around corporate actions (no above/below divergences found in the current 668 matches).

21. **Volume-spike source and interpretation**: Spike = completed daily volume ≥2× the simple average of the prior 20 observed stock-provider bars; this deliberately differs from the supplied Pine recursive-smoothed baseline. Stock prices and volumes use the Yahoo daily-bar calendar, which can omit special sessions present in official index data (e.g. November 8, 2026); those sessions are not reconstructed. Missing volume within the source calendar remains unavailable, and incomplete windows are labeled. Current day is excluded until 16:00 IST. Bar heights represent traded shares scaled within each stock; normal bars are hidden. Price direction/change uses adjusted closes. High volume does not identify institutional buyers. The local expanded-volume cache is untracked; fresh checkouts fetch coverage through Refresh All or display unavailable states. Current snapshot remains through December 4, 2026.

22. **Mini spike presentation**: Small spikes have a minimum visible bar height for legibility; exact volumes and ratios remain in hover text. Brightness/tip markers indicate recency (last five provider sessions), not bullishness or institutional participation. The adjacent external-link icon opens Screener; the chart itself continues to open TradingView.

23. **India Refresh All configuration failure — resolved 2026-12-08**: The 5/6 refresh result came from the missing India markets.yaml, not a live provider outage. Restored the verified configuration and unignored only that required file so future checkouts can include it. Cached and live India generation now work, and a full browser-triggered refresh completed 6/6. Source failures remain reported honestly by the existing partial-refresh behavior.

24. **ATH external chart links (2026-12-08)**: ATH now shares Stage 2's TradingView/Screener symbol mapping and its existing provider-alias limitations. External chart settings follow the destination provider. No additional issues found in browser verification.

25. **India RRG stock mini-chart coverage (2026-12-08)**: Mini charts use existing local daily-price/volume caches, preferring the RRG stock cache, with expanded-universe prices as fallback for symbols absent there. Source history can end before a displayed RRG period date (the current primary cache ends December 1); the actual chart date is labeled when earlier. No missing prices or volume are fabricated or forward-filled. Historical selections bound both charts and spikes to each stock's RRG observation date. External TradingView/Screener links select the stock but use the destination's own current chart settings, rather than transferring the historical date. Existing spike-source limitations in item 21 apply.

26. **Connected Stage 2 rotation coverage (2026-12-08)**: Official sector indices are broad industry benchmarks, not exact portfolios of imported Screener members. Generic NSE Broader Market classifications and industries without a verified matching index remain unavailable, with no Nifty 50 fallback. New imported symbols without locally cached prices also remain unavailable for this comparison even if the separate custom-stock analysis fetched their latest metrics. Short-window RRG-style results use the existing engine fallback and are marked `*`; current incomplete weeks/months are marked `◦`. Hover exposes benchmark, actual source cutoff and status. The stock plot shows up to 50 filtered matches, with names available on hover; badges/filter apply to the entire list. Legacy Nifty 50 fields remain in stored Stage 2 payloads for compatibility, but the connected UI and its CSV use the new sector-relative calculations.

27. **Stage 2 rotation presentation (2026-12-08)**: Sector/stock RRG-style chart panels have been removed by request. Their independent timeframe selectors and table comparisons remain; the prior 50-point display limit no longer applies. Source/mapping limitations in item 26 still apply.

28. **Saved Stocks persistence and data (2026-12-08)**: The shortlist is local to this checkout's data/saved_stocks.json, not a cloud-synced account. Retain that file when moving/backing up the app. Browser storage clearing does not remove saved membership. Saved rows survive Stage/SMA exits; other manually selected sector/size/volume/rotation/search filters may hide matches without removing them. Data uses the latest available verified row or retained dated snapshot when refresh fails. Stocks with no verified sector mapping/history retain the existing unavailable rotation labels. Refresh All includes saved analysis in its Stage 2 step; partial saved refresh is reported there. Removing a stock only removes the shortlist entry, not provider caches. Empty lists issue no rotation request.

29. **Global Saved Stocks scope (2026-12-08)**: Saved Stocks is a main feature after ATH Breakout, sharing a single local shortlist across Stage 2/imported lists, India RRG stock drill-downs and ATH. Save actions store current verified source data, not the historical RRG cursor or selected benchmark. The saved view reports current sector-relative rotation and source dates. Indian indices/benchmarks and World RRG assets are outside this Indian-stock shortlist. Short-history observed stocks may be saved with Stage or 200-SMA unavailable. Existing source and local-file persistence limits still apply.

30. **Empty JSON/proxy-port failure — resolved 2026-12-08**: The frontend used a stopped API port because .env.local overrode the launcher's intended target. Dev proxies now follow this checkout's validated runtime backend port per request. If the data service is actually stopped, requests return a structured 503 and the UI directs the user to the desktop launcher. Older app checkouts are separate versions; use the current launcher's URL (currently port 5178) for the latest features. Browser verification used the latest app and preserved the local shortlist.
## DVM trial limitations (2026-12-08)
- Phase one is a three-stock browser feasibility trial, not an operational dashboard feed. Provider score update dates are unavailable; fetchedAt is retrieval time only. Website markup/login changes can break extraction; ten stock navigations/minute is a local ceiling, not a provider-approved quota or a bound on website resource requests.
- A standalone worker needs a separately authenticated Playwright browser. The prototype does not export credentials or transfer the in-app browser session. Access challenges/403/429 stop the queue. The full adapter's sustained live behavior and cache/staleness integration remain for the next phase; no scheduled job or Stage 2 UI wiring has been added. Trendlyne automation/reuse permission remains unverified.

## DVM dashboard coverage and refresh (2026-12-08, supersedes phase-one UI status)
- DVM is now displayed from a separate local cache, currently covering INFY, RELIANCE, DLF and LODHA only. Other rows show Unavailable. Retrieval timestamps are not provider score observation timestamps and are independent of the stock-price snapshot. Cached values older than 36 hours, or retained after failed refreshes, show Stale.
- Local cache polling is automatic; provider fetching is not. Refresh All does not fetch DVM. The phase-one reader can persist observed results through scripts/dvm_cache_writer.mjs or the validated Python importer, but a continuously running authenticated browser collector and full-universe URL discovery are not yet configured. The in-app login is not transferred. Rate-limit/access challenges stop the reader; provider reuse permission remains unverified.
- data/trendlyne_dvm.json is ignored local data. Preserve it when moving the checkout; fresh checkouts correctly begin with no DVM observations. Corrupt caches are reported and preserved rather than silently reset.

## DVM collector live access (2026-12-08, supersedes phase-two worker status)
- The standalone collector and dashboard controls now exist, but a live Chromium preflight received HTTP 403. Four verified in-app observations remain cached; 1,358 snapshot/saved stocks remain queued. No claim of working full-universe collection is made. A separate ordinary login is required if the provider permits browser access; it may still reject the collector after login. The in-app session is not exported or reused.
- Fetch DVM performs a finite pass and resumes by skipping fresh complete observations. It is not a recurring service or a Refresh All step. Browser lookups share the ten-actions/minute ceiling, so initial discovery can take several hours if access is permitted. Missing/ambiguous aliases stay unresolved; no guessed scores/IDs are substituted. Provider blocks stop the job, not trigger workarounds.
- The visible isolated login browser reached the normal features page successfully. Sign-in is pending; this does not establish stock-page or bulk access. Default fetching uses the visible profile; headless remains optional and its preflight was blocked.

## DVM live browser access resolved for current visible session (2026-12-08)
- The user completed ordinary sign-in in the isolated collector browser. A live three-stock pass succeeded for AVANTIFEED, GODREJCP and PRESTIGE and persisted full observed scores. This supersedes the earlier pending-login/blocker status for visible collection; headless access was not retested or enabled. The remaining queue is running as a finite background pass. Provider restrictions, expired sessions, unresolved symbols and partial scores can still stop or limit coverage; full-universe completion is not yet verified.

## DVM collection partial-score pause and 20-action ceiling (2026-12-08)
- Default/maximum controlled browser-action rate is now 20/minute, superseding earlier ten-action descriptions. Newly resolved stocks need a search plus a visit, so practical throughput can be lower; page-internal resources are not bounded by that gate. This is not a confirmed Trendlyne quota.
- Previous queue stopped after three consecutive partial rows (ACMESOLAR, ACUTAAS, ADANIPORTS). A new live three-stock retest still showed dashes for D/V, with Momentum available; no 403/429 was observed in that retest. Cause remains undetermined. Queue remains paused with 16 complete and three partial cached observations; full-universe completion has not occurred. Do not infer rate limiting solely from these missing scores.

## DVM partial-score pause cleared on resume (2026-12-09)
- A new user-authorized resume returned full D/V/M for the first five stocks, including the three previously partial rows. This supersedes the prior paused status for the current run. Cause of the earlier missing D/V values remains unconfirmed; do not label it a verified rate limit. The remaining queue is running, with existing access-block/session stops retained.

## DVM local collector behavior (2026-12-09)
- Dashboard-triggered collection is a detached local Playwright worker, not a ChatGPT job. It writes verified observations to the local ignored cache; the dashboard reads/polls that cache. It is on-demand and finite, not scheduled. The browser profile must remain valid and Trendlyne access available.
- Partial scores and unresolved search results no longer stop the queue. Explicit provider challenge/HTTP block, visible login prompt, or unexpected redirect still stops collection for manual review. Unknown/missing scores remain unavailable; no provider quota or bulk-use permission is asserted.

31. **Trendlyne list reader authentication (2026-12-09)**: The app's list reader has a separate local browser profile from both the in-app browser and the DVM collector. The supplied screen is visible in the authenticated in-app browser (21 entries), but its results were inaccessible to the isolated reader before sign-in. Use Trendlyne sign in beside the pasted URL, sign in in the reader window and close it, then check the list again. End-to-end authenticated import is pending this manual step; no partial list is loaded on failure. URL imports transfer saved screen/URL filters, not unsaved table-only settings. Full list import is limited to 500 stocks, with analysis failures explicitly counted. CSV fallback needs NSE codes or uniquely resolvable exact local names.

32. **Live proxy retargeting correction (2026-12-09)**: The initial port-following implementation in item 30 updated Vite's cloned middleware options rather than http-proxy's retained options. Corrected via a configure-time closure over the live target, verified by an actual two-backend Vite test and existing-preview checks. Reader sign-in now waits for a matching worker window-ready marker before reporting success. Its persistent local profile retains ordinary login cookies until Trendlyne expires them, the user logs out, or the profile is removed; successful first authentication remains user-dependent.

33. **Trendlyne authenticated import — verified 2026-12-09**: The user's screen 656976 successfully imported all 21 rendered results after reader sign-in. This resolves the live authentication/import check in item 31. Current list membership and price/SMA freshness are separate: the demonstrated SMA screen uses December 4, 2026 analytics. Existing DVM-score and sector-mapping gaps remain explicitly unavailable. The sign-in window must close before the importer can reopen the same persistent profile.


### DVM import coverage (2026-12-09)
- Screen 656976 live import now has complete D/V/M observations for all 22 current results. Provider score update dates are not exposed; displayed dates are retrieval dates. Scores require visible source columns and accessible reader sessions.
- This DVM phase does not refresh the December 4 stock-price/SMA cache or resolve generic NSE EQ sector classifications. Those remain separately dated/unavailable.


### Background DVM refresh fix (2026-12-09)
- Resolved development-server full-page reloads caused by backend runtime/cache writes. Runtime progress and data files are ignored by Vite; DVM UI continues API polling without resetting dashboard state. Source-code edits still use normal development reload/HMR behavior.


### India RRG DVM availability (2026-12-09)
- Stock drill-downs show the latest cached DVM, not historical scores at the selected RRG replay date; header/source tooltips distinguish this. Missing/partial provider scores stay explicitly unavailable. No additional collection is started by opening the table.


## DVMG research prerequisites (2026-12-10)
- Existing technical price histories use current stock lists; they do not establish dated historical membership, removed/delisted coverage or point-in-time financial statements/revisions. Custom D/V/M/G scoring and backtest results are not yet implemented or validated.
- Expanded adjusted/volume caches end December 4, but the expanded unadjusted cache is absent. ATH generation therefore falls back to narrower Nifty 500 price caches, whose adjusted/unadjusted dates differ. Do not assume Stage/ATH universe or price-basis parity. See `research/dvmg/reports/phase-0-platform-audit.md`.
- Current provider DVM observations have retrieval timestamps but no provider score dates and cannot support historical DVM comparison. Vendor coverage, pricing and rights remain unverified for the new engine.
- Phase 0 in-app browser preview remained blank on dev port 5183 at both localhost and 127.0.0.1, with no captured console errors, while frontend HTTP and API health probes succeeded and all baseline checks passed. Cause undetermined; visual regression validation is incomplete. No production UI code changed.


## DVMG Phase 1 evidence limits (2026-12-10)
- Supersedes the statement that all vendor pricing/terms are unreviewed: official documentation and published pricing have now been checked. Actual checkout, authenticated company coverage, charges and original financial-version reconstruction remain untested.
- DalalOS Free is 50 REST credits (500 MCP separately), not a 500-call REST pilot. Nifty 500 historical membership is documented from July 1, 2021; Total Market launch was October 13, 2021 and its historical API membership coverage is unconfirmed. No 10–15-year complete dataset has been demonstrated.
- Financial versions are deltas with truncation limits, not whole as-of statements. Current price-history API can coarsen long daily requests; its public schema has no date bounds. The separate raw security-history route has date bounds but requires adjustment/coverage validation.
- Vendor terms allow retained internal research data but restrict redistribution/competing-product reference use; public derived-score rights are unresolved. Open-source tools do not convey exchange-data rights. No package was adopted or installed.
- The successfully fetched official monthly ZIP does not contain the target Nifty 500/Total Market universe. Older official change notices exist, but complete membership reconstruction is not verified. BSE results web-reader access failed; full original-filing validation is deferred to the pilot.


## DVMG Phase 2 pilot gaps (2026-12-10)
- Bounded free-source sample is not a PIT dataset: all 37 curated facts lack certified exact-byte publication/version lineage. Real revision metadata exists, but original/revised numerical chains were not recovered.
- APAR rendered structured parent-profit field conflicts with its signed PDF; quarantine that field pending raw-XBRL mapping validation. DHFL legacy publication clocks diverge by over nine days; no historical execution/terminal payoff inferred.
- Seven of eighteen artifact attempts failed (403/406/timeouts); banking/NBFC/cyclical coverage remains partial. Collector now stops remaining same-host URLs after access/quota refusal; saved initial batch predates that enhancement.
- Complete historical membership anchors, corporate-action adjustments, delisted returns and historical identifiers remain unverified. Free repository reconstructions include synthetic weights/interpolation or permissive matching and are not adopted as verified production inputs.
- Raw originals live under ignored `data/dvmg/raw/`; retain them with manifests outside Git. Reports are current-run summaries. Findings: `research/dvmg/reports/phase-2-pilot-findings.md`. Phase 2 acceptance remains partial; Phase 3 has not started.


## DVMG Phase 2 follow-up — price basis and remaining evidence gaps (2026-12-10)
- Original NSE bhavcopies and split circular establish that the TATASTEEL series in the cache named unadj is already split-adjusted around July 28, 2022. It cannot be used as literal as-traded historical closes or adjusted for the same split again. Broader share/EPS/corporate-action reconciliation remains outstanding; production cache is unchanged.
- A full September 30, 2026 fund-published Nifty 500 index table is now preserved, superseding the absence of any dated full anchor. Publication timing, an independent pre-change anchor and complete historical membership remain unverified. Current file's extra HEGRAPHITE is a dated-universe difference, not automatically an error.
- DHFL completed old-equity extinguishment is supported by a preserved 2023 SEBI finding, but exact contemporary implementation and settlement remain unresolved. Do not backdate the later finding.
- Both KEI revision URLs currently show identical headline fields; this neither disproves the revision nor certifies first-publication content. Raw original/revised numerical chains and the 37 facts' PIT eligibility remain unverified. See `research/dvmg/reports/phase-2-evidence-followup.md`.


## DVMG financial coverage and signed-in provider access (2026-12-10)
- All nine active pilot names now have selected curated financial facts (91 total), superseding their earlier zero-fact cells. Uniform quarterly/annual windows, DHFL financials, original numerical revisions and historical publication lineage remain incomplete. All facts remain explicitly non-PIT for historical original-vintage research.
- TCS, Tata Steel and Yes Bank filing PDFs were preserved from public mirrors; equivalence to separately fetched primary-host bytes is unproved. Infosys issuer PDF returned 403; no facts imported from it. Raw originals require separate backup.
- Current vendor net-profit fields can include non-controlling profit. Bajaj revenue/EPS cross-checks remain unreconciled; no vendor values silently overwrite issuer-reported facts. Banks/NBFCs retain distinct accounting applicability.
- Trendlyne browser login is verified, but its separate document-search connector returned access/subscription/rate error code 1009. Browser table currently defaults to standalone; direct PDF destination rendered blank. This does not establish original-version or historical-score availability.
- Detailed evidence and validation: `research/dvmg/reports/phase-2-financial-coverage-extension.md`.

## DVMG authenticated DalalOS pilot (2026-12-10)
- MCP now works, superseding earlier unavailable-connection status. Background refresh health is ok, while quotes dataset is separately degraded; neither status certifies every figure.
- Selected FY26 TCS/Bajaj comparisons have 15 exact matches out of 16. Bajaj vendor PBT is ₹25,800.19 crore versus reviewed ₹25,816.65 crore; basis/value bridge unresolved. Parent equity must not be substituted for total equity including NCI.
- Seeded first-availability dates, untrusted latency and unconfirmed document checks cannot certify original publication vintages. KEI narrow results search/listing misses previously observed NSE revision evidence. No PIT or full-history acceptance implied.
- Evidence: `research/dvmg/reports/phase-2-dalalos-pilot.md`. ₹0 provider payments; measured total credit consumption is not fully exposed.

## DVMG DHFL historical financial evidence (2026-12-11)
- Eighteen FY2020 DHFL financial facts are now curated, superseding its zero-fact coverage cell. Consolidated statements carry an auditor disclaimer; arithmetic reconciliation does not certify reliability. P&L subtitle says 2019 while current column and surrounding statements identify FY2020; manual period assignment is flagged.
- Exact PDF-to-official-ZIP lineage is verified, but publication/version timestamps are not certified. Filename/signature dates do not establish first availability. No FY2021 financials, terminal proceeds, executable exit prices or successor continuity inferred.
- All 109 pilot facts remain non-PIT. Fresh browser validation is unavailable because Chrome is not currently connected; prior browser observations remain historical checks.
- See `research/dvmg/reports/phase-2-dhfl-financial-review.md`; no production scoring or cache changes.

## DVMG KEI numerical revision evidence (2026-12-11)
- The earlier missing numerical pair is now recovered: exact official XML files differ in two QIP funds-utilisation facts. Earlier headline-only equality does not imply all-field equality. Raw original values are explicit zero despite the metadata description of blank figures.
- Full supported flat-fact snapshots and reversible differences are retained, but first-publication byte identity and complete intervening revision history remain unverified. No historical PIT-ready score inferred.
- Comparator is bounded to flat XBRL instances; no taxonomy/schema validation, network schema resolution or general production ingestion. New evidence remains separate from the 109 PDF-derived pilot facts.
- See `research/dvmg/reports/phase-2-kei-revision-review.md`. Browser source displays verified; earlier local app preview issues remain separate.

## DVMG adjacent membership reconciliation (2026-12-11)
- Adjacent vendor snapshots each have 501 members and reconcile all 27 official additions/removals. The earlier Axis September table covers 500 ISINs and omits the temporary HEG dummy component; it cannot alone establish full membership including corporate-action placeholders.
- Official notices identify DUMMYHEG inclusion September 7 and HEGRAPHITE exclusion December 7 after November 27 listing. Historical vendor rows use a resolved later symbol; exact historical ISIN continuity and executable pre-listing prices remain unverified. Never truncate to 500 or treat zero-price index accounting as a tradable quote.
- UTI's currently served November SID has a June-headed 501-name table with later-inclusion names and no ISINs. It is quarantined for date/scope review, not accepted as a certified June membership anchor.
- First-page vendor responses say continuations are charged, conflicting with tool descriptions. Four calls made; no measured total exposed, no provider payment. Independent primary pre-event coverage and complete older history remain unavailable.
- See `research/dvmg/reports/phase-2-membership-transition.md`; source originals/failed attempts retained, production data unchanged.

## DVMG DHFL terminal-event review (2026-12-11)
- Contemporary evidence supports a proposed zero-consideration equity cancellation and suspension from June 14, 2021. Exact old-share cancellation date and confirmed settlement reconciliation remain unknown; do not use proposal/merger dates as confirmed terminal events.
- June 14 original bhavcopy has no DHFL EQ row but eleven debt rows under the same ticker. Require series plus old ISIN INE202B01012; no debt quote, last-close carry-forward or assumed executable exit.
- Requested PEL results export returned a different one-page delisting document; raw bytes quarantined. A URL/file-type match is insufficient document identity. Later implementation/delisting observations remain web-only where exact local provenance is unverified.
- Phase 2 review is partially accepted; zero original-vintage PIT-ready financial facts. Proposed Phase 3 evidence database requires phase approval. See `research/dvmg/reports/phase-2-acceptance-review.md`.

## DVMG Phase 3 evidence-store foundation (2026-12-11)
- Phase 3 was approved and its bounded local SQLite store now works; this supersedes the earlier absence of an evidence database. It does not supply missing historical publication vintages, full universes or uniformly sampled statements.
- Schema v1 admits local observations only; original-vintage mode intentionally returns zero. Actual first DB import time is a conservative lower bound even where earlier file retrieval/review exists. Data snapshots do not become historical signals from their printed period or vendor as-of date.
- Membership index components and current-resolved symbols are not automatically tradable equities. Nine issuers' financial facts lack independently certified historical security mappings; DHFL uses its explicitly supplied old equity ISIN. Missing accounting metadata, audit disclaimers and quarantined exports remain flagged.
- SQLite/snapshot files and raw/frozen artifacts are ignored local data and require joint backup. Logical rebuild needs every referenced artifact; snapshot hashes do not independently attest publication or first-observation time. No new general XBRL taxonomy validator or financial certification introduced.
- The existing local preview at port 5183 still renders blank in the in-app browser; this research-only change did not alter UI code. Full historical Phase 3 expansion and Phase 4 features/scores remain unimplemented.
- Validation and commands: `research/dvmg/reports/phase-3-evidence-store.md`.


## DVMG Phase 3 query limits (2026-12-11)
- Schema v2 now clocks revision relationships, superseding timeless v1 selection. Legacy edges become usable only at migration observation time; earlier queries cannot infer that relationship. Existing fact/source timestamps are unchanged.
- 37 of 109 financial groups retain incomplete accounting scope and are isolated by source. Selected values do not imply reliable, comparable or complete statements. XML nil/removal remains missing; unresolved differences/cycles produce no selected value.
- Membership requires an exact vendor-claimed date plus knowledge cutoff, without interpolation or tradability inference. Historical aliases and full-universe coverage remain incomplete. Zero certified original-publication financial observations; no historical scoring acceptance.
- v1/v2 rebuilds need preserved raw/frozen artifacts and snapshots. Migration backup is local ignored data. Existing in-app localhost preview remains blank; no UI code changed.
- See `research/dvmg/reports/phase-3-query-views.md` for rules, commands and validation.


## DVMG Nifty 100 cohort coverage (2026-12-11)
- Adjacent DalalOS snapshots reconcile five official changes but do not establish a full independent primary starting set or the vendor's claimed entire history since July 2021.
- Current local mappings agree for all 105 union identities; historical ISIN validity and price joins remain uncertified. Existing financial candidates cover only five names/54 facts without uniform periods; these are observed now, not proven available at September membership dates.
- VAML has no adjusted-cache column. No substitute history, zero price or execution assumption supplied. The 104 other symbol series do not certify adjustment/session completeness.
- This large-cap cohort does not represent historical delisted failures; retain separate DHFL stress evidence. Zero original-vintage financial certifications; broad collection/scoring remain gated on evidence.
- Two DalalOS calls, no provider payment; measured credit consumption unavailable. See `research/dvmg/reports/phase-3-nifty100-feasibility.md`.


## DVMG additions/removals filing sample (2026-12-11)
- Nine FY2026 vendor periods across ten requested ISINs are available on explicit reporting bases: seven consolidated, two separate standalone. UNITDSPR connection failed. Missing consolidated data is not an absent-filing or zero-value claim.
- Two primary documents match filing identities; only BSE's seven selected numeric values have been checked against this sample's raw source. Other returned values remain vendor evidence candidates, outside the 109 curated DB financial facts.
- VAML's source describes a May demerger, June listing and no operations for its FY2026 pre-demerger period. Do not equate it with later operating history, splice parent figures, or infer pre-listing prices. Explicit validity and first-publication byte lineage remain uncertified.
- No new original-vintage certification, DB rows or production analytics. Current source checks do not resolve the prior localhost preview issue. See `research/dvmg/reports/phase-3-filing-sample.md`.


## DVMG exchange-source verification (2026-12-11)
- UNITDSPR retry recovered its FY2026 consolidated period, superseding the failed-attempt-only coverage cell; original failure remains preserved. All ten sample source identities checked, without historical validity/publication certification.
- Eight additional originals support 53 exact numeric pairs, with three unavailable comparisons: POWERINDIA/IDEA owners' profit and RECLTD's exact vendor revenue-from-operations field. No substitute values supplied; general NBFC applicability remains separate.
- UNITDSPR reported revenue includes excise duty while segment revenue uses a net basis. Exact matching does not prove common cross-company revenue definitions. VAML pre-demerger/no-operation exception remains active.
- Inline comparator supports only observed bounded formats and seven fields. No general XBRL/taxonomy acceptance, new DB facts, full-history or score acceptance. See `research/dvmg/reports/phase-3-exchange-verification.md`.


## DVMG reviewed-admission limits (2026-12-11)
- Current store now has 172 financial observations, superseding the earlier 109-record baseline: 169 reported numeric values and three explicit unavailable fields. New facts are local observations only, unavailable before first DB admission; zero original-vintage certifications.
- Metric definition is part of query scope. Legacy unspecified/PDF scope and newly checked filing scope remain distinct. Multiple observations must not be treated as additional independent company periods or automatically averaged.
- Filing ISIN is retained without an inferred historical security link. NBFC accounting applicability, unverified revenue comparability and VAML pre-demerger exception remain unresolved; no fabricated substitute values or predecessor continuity.
- Earlier phase-specific validation reports are preserved snapshots with old counts/digests. Use `scripts/audit_dvmg_reviewed.py` for current expanded-store checks. Raw/frozen artifacts, snapshots and pre-admission backup require joint backup.
- Existing localhost preview remains blank; no production UI changed. See `research/dvmg/reports/phase-3-reviewed-admission.md`.


## DVMG identity-event limits (2026-12-11)
- Three VAML claims are locally observed, not certified identity intervals. The exchange circular has no printed ISIN; symbol/name association does not establish historical identifier continuity. Issuer statements of demerger/listing remain distinct from executed exchange events.
- Original listing circular reference URL returned 404; later BE-to-EQ announcement recovered. Actual series-transition execution and complete identity validity remain unresolved. Empty EQ query is not evidence of no trading; the separately queried BE rows are marked stale and remain candidate support only.
- Identity view always withholds interval, trading eligibility and historical-join permission, including when asserted claims agree. Zero original-vintage certifications; VAML numeric admission remains excluded.
- Raw exchange-price tool envelopes are ignored local evidence, not report exports. No new price rows or security mappings. Use `scripts/audit_dvmg_identity.py` for the latest store audit; earlier reports retain prior digests/counts. See `research/dvmg/reports/phase-3-identity-events.md`.


## DVMG recovered listing and sampled-series limits (2026-12-11)
- Original listing-document gap is resolved by the official CML74659 ZIP and exact PDF member, superseding the claim that no original notice is locally available. The failed standalone-PDF URL remains preserved as historical retrieval evidence.
- Exact VAML/ISIN BE rows June 15/29 and EQ June 30 corroborate sampled series identities; June 12 absence applies only to the received CM file. No continuous window, unsampled date, other-market absence or first-publication certification inferred.
- Session view withholds continuous validity, historical-join permission and executable fills. No quotes/financials/new security mappings imported; parent financial continuity and post-demerger comparability remain unresolved.
- Latest store audit: `scripts/audit_dvmg_sessions.py`; previous reports retain original counts/digests. See `research/dvmg/reports/phase-3-series-sessions.md`.


## DVMG bounded session-window limits (2026-12-11)
- June 15–30 now has 11/11 original daily observations under the reviewed weekday/holiday plan, superseding earlier sparse coverage for those dates. Exceptional openings/calendar amendments are not comprehensively certified; unexpected closed-day evidence becomes a conflict.
- Exact same-day identity reconciliation is allowed only with matching date/symbol/ISIN/series and locally available verified evidence. No historical backtest, execution, continuous identity interval, prior financial-publication or post-demerger business-continuity permission follows.
- New calendar/eight sessions remain unavailable before local admission. Existing rows retain earlier knowledge clocks. No holiday/weekend probing, synthetic rows, price/financial updates or new security mappings.
- Latest store audit: `scripts/audit_dvmg_window.py`. Prior reports preserve original digests/counts. See `research/dvmg/reports/phase-3-session-window.md`.


## DVMG renamed-issuer limits (2026-12-11)
- LODHA legal-name and exchange-display dates differ and remain separate domains, not one conflicting effective-date field. Original row labels are preserved; no name inferred for unsampled dates or retroactively rewritten from current tables.
- The legacy Macrotech name is ambiguous in DalalOS, with no dated sources supplied. No vendor candidate selected; name-only joins stay disabled despite primary sampled identity evidence. No full name-validity interval or original-publication financial certification.
- PDFs print symbol but no equity ISIN; sampled EQ rows provide that identity separately. Existing VAML window, financial/price/security data and previous evidence remain unchanged. Latest audit: `scripts/audit_dvmg_rename.py`.
- See `research/dvmg/reports/phase-3-renamed-issuer.md`; broader coverage and publication lineage remain Phase 3 work.


## DVMG current coverage ledger (2026-12-11)
- Current ledger supersedes older coverage CSV counts: 13 of 105 cohort identities have exact-symbol candidate financial associations; 92 have none. Five supplementary pilot/stress issuers stay outside the cohort. Candidate associations remain uncertified historical ISIN joins.
- There are 169 numeric and three unavailable financial observations, not 172 complete statements. No complete-statement, original-vintage or full historical identity certification is inferred. Multiple source records/unknown accounting scope are not extra years of data.
- Three evidence issues remain unresolved; VAML listing-source recovery is linked without deleting its earlier failed attempt. Candidate-name ambiguities remain unresolved rather than auto-merged.
- Use `scripts/check_dvmg_phase3.py` for current consolidated checks. Older bounded-stage assertions/reports retain their original baselines and need not describe later-expanded coverage. Existing localhost preview remains blank; no UI change.
- See `research/dvmg/reports/phase-3-coverage-ledger.md`; Phase 4 remains gated on historical publication, coverage and comparability evidence.


## DVMG publication-lineage limits (2026-12-11)
- KEI metadata and exact XML bytes are stable across preserved local captures, without proving first-publication byte identity. Current Last-Modified/weak ETag and filename clocks are not historical availability attestations; no inferred trading start.
- Original XML filename clock differs from metadata by 12 hours, revised by 12 hours plus one second; no AM/PM/timezone correction is assumed. Revised broadcast remains missing. All raw identifiers/clocks remain separate.
- One limited original-URL CDX query has zero entries. Revised URL/alternate hosts/HTML/PDF/other archives are not comprehensively tested; zero verified contemporary captures is not proof that none exist. Complete intervening revision history remains unverified.
- Two lineage records and one explicit gap are admitted; financial original-vintage certification remains zero. Consolidated check now covers six reviewed batches. Repeating the same recapture/index request without a new witness does not resolve the gap.
- See `research/dvmg/reports/phase-3-kei-publication-lineage.md`; all financial/price/revision/security data remain unchanged.


## DVMG bounded TCS history limits (2026-12-11)

- TCS consolidated FY2024–26 has 21 source-matched candidate values but no new DB admissions. Later inline files provide no eligible prior-year contexts for 14 comparative checks; revision equality/completeness remains unverified.
- Three annual periods span only two growth intervals. Original publication, historical identity and financial completeness are not certified; no scores or historical backtest acceptance.
- Vendor plan clipping starts December 11, 2023 even though the returned FY2024 annual duration starts April 1, 2023. Do not infer complete intra-year history from the annual row. Full vendor response remains ignored because it includes incidental price data.
- Initial sandbox DNS failures are retained separately from the successful authorized three-URL retrieval. No exchange access restriction was bypassed.


## DVMG reviewed TCS admission limits (2026-12-11)

- The bounded TCS window is now admitted: 16 new financial observations, five timed support updates and one reconciliation event. Prior acquisition-only counts describe that earlier stage; current total is 188 financial observations. No original-publication certification or historical backtest acceptance.
- Five legacy aliases were reconciled for the reviewed FY2026 values only. Existing definitions remain untouched; new `net_operating_cash_flow`/group-PAT history is not automatically merged with legacy metric names into feature inputs. A scoped cutoff-aware reconciliation view remains next.
- Fourteen later-comparative checks remain unavailable and complete revision history remains unverified. New balance-sheet observations use instant scopes; owners' equity and total equity remain distinct. Three annual periods do not provide a three-year CAGR.
- Zero additional provider calls/payments/dependencies for this admission. Current browser verification covers the original filing, with no frontend change or new application-preview visual-pass claim.


## DVMG TCS reconciliation-view limits (2026-12-11)

- Scoped TCS view now exposes 21 reviewed values, two local name aliases and five unrecorded legacy definitions; stored definitions are unchanged. Display labels do not certify uniform feature inputs or authorize a global alias merge.
- View hides review details before event/curation visibility, withholds missing/conflicted/superseded cells, and provides no original-vintage rows. Fourteen comparative checks and publication/version/identity limitations remain unresolved.
- HTML/JSON are dated research exports, not a refreshed application dashboard. Browser inspection verified the generated report only; temporary localhost server was stopped and the RRG frontend was not changed.


## DVMG TCS source-definition candidate limits (2026-12-11)

- Five FY2026 line-item definitions are supported by reviewed PDF/BSE evidence but remain separate candidate claims. They have not been admitted or overlaid on cutoff-aware queries; existing stored definitions remain unrecorded. Historical uniformity and original publication remain uncertified.
- BSE/PDF pre-tax operating subtotals differ by the displayed interest/dividend adjustments although the net after-tax endpoint matches. Do not alias those subtotals or infer general classification rules from this one case.
- Annual-report FY2025 comparative columns exist. Fourteen unavailable checks refer to later machine-readable contexts only; do not report universal absence of comparative disclosures or complete revision history.
- Consolidated source-definition validation now needs the installed Poppler `pdftotext` command. No new dependency was installed; missing Poppler on another machine prevents this offline validation until available.


## DVMG timed TCS definition-claim limits (2026-12-11)

- Five previously candidate definition claims are now admitted as separately timed event observations and displayed beside legacy fields. Earlier candidate-stage reports retain their historical zero-admission result. Stored financial definitions remain unchanged/null; no financial observation was duplicated.
- Scope support applies only to five exact FY2026 TCS observations. The overlay does not certify historical uniformity, global metric aliases, primary-host mirror byte identity, original publication or backtest eligibility; no definitions are inferred for other periods.
- Before definition admission the 21 financial cells remain available without later claim annotations. Missing sources, scope conflicts or multiple claims withhold reviewed definitions. Current HTML/JSON are dated exports; the temporary server has stopped and the RRG application UI is unchanged.


## DVMG Polycab source-window limits (2026-12-11)

- Polycab FY2024-FY2026 has 21 exact source-matched selected values; 14 earlier-period values remain candidates and seven FY2026 values/bytes match existing reviewed evidence. No new database facts or scope claims admitted in this audit.
- Three existing reviewed FY2026 balance-sheet records (assets, liabilities, owners' equity) carry annual-duration labels although their original source contexts are year-end instants. Amounts match; scope needs separately timed review. No silent rewrite, duplicate scope admission or inference about other issuers' labels.
- Fourteen missing later prior-year contexts apply only to the inspected machine-readable files. Original publication, complete version history, historical identity and uniform financial comparability remain uncertified. Vendor plan clipping remains visible even though FY2024's duration starts before its effective history floor.


## DVMG Polycab admitted-scope limits (2026-12-11)

- Fourteen FY2024/FY2025 values are now admitted; seven FY2026 existing rows remain unchanged and receive late support. Three source-instant claims annotate the old annual-duration labels in a separate cutoff-aware layer. Old stored scopes remain present for provenance; consumers must not silently treat them as corrected financial groups.
- Scoped Polycab view contains 21 reviewed cells and excludes older unmerged PDF observations. Missing/conflicting scope evidence withholds overlays. Original publication, complete revision history, financial comparability and historical identity remain uncertified; no feature/score/backtest acceptance.
- Definition-admission audit now checks unchanged financial rows at that admission's own cutoff rather than rejecting later legitimate additions. All previous rows must still be retained unchanged. Regression test covers later financial batches.
- Current report is a dated research export; temporary localhost server was stopped. RRG application UI is unchanged. Current store has 202 financial observations and nine replayable admission batches.


## DVMG cross-issuer readiness limits (2026-12-11)

- Matrix reports 44 observations missing required scope metadata and 104 pending missing-definition observation reviews after five validated supports. These are overlapping metadata categories, not independent statements or evidence of poor company quality. A recorded definition can still require comparability research.
- Twenty-seven stored balance-sheet concept/period-label candidates include three separately supported Polycab instants; 24 across eight issuers still need exact-source review. Concept convention alone does not certify an instant context or authorize rewriting. Next bounded unit is `pilot:BSE`.
- Four entities have recorded bank/NBFC model tags; missing-model rows remain unrecorded rather than inferred from issuer names. Two reviewed selected-field windows do not establish complete history, original publication, uniform feature inputs or Phase 4 readiness.
- Matrix annotations are validated only through the current TCS/Polycab scoped views. Unvalidated or conflicting raw claim events do not reduce pending counts. Cohort associations remain symbol candidates, with no historical ISIN-join permission. HTML/CSV/JSON are dated research exports; temporary server is stopped.


## DVMG BSE scope-review limits (2026-12-11)

- Three BSE issuer scope claims now support exact source instants, but the original annual labels remain unchanged for provenance. Consumers must use the separate cutoff-aware annotation rather than silently rewriting financial groups. Original publication, historical identity and uniform feature inputs remain uncertified.
- Readiness now validates BSE scope claims as well as the TCS/Polycab views. Six supported instant annotations leave 21 pending reviews across seven issuers. A raw claim event or balance-sheet concept name alone never certifies source scope. Next bounded queue item is `pilot:IDEA`.
- Current BSE HTML/JSON and readiness matrix are dated exports. Local verification server is stopped; no RRG application UI changed. All 202 financial observations remain unchanged and ten admission batches replay.


## DVMG IDEA scope-review limits (2026-12-11)

- Three IDEA claims support exact source instants; original annual labels and all 202 financial observations remain unchanged. Negative owners' equity is preserved. This bounded scope review does not establish financial quality, feature comparability or original publication.
- Validated Polycab/BSE/IDEA scope views now support nine instant annotations, leaving 18 pending reviews across six issuers. Raw events and concept names alone cannot reduce pending counts. Next bounded item is `pilot:INDHOTEL`; 44 incomplete-scope observations and 104 pending definition reviews remain separate overlapping worklists.
- Current HTML/JSON and readiness exports are dated research artifacts. Local verification server is stopped; no RRG application UI changed. Eleven admission batches replay; Phase 4 has not started.


## DVMG INDHOTEL scope-review limits (2026-12-11)

- Three INDHOTEL scope claims support exact source instants while the original annual labels and all 202 financial observations remain unchanged. Selected owners' equity is not total equity; this scope review does not establish a complete balance sheet, financial quality or original public availability.
- Validated scoped views now support 12 instant annotations, leaving 15 pending reviews across five issuers. Next is `pilot:LODHA`; RECLTD retains separate NBFC accounting requirements. Raw claim events alone do not promote readiness. The 44 incomplete-scope observations and 104 pending definition reviews remain overlapping worklists.
- Current HTML/JSON/readiness outputs are dated research exports. Local verification server is stopped; no RRG application UI changed. Twelve batches reconstruct/rebuild/replay. Original publication, feature comparability and Phase 4 readiness remain uncertified.


## DVMG remaining scope queue and continuation limits (2026-12-11)

- All 27 selected balance-context candidates now have validated separate instant support. Old annual labels remain unchanged. Completion of this bounded worklist does not establish complete statements, original publication, accounting comparability or historical identity validity. POWERINDIA stays standalone; RECLTD stays NBFC with missing accounting-regime work still explicit.
- Forty-four observations still lack required scope metadata and 104 definition reviews remain pending. Seventeen admission batches replay. Current reports are dated exports; verification server is stopped and the RRG UI is unchanged.
- The user authorized automatic next-step progression. The durable continuation file guides a resumed run and records mutations before retry; it does not itself restart execution when a rate limit resets. No background restart schedule is configured.


## DVMG metadata inventory and APARINDS notes (2026-12-11)

- Source-byte availability and PDF page locators are not metadata claims. The read-only worklist covers 44 incomplete rows, with 37 missing model/period-kind tags and all 44 missing regime tags. Counts overlap. HDFCBANK model gaps remain unrecorded; RECLTD retains its NBFC model.
- Six APARINDS annual rows have rendered-source review notes only. Offline reconstruction and separately timed claim admission/view are still required; five quarterly rows are outside this annual review. Model classification is a research annotation distinct from source-reported accounting standards. No existing row, clock or readiness gap was rewritten.
- Current worklist is a dated export and the browser server is stopped. Three review PNGs are local preserved inputs, not additional admitted store artifacts. Full Python suite 320 passed; 17 admission batches replay; original-publication and Phase 4 readiness remain uncertified.


## DVMG APARINDS annual metadata limits (2026-12-11)

- Six annual metadata claims are separately supported; all 44 stored metadata-gap rows remain unchanged. Six validated supports leave 38 pending reviews. Research model classification is explicit and does not establish a historical model, original publication, uniform feature input or global alias merge.
- The five quarterly APARINDS observations are not covered by annual claims. Quarter/half-year and consolidated/standalone columns require separate exact source review. The new overlay withholds missing/conflicting/superseded evidence; it never rewrites old financial rows or fills missing data.


## DVMG APARINDS completed metadata worklist (2026-12-11)

- All 11 APARINDS selected observations now have separate metadata support; original missing fields and all 202 financial rows remain unchanged. Forty-four stored gaps include 11 validated supports, leaving 33 pending. Metadata annotations do not certify source definitions, global aliases, historical availability or model validity in earlier vintages.
- Quarterly views use exact consolidated date columns and preserve quarter versus half-year/year distinctions. Owner-profit and group-profit stored names remain separate even when the reported numbers agree. Original-publication and Phase 4 readiness remain uncertified; all 19 batches replay.
- Next issuer HDFCBANK needs banking-specific source regime/model evidence. Neither Ind AS nor non-financial accounting may be inferred from the prior APARINDS workflow. Current verification servers are stopped.


## DVMG HDFCBANK banking metadata limits (2026-12-11)

- HDFCBANK's two reviewed rows retain missing stored tags; separate annotations use a bank model and Accounting Standards / Banking Regulation Act / RBI / applicable IRDAI regime, not Ind AS. Consolidated insurance subsidiaries prevent assuming one feature model fits every group component. Model is an explicit research classification; financial comparability remains uncertified.
- Recorded and separately supported model tags stay distinct. Five entities have specialized-model requirements through validated evidence; original stored metadata gaps remain 44, with 13 supported reviews and 31 pending. Coverage ledger counts raw metadata events separately; readiness uses validated frozen views.
- No source-publication or Phase 4 certification. Twenty batches replay; all financial rows unchanged. Temporary browser verification server is stopped. Next queue: KEI preserved-source metadata.


## DVMG KEI metadata and OCR limits (2026-12-11)

- Eleven KEI metadata supports retain all original financial rows/missing fields. Stored gaps remain 44, separately supported 24, pending 20 across POLYCAB/RECLTD/SUZLON. Source definitions, historical identity, original publication, complete history and Phase 4 readiness remain uncertified.
- Revised-Q1 embedded text and ordinary-resolution OCR are unreliable. Admitted review uses source-rendered high-resolution OCR/visual checks; exact render/OCR hashes and recipes reproduce offline. An engine/render output change requires explicit re-review, not silent regeneration. No new values were inferred from corrupted digits.
- All 21 batches replay and browser verification server is stopped. Next: POLYCAB's eight old PDF metadata rows; RECLTD's already recorded NBFC model and prior source-instant annotations must remain distinct from any accounting-regime review.


## DVMG POLYCAB metadata limits (2026-12-11)

- Eight legacy PDF metadata supports do not merge metric definitions or the BSE financial window. Source balance totals include obscured/unlabelled rows; exact reviewed layout and arithmetic are required. All financial rows and missing stored metadata remain unchanged.
- 44 stored gaps include 32 validated supports and 12 pending. RECLTD preserved XBRL has no explicit framework fact; NBFC taxonomy alone cannot establish regime. Suzlon results PDFs need corresponding audit/review framework evidence. Definitions pending 104; historical publication/comparability and Phase 4 remain uncertified.


## DVMG RECLTD regime-only limits (2026-12-11)

- Explicit consolidated PDF note supplies REC framework missing from original XBRL. Seven regime annotations preserve the recorded NBFC model and separate instant scopes; other fields are not labelled reviewed. One revenue value remains unavailable and is not filled by framework support.
- 44 stored gaps include 39 validated supports and five pending Suzlon reviews. Partial claims close only fully covered missing-field sets; metadata support never supplies a missing financial value or certifies comparability. Definitions pending 104; Phase 4 remains unavailable.


## DVMG completed metadata queue and source definitions (2026-12-11)

- All 44 incomplete stored metadata rows have separately validated current-period support; no stored fields are filled. Zero pending metadata reviews does not establish complete financial data, original publication, historical comparability or Phase 4 readiness. REC revenue remains unavailable; annual balance labels still rely on separate instant annotations.
- Source definitions remain a distinct queue: 109 missing stored tags, five validated supports and 104 pending across ten issuers. Every pending row has a preserved PDF route, but bytes/values/metadata do not establish semantic definitions or global aliases. APARINDS annual/quarterly and parent/group endpoints require explicit review.
- Twenty-four admission batches replay. Latest full Python suite 387 passed (271 warnings); browser report servers stopped. No execution restart schedule is configured; use the durable continuation checkpoint after interruption.


## APAR annual definition limits (2026-12-12)

- Source comprehensive-income total differs from printed profit plus OCI by INR 0.01 crore current / 0.00 comparative. Exact difference is retained; no cause, correction or normalization is certified. Definitions do not confer global aliases, owners-only attribution where absent, or uniform feature inputs.
- All financial rows/old definitions remain unchanged. Eleven separate definition supports leave 98 pending; metadata queue remains fully supported separately. Phase 4 and original-publication readiness remain uncertified.


## APAR quarter source discrepancies and NBFC next work (2026-12-12)

- June OCI differs between original Q1 and later Q2 comparative by INR 109.28 crore; cause and normalization remain uncertified. Selected original revenue/PAT agree. A non-selected Q2 sales comparative has corrupt native text and is neither repaired nor used. Current selected-row definitions do not certify every statement cell.
- All 11 APAR definition supports are separate from stored definitions/financials. Total definition supports 16, pending 93; all 26 batches replay and financial rows remain unchanged. Metadata/balance support does not establish historical availability or Phase 4 readiness.
- BAJFINANCE 16-row source plan is not an admission. Financial/non-financial liability unlabelled totals, equity/NCI, signed exceptional items and NBFC loan-driven operating cash flow require their own source diagnostics. Five full original pages inspected; no financing metric is interpreted as industrial-company cash quality.


## December 12, 2026 — Current DVMG coverage limits

- Current working pilot covers a complete named Nifty50 reference population only; broad Nifty500/all-NSE-BSE eligibility and scoring remain incomplete. No market-cap benefit or filter-specific recalculation.
- Specialized bank/NBFC D/G, insurers/exchanges/other-financial fundamentals, governance verification, dilution/corporate-action-certified EPS, supplementary discovery routes and score changes need reliable inputs. They stay explicitly unavailable and companies are retained for research.
- Historical valuation uses three year-end observations, not a daily median. Sparse industry peers withhold valuation features; source-specific definitions and consolidated/standalone scopes are not globally merged. Initial standard scores D37/V13/M50/G32. Primary1 + borderline4 + insufficient38 =43 retained; this is not measured recall.
- Source quote ratios Dec11 versus yfinance prices Dec10 are shown separately. Screener full-analysis HTTP405 persisted, smaller statement endpoints worked; free DalalOS briefly rate-limited. No payments. Historical evidence store unchanged; backtesting deferred by user.


## Current Nifty500 release current-0.3

The earlier50-name pilot is superseded by the local500-record snapshot.495 eligible;IGIL eligibility pending due15-month transition;3 REITs and MMTC not eligible. Provisional percentile reference excludes only unconfirmed eligibility and discloses the gap. Financial D/G and specialized models remain unavailable where inputs are unreliable. Risk-adjusted Momentum is unavailable because Yahoo misses two official special sessions; no price fill. Historical valuation is a three-year-end snapshot approximation, not a daily median. All-India completeness, governance certification and recall are unproven. User explicitly defers backtesting. See current Nifty500 implementation report for actual coverage and checks.


## Current-0.4 discovery limitations

Source-backed improvement routes are provisional, not certified turnarounds. Improved CFO can remain negative and exceptional income can affect PAT; original warnings stay visible. Stage2 is stale; specialized financial improvement signals unavailable. Current queues retain306 including232 insufficient-data records. No measured recall, backtesting or all-India completeness claim.


## Current-0.5 lender coverage

No lender D/G published yet. Current free-source schema lacks capital/LCR and NBFC explicit NPA ratios; most consolidated owners-equity attribution is ambiguous. Free3-year window supplies at most3annual endpoints and cannot establish3-year CAGR. Five broad NBFC classifications corrected; M industry reference fixed across accounting models. See current-lender-input-coverage.json for each missing field. Provider extraction is secondary, not independent filing certification.


## Current-0.6 primary regulatory coverage

Five bankD research scores now publish at85%coverage, superseding the0.5no-bankD state. CAR/LCR references remain only5of26banks and use explicitly labelled regulatory perimeters. Missing owners ROE remains missing; lending G lacks four annual endpoints. KotakPDF403 and SBIPDF/index404 remain unresolved access limitations; no source bytes admitted for them. NBFC and specialized financial coverage incomplete. No validated recall/backtest or whole-document certification.


## Current-0.7 DVMG coverage limits — December12,2026

Regulatory capital10/26 and liquidity11/26 are selected source subsets, not complete bank-risk rankings. Ten bankD publish at85%; owners-equity attribution remains unavailable. FederalD is withheld at70% despite availableLCR because capital is missing. Its official capital link returnedHTTP200non-PDF; this does not prove issuer disclosure absence. BankBaroda saved index is a CAPTCHA verification page, so source stopped; prior unresolved-link wording is superseded. Kotak403/SBI404 remain access issues without admitted bytes or bypass.

Indian Bank LCR is scanned; both reviewed pages use reproducible pinnedOCR with PDF/native/render/OCR/tool/language hashes. A different toolchain requires fresh source review rather than accepting changed extraction. LenderG stays partial with onlythree comparable annual endpoints; no synthetic fourth endpoint or industrial fallback. All scores remain provisional current research, no historical validation/recall certification.


## Current-0.8 lender history comparability

CUB FY2025 issuer note15 explicitly makes FY2024 non-comparable after investment-accounting policy change. Current overlay withholds three cross-boundary Growth inputs; raw observations and FY2026/FY2025 YoY preserved. Four reconstructed FY2023–26 endpoints remain research staging, not a certified homogeneous growth history. Other banks need issuer-specific accounting-policy/merger/perimeter reviews; this one-issuer finding is not silently extrapolated or a certification of peers. Higher partial score after exclusions does not imply improving fundamentals. No new bank standard G scores.


## Current-0.8 lender accounting comparability

CUB's explicit FY2024/FY2025 policy break prevents using its reconstructed four-year figures as a homogeneous growth series. Three crossing-window inputs are withheld with source evidence; latest post-change YoY remains. Its30%-coverage partialG is not a published standard score. Other banks' own policy/restatement evidence remains to be reviewed; CUB's exclusion is not automatically generalized. Overlapping edits were reconciled and current0.8 was independently verified (554Python/41JS-TS/build/browser/source hashes).


## Current-0.9 bank comparability coverage

CUB standalone and YESBANK consolidated now have primary-source accounting-break exclusions. Both Growth scores remain unpublished at30% coverage; their partial numbers are not standard factor scores. Other banks' matching-scope policy and restatement disclosures remain to be reviewed. Four annual labels do not establish comparable histories, and no adjustment is inferred from transition reserve movements. Existing lender Growth history and efficiency gaps remain.


## Current-0.9 YESBANK consolidated policy break

Consolidated FY2025 results note5 resolves the earlier source-scope gap and triggers a separate reviewed exclusion for three cross-policy Growth inputs. Standard G remains withheld at30% coverage. LatestYoY/rawobservations preserved. Other banks remain subject to issuer-specific policy/merger/scope review; peer percentiles are provisional and not independent comparability certification.


## Current-0.10 bank policy review coverage

Four banks have matching-scope primary policy-break claims (CUB,YESBANK,HDFCBANK,ICICIBANK);22banks remain unreviewed. The four G scores stay unpublished at30%coverage. Primary filings also disclose merger/ownership changes; no adjusted history is inferred from those disclosures or transition reserve amounts. Other banks require their own source review before any exclusion. Source-derived partial scores are not certified comparable growth rankings.


## Current-0.11 latest bank comparison limits

The FY2026 ICICI consolidated issuer note makes its latest annual comparison non-comparable; it now has0% Growth coverage and no partial score. The older0.10 claim's statement that latestYoY was preserved describes that release only; the explicit FY2026 annual review supersedes it in current feature explanations. Other banks' unreviewed latest-period growth remains secondary-source research, not a comparability certification. HDFC FY2026 PDF is staged, but native-text absence of a non-comparability phrase does not certify a series. Other accounting-scope/perimeter and specialized financial model gaps remain.


## Staged SBI/Kotak/Axis comparability evidence

Three matching consolidated FY2025 primary reviews are complete but not admitted. Current cross-policy Growth inputs remain provisional pending strict native-date support (SBI/Axis), clean-date or pinned-OCR evidence (Kotak), and latest FY2026 comparison/perimeter review for all three. Kotak standalone page33 cannot be used for group features. Staged evidence does not certify recent YoY comparability or create adjusted histories. Exact blockers and unchanged-active-input checks are in current-next-bank-source-review.json.


### Refresh All provider deadlines and observation dates (2026-12-12)
- Resolved indefinite global-refresh lockouts by isolating/killing/reaping stalled provider steps and continuing the remaining datasets. A failed step remains explicitly reported; successful updates do not imply every source is current.
- Stage 2 and ATH generation still use their existing stock-price caches (observed December 4 and December 8 respectively in the verification). Refresh All does not yet rebuild the full expanded daily-stock price history. Those view dates remain visible; no date is advanced merely because generation ran.
- Macro/Breadth has a larger bounded 300-second allowance due to its multi-provider release-history batch. If the provider fails or the deadline is reached, cached data remains available and a later Refresh All retry is permitted.

- Final browser retry with the separate Macro/Breadth allowance completed all six datasets and released the lock normally. The initial Macro timeout is resolved for the verified run; future provider failures remain bounded and explicit.


## Current-1.0.2 source-only product limits

The functional current-data app is released with explicit coverage.22of501eligibility records remain pending; reference percentiles include475confirmed eligible companies. Complete bank/NBFC risk and comparable NII growth inputs are not supported by the permitted source profile, so D/G remain unavailable for those models; other specialized financial/holding models retain explicit gaps. No industrial fallback or fabricated scores. Four eligibility exclusions and eight severe financial-rule exclusions total12; these rules are research hypotheses, not proven predictions of loss.

Historical PE/PB comparisons are3/5fiscal-year-end observations, not daily medians/percentiles. Screener current financial histories can be revised, and corporate-action/perimeter comparability is not independently certified. Source pledge absence is unknown, not zero. Yahoo calendars are observed sessions, not independently certified exchange completeness; BAGMANEprice download is unavailable and not treated as proof of delisting. Universe identity metadata is frozen locally and membership is not newly certified. Existing271Pandas warnings are nonblocking. Backtesting and return/recall certification remain deferred by user instruction.


### Monthly ATH chart history (2026-12-12)
- Large one-stock ATH charts request ten years but show only available observed history for newer listings, with actual dates below the chart. A prior ATH older than the ten-year window is labelled outside the window. Prices retain the existing unadjusted ATH cache basis and December 8 observation date; extending the display does not download newer stock prices. Stage 2 and India RRG chart sizes/windows are unchanged.


### Stage 2 display window (2026-12-12)
- Stage 2 prices/SMA show up to five years; volume spikes deliberately show only the last year on that same axis. Newer listings retain their shorter observed history. Tooltips show real dates and the distinct requested windows. Legacy trend1y JSON keys are retained for compatibility but carry explicit years metadata. Extending charts does not make the cached stock-price observations newer.


### Resolved: stale stock caches after Refresh All (2026-12-13)
- Supersedes the December 12 limitations that Stage 2/ATH/stock breadth only rebuild old prices. Refresh All now downloads current stock observations first and rebuilds dependent datasets afterward. Verified all core market datasets through December 11, the latest completed weekday session. CGCL now qualifies for Stage 2 with current source prices.
- Remaining provider exceptions are explicit in Data status: BAGMANE has no latest quote; CLEANMAX, CMPDI, HEGRAPHITE, VAML, VEDPOWER, VISL and VOGL have unverified revised histories. Original observations are retained; they are not described as current.
- FRED/OECD Indian credit growth (April 2026) and India CPI (March 2025) still expose older observations and are marked stale. Normal weekly/monthly/annual release lags are shown separately. This refresh does not manufacture newer releases or certify inaccessible/revised histories.
- Data status uses a conservative latest-weekday close target; exchange holidays are not inferred and are disclosed in the panel. Trendlyne DVM and DVMG Research retain their separate collection dates/workflows.

### CGCL business-change pilot (2026-12-13)
- Available for CGCL only, using a fixed consolidated financial snapshot through September 2026 retrieved December 13. Market Refresh All does not recollect these fundamentals; the panel shows its snapshot date and source. Expansion to other companies and automated financial refresh are intentionally pending review of this one-stock example.
- These are observed business changes, not verified causes of Stage 2 entry. Reported profit growth is not normalized for exceptional items; financing margin is not NIM. Rising gross NPA is a QoQ warning even though its YoY comparison can improve. No debt/ROE/ROCE improvement is asserted without supporting comparable data.

### CGCL positive TTM sample revision (2026-12-13)
- Supersedes the pilot’s warning cards: this panel intentionally displays positive changes only for shortlisting, not a complete financial assessment. Uses the latest four quarters present in the dated source snapshot, ending September 2026; TTM does not imply live financial data. Financial collection remains separate from market Refresh All. Profit is reported rather than exceptional-item normalized, and financing margin is not NIM.

### Manufacturing positive-TTM pilot (2026-12-13)
- Force Motors is the sole manufacturing example; CGCL remains the lending example. Both use dated consolidated quarterly snapshots through September 2026, not automatic market Refresh All financial collection. Only positive screening highlights are displayed. Force Motors profit is reported PAT and may reflect other income/tax changes; no recurring-profit claim or reason for technical Stage 2 entry is inferred. Debt reduction/ROCE were not added without comparable supporting observations.

### Supersedes computed pilot fundamentals: source-reported ratios (2026-12-13)
- Force Motors and CGCL panels now use only Screener-reported ratios/comparisons. Force Motors’ exact 16.4%/27.2% are evidenced by the user’s Screener screenshot; public growth tables show rounded equivalents. Screener’s internal profit-growth adjustments have not been independently reconciled. No independent reconstruction is substituted.
- Annual ROCE and quarterly margin observations carry distinct periods despite TTM growth; preserved older computed-pilot entries describe historical work, not the active display. Both source snapshots remain dated rather than automatically recollected by market Refresh All. See FUNDAMENTALS_DATA_POLICY.md.

### Stage 2 fundamentals: rollout complete, source coverage partial (2026-12-13)
- The panel now supports all Stage 2 rows, but collection reached 84 usable snapshots out of 477 Stage 2 matches before Screener returned HTTP 429. 3 additional attempts were unavailable (including mixed/unsupported financial periods); uncollected stocks remain explicitly awaiting Screener data. No substitute numbers or other provider are used. Older financial results and failed-refresh retained data have separate labels.
- The collector is paused until at least 15:04 IST December 13. Refresh All can resume after cooldown; repeated clicks during cooldown make no provider calls. New request pacing is persisted at 10 requests per rolling minute with six-second spacing, including redirects/fallbacks. Longer provider Retry-After is honored. Do not claim all fundamental data is refreshed while this gap remains.
- Source public tables may show rounded growth; Force Motors keeps the user's exact source screenshot precision only for matching September 2026 consolidated ratios. No precision is inferred for other stocks, and no screenshot values are carried into a later quarter. Statement basis/period/identity gaps remain unavailable rather than relabelled. Comparison thresholds are shortlisting rules, not evidence that fundamentals caused Stage 2 entry.
- Supersedes earlier notes that market Refresh All cannot recollect fundamental pilots: it now starts/resumes background source collection. Trendlyne DVM and DVMG Research workflows/evidence remain separate and unchanged.

### ChatGPT analysis handoff scope (2026-12-13)
- Saved Stocks prepares a prompt and opens the user’s existing ChatGPT account. The user must paste/send it in a chat where Screener.in MCP is enabled/available. The dashboard does not execute ChatGPT inference or display an already-generated AI summary. If MCP is unavailable there, the prompt requires an explicit limitation rather than fabricated evidence.
- Prompt context is a dated dashboard snapshot, frozen when opened; current fundamental evidence must be verified through Screener MCP. Only the selected stock is included. Source shortages, stale DVM, unavailable/partial rotation and source financial-basis gaps remain explicit. The prompt requests provider pacing, while ChatGPT’s own scheduler/connection controls its actual tool calls; the local collector’s enforced quota remains independent.

### Recent Stage 1 → Stage 2 screening (2026-12-13)
- “Recent” means entry within the last five observed market sessions, including the latest session. It is not calendar days or simply a low Stage 2 day count. The previous classification must be observed immediately before the current consecutive Stage 2 run. Unknown origins (including a run reaching the 252-session classification window boundary), unavailable market calendars and older quote dates are excluded.
- This uses the existing computed stage definitions and observed-price history, not a separate claim of an independently confirmed Weinstein transition. Rules, source price dates and fundamental collection remain unchanged. Custom imports receive transition metadata when analyzed by the updated local API; older saved/imported payloads without entry evidence do not qualify until reanalyzed.

### Refresh All audited after response-lock fix (2026-12-13)
- Live six-job refresh finished in 285 seconds and released its running lock before sending the large response. Failed/slow response delivery no longer leaves completed provider work locked. A second concurrent refresh is rejected without spawning duplicate jobs.
- Job completion does not mean every provider observation is fresh: two macro series remain stale (India private non-financial credit April 2026; OECD/FRED India CPI March 2025), and eight stock-provider exceptions remain partial. Source dates and warnings are preserved. The core India/World RRG, Stage 2/ATH prices, price/phase/breadth and cash-flow observations verified through December 11.
- Screener fundamentals are a separately paced background queue, not part of the six synchronous job completion count. At final audit 351/477 Stage 2 source snapshots were present; remaining/mixed-basis/unsupported source data stays unavailable. This supersedes the earlier 15:04 cooldown snapshot: collection has resumed under the same persisted maximum of ten requests per minute. Trendlyne DVM still has its own collection/login status.

### Stage 2 pagination preference (2026-12-13)
- One stock per page is intentional across Stage 2 screens/imports regardless of viewport height. Use Previous/Next to browse the filtered list. Saved Stocks pagination remains adaptive. No data collection or screening criteria changed.

### Stage 2 enlarged single-stock layout (2026-12-13)
- Stage 2 uses available result height for a large chart below the stock metadata, with a DVM/fundamental rail. Five-year history and recent-one-year spike window remain unchanged; shorter/missing source histories retain their labels. Verified no document overflow at 770×805. Extremely short/small viewports can still need more room for all global navigation, filters and source-status messages.

### Consolidated-only fundamentals supersede standalone fallback (2026-12-13)
- Standalone source pages, including redirects and old cache entries, cannot supply the positive-fundamental panel. Missing verified consolidated statements remain unavailable. Raw historical snapshots are preserved. This supersedes previous documentation allowing a labelled standalone fallback.
- 360ONE screenshot comparison used standalone figures; active dashboard uses verified consolidated TTM growth of 29% sales and 11% profit to September 2026. Shared Screener links now open the matching consolidated basis. ChatGPT handoff explicitly requests consolidated evidence.

### All Stage 2 TTM growth audit (2026-12-13)
- All 477 current Stage 2 rows were checked. 429 have verified consolidated Screener snapshots retrieved December 13; no displayed growth mismatches against source TTM tables were found. Two Force Motors values retain explicitly documented source screenshot precision where the public tables round. Six source ratios are absent and 96 are non-positive, so they are correctly omitted from the positives panel.
- 48 stocks cannot be certified: 47 have recent quarters marked standalone/mixed basis and one lacks a reported quarter. Keep those consolidated fundamentals unavailable; do not infer values or substitute standalone statements. This source-snapshot audit is not a claim of a new live page fetch for all stocks. Audit reports include each stock's source URL, retrieval date, period, source values and displayed-positive status.

### Free TradingView widget trial: 360ONE only (2026-12-13)
- NSE:360ONE was explicitly blocked inside the free hosted widget, despite existing on TradingView's main website. A verified BSE listing loads as BSE_EOD:360ONE. Chart is labelled BSE end-of-day; displayed NSE screener price may differ. No silent exchange/data substitution for screening calculations.
- Five-year widget range uses weekly bars, not daily. The attempted 200-day moving-average configuration was ignored; removed rather than claiming the SMA loaded. Widget has ordinary volume, not the dashboard's spike-only/Pine overlay. Use local chart to retain daily 200-SMA and recent-one-year spikes. Toggle remains available for comparison. Other stocks/Saved Stocks keep local charts.

### TradingView trial removed (2026-12-13)
- Supersedes the previous pilot note: user chose local charts only. No TradingView widget or external chart-loading script remains; ordinary external links are retained.

### Compact Stage 2 controls and responsive chart canvas (2026-12-13)
- Filters/timeframes stay visible in a single responsive panel. Collector status is concise; hover for full messages. DVM login and source coverage/cooldown remain accessible. Source dates and stale/missing indicators remain in the stock details.
- Local chart dynamically sizes its SVG coordinates to the available screen area. Verified no document overflow at 770×805 and 1440×850; extremely small/short screens may still need more room for all filters and warnings. No external chart embed was reintroduced.

### Screen-switch spacing fixed (2026-12-13)
- Recent Stage 1 → 2 no longer inserts explanatory text into the filter grid or expands the page heading. Criteria are shown by the Screen dropdown, with the five-session/current-quotes explanation in its label tooltip. Verified equal chart dimensions for the same stock before and after switching.


## 24-12-2026 · Live VLRT data coverage

- The broad terminal refresh timed out. The successful market-risk observation on 21-12-2026 and older official liquidity/flow observations remain dated in the live screen while stock prices are current through 24-12-2026.
- Screener.in valuation coverage is still limited by verified consolidated availability, peer counts and month-end valuation history. Check dates identify attempts. An attempted name may still have no usable valuation. Keep provider pacing and cooldowns, and recompute the screen after verified data lands.

## 24-12-2026 · VLRT P/B coverage

- The live peer-group verification snapshot had 332 stocks assigned P/B and zero usable current P/B multiples. The Value breakdown shows unavailable peer groups. Qualification still depends on the verified consolidated inputs and existing requirements for real estate evidence.
