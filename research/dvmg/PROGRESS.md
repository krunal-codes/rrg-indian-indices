# DVMG project progress

Last updated: December 11, 2026 (India).

## Completed

- Preserved the complete project brief in `DVMG_PROJECT_PROMPT.md` and linked it from `AGENTS.md`.
- Phase 0 repository/data audit and proposed integration architecture documented in `reports/phase-0-platform-audit.md`.
- Added read-only, standard-library input inventory script and generated its report.
- Baseline Python tests: 129 passed. JavaScript/TypeScript tests: 41 passed. Production build passed.
- Phase 1 official documentation/pricing/rights review, free-source investigation and public schema/archive probes.
- Prepared the ten-company free-first pilot plan, budget, credential requirements and evidence acceptance criteria.

## Current phase

Phase 3 is authorized and its first bounded SQLite evidence-store increment is implemented.
See `reports/phase-3-evidence-store.md` and `reports/phase-3/store-validation.json`.
It imports 109 selected financial facts, 300 separate XML revision facts, two membership snapshots
and event/price/quarantine evidence. Strict observed-availability cutoffs, append-only records and
deterministic rebuilds are verified. Zero records have certified original-publication availability.
Schema v2 now supports conflict-aware queries and timed revision relationships. The next
bounded Nifty 100 feasibility audit is complete: 105 adjacent-date identities, five issuers
with financial candidates and 104 with symbol-price candidates. See
`reports/phase-3-query-views.md` and `reports/phase-3-nifty100-feasibility.md`.
The ten-name filing sample now has nine FY2026 periods on explicit bases, two
primary identity checks and seven exact BSE numeric matches; no DB facts admitted.
VAML's pre-demerger/no-operation notes require distinct business scope. See
`reports/phase-3-filing-sample.md`.
UNITDSPR retry and eight remaining originals are now preserved: all ten sample
identities checked, 53 additional exact numeric pairs and three unavailable pairs.
See `reports/phase-3-exchange-verification.md`; no new DB facts admitted.
The subsequent reviewed admission is complete: 60 values and three unavailable
fields were added. Current store has 172 financial observations (169 numeric),
with all legacy evidence retained and zero original-vintage certification. See
`reports/phase-3-reviewed-admission.md` for the current digest and audit command.
The identity-event follow-up adds three VAML claims and one missing-source issue.
It distinguishes issuer assertions, exchange announcements and stale candidate
support; no historical validity interval or join permission is certified. See
`reports/phase-3-identity-events.md` for the latest digest and current-store audit.
The listing circular is now recovered from its official ZIP; four original daily
files verify sampled BE/EQ identities. Six appended event records retain the old
missing-source issue and link its recovery. See `reports/phase-3-series-sessions.md`
for the latest digest and audit; continuous validity/publication remain uncertified.
The June 15–30 reviewed calendar plan now has 11/11 original daily observations,
with holidays/weekends explicit and an exact local-only identity resolver. Nine
new events were admitted. See `reports/phase-3-session-window.md` for the latest
digest/audit; historical backtests and execution remain disabled.
The renamed-issuer check now retains LODHA's legal and exchange-name dates
separately, four exact original daily labels and an ambiguous old-name lookup.
See `reports/phase-3-renamed-issuer.md` for the latest digest/current-store audit.
Current checks and gap reporting are consolidated in `scripts/check_dvmg_phase3.py`.
The ledger has 18 financial issuers: 13 candidate matches in the 105-identity
cohort and five supplementary issuers; 92 cohort identities lack financial
observations. See `reports/phase-3-coverage-ledger.md`; no Phase 4 readiness claimed.
The KEI publication probe is now recorded: stable recaptured bytes/metadata,
untrusted HTTP/filename clocks and a scoped empty archive index. No certification
was granted. Current check replays six batches; see `reports/phase-3-kei-publication-lineage.md`.
The bounded TCS consolidated FY2024–26 acquisition audit now verifies 21 selected
values against three exact BSE sources. Fourteen later-comparative checks remain
unavailable; no database admission or publication certification. The consolidated
check reconstructs this candidate window too. See `reports/phase-3-tcs-financial-window.md`.
That TCS window is now admitted with 16 new facts and five timed support updates
to existing FY2026 facts, plus one reconciliation event. Current store: 188
financial observations; seven batches replay successfully. Existing rows/clocks
remain unchanged and publication/comparability remain uncertified. See
`reports/phase-3-tcs-admission.md` for current counts and reproducible checks.
The scoped TCS reconciliation view now displays all 21 reviewed values with
stored names/definitions and dated evidence. Two local name aliases and five
unrecorded legacy definitions remain explicit; review details are hidden before
admission and original-vintage mode remains empty. Conflicts/supersession withhold
values. See `reports/phase-3-tcs-reconciliation.md`; database digest is unchanged.
The five legacy TCS FY2026 line-item definitions now have a separate candidate
source review, backed by visually checked PDF pages and exact BSE contexts.
Cash-flow subtotals differ by presentation but reconcile to the same net endpoint.
Claims are not yet admitted; old definitions and query behavior stay unchanged.
See `reports/phase-3-tcs-definitions.md`; historical comparability remains uncertified.
Those five definition claims are now admitted as separate timed events. The
view displays them beside unchanged legacy definitions, withholding them before
this later admission. Financial observations remain 188; eight batches replay.
See `reports/phase-3-tcs-definition-admission.md` for current counts and digest.
The second-issuer Polycab FY2024-FY2026 source audit now matches 21 values across
three BSE originals. Seven FY2026 values/bytes match existing reviewed evidence;
three stored balance-sheet duration labels need separately timed instant-scope
review. Fourteen earlier-period values remain candidates, with no DB mutation.
See `reports/phase-3-polycab-financial-window.md` for the bounded admission plan.
The Polycab window is now admitted: 14 earlier-period facts, three timed scope
claims and one window event, with seven unchanged FY2026 rows receiving late
support. The view shows stored and reviewed source scopes separately. Current
store: 202 financial observations, nine replayable batches. See
`reports/phase-3-polycab-admission.md` for the current digest and verification.
The cross-issuer readiness matrix now covers 19 visible pilot entities/18 financial
issuers: 44 observations lack required scope metadata; 109 lack stored definitions
with five separately supported; 27 balance-scope candidates have three validated
annotations, leaving 24 pending across eight issuers. Two reviewed three-period
windows remain incomplete for Phase 4. Next bounded scope review: `pilot:BSE`.
See `reports/phase-3-readiness-matrix.md`; no database mutation or provider calls.
BSE's three exact XML instant contexts have now been reviewed and admitted as
separately timed scope events. All 202 financial rows stay unchanged. Matrix:
six validated instant supports and 21 pending balance reviews across seven
issuers; next bounded item is `pilot:IDEA`. Ten batches replay; see
`reports/phase-3-bse-scope.md` for the latest digest and current-store audit.
IDEA's three exact inline-XBRL instant contexts are now separately supported,
including unchanged negative owners' equity. All 202 financial rows remain
unchanged. Nine validated instant supports leave 18 pending reviews across six
issuers; next is `pilot:INDHOTEL`. Eleven batches replay. See
`reports/phase-3-idea-scope.md` for the latest digest and verification.
INDHOTEL's three preserved inline-XBRL instant contexts are now separately
supported. All 202 financial rows remain unchanged. Twelve validated instant
supports leave 15 pending reviews across five issuers; next is `pilot:LODHA`.
Twelve batches replay. See `reports/phase-3-indhotel-scope.md` for the current
store digest and verification.
The remaining five issuer scope reviews are now complete: 15 separate claims,
202 unchanged financial observations, 27 validated instant supports and zero
pending balance-context reviews. POWERINDIA remains standalone and RECLTD NBFC.
Seventeen batches replay; 317 Python / 41 JS/TS tests, build and five browser
reports pass. See `reports/phase-3-remaining-scope.md`. User authorized automatic
progression; `CONTINUATION.md` preserves the next action after interruptions.
The missing metadata worklist is now source-bound and hash-checked: 44 rows across
six issuers, with 37 PDF routes and seven machine-context routes. APARINDS annual
review notes preserve six targets and three rendered pages, pending offline
reconstruction/admission. No metadata gaps have been promoted. See
`reports/phase-3-metadata-inventory.md`; full Python suite now 320 passed.
APARINDS annual six and quarterly five metadata claims are now admitted through
separate frozen batches and cutoff-aware views. All 202 financial rows remain
unchanged. Stored metadata gaps stay 44, with 11 separate supports and 33 pending;
19 batches replay and 340 Python tests pass. See
`reports/phase-3-apar-quarterly-metadata.md`; continuing to banking-specific
HDFCBANK source review.
HDFCBANK's two banking metadata claims are now admitted: separate bank model and
AS/Banking Regulation Act/RBI/applicable IRDAI regime, with unchanged stored gaps.
Thirteen separate metadata supports leave 31 pending; 20 batches replay and 349
Python tests pass. See `reports/phase-3-hdfc-metadata.md`; continuing to KEI.
KEI's eleven metadata claims are now admitted after exact million-unit/column
checks and source-rendered OCR recovery. All 202 financial rows remain unchanged.
Twenty-four separate metadata supports leave 20 pending; 21 batches replay and
357 Python tests pass. See `reports/phase-3-kei-metadata.md`; continuing to
POLYCAB, with RECLTD and SUZLON following.








