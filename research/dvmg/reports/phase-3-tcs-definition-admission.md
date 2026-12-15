# Phase 3 - timed TCS definition-claim admission

Completed December 11, 2026 (India). The five
[source-reviewed FY2026 definitions](phase-3-tcs-definitions.md) are now admitted
as **five separately timed event observations**. The TCS reconciliation view
shows each supported definition beside its unchanged legacy stored definition.
All 188 financial observations remain exactly unchanged.

Open the updated [reconciliation report](phase-3/tcs-reconciliation/current.html).
The original field still reads "Unrecorded legacy definition" for five rows;
the adjacent column shows the reviewed current-period scope and claim-observation
clock. Earlier years and the two other FY2026 fields receive no inferred overlay.
These are dated research exports, not a refreshed application dashboard.

## Admission boundaries

`scripts/dvmg_tcs_definition_claims.py` reconstructs the previous source review,
verifies inputs and matches every claim to the exact existing financial
observation, issuer, metric, definition, value, reporting scope and PDF hash.
It imports atomically with a consistent pre-admission backup. Future-dated
reviews, mismatched targets and tampered inputs are rejected before admission.

Each event links the preserved annual-report mirror, BSE filing, frozen candidate
review and frozen admission batch. The mirror provenance limit remains explicit.
No historical security, original-publication or global metric-alias certification
is added. No financial values are duplicated or financial payloads edited.

The original candidate review remains preserved as a record of the preceding
review stage. Its own zero-admission result describes that stage; this later
batch records the five actual event admissions.

## Cutoff-aware view

The definition layer queries only visible event observations and evidence links
at the requested cutoff. It requires the exact target financial cell and scope,
verified original/supporting sources, the candidate-review hash and matching
hash-checked frozen batch curation. Editing a working batch cannot rewrite the
admitted overlay. A missing source, incompatible scope, multiple claims or an
unavailable financial cell withholds the definition instead of selecting a latest
claim or inferring a replacement.

One microsecond before this admission, all 21 reviewed financial cells remain
visible but none has a separate reviewed definition. After admission, five cells
have the separate current-period scope description, while all five original
stored definitions remain null. Financial values and their original knowledge
clocks remain unchanged. Original-vintage mode still returns no financial rows.

The view does not turn these five descriptions into a globally uniform feature
series. Fourteen prior-year comparative checks remain unavailable in the later
machine-readable files; the source review separately noted PDF comparative
columns. Publication/version-history limitations and the cash-flow subtotal
distinction remain in force. No feature, ratio, score or backtest is computed.

## Reproduction and validation

```sh
python3 scripts/dvmg_tcs_definition_claims.py validate
python3 scripts/audit_dvmg_tcs_definition_admission.py
python3 scripts/audit_dvmg_tcs_reconciliation.py
python3 scripts/check_dvmg_phase3.py
```

The read-only definition-admission audit exports
`phase-3/tcs-definition-admission/current-overlay.json` and
`before-definition-admission.json`, and verifies prior-row retention, unchanged
financial rows, overlay cutoffs, rebuild and replay. The coverage ledger now
counts five visible TCS definition claims separately from financial evidence.
The consolidated checker reconstructs and replays **eight** admission batches.

The actual dry run, live import, actual CLI replay and temporary rebuild/replay
passed. CLI replay preserves the first admission report and its clock.
**245 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Five focused coverage-ledger tests
also pass after the ledger-count addition. Four new synthetic admission tests
cover immutable old facts, zero values, cutoff-aware claims, frozen evidence,
missing supporting sources, scope conflicts, ambiguous claims, rollback,
tampering and future-review refusal.

Browser verification confirmed the updated HTML column, five definitions and
their own observation timestamps beside the unchanged legacy definitions. The
temporary localhost server was stopped afterward. No RRG application UI changed.

## Store state and remaining work

First admission: `2026-12-11T08:53:05.828745Z` (14:23:05 India).
Pre-admission backup:
`data/dvmg/backups/evidence-before-definitions-2026-12-11T085305801183Z.sqlite`.

Current store: 188 financial observations (185 numeric, three unavailable),
40 events, five evidence issues, two membership snapshots, two price records,
300 revision facts, 148 sources, 123 artifacts and 529 securities. Financial
issuer count stays 18; original-publication certifications remain zero.

Logical digest:
`98674c11352c38679a2518393b7ccec976b3882ef4e08e82ae33dafc7164598d`.

No new provider call, payment, subscription or dependency was required. The
existing free Poppler tooling remains required for source-review reconstruction.
Phase 3 remains incomplete; Phase 4 has not started.

Next within Phase 3: apply the bounded financial-window and definition workflow
to a second already reviewed non-financial issuer, keeping accounting scope,
historical identity and publication gaps explicit before expanding acquisition.
