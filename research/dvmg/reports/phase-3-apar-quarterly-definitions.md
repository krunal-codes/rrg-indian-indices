# Phase 3 - APARINDS quarterly source definitions

Completed December 12, 2026 (India). Five separately timed definition claims cover the two selected quarterly revenue rows, two after-tax group-profit rows and one June owners-profit row. All 202 financial observations, stored definitions, source links and first knowledge clocks remain unchanged.

[Report](phase-3/apar-quarterly-definitions/current.html) / [JSON](phase-3/apar-quarterly-definitions/current.json) / [Frozen review and diagnostics](phase-3/apar-quarterly-definition-review/review.json).

Both full original page-3 statement renders were re-inspected; existing exact-source metadata reconstruction independently validates dates, basis, units, consolidated auditor notes and model evidence. Selected current revenue is sales plus other operating income, excluding other income. Current profit follows the presented share of associates and printed tax lines; OCI and owners attribution remain separate. Identical reported parent/group amounts do not authorize a metric alias. Half-year, annual and standalone columns are excluded.

Current revenue/income/tax/owner-profit/comprehensive-income diagnostics reconcile. Printed earlier-year-tax and NCI markers are recorded as non-numeric markers; no missing financial value is filled with zero. The Q2 native text corrupts its June sales comparative as `o,5a6.az`; only the visually verified current sales cell is used in the current-quarter diagnostic. That comparative is never repaired or used as a financial value.

Original June-quarter OCI and the later Q2 June comparative differ by INR 109.28 crore (original -138.56 versus later -29.28). The selected original revenue/PAT agree with later comparatives. The OCI difference is explicitly unreconciled; no cause, replacement or historical normalization is certified. These are source-row definitions, not validation of every cell in either filing.

Actual rebuilt dry run, live import, retention/cutoff audit, CLI replay and all 26 batch reconstruction/rebuild/replays passed; first reports/clocks preserved. Full Python suite 412 passed (271 existing warnings). The 41 JS/TS tests and build passed during this definition increment; no frontend source change. Browser verified five quarterly rows and the 109-row definition inventory with 16 supported / 93 pending. Temporary server stopped.

All 11 selected APAR annual/quarterly definitions now have separate support. Stored definition gaps remain 109, validated supports 16 including the five earlier TCS claims, pending 93 across nine issuers. Metadata supports remain 44, selected balance-context supports 27. Source discrepancies, original publication, complete history and Phase 4 remain uncertified.

First admission `2026-12-11T19:11:56.965668Z`; backup `data/dvmg/backups/evidence-before-apar-quarterly-definitions-scope-2026-12-11T191156933627Z.sqlite`. Store: 202 financial observations, 123 events, five issues, 256 sources, 196 artifacts, 529 securities. Digest `e4c0226efbd198545e70e2f764667d01870a447b340f15314339ace5ed78ff32`.

No new provider call, download or payment. Continued automatically to Bajaj Finance source review: five full original pages 13/14/15/16/19 inspected and a 16-target exact-source plan saved under `phase-3/bajfinance-definition-review/review-plan.json`. This plan admits no definition or financial claims; NBFC model and lending cash-flow interpretation remain explicit.