Phase 2 acceptance remains partial as documented in `reports/phase-2-acceptance-review.md`;
the store preserves those limits rather than filling missing history. Broad historical Nifty
100/500/750 coverage and publication certification remain Phase 3 work. No Phase 4 feature
engineering, custom scores or production analytics changes have started.

## Verified findings

- Reusable technical analytics, API, stock tables and shortlist persistence already exist.
- The new local evidence store now retains financial/version and dated membership observations, but no certified original-vintage financial history is admitted.
- Current universe files cannot establish survivor-safe historical membership.
- Expanded unadjusted-price cache is missing; Stage and ATH input paths and dates differ.
- Provider DVM observations lack provider score dates; historical DVM comparison is unavailable.
- DalalOS published Free REST allowance is 50 credits, separately from 500 MCP credits; Pro is ₹699/20,000 REST credits.
- Its documentation bounds membership history for Nifty 500 at July 1, 2021 in the published demonstration.
- Its version API provides changes, not complete as-of financial statements; original-vintage reconstruction remains untested.
- Public OpenAPI and one official monthly ZIP fetched successfully. ZIP has seven PDFs, no Nifty 500/Total Market file.
- An official 2016 Nifty 500 change notice is accessible; complete older reconstruction remains unverified.
- Nifty Total Market launched October 13, 2021; distinguish pre-launch reconstruction from actual membership history.

## Research assumptions

- All candidate feature weights, score gates and multibagger targets remain hypotheses.
- Four independent D/V/M/G scores; no combined score, cap-based scoring advantage or sector-strength exclusion.
- Local Python research is the initial architecture candidate; final storage/source choices await feasibility.

## Data limitations and technical blockers

- Missing original financial filings, revisions, governance evidence and historical membership records.
- Missing delisting/corporate-action outcome ledger and persistent historical security mapping.
- Mixed cache dates, price bases and existing fill policies require explicit adapters before research reuse.
- Published vendor pricing, credits and terms were reviewed; checkout, exact measured charges, actual stock coverage,
  derived public-score rights and original-vintage completeness remain unresolved.
- Authenticated DalalOS MCP access now works; a bounded financial/disclosure pilot is saved below.
- DalalOS terms permit internal retention but restrict competing-data-product reference use and redistribution.
- NSE/BSE public listings alone do not establish complete older financial coverage; BSE web-reader access failed.
- Open-source code licences do not grant exchange-data rights; candidate tooling is documented, not installed.

## Pending and next actions

1. Review the saved pilot evidence and its explicit failed coverage cells.
2. Complete a numerical revision chain, adjacent membership reconciliation and corporate-action/outcome case.
3. Resolve banking/NBFC and inaccessible-source coverage before expanding historical depth.
4. Report Phase 2 acceptance results before seeking Phase 3 approval under `AGENTS.md`.

## Phase 1 validation

- 129 Python tests passed, with 271 existing pandas warnings.
- 41 JavaScript/TypeScript tests passed. Production build passed.
- Probe JSON and relative Markdown links validated; diff whitespace check passed.
- Vendor pricing visually confirmed; no purchase, authenticated financial call or production analytics change.

## Phase 2 bounded pilot validation

- Thirteen metadata queries / 101 records; eleven PDFs / eighteen artifact attempts; 37 reviewed facts.
- Zero PIT-ready facts: exact-byte publication/version lineage remains uncertified.
- Twenty-four original hashes/lengths, fact units/source hashes/page bounds and three balance identities checked.
- 135 Python tests, 41 JS/TS tests and production build passed; 271 pre-existing pandas warnings.
- Browser confirmed issuer links to KEI's revised first-quarter and second-quarter PDFs.
- ₹0 provider payments, zero DalalOS calls. Raw artifacts are ignored local files requiring separate backup.
- Known source discrepancies, access errors, legacy clock gaps and unsafe universe reconstructions documented.

## Phase 2 evidence follow-up

- Preserved a fund-published September 30, 2026 Nifty 500 index table: 500 unique identifiers and reported weights; all map by exact ISIN to the current file, which additionally contains HEGRAPHITE. Publication time and an independent pre-change anchor remain unverified.
- Official 27 additions/27 removals are consistent with the post-event anchor. No unobserved earlier universe generated.
- Reconciled Tata Steel's 2022 split using original NSE bhavcopies/circular. The cache named unadj already incorporates the split; do not adjust it again. No production cache modified.
- Preserved a later SEBI finding supporting completed DHFL old-equity extinguishment; contemporary timing/terminal settlement remain unavailable.
- Browser compared KEI original/revised displays; equal headline figures do not certify their original vintages. Local source downloads timed out.
- Added offline membership/corporate-action audit scripts and three regression tests. 138 Python, 41 JS/TS tests and build passed; existing warnings remain.
- See `reports/phase-2-evidence-followup.md`. Phase 2 acceptance remains partial; original numerical version chains and missing company/accounting-class coverage are next.

## Phase 2 financial coverage extension and browser login

- Added 54 visually reviewed facts for TCS, Bajaj Finance, Tata Steel and Yes Bank; total 91 across nine active issuers. Corrected the initial 37-fact issuer count from six to five.
- Preserved five additional public PDFs, explicitly distinguishing issuer-hosted documents and mirrored filing copies. Infosys issuer PDF was refused; clarification download timed out. No coverage inferred from failed requests.
- Thirteen exact financial identities pass. New audit checks original hashes, issuer/basis/period/unit lineage, physical PDF page bounds and conservative observation availability.
- Current Screener Bajaj net profit agrees with total PAT, not parent PAT. Revenue/EPS definitions remain unreconciled and are not substituted.
- User's Trendlyne browser login verified: financial tables/filing links accessible; default Infosys table is standalone. Linked external PDF viewer blank. Separate document connector returned code 1009; browser login does not establish its entitlement. No credentials copied.
- 140 Python tests, 41 JS/TS tests and build passed; existing warnings remain. Report: `reports/phase-2-financial-coverage-extension.md`.
- Phase 2 still lacks a complete original numerical revision pair and uniform historical statement coverage. No original-vintage PIT-ready facts or scores claimed.

## Phase 2 authenticated DalalOS pilot

- Connected MCP ping succeeded; five further bounded read-only calls tested refresh health, TCS/Bajaj FY26 consolidated financials and KEI revision-document coverage. No key handling, subscription or provider payment.
- Sixteen selected monetary comparisons: fifteen exact matches; Bajaj PBT differs by ₹16.46 crore and remains quarantined. Vendor definitions separate group/parent PAT, parent equity and lender total income.
- Both financial responses mark first availability as seeded with untrusted latency and document checks unconfirmed. No PIT-ready facts inferred from their filing timestamps.
- KEI search and results listing returned no matching documents in the narrow known-revision window. Earlier NSE revision evidence remains valid; the vendor gap is explicit.
- See `reports/phase-2-dalalos-pilot.md` and `scripts/audit_dvmg_dalalos.py`. Phase 2 remains partial; no Phase 3 or custom scores.
- Validation: 140 Python tests, 41 JS/TS tests, production build and offline comparison passed; existing Chrome dashboard renders. No UI changed; earlier in-app preview limitation remains a separate issue.

## Phase 2 DHFL archive review — validation completed December 11, 2026

- Reviewed the recovered official NSE FY2019–20 archive member: eighteen selected consolidated NBFC facts; total pilot 109 across ten issuers. Original report and earlier phase records remain preserved.
- Every DHFL fact retains the auditor disclaimer and uncertified financial reliability; the P&L period subtitle conflict is explicit. Exact ZIP-member lineage is verified against both hashes and bytes.
- Added seven financial identities (twenty extension identities now pass), negative-equity/tax-credit and archive-provenance tests. Per-fact review timestamps prevent newly reviewed facts inheriting an earlier batch observation time.
- 142 Python tests (271 existing warnings), 41 JS/TS tests, production build and offline evidence audit passed. Chrome is not currently connected, so a fresh browser check is unavailable; no UI changed.
- No provider calls/payment during this review; zero original-vintage PIT-ready facts. Phase 2 remains partial, with numerical revision chains, adjacent membership and terminal-settlement evidence outstanding.

## Phase 2 KEI numerical revision review — December 11, 2026

- Recovered and hashed both exact metadata-linked NSE XML files for sequences 181927/181957. Each has 150 supported flat facts; 148 unchanged and two funds-utilisation amounts changed. Headline revenue/profit are unchanged.
- Compared concept/context/unit aspects and rounding precision, retaining explicit zero versus nil/empty. Reverse application of the changes reproduces the complete observed original parsed facts. No taxonomy or original-publication certification claimed.
- Both HTML funds-use tables checked successfully in the in-app browser. This supersedes the lack of any preserved numerical pair, while historical-vintage readiness remains false.
- Separate 300 XML fact observations are revision evidence, not additions to the 109 PDF-derived pilot facts. No vendor calls, provider payments or production changes.
- Validation: 146 Python tests (271 existing warnings), 41 JS/TS tests and build passed; final four revision tests passed after the encoded-XML guard update. Raw hashes, reverse reconstruction and JSON checked.

## Phase 2 adjacent membership transition — December 11, 2026

