# Phase 2 — adjacent historical membership reconciliation

Reviewed December 11, 2026 (India). One vendor-recorded transition now reconciles to original
index notices. This does not establish a complete independent historical universe or first-publication
availability. Phase 2 remains partially accepted.

## Adjacent vendor snapshots

Four read-only DalalOS MCP calls retrieved September 29 and September 30, 2026 membership,
two pages per date. Each date reports 501 members, and all 501 distinct ISINs were retained.
The first page contains 500; the last page contains ECLERX. The final page's global `truncated=true`
flag does not imply missing combined rows: offsets, remaining counts, next-cursor termination,
page numbers, identities and total counts were checked across the complete walk.

The exact ISIN-set differences contain **27 additions and 27 removals**, matching the Nifty 500
section of the [official August 10 notice](https://niftyindices.com/Press_Release/ind_prs10082026.pdf).
The notice is now preserved, hashed and visually reviewed; automated extraction of its 54 change
symbols agrees with the earlier transcription. The dates label adjacent vendor snapshots; the
precise intraday cutoff convention was not independently tested.

The vendor's September 30 set contains all 500 ISINs in our Axis fund-published September 30 table,
plus INE0Y9J01020 (resolved by the vendor as HEGRAPHITE). No Axis-only identifiers remain. The
original fund table is retained unchanged; it is not silently augmented and called an observed 501-row table.

## Why an extra constituent is possible

The [September 3 official notice](https://www.niftyindices.com/Press_Release/ind_prs03092026.pdf)
adds HEG's resulting graphite business to Nifty 500 under **DUMMYHEG** from September 7,
after September 4 close. It specifies zero price on inclusion for index accounting.
The [December 3 notice](https://www.niftyindices.com/Press_Release/ind_prs03122026.pdf)
connects that dummy to HEGRAPHITE, reports November 27 listing and exclusion effective December 7
after December 4 close. Both original PDFs were recovered through browser document export and
visually reviewed after bounded urllib downloads timed out.

This supports retaining a temporary extra component through the September rebalance. Do not
force an index to exactly 500 rows by discarding it. The historical notice uses DUMMYHEG; the vendor
resolves the September row to HEGRAPHITE and a current ISIN. Independent historical ISIN continuity
is not established by the notices, which do not print the ISIN. Symbol observations and listing dates
must remain distinct. A zero index-accounting entry is not a free tradable share or an executable
price. Pre-listing momentum/exit prices remain unavailable; membership and tradability need separate fields.

## Rejected pre-event anchor candidate

The linked [UTI SID on AMFI](https://portal.amfiindia.com/spages/14548.pdf) currently serves a November
2026 edition. Its physical pages 46–57 contain a 501-name table headed June 30, 2026, including
September-inclusion names and both HEG-related names. Pages 46, 47 and 57 were visually checked.
Names include truncated fragments and no ISINs. The table is preserved as candidate evidence with
its reported weights, but quarantined for date/scope review. Neither its heading nor the launch
date of the scheme certifies that this currently served table is a June universe. No fuzzy identity
mapping, invented equal weights or synthetic earlier membership was generated. The separately
linked launch SID returned 403; no retries or access bypass attempted.

## Artifacts, cost and acceptance

- `pilot-membership-transition/reconciliation.json`: ISIN differences, residuals, source hashes and dummy-event evidence.
- Four full vendor response pages; `uti-candidate-table.json`; preserved PDF manifests, including failed retrievals.
- Reproduce offline with `python3 scripts/audit_dvmg_transition.py`.
- Four MCP calls, no provider payment or subscription. Measured credit totals are not exposed.
  First pages state `next_charged=true` and describe continuation as a new charged call, contrary
  to the tool description's free-continuation claim; do not budget future bulk calls as free.

The narrower adjacent vendor-transition check passes. A complete independent pre-event primary
anchor, certified historical publication timestamps and full older identity/event history remain
unverified. No production universe/cache, score or backtest changed.

Validation: 149 Python tests passed (271 existing pandas warnings), 41 JS/TS tests passed,
production build passed, saved JSON/response hashes and exact transition residuals verified,
and tracked diff whitespace checks passed. Three new tests reject incomplete/mixed/duplicate
pagination, expose an omitted dummy component and reject malformed/truncated candidate tables.
The in-app PDF viewer exposed a blank accessibility tree; document export succeeded. Source
content was verified from local text extraction and rendered PDF pages, not a claimed browser
visual rendering of the notice. Original failed network attempts remain recorded separately.
