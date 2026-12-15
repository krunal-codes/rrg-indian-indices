# Phase 3 — cutoff-aware TCS reconciliation view

Completed December 11, 2026 (India). The scoped read-only view now displays the
21 reviewed TCS values across FY2024–FY2026, with the stored metric name,
definition, accounting basis, instant/annual scope and dated supporting evidence
visible beside each value. **No observations or legacy definitions were changed.**

Open the generated [browser report](phase-3/tcs-reconciliation/current.html) or
[JSON view](phase-3/tcs-reconciliation/current.json). These are dated exports,
not a continuously refreshed dashboard. The local verification server was
stopped after browser inspection; the saved files remain available.

## What the view exposes

| Current reviewed window | Result |
| --- | ---: |
| Periods | FY2024, FY2025, FY2026 |
| Selected fields per period | 7 |
| Available reviewed cells | 21 |
| Local metric-name aliases | 2 |
| Legacy definitions not explicitly recorded | 5 |
| Later-comparative checks unavailable | 14 |

FY2026 `cash_flow_from_operations` is displayed beside the reviewed
`net_operating_cash_flow` label, and `profit_after_tax` beside
`profit_after_tax_including_nci`. This is the explicitly reviewed local
correspondence from the admission batch, without a global alias merge. All five
supported legacy records retain their unrecorded-definition flags, including
the three whose names already match. Equal values or names do not establish
uniform definitions for feature calculation.

Owners' equity remains distinct from total equity. Balance-sheet values remain
year-end instants; annual revenue/profit/cash flow retain their duration scopes.
No unavailable field is filled with zero. No growth feature, ratio or score is
computed. Three annual observations still provide only two growth intervals.

## Evidence and cutoff rules

The view first queries the admitted reconciliation event at the requested
knowledge cutoff. Until that event is visible, it returns no reviewed-window
rows, aliases, comparative presentations or vendor history details. This does
not hide legacy facts from the ordinary financial view; it withholds the later
reconciliation claim.

When the event is visible, the view reads its **frozen admitted batch**, verifies
the curation artifact hash and byte length, checks its review clock and requires
the event payload to match the batch. Editing the working batch file cannot
rewrite the displayed admitted review.

Each new fact needs its expected verified original BSE source and batch-curation
link. Each legacy fact needs its exact unchanged row and its later verified BSE
support/curation links. Both source and link clocks must pass the cutoff. Missing
review evidence produces a null displayed value and an explicit unavailable
status; another year, quarter or nearby observation cannot substitute.

The existing financial resolver supplies conflict/version state. Same-scope
conflicts withhold the value. If explicit version evidence supersedes the
reviewed source, the old reviewed value is withheld rather than displayed as
current or replaced with an unreviewed value. Multiple visible review events
produce a review conflict instead of a latest-timestamp choice.

Original-vintage mode returns no rows. Original publication, complete statements,
complete revision history, historical security validity, uniform feature inputs
and historical backtest acceptance all remain uncertified. Vendor clipping and
the 14 unavailable comparative checks remain in the current JSON view.

## Implementation and verification

`scripts/dvmg_tcs_reconciliation.py` provides the CLI and read-only view.
`scripts/audit_dvmg_tcs_reconciliation.py` exports current, pre-admission and
original-vintage JSON plus the HTML report and validation record. The consolidated
Phase 3 checker now verifies this view alongside all seven admitted-batch replays.

```sh
python3 scripts/dvmg_tcs_reconciliation.py
python3 scripts/dvmg_tcs_reconciliation.py --as-of 2026-12-11T08:10:51.132031Z
python3 scripts/dvmg_tcs_reconciliation.py --mode original-vintage
python3 scripts/audit_dvmg_tcs_reconciliation.py
python3 scripts/check_dvmg_phase3.py
```

The actual pre-admission cutoff is one microsecond before the admission clock:
`2026-12-11T08:10:51.132031Z`. Its export contains no reviewed-window rows or later
review details. The current export contains all 21 values, two name aliases and
five unrecorded legacy definitions. All 14 unavailable comparative checks remain
explicit. Original-vintage output is empty.

**236 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed** and the production build passed. Five new synthetic-only tests cover
cutoff gating, explicit aliases/scopes and zero values, read-only behavior,
working-file edits versus frozen evidence, missing support, later conflicts,
explicit supersession and corrupt curation. The generated report was served only
on localhost and verified in the browser: all 21 rows, stored names/definitions,
evidence clocks and source links were present. No RRG application UI changed.

The database remains at 188 financial observations across 18 issuers. Logical
digest remains `87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`.
No new provider call, payment, dependency or evidence-store mutation was needed.
Phase 3 remains incomplete and Phase 4 has not started.

Next within Phase 3: a bounded source-definition review for the five legacy
fields, preserving the original observations and the new evidence clocks, before
generalizing the view to another issuer.