- Preserved complete two-page DalalOS snapshots for September 29/30 (501 unique ISINs each); exact differences match all 27 announced inclusions and 27 exclusions. No implied completeness for older dates.
- Preserved and visually reviewed the original rebalance and two HEG demerger notices via browser export. The temporary DUMMYHEG component explains retaining an extra index member; historical alias/ISIN continuity and tradability are separate.
- The Axis September table matches 500 vendor ISINs, omitting the extra HEGRAPHITE component. A UTI candidate table headed June in a November SID is quarantined; it is not an independent certified pre-event anchor.
- Added offline pagination/difference/candidate extraction audit and three tests. Four MCP calls, no payment; reported continuation-charge behavior conflicts with tool description, so measured total credits remain unknown.
- Validation: 149 Python tests (271 existing warnings), 41 JS/TS tests and build passed; offline transition, hashes and JSON checked. Browser document export succeeded; relevant PDF pages visually reviewed locally because browser viewer tree was blank.

## Phase 2 DHFL terminal-event review — December 11, 2026

- Preserved contemporary issuer no-equity-consideration proposal and NSE equity suspension; recovered original June 11/14 bhavcopies. June 14 contains eleven same-ticker debt rows but no EQ row; strict series/ISIN safeguards reject substitution and stale exits.
- Proposed equity consideration is explicit zero; confirmed terminal cash/exact cancellation date remain unavailable. Delisting and issuer-reported implementation dates are distinct, with web-only provenance explicit.
- Quarantined an exported one-page delisting document returned for a requested 77-page PEL results URL. Content identity checks prevent its import under the wrong source.
- Added terminal audit and three tests. Saved consolidated Phase 2 acceptance review with a concrete proposed Phase 3 SQLite/as-of evidence increment; no phase advancement or scores.
- Validation: 152 Python tests (271 existing warnings), 41 JS/TS tests, production build, offline terminal audit, hashes and JSON-state checks passed. Relevant accepted PDF pages visually checked locally after browser export; wrong export remains quarantined.

## Phase 3 evidence-store foundation — December 11, 2026

- User approved the proposed increment. Added SQLite schema/core/CLI importer with source hash checks, frozen curation reports, explicit instrument identities and availability clocks; no new dependencies/provider calls.
- Imported 109 financial, 300 revision, two membership, eight event, two price and two evidence-issue observations; 64 artifact hashes, 81 sources, 529 security references and 1,002 membership rows. Quarantines/missing states retained.
- Original-vintage certification is disallowed by schema v1. Current observed financial lookup returns 109; historical/pre-import and original-vintage checks return zero. Late supporting evidence has its own clock.
- Repeat import and snapshot rebuild have identical logical digests. Ten new tests; 162 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Existing port-5183 in-app preview remains blank; no UI visual pass claimed.
- First bounded increment complete; Phase 3 broader identity/availability coverage and certification remain outstanding. No Phase 4 or scoring started.


## 2026-12-11 — DVMG Phase 3 conflict-aware queries

- Added read-only financial, XML revision and exact-date membership views. Different values stay conflicts until a supported relationship is known; nil/removal never falls back. Unknown accounting scope stays isolated by source.
- Migrated to schema v2 with a new relationship knowledge clock and a preserved v1 backup. All legacy evidence rows/timestamps remain unchanged. Real KEI returns two conflicts before that clock and 150 selected revision groups afterward; all 300 raw facts remain.
- Real pilot: 109 financial groups (72 explicit scope, 37 incomplete), two 501-component snapshots, zero certified original-vintage groups. Read-only queries, repeat import and v1/v2 rebuilds preserve logical contents.
- Validation: 172 Python tests (271 existing warnings), 41 JS/TS tests and production build pass. In-app localhost preview still blank; no frontend code changed or visual pass claimed. ₹0 provider payments/calls; no dependencies, features, scores or backtests added.
- Bounded query increment complete; historical coverage/certification remain Phase 3 work. See `research/dvmg/reports/phase-3-query-views.md` and `research/dvmg/reports/phase-3/query-validation.json`.


## 2026-12-11 — DVMG Phase 3 Nifty 100 feasibility audit

- Used two DalalOS tool calls for adjacent September 29/30 membership: 100 unique ISINs each, 105 in union. Five additions/removals match preserved official notice pages 3/4, visually reviewed; both sets are exact subsets of saved Nifty 500 snapshots.
- Added offline hash-checked cohort audit and CSV/JSON coverage. All 105 agree with current local mappings, without certifying historical identity. Existing financial candidates cover five issuers/54 facts; adjusted-price candidates cover 104 identities, with VAML absent. No uniform financial windows or historical availability inferred.
- Preserved full provider envelopes and conservative local capture manifest. Database digest and production caches unchanged. Two provider calls, ₹0 payment, measured credits unknown; no dependencies, synthetic production data or scores.
- Validation: 175 Python tests (271 existing warnings), 41 JS/TS tests and build pass; offline cohort audit passes. Existing in-app localhost preview remains blank, with no frontend change or visual-pass claim.
- Next within Phase 3: bound filing/identity acquisition to five inclusions and five removals; resolve validity/publication evidence before expanding breadth. Full historical certification remains incomplete. See `research/dvmg/reports/phase-3-nifty100-feasibility.md`.


## 2026-12-11 — DVMG Phase 3 additions/removals filing sample

- Queried ten cohort ISINs for FY2026 consolidated financials using DalalOS. Seven periods returned; POWERINDIA/VAML had none on that basis, so two explicit standalone requests retrieved their periods separately. UNITDSPR connection failure is preserved as unavailable, without inferring absent filings.
- Preserved original BSE-company NSE XML and VAML BSE HTML. Both identities/bases match. Seven context/unit-aware BSE financial comparisons match exactly, with group/owners' profit and owners'/total equity kept distinct.
- VAML primary notes identify a pre-demerger FY2026/no-operation period and June listing; retained explicit scope flags, without splicing parent history or certifying earlier tradability. Browser verified VAML identity/basis/notes. No inline numeric ingestion or publication certification.
- Added offline hash/identity/basis/window audit and four synthetic-fixture tests. Validation: 179 Python tests (271 existing warnings), 41 JS/TS tests and build pass; final audit and four focused tests pass. Database digest unchanged, zero admitted facts, no production changes.
- Twelve DalalOS calls and two primary downloads; ₹0 provider payment, measured total credits unknown, no dependencies. Phase 3 remains incomplete. Next: recover failed UNITDSPR request, verify remaining primary sources and explicit identity/publication validity. See `research/dvmg/reports/phase-3-filing-sample.md`.


## 2026-12-11 — DVMG Phase 3 exchange-source verification

- UNITDSPR's single DalalOS retry succeeded. All ten sample securities now have a FY2026 period on explicit basis (eight consolidated, two standalone); prior failed/empty responses remain unchanged.
- Preserved eight remaining exact exchange URLs. All eight primary identities/bases match; restricted context/unit/sign/scale-aware comparisons give 53 exact pairs and three explicit unavailable pairs. Together with prior BSE check, 60 numeric pairs match; VAML remains identity/scope only.
- Added bounded collector and offline comparator with eleven synthetic cases. Retained UNITDSPR gross/excise-versus-net-segment revenue scope notes; NBFC missing revenue field and missing owners' facts are not substituted. Original-byte historical publication/identity validity remain uncertified.
- Validation: 190 Python tests (271 existing warnings), 41 JS/TS tests and production build pass. Final offline audit and focused tests pass; UNITDSPR original identity/basis/annual column verified in browser. No frontend changes or new local-app visual-pass claim.
- One DalalOS call and eight public downloads; ₹0 provider payment, measured credits unknown, no dependencies. DB digest unchanged; zero admitted financial facts or scores. Next within Phase 3: reviewed admission records with source clocks, scope definitions and missing fields, followed by historical identity/publication lineage. See `research/dvmg/reports/phase-3-exchange-verification.md`.


## 2026-12-11 — DVMG Phase 3 reviewed financial admission

- Prepared an immutable, hash-checked nine-issuer review batch from 60 exact primary/vendor values and three explicit unavailable fields. Recomputes raw-source comparisons before import; VAML remains excluded from numeric admission. Source definitions, context IDs, units, missing states and quality flags retained.
- Added offline transactional importer, consistent pre-admission SQLite backup and current-store audit. Imported 63 financial observations: store now has 172 financial records (169 numeric, three unavailable), 100 sources and 83 artifacts. All previous rows remain unchanged; filing ISINs do not certify historical security links.
- Query grouping now includes metric definitions, preserving UNITDSPR gross/excise and unverified revenue scopes. RECLTD retains separate NBFC model and unverified accounting regime. No original-publication certification or historical score acceptance.
- Validation: 194 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Actual dry run, live import, null/cutoff gates, previous-row retention, fresh rebuild and idempotent replay pass; replay preserves first admission clock/report. Existing localhost preview remains blank, no frontend changes or visual-pass claim.
- New logical digest `81692bb25acd4ad6d955320deb37485ff45fa15936b924933bd811478a108e6a`. No provider calls, payments or dependencies. Next within Phase 3: bounded identity-event records and validity/publication rules before historical breadth. See `research/dvmg/reports/phase-3-reviewed-admission.md`.


