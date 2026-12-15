# Current Nifty500 source release — December 12, 2026

Model current-0.3 is active locally. Backtesting is deferred by the user. This is a bounded provider-supplied Nifty500 candidate universe, not an all-NSE/BSE census or certified index history.

500 input records: 495 confirmed eligible, four not eligible, one pending. Three REITs are non-company securities; MMTC's reported annual operating revenue is below ₹100 crore. IGIL's latest report spans 15 months; its last comparable 12-month annual report is stale. IGIL remains in the insufficient-data queue, with no zero scores or eligibility inference from annualization. The local-only HEGRAPHITE ISIN was separately verified as a recently listed identity outside this provider's current Nifty500 membership; it is not joined to a predecessor.

All 495 confirmed eligible companies are used in their appropriate reference populations. One unresolved record is visibly excluded from percentile references and retained for research. Published scores are therefore labelled **provisional_reference**. `require_complete_eligibility_reference=true` can instead withhold every score until all eligibility records are resolved; the current explicit policy permits research scores over the complete confirmed-eligible subset. This is not a dashboard filter or silent missing-company exclusion.

Published scores: D362, V292, M389, G328. Initial five OR patterns produce 15 primary candidates, 19 borderline, 253 insufficient-data, 209 not shortlisted and four ineligible. Combined retained research queues contain 287 unique records. No recall, future-multibagger probability or optimal shortlist-size claim.

## Source acquisition and safeguards

- Complete membership was fetched in two cursor pages. Metric-range queries returned only 496 distinct records despite a 500-match count. Four missing records were explicitly supplemented with matching ISIN quotes/profiles. No stock was silently dropped based on the range query.
- Five preserved Screener MCP response kinds for all 500 records: annual P&L, raw balance sheet, cash flow, ratio history and quarterly results. Ten newer explicit standalone sets recover stale or nonstandard consolidated series. Selection uses the newer annual reporting series; every component must retain the same financial basis. Old consolidated bytes remain preserved.
- Financial-business income for all 85 provider-tagged financial records uses an explicitly labelled annual total-income source and matched current ISIN/symbol. Newer/available standalone income is identified separately; no claim is made that an empty provider response proves an issuer has no consolidated reports.
- Industrial leverage now requires explicit raw capital, reserves and borrowings, positive equity and nonnegative borrowings. Missing components are not zero-filled. Ratio cells explicitly flagged by the source are withheld individually. Quarter acceleration requires an actual preceding quarter. Stale/future-dated feature periods are withheld.
- Free yfinance data provides 499 nonempty histories, ending December 10. BAGMANE has no price history in that response and is a source-labelled REIT; no delisting conclusion is drawn. Official Nifty50 TRI is retained through December 11. Relative returns use matched dates and a consistent dividend-aware basis, ending December 10.
- Yahoo lacks the official February 1 and November 8 special-session observations. The 252-session risk-adjusted feature is unavailable; no prices are filled. The 80% applicable-weight coverage rule determines which other Momentum scores can be published. Missing industry peers remain explicit.
- Historical valuation uses three source-reported fiscal-year-end chart observations, not a daily three-year median. Underlying chart-point dates are not returned by the MCP, so exact timestamp certification is unavailable. PEG uses reported historical EPS growth as a proxy, not a forecast or certified sustainable-growth estimate.

## Local use and reproducibility

Saved source files and output datasets stay in ignored `data/dvmg/current/`. Acquisition reuses the configured local Screener MCP, preserves its pacing, stops on access/rate challenges, archives earlier attempts/runs, and skips successful files. An exclusive acquisition lock prevents duplicate jobs; scoring refuses an actively mutating batch. Before/after source manifests prevent publishing a mixed build. Dated score snapshots are retained. The active pointer verifies the selected snapshot hash and activation checks source manifests.

