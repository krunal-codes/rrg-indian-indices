# Phase 3 - Polycab history admission and timed scope claims

Completed December 11, 2026 (India), within Phase 3. Admitted **14 selected
financial observations**, seven each for FY2024/FY2025; **three separately timed
scope-review events** for existing FY2026 balance-sheet observations; and one
window reconciliation event. Seven existing FY2026 financial records receive
later BSE support/curation links without duplicated values or rewritten scopes.

Open the generated [Polycab report](phase-3/polycab-admission/current.html) or
[current JSON view](phase-3/polycab-admission/current.json). These are dated
research exports. The temporary localhost verification server has been stopped.

## Financial and scope behavior

| Period ended | New financial observations | Existing observations supported | New scope claims |
| --- | ---: | ---: | ---: |
| March 31, 2024 | 7 | 0 | 0 |
| March 31, 2025 | 7 | 0 | 0 |
| March 31, 2026 | 0 | 7 | 3 |

The selected fields are revenue from operations, group profit after tax, owners'
profit, total assets, total liabilities, owners' equity and net operating cash
flow. New balance-sheet records are instants with null duration starts; new
income/cash-flow records retain exact annual durations. Decimal normalization
preserves the original INR amounts. No missing value is filled with zero.

The existing FY2026 assets, liabilities and owners' equity records retain their
stored `annual` labels and April 1, 2025 starts. Separate claims identify their
original source contexts as March 31, 2026 instants. Each claim points to the
exact old observation, source concept/context, value and BSE hash. The view shows
stored scope and reviewed source scope side by side with the claim's own
knowledge timestamp. It does not duplicate those financial values into new
instant-scope groups or mutate the old payloads.

Seven exact legacy rows, original-source keys and first knowledge clocks are
frozen in `phase-3/polycab-admission/legacy-review.json` and the admission batch.
The seven new supporting links carry their later observation clocks. A
pre-admission financial query still sees the old FY2026 facts and their original
scope labels, without the new support or scope claims.

## Scoped view and evidence gates

The Polycab view uses the admitted window event and hash-checked frozen batch.
It displays 21 reviewed cells: 14 new observations and seven existing ones.
The separate older PDF observations remain outside this reviewed window; no
unverified alias or source-scope merge is performed.

The window is hidden before its admission. Scope annotations require a visible
claim, its exact expected payload, the matching financial cell, verified original
source and frozen batch curation at the cutoff. Missing evidence, unavailable
financial cells or multiple/incompatible claims withhold the annotation rather
than choose a latest claim. Original-vintage mode returns no rows. Source scope
support does not certify original publication, complete statements, historical
identifier validity or uniform feature inputs.

Fourteen comparative checks remain unavailable in the inspected later
machine-readable files. Their absence does not assert absence of comparative
figures in all other documents. Three annual observations span two growth
intervals; no three-year CAGR, feature, ratio, score or backtest is calculated.

## Reuse and audit correction

The existing window admission and reconciliation code now accepts explicit
source-prefix/entity/validator and batch-scope parameters. TCS retains its old
defaults and source keys; all prior TCS batches replay unchanged. Polycab's
separate module supplies its validated plan and scope-review layer.

An earlier definition-admission audit compared its old financial snapshot with
the entire current store. That would incorrectly reject later legitimate
financial additions. It now compares the old snapshot with financial rows at
**that definition admission's own cutoff**, while still requiring every old row
to be retained unchanged. A regression test verifies that later additions are
allowed and cannot be mistaken for facts present at the earlier cutoff.

## Reproduction and validation

```sh
python3 scripts/dvmg_polycab_admission.py validate
python3 scripts/dvmg_polycab_admission.py view
python3 scripts/audit_dvmg_polycab_admission.py
python3 scripts/check_dvmg_phase3.py
```

The read-only audit checks all earlier table rows, 14 new financial facts, four
new events, seven unchanged legacy rows/clocks, late supporting-link visibility,
annual/instant scopes, view cutoffs, rebuild and replay. It exports current,
pre-admission and original-vintage JSON plus the browser report. The coverage
ledger counts three Polycab scope claims separately from financial observations
and five TCS definition claims.

Actual dry run, live import, actual CLI replay and temporary rebuild/replay pass.
CLI replay preserves the first admission report and clock. **252 Python tests
passed** (271 existing pandas warnings), **41 JS/TS tests passed**, and the
production build passed. Five focused coverage-ledger tests also pass after the
scope-count addition. Four new synthetic Polycab cases cover immutable old rows,
zero values, timed scope overlays, frozen curation, missing/conflicting claims,
rollback after late failure, target/value mismatches, tampering and future review.
The additional definition-audit cutoff regression passes.

All **nine admitted batches** reconstruct, rebuild and replay unchanged. Browser
inspection verified all 21 report rows, the three old annual labels beside the
new instant-scope claims, their timestamps and BSE source links. No RRG
application UI changed.

## Current store and remaining work

First admission: `2026-12-11T10:22:18.361312Z` (15:52:18 India).
Backup: `data/dvmg/backups/evidence-before-polycab-2026-12-11T102218332872Z.sqlite`.

The store now has **202 financial observations** (199 numeric, three unavailable),
44 events, five evidence issues, two membership snapshots, two price records,
300 revision facts, 153 sources, 127 artifacts and 529 securities. Financial
issuer count stays 18. The 105-identity cohort has 13 candidate financial matches
and 147 observations, while 92 identities still lack financial observations.
Five supplementary issuers retain 55 observations. Counts do not imply complete
statements or certified historical membership.

Logical digest:
`a2b56d2d1ac771fb98fbb7599187852b0f869797ebf3aaefa55da8f70a7393e0`.

No new provider call, payment or dependency was required for this admission.
The earlier acquisition cost remains in the source-window report. Original
publication certifications remain zero. Phase 3 remains incomplete; Phase 4 has
not started.

Next within Phase 3: consolidate a cross-issuer scope/readiness matrix to expose
remaining duration labels, definition gaps and bounded acquisition priorities
before expanding the historical dataset further.