## 2026-12-11 — DVMG Phase 3 identity-event claims

- Preserved a three-claim VAML batch (issuer demerger/listing assertions and exchange-announced BE-to-EQ transfer), plus one missing-original-source issue. Later NSE circular PDF recovered and visually reviewed; original listing-reference URL returned 404, retained without inferring absent listing.
- Two DalalOS requests distinguish no-data EQ response from stale two-row BE response. Full price-bearing envelopes kept in ignored raw storage; candidate supporting sources only, no imported or exported executable prices. No cause inferred from requests that changed identifier, series and window together.
- Added transactional admission and conflict-aware read-only identity view. No ISIN invented for the circular, no new security mapping, no validity interval or historical-join permission. All old rows retained; financial/price counts remain 172/two.
- Validation: 198 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Real dry run, import, cutoff, rebuild and replay pass. Browser notice access checked; PDF content verified through local rendering because viewer text was blank. No frontend changes.
- Current logical digest `33ee61ec3421a52fab3307f873b6babcdfdcf34a5cd76c5ca349b2337cdb5d8f`; 11 events, three evidence issues, 106 sources, 88 artifacts. Two provider calls, no payment or dependencies; measured credits unknown. Next: original listing record and actual series observations before interval certification. See `research/dvmg/reports/phase-3-identity-events.md`.


## 2026-12-11 — DVMG Phase 3 recovered listing and session evidence

- Recovered officially linked CML74659 ZIP; listing PDF member verified byte-for-byte and all three relevant pages visually checked. Original notice prints VAML ISIN/BE series and June 15 admission. Earlier PDF-URL 404 and issue are preserved with an appended archive-recovery record.
- Four original NSE CM UDiFF files show no VAML row June 12, BE June 15/29 and EQ June 30. Strict full-received-file date/header checks, symbol plus ISIN/instrument/series matching and duplicate rejection. No price values or executable fills imported; unsampled dates remain unavailable.
- Added six event observations, an exact-date view and current-store audit. No interpolation/continuous interval or historical-join permission; financial/price/security counts unchanged. Original-vintage mode empty, pre-import cutoff hides all new records.
- Validation: 202 Python tests (271 existing warnings), 41 JS/TS tests and build pass; four final focused tests pass. Real dry run/import, raw lineage, old-row preservation, cutoff, rebuild and repeat import pass. Browser discovery-to-original ZIP link checked; primary PDF rendered locally. No frontend change.
- Current digest `676da5768499a3115bb44d9a3733fe9e7f77f1b45e7e8ce780ab43964059bcc6`; 17 events, three evidence issues, 113 sources, 95 artifacts. Five public downloads, zero new provider calls/payments/dependencies. Next: narrowly scoped session identity use and calendar-backed contiguous coverage, independently of publication and financial-scope certification. See `research/dvmg/reports/phase-3-series-sessions.md`.


## 2026-12-11 — DVMG Phase 3 bounded contiguous session plan

- Preserved/visually reviewed original CM holiday circular; browser confirmed weekday policy. June 15–30 plan has 11 sessions, four weekend dates and June 26 holiday. Eight new original daily files plus three preserved files supply 11/11 planned observations, BE through June 29 then EQ June 30. Exceptional-session completeness remains uncertified.
- Added calendar-aware coverage view and exact date/symbol/ISIN/series resolver for local reconciliation only. Missing files remain gaps, unexpected closed-day files produce calendar conflicts, and wrong-series/unsampled-date requests remain unresolved. Historical backtest/executable-fill permissions stay false.
- Imported one bounded calendar event plus eight daily identity events. All prior rows retained; financial/price/security counts unchanged. Current digest `4061d173e1d3942f0bc827ae32654dfaa349fe11d2b465284efa30765df2e893`; 26 events, 123 sources, 105 artifacts.
- Validation: 205 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Final focused tests and CLI checks pass; real dry run/import, cutoffs, old-row retention, rebuild and replay pass. No frontend changes or new localhost visual-pass claim.
- Nine public downloads, zero new provider calls/payments/dependencies. Phase 3 remains incomplete: apply identity checks to another transition/removed issuer and investigate publication lineage independently. See `research/dvmg/reports/phase-3-session-window.md`.


## 2026-12-11 — DVMG Phase 3 renamed removed-cohort issuer

- Preserved LODHA issuer/NSE name-change documents and four original daily files. Legal-name assertion is June 16, 2025; exchange name change is July 11. Original daily names remain MACROTECH through July 10 and LODHA on July 11, with sampled symbol/ISIN/EQ identity unchanged. No current-name backfill or invented ISIN in PDF claims.
- DalalOS old-name lookup is ambiguous (unlisted and renamed candidates, without dated sources). Candidate response retained, no selection or name-only join. Added domain-specific claims, exact dated name view and explicit ambiguity issue.
- Generalized session parser by explicit symbol/ISIN and optional raw name, preserving default VAML results. Imported six events and one issue; all prior rows unchanged. Current digest `45bd91e6423619eb638ccef220ffe36b8f7e93a442a30580fbb162344c7211df`; 32 events, four issues, 131 sources, 113 artifacts. Financial/price/security counts unchanged.
- Validation: 208 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Three final focused tests and original-source audit pass after effective-date tightening; actual dry run/import, cutoffs, original names, VAML coverage, rebuild and replay pass. Browser notice access checked; primary pages rendered locally, no frontend changes.
- One provider call/six downloads, no payment or new dependencies; credits not fully measured. Next within Phase 3: consolidate admission/audit workflows and overall gap ledger, with publication lineage separate. See `research/dvmg/reports/phase-3-renamed-issuer.md`.


## 2026-12-11 — DVMG Phase 3 consolidated coverage and checks

- Added one offline current-store check for five reviewed admission batches: input reconstruction, all preserved pre-admission row retention, admission clocks, DB/artifact integrity, temporary rebuild and idempotent replay. Older stage reports remain unchanged; live DB digest unchanged.
- Added cutoff-aware 105-identity ledger/CSV and acquisition-gap JSON. Current data: 18 financial issuers, 172 observations (169 numeric/three unavailable); 13 cohort candidate matches with 117 observations, five supplementary issuers with 55, and 92 cohort identities without financial observations. Selected facts/annual scope/source duplicates do not imply complete statements or certified history.
- Candidate symbols shared across cohort ISINs are not joined; before-capture cohort visibility withheld. Three unresolved issues and one recovered-source issue are explicit. Phase 4 readiness remains false; next bounded work is KEI publication/version-lineage evidence before broad collection.
- Validation: 212 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Four final focused tests, ledger CSV/JSON consistency and consolidated reconstruction/rebuild/replays pass. Existing localhost preview remains blank; no frontend change or visual-pass claim.
- Zero provider calls/payments/dependencies or live DB mutations. Current digest remains `45bd91e6423619eb638ccef220ffe36b8f7e93a442a30580fbb162344c7211df`. See `research/dvmg/reports/phase-3-coverage-ledger.md` and run `python3 scripts/check_dvmg_phase3.py`.


## 2026-12-11 — DVMG Phase 3 KEI publication-lineage probe

- One-day NSE metadata and both exact XML URLs recaptured. Target metadata fields and XML hashes match earlier captures; Last-Modified claims are five seconds after metadata candidate times. Missing revision broadcast and unzoned XML/HTML filename clocks retained, without AM/PM corrections or backdating.
- One scoped CDX query for the original-labelled URL over August 3–4 returns no index rows. No capture bytes verified; no inference about other URLs/archives or first publication. Repeated current bytes/cache headers/labels do not certify original vintages or complete revision history.
- Imported two typed lineage events and one explicit witness/version-chain gap. No financial/price/revision overwrite or new version edges. Six reviewed batches now validated/replayed by consolidated check; acquisition queue records the bounded probe as insufficient, requiring new evidence before repeating it.
- Fixed a report-writer scope error exposed by consolidated execution and added an end-to-end output regression. Validation: 216 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Final lineage tests, six-batch source/rebuild/replays and ledger output pass; exact metadata verified in browser. No UI change.
- Current digest `36da2dd4c6bfcd05e3236440420048dbf957c39c12981240ba9960d4f10f8c36`; 34 events/five issues, 139 sources/116 artifacts; financial/revision/price/security counts unchanged. Four public requests, no provider calls/payments/dependencies.
- Next within Phase 3: one bounded multi-period financial window for an existing reviewed issuer, with publication certification still withheld. See `research/dvmg/reports/phase-3-kei-publication-lineage.md`.


## 2026-12-11 — DVMG Phase 3 TCS financial-history acquisition

- One DalalOS annual/consolidated FY2024–26 request returned three explicit periods; response reports two credits charged, no provider payment. Plan clipping, cache/filing claims and untrusted latency preserved. Full price-bearing envelope stays in ignored raw storage.
- Preserved three exact BSE originals after a separately recorded recovery from local sandbox DNS failures. Identity/basis/units and 21 selected annual values match. Later filings lack eligible prior-year contexts: 14 comparative checks explicitly unavailable, without quarter substitution or a no-revision claim.
- Added bounded collector/offline window audit; comparator accepts explicit annual dates and explicit allowlisted 2025 inline namespace. Consolidated check now reconstructs candidate bytes alongside six admitted batch replays. No new database observations; digest remains `36da2dd4c6bfcd05e3236440420048dbf957c39c12981240ba9960d4f10f8c36`.
- Validation: 226 Python tests (271 existing warnings), 41 JS/TS tests and production build pass. Browser checked actual FY2025 quarter/year-to-date columns, annual financial values and reporting identity. Initial JS localhost restrictions resolved by authorized test execution; no frontend changes.
- Next within Phase 3: bounded financial admission with period-specific definitions/clocks and reconciliation of existing TCS FY2026 observations. Historical publication, revisions and identity remain uncertified. See `research/dvmg/reports/phase-3-tcs-financial-window.md`.