The dashboard reads saved data only. Independent filters/sorts retain frozen percentiles; pagination limits rendering to 50 rows. It shows source/period/weight/contribution explanations, raw unscored metrics, unavailable financial submodels, exact qualification gaps, ineligibility reasons, source confidence, stale technical context and separately dated RRG-style/Stage2/ATH data. No combined score exists.

Verification: Python470 passed (271 existing warnings), JS/TS41 passed, build passed; browser verified the 500/495 counts, provisional reference warning, pagination, IGIL pending, TCS TRI/coverage/missing-risk explanation, primary and ineligible filters, with no console errors. Historical evidence database remains byte-identical to SHA256 `70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603`.

## Remaining current-data work

Source-supported recovery/improvement routes are the next bounded increment. Specialized financial D/G, external capacity/order-book/transformation evidence, reinvestment-efficiency verification, governance certification, daily historical valuation, comparable score-change history and broad all-NSE/BSE coverage remain incomplete. No paid purchase or public deployment occurred. Historical research remains deferred.


## Current-0.4: source-backed OR discovery routes — December 12, 2026

Added four provisional discovery routes without changing factor definitions or score weights:

- Financial turnaround: adjacent comparable annual PAT changes from negative to positive, CFO increases, ROCE and operating EBIT margin increase, and raw debt/equity declines or explicit equity is restored. Nonfinancial models only. No D/V/M/G threshold or conventional CAGR requirement. Improved CFO need not yet be positive; original warnings remain visible.
- Emerging quality: D≥50, G≥85 and improving ROCE. Cash conversion remains a separate observation rather than an unsupported universal gate.
- Exceptional individual strength: twelve-month market-RS feature percentile≥85, positive raw market and industry RS, plus improving ROCE or positive quarterly revenue acceleration. No sector RRG gate; financial models remain unavailable for the fundamental-improvement predicate.
- Stage2 growth: D≥60, G≥65, M≥75 and independently fresh Stage2 evidence. Saved December4 Stage2 data is stale on December12, so this route has no current confirmed matches.

500 records:495 eligible /4 not eligible /1 pending. Queues:59 primary,15 borderline,232 insufficient,190 not shortlisted,4 not eligible. Pattern memberships overlap:48 exceptional strength,15 earnings acceleration and5 turnaround (ITI,PFOCUS,PVRINOX,STLTECH,WOCKPHARMA); emerging quality and fresh Stage2 have zero matches. Total retained research candidates306 including insufficient-data records; do not describe59 as the complete retained research universe.

Every published and partial D/V/M/G value, coverage and feature percentile is unchanged versus the frozen0.3 release. Family-contribution floating-point summation can differ at machine precision across interpreter runs. Unscored adjacent-period observations preserve both raw values, dates and statement scope; the dashboard displays the evidence and met/not-met/unavailable signals. Config is embedded in the snapshot and separately archived. Default builder derives its bounded-universe label from record count rather than incorrectly using the old50-name pilot label.

Checks:478 Python passed (271 existing warnings),41 JS/TS passed; build/browser acceptance recorded in the continuation checkpoint. Historical evidence database SHA256 remains70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603. No new provider requests, historical backtests, paid services or public deployment.

Next: specialized current financial model input coverage review and source-supported bank/NBFC features. External transformation/reinvestment/cyclical demand routes stay deferred. These current screening rules have no measured recall or predictive certification.


## Current-0.5: accounting-appropriate lender inputs — December12,2026

64 source sets preserved under ignored `data/dvmg/current/nifty500/lenders/`:57 have3 annual endpoints,2 have2,5 have1. Free history clipping is respected; no paid upgrade or inferred fourth endpoint. Sixty additional connector calls completed at10-second pacing, with four seed sets (one fresh HDFC probe and three previously saved full responses). The initial field-validation probe was rejected for an unsupported field and was corrected; no source figure was guessed.

Exact current ISIN/symbol, INR, annual12-month duration, contiguous dates, reporting scope, balance as-of, filing/evaluation dates and positive average-balance denominators are checked. Owners ROE is withheld when consolidated owners attribution/equity is ambiguous. Explicit NPA ratios retain percent-to-fraction units; Stage3 values do not become NPA by alias. Provider-stale inputs are withheld. No industrial CFO/ROCE/leverage substitute enters lender scores.