## 2026-12-11 — DVMG Phase 3 reviewed TCS financial-history admission

- Admitted 16 source-checked financial observations: seven each for FY2024/FY2025 and two FY2026 balance-sheet fields. Five matching FY2026 facts receive timed BSE support/curation links without duplicate observations or changes to values, original provenance or first knowledge clocks. One event preserves scoped aliases and 14 unavailable comparative checks.
- New balance-sheet fields are instants with no duration start. Owners' equity remains distinct from total equity; liability totals are directly reported. Aliases are local reviewed correspondences, with no global renaming or feature-series certification.
- Added immutable batch/legacy review, hash-checked transactional importer, pre-import backup and read-only cutoff/rebuild/replay audit. Future-dated reviews fail before mutation. Actual dry run/import/CLI replay preserve all earlier rows and the first admission report. Consolidated check now replays seven batches; coverage queue records the bounded reviewed window.
- Current store: 188 financial observations (185 numeric/three unavailable), 18 issuers, 35 events/five issues, 144 sources/121 artifacts. Cohort: 13 financial candidate matches/133 observations, 92 identities still without financial evidence; supplementary five issuers/55 observations. Digest `87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`; certified publication remains zero.
- Validation: 231 Python tests (271 existing warnings), 41 JS/TS tests and production build pass. Seven source reconstructions/rebuild/replays and current-store admission checks pass; browser confirmed the actual FY2026 primary filing. No frontend changes, new provider calls, payments or dependencies.
- Next within Phase 3: explicit cutoff-aware reconciliation view for reviewed metric/period correspondences, preserving legacy definitions and exposing missing coverage before further acquisition. See `research/dvmg/reports/phase-3-tcs-admission.md`. Phase 4 has not started.


## 2026-12-11 — DVMG Phase 3 cutoff-aware TCS reconciliation view

- Added read-only reviewed-window view/CLI and current/pre-admission/original-vintage exports. All 21 cells display exact reviewed period scopes, stored names/definitions and dated original/supporting evidence; two local name aliases and five unrecorded legacy definitions remain explicit. Fourteen unavailable comparative checks retained; no global alias merge, feature or score.
- Review visibility is gated by the admitted event and hash-checked frozen curation batch. No future review details leak before admission; original-vintage mode empty. Missing support, same-scope conflict or explicit supersession withhold values rather than borrowing/replacing observations. Working batch edits cannot rewrite admitted review output.
- Added five synthetic regression tests and consolidated view checks; seven admission batches still reconstruct/rebuild/replay. Validation: 236 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Generated HTML verified in browser through temporary localhost server, then server stopped. No RRG application UI changes.
- Database unchanged at 188 financial observations/18 issuers; digest `87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`. No provider calls, payments, dependencies or evidence-store mutation. Original-publication/feature comparability/backtest certification remain false.
- Next within Phase 3: source-definition review for five legacy fields before generalizing the view to another issuer. See `research/dvmg/reports/phase-3-tcs-reconciliation.md` and generated `research/dvmg/reports/phase-3/tcs-reconciliation/current.html`.


## 2026-12-11 - DVMG Phase 3 TCS legacy source-definition review

- Preserved five candidate FY2026 definition claims against exact legacy observation keys, annual-report PDF labels/pages and BSE contexts. Full PDF pages 167/168/173 rendered and visually inspected; source hashes and render hashes retained. Group profit, owners' profit, operating revenue and asset instant scope remain distinct.
- Net operating cash flow is the after-tax endpoint. BSE subtotal 70,367 less displayed interest/dividend adjustments 3,854/35 matches PDF subtotal 66,478; after tax 14,384 both reach 52,094. This is a signed source-layout diagnostic, with no subtotal alias or new financial observation.
- Added offline hash/row/context/decimal reconstruction script and five synthetic tests. Consolidated checker validates candidate definition review alongside seven admitted batch replays. Annual-report FY2025 comparative columns were noted; 14 previous unavailable checks remain specifically machine-readable-context gaps, not absence in every document.
- Validation: 241 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Seven batch reconstructions/rebuild/replays and definition validation pass; actual BSE source checked in browser. No frontend change.
- Database remains unchanged at 188 financial observations/18 issuers; digest `87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`. No additional provider calls/payments/dependencies. Candidate claims do not alter the five unrecorded stored definitions or certify historical comparability/publication.
- Next within Phase 3: separately timed definition-claim admission and a scoped view layer beside original definitions. See `research/dvmg/reports/phase-3-tcs-definitions.md`.


## 2026-12-11 - DVMG Phase 3 timed TCS definition-claim admission

- Admitted five separate definition events from the preserved source review; all 188 financial observations remain byte-for-byte unchanged. Each claim checks exact issuer/target metric, definition/value/scope and PDF hash, with original/supporting sources and frozen review/batch curation. Atomic import, backup and future-review rejection.
- Added cutoff-aware overlay beside legacy definitions: before claim admission 21 financial cells remain visible with no new definitions; afterward five show separately timed current-period scope descriptions while original definitions remain null. Missing evidence, incompatible scope, multiple claims or unavailable financial rows withhold annotations; no latest-claim selection/global alias merge.
- New read-only audit exports current/before-definition views and verifies earlier-row retention, unchanged financial rows, cutoffs/rebuild/replay. Actual dry run/live import/CLI replay pass and preserve first admission report. Consolidated checker now reconstructs/replays eight batches; ledger counts five definition events separately.
- Validation: 245 Python tests (271 existing warnings), 41 JS/TS tests and build pass; five final focused coverage-ledger tests pass. Browser verified separate definition column and claim clocks alongside unchanged stored fields; temporary local server stopped. No RRG application UI change.
- Current store: 188 financial observations, 40 events/five issues, 148 sources/123 artifacts, 529 securities; publication certification remains zero. Digest `98674c11352c38679a2518393b7ccec976b3882ef4e08e82ae33dafc7164598d`. No new provider calls/payments/dependencies. Historical uniformity, version/publication/identity limits remain explicit.
- Next within Phase 3: bounded financial-window and definition workflow on a second already reviewed non-financial issuer before broader acquisition. See `research/dvmg/reports/phase-3-tcs-definition-admission.md`.


## 2026-12-11 - DVMG Phase 3 Polycab second-issuer source audit

- One DalalOS annual/consolidated FY2024-FY2026 call (two reported credits) and three exact BSE downloads produced 21 exact source matches. Identity, annual/instant contexts and INR scales are explicit; full price-bearing vendor response remains ignored. All 14 later comparative-context checks unavailable, without inferring absence in other documents.
- Existing FY2026 seven reviewed values and source bytes match. Three old balance-sheet records carry annual-duration labels despite source instant contexts; recorded as scope-review requirements without rewriting immutable observations. Fourteen earlier-period values remain candidates; older PDF observations are not merged.
- Shared collector/auditor now takes explicit issuer identity with preserved TCS defaults. Added second-issuer audit and two synthetic identity/basis/context-isolation cases. Consolidated check reconstructs both source windows and replays eight admitted batches.
- Validation: 247 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Both issuer source checks, existing TCS definition checks and eight batch replays pass. Browser verified actual FY2025 Polycab identity, consolidated annual columns and million-unit presentation. No frontend changes.
- Database unchanged at 188 financial observations/18 issuers; digest `98674c11352c38679a2518393b7ccec976b3882ef4e08e82ae33dafc7164598d`. No provider payment/dependencies. Original-publication/history/comparability limits remain explicit.
- Next within Phase 3: bounded 14-value admission plus separately timed scope-review claims for three existing FY2026 balance-sheet observations. See `research/dvmg/reports/phase-3-polycab-financial-window.md`.


## 2026-12-11 - DVMG Phase 3 Polycab admission and timed scope claims

- Admitted 14 selected FY2024/FY2025 financial observations, three FY2026 source-instant scope claims and one window event. Seven existing reviewed FY2026 rows retain values, stored scopes, original provenance and first knowledge clocks; new BSE support/curation links are separately timed. New balance-sheet facts use instant scopes.
- Added Polycab view/CLI with 21 reviewed cells and separate stored/source-scope columns. Frozen batch, exact target/value/context/source and cutoff gates withhold missing/conflicting scope claims; no duplicate instant financial facts or rewriting of old annual labels. Older PDF observations remain outside this scoped view.
- Reused window admission/view helpers with explicit issuer parameters and unchanged TCS defaults/source keys. Corrected earlier definition audit to compare financial rows at its own admission cutoff, allowing later legitimate financial additions while retaining all older rows. Added regression test.
- Actual dry run/live import/CLI replay, old-row retention, support/scope cutoffs, rebuild and nine batch replays pass. Validation: 252 Python tests (271 existing warnings), 41 JS/TS tests and build; five final focused ledger tests pass. Browser verified all 21 rows and three separately timed instant scopes beside stored annual labels. Temporary server stopped; no RRG application UI changes.
- Store: 202 financial observations (199 numeric/three unavailable), 44 events/five issues, 153 sources/127 artifacts, 529 securities. Cohort 13 financial candidate matches/147 observations, 92 identities still without financial evidence; five supplementary issuers/55 observations. Digest `a2b56d2d1ac771fb98fbb7599187852b0f869797ebf3aaefa55da8f70a7393e0`. No new provider calls/payments/dependencies; certified publication remains zero.
- Next within Phase 3: cross-issuer scope/readiness matrix to identify remaining duration labels, definition gaps and bounded acquisition priorities before further expansion. See `research/dvmg/reports/phase-3-polycab-admission.md`.


## 2026-12-11 - DVMG Phase 3 cross-issuer readiness matrix

- Added cutoff-aware read-only HTML/CSV/JSON matrix and acquisition queues covering 19 visible pilot entities/18 financial issuers and 202 financial observations. Counts are evidence worklists, not quality scores, complete statements or investment rankings.
- Exposes 44 observations with incomplete required scope metadata; 109 with no stored definition, five validated separate supports and 104 pending observation reviews; 27 balance-scope candidates, three validated Polycab supports and 24 pending across eight issuers. Two selected-field three-period windows; four recorded specialized model entities; no Phase 4 readiness.
- Support counts reuse validated frozen TCS/Polycab views; raw claim events do not promote readiness. Ambiguous cohort associations remain unresolved. Stored labels/definitions are never rewritten, missing model labels explicit, banks/NBFCs separate. Concept-based conflicts are candidates requiring exact-source review.
- Added read-only accounting/cutoff audit and nine-batch consolidated integration. Polycab boundary check shows 14 financial observations and three validated annotations arriving only at admission. Validation: 257 Python tests (271 existing warnings), 41 JS/TS tests and build pass; five final focused matrix tests pass. Browser verified all 19 rows and explicit gap/support/model labels; temporary server stopped. No RRG application UI change.
- DB digest unchanged: `a2b56d2d1ac771fb98fbb7599187852b0f869797ebf3aaefa55da8f70a7393e0`. No provider calls/payments/dependencies/admissions. Original publication, complete financial history and historical security validity remain uncertified.
- Next within Phase 3: exact preserved-source review of three `pilot:BSE` balance-sheet contexts; other missing-scope/definition work stays in separate bounded queues. Require a new witness before repeating exhausted publication probes. See `research/dvmg/reports/phase-3-readiness-matrix.md`.


## 2026-12-11 - DVMG Phase 3 BSE exact-source scope claims

- Verified three original NSE-hosted XML balance-sheet contexts for the BSE issuer: exact identity/consolidated basis, Symbol entity scheme, INR monetary unit and `OneI` March 31, 2026 instant. Candidate concept flags alone were not accepted as source proof.
- Admitted three separately timed scope events with frozen old rows/source provenance and hash-checked batch curation. All 202 financial observations, old stored annual scopes, values and first knowledge clocks remain unchanged. Missing/conflicting/superseded financial evidence or ambiguous claims withhold annotations; no original-vintage acceptance.
- Added BSE view/CLI, atomic backup/import, read-only cutoff/retention/readiness/rebuild audit and ten synthetic test cases. Matrix now has six validated instant supports and 21 pending scope reviews across seven issuers; missing-scope/definition totals unchanged. Next bounded item is derived from the remaining queue: `pilot:IDEA`.
- Actual dry run/import/CLI replay preserve earlier rows and first admission report. Validation: 267 Python tests (271 existing warnings), 41 JS/TS tests, build and ten batch reconstructions/rebuild/replays pass. Browser verified old scopes beside exact source instants and new claim timestamps; temporary server stopped. No RRG application UI change.
- Store: 202 financial observations, 47 events/five issues, 155 sources/128 artifacts, 529 securities; original-publication certification zero. Digest `518e1efe1edcb7e83a339b2cd26cb1f5b961a1d578c6f9cae5767e403e4b443f`. No provider calls/new downloads/payments/dependencies.
- Next within Phase 3: exact preserved-source review of `pilot:IDEA`'s three balance-sheet contexts, retaining separate scopes/claim clocks and specialized accounting queues. See `research/dvmg/reports/phase-3-bse-scope.md`.


## 2026-12-11 - DVMG Phase 3 IDEA exact-source scope claims

- Verified three preserved BSE inline-XBRL contexts: IDEA identity/consolidated basis, exact scrip entity scheme, INR unit and March 31, 2026 instant. Numeric sign/scale preserve owners' equity of -35,758 crore; no clipping or quality inference.
- Admitted three separately timed scope events. All 202 financial observations, stored annual labels, values, provenance and first knowledge clocks remain unchanged. Frozen batch/target checks and cutoff-aware views withhold unsupported or ambiguous claims; original-vintage view empty.
- Explicit issuer parameters reuse BSE admission/view/audit helpers while retaining BSE defaults and replay behavior. Added ten IDEA synthetic cases. Matrix now validates nine instant supports with 18 pending reviews across six issuers; other scope/definition gaps unchanged.
- Actual dry run/import/CLI replay, cutoff/retention audit and 11 batch reconstructions/rebuild/replays pass. Validation: 277 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Browser verified three rows, negative equity and separate claim clocks; temporary server stopped. No RRG application UI change.
- Store: 202 financial observations, 50 events/five issues, 157 sources/129 artifacts, 529 securities; certified publication remains zero. Digest `1837d877901b8846c16c939527d928775b76c8d51ed9fa56227538fe8d6ff3bf`. No new provider calls/downloads/payments/dependencies.
- Next within Phase 3: `pilot:INDHOTEL`'s three preserved-source balance-sheet contexts. See `research/dvmg/reports/phase-3-idea-scope.md`. Phase 4 has not started.


## 2026-12-11 - DVMG Phase 3 INDHOTEL exact-source scope claims

- Verified three preserved BSE inline-XBRL contexts: exact INDHOTEL identity/consolidated basis, scrip entity scheme, INR unit and March 31, 2026 instant. Assets 20,296.98 crore, liabilities 5,357.66 crore and owners' equity 13,052.29 crore match existing financial rows. Owners' equity remains distinct from total equity.
- Admitted three separately timed scope events with frozen legacy targets and curation. All 202 financial observations, stored annual labels, values, provenance and first knowledge clocks remain unchanged. Cutoff/original-vintage checks withhold later review claims; no publication or feature certification.
- Reused the inline parser with explicit issuer parameters and preserved IDEA defaults. Nine new synthetic cases cover identity/context/currency refusal, issuer isolation, unchanged rows, cutoff/replay/frozen curation, future-review rejection and atomic rollback. Matrix now validates 12 instant supports, leaving 15 pending reviews across five issuers; other metadata gaps unchanged.
- Actual dry run/import/CLI replay and 12 batch reconstructions/rebuild/replays pass. Validation: 286 Python tests (271 existing warnings), 41 JS/TS tests and production build pass. Browser verified three amounts/scopes/claim clocks; temporary server stopped. No RRG application UI change.
- Store: 202 financial observations, 53 events/five issues, 159 sources/130 artifacts, 529 securities; certified publication remains zero. Digest `6b6ff39f318964887c2ed2cceb99bc53bcf92edf06b341410156f852a39670c5`. No new provider call/download/payment or dependency-file change.
- Next within Phase 3: `pilot:LODHA`'s three preserved-source balance-sheet contexts. See `research/dvmg/reports/phase-3-indhotel-scope.md`. Phase 4 has not started.


## 2026-12-11 - DVMG automatic continuation and remaining scope queue

- User authorized proceeding directly between verified steps without repeated “next.” Updated AGENTS.md and added `research/dvmg/CONTINUATION.md` with last state, current task and safe resume instructions. This saves recovery state; no automatic rate-limit restart or schedule is configured.
- Sequentially admitted/audited 15 exact-source instant claims for LODHA, POWERINDIA, RECLTD, SHREECEM and UNITDSPR. All 202 financial observations, stored scopes, provenance and clocks remain unchanged. Explicit profiles preserve POWERINDIA standalone reporting and RECLTD's NBFC/XML ScripCode scheme.
- Each issuer has a separate frozen batch, backup and first admission clock/report. Actual dry runs, live imports, individual cutoff/readiness/rebuild audits and CLI replays pass. All 17 batches reconstruct/rebuild/replay; 27 validated instant supports leave zero pending reviews in this bounded queue.
- Validation: 317 Python tests (271 existing warnings), 41 JS/TS tests, build and all five browser reports pass. Temporary server stopped; no RRG application UI change. No new provider call/download/payment or dependency-file change.
- Store: 202 financial observations, 68 events/five issues, 169 sources/135 artifacts, 529 securities. Digest `ac3dd42005151f33b3731d1792d397792e78f6ceaa3e3fc7a410347708abaf79`; original-publication certification remains zero.
- Continuing within Phase 3: preserved-source inventory for 44 incomplete metadata observations, beginning with APARINDS; 104 pending definition reviews remain. See `research/dvmg/reports/phase-3-remaining-scope.md`. Phase 4 has not started.