Five source-supported model corrections:ABCAPITAL/CHOLAHLDNG investment companies and JMFINANCIL holding company →other_financial; ANGELONE/MOTILALOFS stockbroking →broker. Result26banks/33lendingNBFCs. D partial values available26/29; G partial values25/29 respectively. No bank/NBFC D or G is published: capital/liquidity disclosure and/or NPA/attribution remain incomplete; four annual endpoints needed for mandatory three-year NII growth are unavailable. Coverage thresholds are unchanged. Recent G uses annual NII/PAT YoY and annual acceleration, explicitly not quarterly; operating-efficiency improvement stays missing rather than calling NII/income NIM.

Momentum industry return peers now use all eligible same-industry/same-return-date companies across accounting models. This fixes unintended dependence on fundamental classification. M values change with this corrected peer reference; raw prices and market-RS anchors do not change. Two formerly published V values disappear after broker reclassification; nonfinancial D/V/G numeric values remain identical.

Current published counts:D362/V290/M400/G328.500records/495eligible/4ineligible/1pending. Queues59primary/15borderline/232insufficient/190not-shortlisted/4ineligible; total retained306. No combined score or measured recall claim.

502Python tests,41JS/TS tests and production build passed. Browser verified0.5, HDFC D55%/G55% partial explanations, exact three-endpoint/free-history warning, source statement basis, Bajaj Finance D25% with no Stage3 alias, corrected broker rows, restored full500 view and no consoleerrors. Active pointer/source manifests verified. Historical DB remainsSHA70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603. Raw input coverage and missing reasons are recorded in `research/dvmg/reports/current-lender-input-coverage.json`.

Next: primary free bank regulatory capital/liquidity disclosures and scope-bound inputs; issuer filings are needed beyond the current connector schema. Specialized insurance/AMC/broker/holding models and fourth comparable annual endpoints remain unfinished. Backtesting remains deferred.


## Current-0.6: reviewed primary bank capital/liquidity disclosures

Advanced automatically after the current-0.5 acceptance gate. Ten primary regulatory cells across HDFCBANK,ICICIBANK,AXISBANK,IDFCFIRSTB,INDUSINDBK were visually reviewed on complete table pages, plus two scope pages. Source dates are September30,2026. Official PDFs, native text and reviewed PNGs are frozen under ignored `data/dvmg/current/nifty500/primary/`; exact claims are pinned by SHA256 in versioned methodology config. No search snippet became a factor input.

The offline adapter reconstructs native PDF text; verifies PDF/text/render hashes, exact current identity, reviewed row, percentage-column count/index, source date anchor, percent-to-fraction units, measurement basis and fresh reporting date. Changed inputs, duplicate/mismatched claims or unexpected rows/columns stop reconstruction. Capital uses disclosed total CAR/CRAR, not Tier1/CET1 or a minimum requirement; LCR uses the explicitly disclosed quarter daily average, not an instant observation. Regulatory standalone, consolidated and explicitly dual-scope declarations remain visible. Regulatory scope is not aliased to financial accounting consolidation and no arithmetic combines different perimeters.

This is a selected disclosure sample:CAR/LCR reference5of26banks. Applicable percentiles use the existing minimum5valid rule and display the subset warning; coverage threshold80% and feature weights are unchanged. Five banks now have research D at85%coverage; the missing owners-ROE feature remains missing. These are provisional relative scores, not complete bank-risk rankings or compliance/governance certification. No new financial G score is published without the required fourth annual endpoint. NBFC capital/NPA/liquidity gaps remain.

Published counts:D367/V290/M400/G328;500records/495eligible/4noteligible/1pending. Primary59/borderline15/insufficient232/not-shortlisted190/ineligible4, totalretained306. Relative to0.5 all500V/M/G numeric values are identical and only the five bank D publications change. Historical evidence database SHA70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603 remains unchanged.