## 2026-12-11 - DVMG incomplete metadata source inventory

- Continued automatically into the next Phase 3 queue. Read-only worklist binds 44 incomplete financial observations across six issuers to exact original sources and page/context review routes: 37 PDF rows and seven machine-readable rows. Verified 11 unique visible original artifacts; preserved bytes alone do not support a metadata claim.
- Explicit missing fields: accounting model 37, regime 44, period kind 37. Existing model labels remain unchanged, including unrecorded HDFCBANK rows and recorded NBFC RECLTD rows. Wrong source hashes and later evidence cannot supply an earlier exact-source route. No new financial/metadata observations or readiness promotions.
- Added three cutoff/binding/tamper regression cases. Full Python suite 320 passed (271 existing warnings); earlier 41 JS/TS and build passes remain applicable. Seventeen batches reconstruct/rebuild/replay; consolidated checker matches inventory and matrix counts. Browser verified 44-row worklist; temporary server stopped. No RRG UI change.
- Began APARINDS annual metadata source review: full PDF pages 185/186/187 rendered and inspected; six frozen annual observation targets, source/render descriptors and proposed field notes saved under `phase-3/apar-metadata/review-notes.json`. These notes await offline reconstruction/admission; five quarterly APARINDS rows remain outside this group. Stored gaps remain 44, definitions pending 104.
- DB unchanged: `ac3dd42005151f33b3731d1792d397792e78f6ceaa3e3fc7a410347708abaf79`. No new provider calls/downloads/payments/dependency-file changes. Next autonomous action: exact-source reconstruction and separately timed metadata-claim workflow for the six APARINDS annual targets. See `research/dvmg/reports/phase-3-metadata-inventory.md` and `research/dvmg/CONTINUATION.md`.


## 2026-12-11 - DVMG APARINDS annual metadata admission

- Reconstructed six annual PDF observations against exact original source/pages, values and frozen old rows; Ind AS and period headings are source-reported, non-financial model is an explicitly labelled research classification from operations.
- Admitted six separately timed metadata events with frozen curation and exact original-source binding. All 202 financial rows, missing stored fields and clocks unchanged. Cutoff-aware layer withholds missing/conflicting/superseded evidence; original-vintage empty. Source inventory/matrix retain 44 stored gaps, six validated separate supports and 38 pending reviews.
- Actual dry run/import/CLI replay and 18 batch reconstruction/rebuild/replays pass. Validation: 330 Python tests (271 existing warnings), 41 JS/TS tests and build pass. Browser verified six stored/reviewed rows; no RRG UI change. Report: `research/dvmg/reports/phase-3-apar-annual-metadata.md`.
- Store: 202 financial observations, 74 events/five issues, 176 sources/141 artifacts, 529 securities. Digest `fcee695466b144da4524835bed4f0647926585359a63d3bf9ec1acca66c51118`. No new provider call/download/payment/dependency-file change. Continuing automatically to APARINDS quarterly metadata; Phase 4 has not started.


## 2026-12-11 - DVMG APARINDS quarterly metadata admission

- Verified five preexisting quarter observations against exact first consolidated columns, date order, original source values and full source renders. Q1 page 8 / Q2 page 10 consolidated auditor evidence is separate from standalone reports; Ind AS source notes and explicitly labelled model research classification remain distinct.
- Admitted five metadata events without changing any of the 202 financial observations, missing stored fields, provenance or clocks. The separate view preserves annual six and quarterly five target sets; quarter/half-year/standalone fields are not merged. Definitions remain separately pending.
- Actual dry run/import/CLI replay, cutoffs/readiness/retention audits and all 19 batch reconstructions/rebuild/replays pass. Validation: 340 Python tests (271 existing warnings), 41 JS/TS tests and build passed. Browser verified both metadata reports; temporary server stopped. No RRG UI change.
- Stored metadata gaps remain 44; 11 validated supports leave 33 pending. Definition reviews pending 104; 27 selected balance contexts still separately supported. No original-publication/feature/Phase 4 certification.
- Store: 202 financial observations, 79 events/five issues, 186 sources/149 artifacts, 529 securities. Digest `f076cf0cdfc5fd5cb3bad0e38fb8312cac65b29970524d98dcee92ca4c1ad4e4`. No new provider call/download/payment/dependency-file change. Continuing automatically to HDFCBANK accounting evidence. Report: `research/dvmg/reports/phase-3-apar-quarterly-metadata.md`.


## 2026-12-11 - DVMG HDFCBANK banking metadata admission

- Reviewed/rendered original PDF pages 8/11 and reconstructed two consolidated quarter observations with exact six-column dates, amounts and after-minority endpoint diagnostic. Banking-specific Accounting Standards / Banking Regulation Act / RBI framework retains applicable IRDAI caveat; no Ind AS substitution or non-financial model inference.
- Admitted two separate metadata events. All 202 financial rows, old missing fields, provenance and clocks unchanged. Readiness now exposes recorded versus separately supported model tags; HDFCBANK remains recorded Unrecorded beside supported bank. Specialized-accounting evidence count is five entities.
- Actual dry run/import/CLI replay, cutoffs/retention/readiness audit and all 20 batch reconstruction/rebuild/replays pass. Full Python suite 349 passed (271 existing warnings); 41 JS/TS and build passed during this metadata increment. Browser verified bank report and separate model cells; temporary server stopped. No RRG UI change.
- Store: 202 financial observations, 81 events/five issues, 191 sources/153 artifacts, 529 securities. Digest `cd25a4cef7ad497a924612f52aa0845c0166c525002a4be517392c95a27f8bc3`. Stored metadata gaps 44, supported 13, pending 31; definitions pending 104. No original-publication/Phase 4 certification.
- No new provider call/download/payment/dependency-file change. Continuing automatically to KEI's 11 preserved-source metadata observations. Report: `research/dvmg/reports/phase-3-hdfc-metadata.md`.


## 2026-12-11 - DVMG KEI metadata and OCR reconstruction

- Reviewed eight full original PDF pages and reconstructed 11 exact-source metadata claims. INR-million amounts divide by ten; annual P&L uses fourth column, quarterly values first column. Instants, annual periods and quarters remain distinct. Ind AS notes and source Cables/Wires/EPC research classification explicitly supported.
- Corrupted revised-Q1 text was not trusted or patched by guess. Fresh 5000-pixel render/Tesseract PSM 4 recovered the values and visually checked source agrees; independent PSM 3 agrees on selected cells. Source/render/OCR hashes, version and recipes preserved and reproduced offline; changed outputs fail closed.
- Admitted 11 separately timed events without changing any of 202 financial rows, stored missing fields, provenance or clocks. Actual dry run/import/audit/CLI replay and all 21 batch reconstruction/rebuild/replays pass. 357 Python tests (271 existing warnings); 41 JS/TS and build passed during metadata implementation. Browser verified 11 rows; server stopped. No RRG UI change.
- Store: 202 financial observations, 92 events/five issues, 207 sources/166 artifacts, 529 securities. Digest `5d53a45f1c62d1e1cc8098ce92891057ba22db3b1f1f0c813e726a30902d7686`. Stored metadata gaps 44, validated supports 24, pending 20. Definitions pending 104; original-publication and Phase 4 uncertified.
- No new provider call/download/payment/dependency-file change. Continuing automatically to POLYCAB 8, RECLTD 7 and SUZLON 5 metadata observations. Report: `research/dvmg/reports/phase-3-kei-metadata.md`.


## 2026-12-11 - DVMG POLYCAB legacy PDF metadata

- Eight separately timed metadata claims admitted after exact source reconstruction and full-page review. Parent/group profit and equity/NCI diagnostics pass; original PDF observations remain separate from the BSE window. All 202 financial rows, old missing fields, provenance and clocks unchanged.
- Actual dry run/import/audit/CLI replay and 22 batch rebuild/replays pass. 364 Python tests (271 existing warnings); 41 JS/TS and build passed during metadata implementation. Browser verified eight rows; server stopped.
- Store: 100 events, five issues, 216 sources/174 artifacts, 529 securities. Digest `23ce76b3dba71dd6612531e73af58d83b42db0a053c1fe6f28cce374616eb8d2`. Stored gaps 44, validated supports 32, pending 12; definitions pending 104. Phase 4 remains unavailable.
- Report: `research/dvmg/reports/phase-3-polycab-metadata.md`. Continuing automatically to RECLTD/SUZLON framework evidence.


## 2026-12-11 - DVMG RECLTD regime-only metadata

- Seven Ind AS regime annotations admitted from original XBRL plus complete consolidated BSE notes. Field-specific claims preserve recorded NBFC model, old annual labels, prior instant claims and unavailable revenue. All 202 financial rows and clocks unchanged.
- New partial-field/missing-value regression cases pass; 375 Python tests (271 warnings). Actual dry run/import/audit/CLI replay, all 23 batch rebuild/replays and browser checks pass. Server stopped.
- Store 107 events, five issues, 224 sources/181 artifacts, 529 securities; digest `175f3f0a2a5477e127b13ef664d67c97be0532bfee6de13ade7592302411e62e`. Stored gaps 44, validated supports 39, pending 5; definitions pending 104.
- DalalOS discovery located complete REC/Suzlon filings; four calls/two existing credits, three public PDF downloads, no payment. Report `research/dvmg/reports/phase-3-rec-metadata.md`. Continuing automatically to five Suzlon metadata targets; Phase 4 remains unavailable.