Acceptance:521Python tests (271 existing warnings),41JS/TS tests, production build, actual ten-cell offline reconstruction and browser verification pass. Browser shows current0.6,HDFC D85%coverage, 5/26reference warning, Sept regulatory dates/primary links, IDFC standalone CAR versus explicitly dual-scope LCR, and full500view restored with no console errors. Active snapshot and source manifests verified. Source checks: `research/dvmg/reports/current-primary-regulatory-checks.json`; lender coverage report updated with archived0.5copy.

Access issues preserved:Kotak official LCR download HTTP403; SBI indexed LCR and corporate-governance index HTTP404. No blocked source bytes or search-cache text admitted, no challenge bypass. Bank of Baroda index did not yield a resolved current PDF link in this read; no data absence inferred. DalalOS free-account notice436/500used; no upgrade/purchase. Future expansion should use free issuer documents and preserve source limits.

Remaining:broader26-bank regulatory coverage, NBFC source-defined NPA/capital/liquidity, fourth comparable annual endpoints and recent quarterly lender inputs; insurer/AMC/broker/holding models and external business signals. Current methodology remains provisional, with no backtesting or recall certification.


## December 12, 2026 — current-0.7 bank disclosure expansion

Activated 21 reviewed regulatory cells across 11 banks: capital adequacy10/26 and liquidity11/26. Added RBL, PNB, Indian Bank, Canara and Union Bank capital/LCR pairs, plus Federal Bank LCR. Ten bank D scores now publish at85% coverage; total D372/V290/M400/G328. Universe500/495eligible/4ineligible/1pending; queues59primary/15borderline/232insufficient/190not-shortlisted/4ineligible unchanged.

Exact PDF/native-text/render hashes and reviewed row, column, scope and reporting-date bindings reconstruct all21 cells offline. New extraction checks handle explicit bare-percent labels, repeated scope blocks, numeric dates and pinned OCR of visually reviewed scanned pages. Indian Bank LCR date/value pages reproduce with pinned Tesseract/Poppler/English data; dashboard labels scanned-source OCR. Canara currentQ2 is fourth percentage cell115.96, distinct from priorQ1115.25. RBL June2026 capital infusion carries a comparability note. Regulatory bank/group perimeters remain independent from accounting scopes.

529Python tests,41JS/TS tests and production build pass. Offline release audit confirms all V/M/G and nonbankD inputs/scores/percentiles unchanged; family sums agree at12 decimals (floating summation order), display-universe label changed only. Historical evidence.sqlite SHA70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603 unchanged. Browser checked0.7, Indian Bank85%/OCR/scope/10-11of26 warning, Federal70%withheldD, full500viewrestored with market-cap descending and no consoleerrors. Sources/config pinned and activation manifest passed. No backtests, payments or historical admissions.

Report: `research/dvmg/reports/current-primary-regulatory-checks.json`; repeat with `python3 scripts/audit_dvmg_current_regulatory.py --directory data/dvmg/current/nifty500 --previous data/dvmg/current/nifty500/releases/current-0.6/snapshot.json`.


## December 12, 2026 — current-0.8 accounting comparability protection

Verified the reconciled active release against frozen0.7. CUB's FY2025 annual report note15 explicitly identifies an April1,2024 investment-accounting change and says FY2024 is not comparable. The hash-pinned primary review now withholds three cross-boundary Growth inputs (NII/PAT acceleration and NII consistency), retaining their reported values, source link and review date. Latest FY2026/FY2025 YoY remains available. CUBG stays unpublished with30%coverage; other bankG partial percentiles adjust to the valid reference. All500DVM/nonbankG and allpublishedG scores, eligibility and research queues stay unchanged. Four reconstructed primary endpoints are not certified as homogeneous growth history.