## 2026-12-11 - DVMG SUZLON metadata and definition worklist

- Admitted five exact-source Suzlon metadata claims, matching old source tables to full BSE consolidated audit/review attachments. Annual fourth-column P&L, third-column consolidated cash flow and first-column Q2 checks pass. All 202 financial rows and original clocks/fields unchanged.
- All 24 admitted batches reconstruct/rebuild/replay; actual CLI replay preserves first report/clock. 384 Python tests at admission; 387 after definition inventory (271 existing warnings). Earlier 41 JS/TS/build remain applicable with no frontend changes. Browser verified all 44 metadata supports and 109-row definition inventory; server stopped.
- Store 112 events, five issues, 237 sources/192 artifacts, 529 securities. Digest `85b14bc2d1656ef9bb71fc6d3d6d6e479bfe9c155c4d301860cc5e69d267a8a9`. Stored metadata gaps 44, separate supports 44, pending zero. No financial fill or Phase 4 certification.
- Continued automatically to a read-only exact-source definition inventory: 109 missing stored definitions, five supported, 104 pending across ten issuers; 15 visible originals hash checked. Three new cutoff/binding/tamper tests pass. Next APARINDS annual six then quarterly five source definitions. Reports `research/dvmg/reports/phase-3-suzlon-metadata.md` and `research/dvmg/reports/phase-3-definition-inventory.md`.


## 2026-12-12 - APARINDS annual source definitions

- Six separate source-definition events admitted after exact original PDF row/scope reconstruction and full-page visual review. Balance, tax and signed CFO diagnostics reconcile; printed profit-plus-OCI versus comprehensive-income difference of INR 0.01 crore is preserved without correction or inferred cause. All 202 financial rows, stored definitions and clocks unchanged.
- Explicit issuer-scoped frozen definition view, cutoff/conflict/provenance/supersession/rollback tests, actual dry run/import/audit/CLI replay and all 25 batch rebuild/replays pass. 405 Python tests (271 warnings), 41 JS/TS and build pass. Browser verified six rows; server stopped.
- Store 118 events, five issues, 245 sources/194 artifacts, 529 securities; digest `7f53ca329c31d459f8ade6c2627ed9e2ae487132a0ac9dbb3f1c3f897ff7c319`. Definitions 109 stored gaps, 11 supports, 98 pending; metadata supports 44 and balance contexts 27 retained. Phase 4 unavailable.
- Report `research/dvmg/reports/phase-3-apar-annual-definitions.md`. No provider call/download/payment. Continuing automatically to five APAR quarterly definition targets.


## 2026-12-12 - APAR quarterly definitions and NBFC source review

- Admitted five source-specific quarterly definitions, retaining group versus owners profit and quarter/half-year/standalone distinctions. Current endpoint diagnostics pass. Original/later June OCI difference remains unreconciled; native Q2 comparative sales text stays unrepaired. No missing marker becomes a stored zero. All 202 financial rows/definitions/clocks unchanged.
- All 26 batches reconstruct/rebuild/replay; actual CLI replay first report/clock preserved. Full Python 412 passed (271 warnings); 41 JS/TS and build passed during definition implementation. Browser verified five quarterly rows and 109-row definition inventory (16 supported / 93 pending); server stopped.
- Store: 123 events, five issues, 256 sources/196 artifacts, 529 securities; digest `e4c0226efbd198545e70e2f764667d01870a447b340f15314339ace5ed78ff32`. Metadata supports 44 and selected balance contexts 27 retained. Phase 4 unavailable.
- Continued automatically to BAJFINANCE: 16 exact original targets and source keys frozen in a source-review plan after five full PDF pages were inspected. NBFC liabilities, total equity/NCI, signed exceptional item and lending cash-flow endpoints need independent reconstruction before definition admission. No Bajaj claims admitted; DB unchanged by plan. Report `research/dvmg/reports/phase-3-apar-quarterly-definitions.md`. No provider calls/downloads/payments.


## December 12, 2026 — Current-data DVMG pilot verified

Latest complete brief replaces historical-first sequencing; user defers backtesting and permits Screener MCP/yfinance/free sources. Implemented configurable independent D/V/M/G engine, fixed eligibility, source-specific adapters, coverage/risks, five OR routes, borderline/insufficient queues, dated snapshots, API and dashboard score explanations. Real complete Nifty50 pilot: 50 eligible, standard D37/V13/M50/G32; 1 primary, 4 borderline, 38 insufficient, 7 not shortlisted. Combined retained 43. No all-India/recall claim. Python456, JS/TS41, build and browser pass; historical DB unchanged. See `research/dvmg/reports/current-data-implementation.md`. Continuing to broader current-data coverage, not backtesting.


## December12,2026 — Current Nifty500 release verified

Activated current-0.3 over500 records:495 eligible,4 ineligible,1 pending (IGIL15-month period). Provisional confirmed-eligible reference policy is explicit. Published D362/V292/M389/G328; primary15/borderline19/insufficient253/not-shortlisted209/ineligible4. Full five-kind Screener acquisition, ten standalone recoveries,85 financial income definitions, matched official TRI/yfinance dates and raw denominator/source-quality safeguards. Python470,JS/TS41,build/browser pass. Historical DB unchanged. See `research/dvmg/reports/current-nifty500-implementation.md`. Continuing automatically to source-supported recovery/improvement OR routes; no backtesting.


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


## December12,2026 — saved lender history feasibility reviewed

Read-only59-lender/118-source audit completed; all59 have4+Screener annual labels but no certified four-endpoint NII/PAT series.20NII-overlap agreements/31PAT agreements/5both within₹1cr across3overlaps; allfivebanks,zeroNBFCNIIproxyagreements. No providerhistorysplicing or Ggatechanges. Active0.7SHA and historicalDB unchanged; all118sourcehashes verified. Detailedreport reports/current-lender-history-feasibility.md/.json; script scripts/audit_dvmg_lender_history.py. Next primary annual lender NII/PAT definition/period/scope reconciliation.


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


## December 12, 2026 — staged SBI/Kotak/Axis source review

Reviewed six complete PDF pages across three official FY2025 filings, with exact matching consolidated scope. Source bytes, native extraction, rendered pages and retrieval provenance are hashed in next-bank-review/review.json; the isolated audit confirms current identities, prospective cross-policy feature windows and no changes to any active input or historical database. Kotak standalone page33 is explicitly rejected; consolidated page22 has native date artifacts requiring clean evidence or separately pinned OCR. All three latest FY2026 comparison/perimeter reviews remain pending. No new scoring claims admitted. See research/dvmg/reports/current-next-bank-source-review.md/.json; repeat python3 scripts/audit_dvmg_bank_review_staging.py.

565Python/41JS-TS/build/source reconstruction/browser checks passed. Browser refreshed current0.11 and verified ICICI0%Growth, five annual exclusions and sourcepage16 provenance; restored full500marketcap-descending view, no consoleerrors. No backtests/payments/historyadmissions.


## December 12, 2026 — completed source-only downside-first DVMG app (current-1.0.2)

Activated a separately versioned current-data product using only preserved Screener.in MCP responses and yfinance analytics. The frozen local identity list contains501 records; it is not claimed as certified current Nifty500 membership or a complete all-India universe. Eligibility:475confirmed/22pending/4ineligible. Published independent scores D353/V286/M471/G325. Risk decisions:150retained for research,339needs review,12excluded by rules;69of the retained match an upside route. Four scores remain independent and are never combined.

The supplied attribution files informed cash-flow yield, interest-cover improvement, leverage improvement and ROCE improvement without importing SHAP weights, vendor predictions or models. Growth remains independent with3/5year revenue/EPS growth, recent YoY, acceleration, consistency and margin improvement. Valuation includes3/5year fiscal-year-end historical PE/PB where appropriate. Fundamental opportunity routes can qualify without strong M. Severe financial-risk combinations cannot be overridden by growth or a route match. Explicit Screener pledge/holding-change flags require review; missing flags never mean zero. Source-defined REIT security types are excluded even where the name omits REIT. Financial/holding models do not receive industrial substitutes.

Dashboard:decision cards/filters, source-backed factor and risk explanations, sorting/pagination, reset, filtered CSV export, source dates, coverage, methodology/risk rules and explicit missing evidence. On-demand npm run dvmg:refresh uses only the permitted providers in a new isolated vintage and audits before activation. No backtesting, payments, historical evidence admission or original-clock mutation.

Acceptance:592Python/43JS-TS tests, production build,3023-entry source-manifest validation, independent numerical reconstruction of valuation medians/cash yields/improvement metrics/price RS/industry comparisons, historicalDBdigest and browser checks pass. Browser verified current1.0.2,69candidates/12excluded, independentGrowth,3/5yearPE, bankGwithheld, financial-risk reasons, CSVdownload12rows, reset501view, no consoleerrors. Live app http://127.0.0.1:5184/?module=dvmg (tab4deliverable); original services retained. Prior0.11and1.0/1.0.1sources/snapshots remain saved. Guide research/dvmg/CURRENT_APP_GUIDE.md; audit research/dvmg/reports/source-only-release-checks.json.