Acceptance:554Python/41JS-TS tests, production build, actualsource/config/manifest/activeSHA checks, currentcomparabilityaudit and browser passed. Browser checked CUB's three exclusions, preservedYoY and issuerPDFpage177link; full500viewrestoredmarketcapdescending, noerrors. D372/V290/M400/G328;59primarycandidates. HistoricalDBSHA70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603unchanged. No backtests, payments or historical admissions.

Evidence: `research/dvmg/reports/current-comparability-checks.json`, `current-primary-cub-history.json`; repeat with `python3 scripts/audit_dvmg_current_comparability.py`. Next bounded review checks other banks' own accounting-policy disclosures without generalizing CUB's finding.


## December 12, 2026 — current-0.9 consolidated comparability protection

Reviewed the complete YES BANK official NSE filing page20, notes3–5. It explicitly binds the investment-accounting change and previous-year non-comparability warning to the consolidated Group, matching the saved annual inputs. Added a pinned consolidated claim with an explicit source scope anchor; standalone claims cannot exclude consolidated inputs or vice versa. CUB's reviewed claim and all prior observation bytes are preserved.

Only YESBANK's NII acceleration, PAT acceleration and NII consistency are newly withheld. Original calculated values and observation periods remain visible with a source link and review date; latest FY2026/FY2025 YoY stays available. YESBANK Growth remains unpublished at30% coverage. Bank partial Growth percentiles rerank; all500 D/V/M, nonbankG, every publishedG score, eligibility and queues are unchanged. Counts remain D372/V290/M400/G328 and59 primary research candidates.

Acceptance:555 Python tests,41 JS/TS tests, production build, offline source reconstruction/release comparison, frozen config and activation manifest, and browser checks passed. Browser verified0.9, YESBANK's three exclusions, consolidated basis,30% withheld score, preserved recent YoY and official page20 link. Full universe view restored; no console errors. Historical evidence.sqlite SHA remains70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603. No backtests, payments or historical admissions.

Repeat the release check with `python3 scripts/audit_dvmg_current_comparability.py --previous-version current-0.8 --changed-symbol YESBANK`. The0.8 snapshot/claim inventory and report are archived. Config SHA37ae6e4391473964f2140ce097cad6bdf121d00aef28c1e9b219493640b98e07. Future banks require their own matching-scope primary evidence; this finding is not automatically generalized.


## December 12, 2026 — current-0.10 HDFC and ICICI comparability protection

Added two independently reviewed consolidated claims from official NSE FY2025 filings (PDFpage14 in each). HDFC discloses non-comparable investment income/profit under the April2024 framework, with group/insurance scope qualifications. ICICI's consolidated note3 explicitly states previous periods are not comparable, with insurance subsidiary exceptions. Six cross-boundary Growth observations are conservatively withheld, retaining calculated values, dates, issuer links and review dates; latest FY2026/FY2025 YoY remains available. Existing CUB/YESBANK claims and prior source bytes are preserved exactly. HDFC and ICICI G remain unpublished at30% coverage; all500DVM, nonbankG, every publishedG score and research queue membership are unchanged. Counts D372/V290/M400/G328;59primary/15borderline/232insufficient/190not-shortlisted/4ineligible.

555Python/41JS-TS tests, production build, offline release audit, frozen config/source manifests/activation and browser pass. Browser verified0.10, both30%-coverage explanations, three exclusions each, preserved raw values, available recentYoY and officialpage14links; full500universe/marketcapdescending restored, noerrors. HistoricalDBSHA70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603 unchanged. No backtests/payments/historyadmissions.

Repeat: `python3 scripts/audit_dvmg_current_comparability.py --previous-version current-0.9 --changed-symbol HDFCBANK --changed-symbol ICICIBANK`. ConfigSHA64a3eb2788a976ee9bfcbaa4a373458b05bc6f815e6f8c32e27f4afa22775421. Bank review inventory generated for all26banks: four reviewed policy breaks,22unreviewed; unreviewed is not evidence of a break. Next primary source reviews are prioritized by market cap in `current-bank-comparability-inventory.json`.
