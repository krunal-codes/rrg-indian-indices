# Phase 3 — reviewed TCS financial-history admission

Completed December 11, 2026 (India), within Phase 3. The source-checked
[TCS FY2024–26 window](phase-3-tcs-financial-window.md) is now represented by
**16 new financial observations, five supporting-evidence updates to existing
observations, and one reconciliation event**. No combined or individual DVMG
scores were calculated. Historical backtest acceptance remains disabled.

## Admission and reconciliation

| Period ended | New financial observations | Existing observations receiving support |
| --- | ---: | ---: |
| March 31, 2024 | 7 | 0 |
| March 31, 2025 | 7 | 0 |
| March 31, 2026 | 2 | 5 |

The five existing FY2026 values are revenue from operations, group profit after
tax, profit attributable to owners, operating cash flow and total assets. The
frozen legacy review records their exact keys, payloads, scopes and original
provenance. Values, consolidated basis, accounting model/regime, duration versus
instant and reporting dates were checked explicitly against the BSE window.
The importer refuses a mismatch rather than choosing a newer source.

Each matching old fact receives a new BSE **supporting** link and batch-curation
link. Its payload, original-source provenance, financial observation key and
first knowledge timestamps stay unchanged. Supporting links have their own later
timestamps, so an earlier query cannot see this new evidence. Current BSE support
does not upgrade the earlier annual-report mirror to primary-host byte identity.

FY2026 total liabilities (₹73,894 crore) and equity attributable to owners
(₹107,240 crore) are new reported observations. The latter differs from the
existing total equity (₹108,478 crore, including non-controlling interests).
No equity measures are merged. Total liabilities was read directly from the
filing, without synthesizing a value from legacy liability components.

All new balance-sheet observations use `period_kind=instant` and null
`period_start`; income and cash-flow observations use their exact annual
durations. INR-to-crore conversion uses decimals. Missing fields are never zero
filled.

## Metric definitions and remaining gaps

The five alias correspondences are explicitly scoped to this reviewed FY2026
reconciliation. Legacy `cash_flow_from_operations` and `profit_after_tax`
remain as stored; new source-checked history uses `net_operating_cash_flow` and
`profit_after_tax_including_nci`. No global metric renaming or automatic series
join was introduced. Existing definitions and source-specific caveats remain
visible. A later query-layer reconciliation must carry those checks before
treating the observations as uniform feature inputs.

The appended event preserves all 14 unavailable comparative checks from the
source audit, vendor plan clipping and the five supported legacy keys. Absent
prior-year contexts in the later machine-readable files do not establish no
revision, nor complete revision history. Three annual periods still span two
growth intervals. No three-year CAGR or financial-quality inference follows.

All observations have null certified/public availability and false point-in-time
readiness. Vendor filing dates remain claims. Historical security validity,
original publication and complete financial statements remain uncertified.

## Reproducibility and validation

- `phase-3/tcs-admission/legacy-review.json` freezes the five pre-admission rows
  and original-source keys; `batch.json` freezes the reviewed admission plan.
- `scripts/import_dvmg_tcs_window.py` reconstructs the source audit, verifies
  hashes/lengths, checks old rows/provenance and imports atomically. A future-dated
  review is rejected before mutation, avoiding early exposure of support links.
- `scripts/audit_dvmg_tcs_admission.py` checks prior-row retention, per-period
  counts, instants/durations, cutoffs, original-vintage refusal, rebuild and replay.
- `scripts/check_dvmg_phase3.py` now validates and replays seven admitted batches
  and reconstructs the TCS source audit. The coverage/acquisition ledger marks
  the bounded reviewed window, while leaving completeness/certification false.

The actual dry run, live import, actual CLI replay and temporary rebuild/replay
passed. All earlier table rows are retained unchanged. Five old TCS observation
keys remain present before admission, while their late support is hidden; the
17 new observation keys are hidden. There are 32 selected TCS financial groups,
with no duplicated or conflicted groups. Original-vintage and pre-capture
historical queries remain empty. The first admission report and clock survive
the actual CLI replay unchanged.

**231 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Five new synthetic-fixture tests cover
deduplication, cutoff-aware support, scope/value conflicts, rollback after partial
work, source/batch tampering and future-review refusal. Browser inspection of the
actual FY2026 BSE filing confirmed identity, consolidated annual columns and the
distinct owners' equity/total equity and reported liabilities values. No frontend
code changed; this is source verification, not a new application visual-pass claim.

## Current store

The pre-admission backup is
`data/dvmg/backups/evidence-before-tcs-2026-12-11T081051108746Z.sqlite`.
First admission: `2026-12-11T08:10:51.132032Z` (13:40:51 India).

Current counts: **188 financial observations** (185 numeric, three unavailable),
35 events, five evidence issues, two membership snapshots, two price records,
300 revision facts, 144 sources, 121 artifacts and 529 securities. Financial
issuer count stays 18. The 105-identity cohort has 13 symbol-matched financial
candidates with 133 observations; 92 identities still lack financial observations.
Five supplementary issuers retain 55 observations. These are evidence counts,
not complete statements or certified historical-universe membership.

Logical digest:
`87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`.

No new DalalOS call, provider payment, subscription or dependency was required.
Original raw files were reused. Earlier acquisition costs remain documented in
the source-window report. Phase 3 remains incomplete; Phase 4 has not started.

Reproduce offline:

```sh
python3 scripts/import_dvmg_tcs_window.py validate
python3 scripts/audit_dvmg_tcs_admission.py
python3 scripts/check_dvmg_phase3.py
```

Next within Phase 3: add an explicit, cutoff-aware reconciliation view for the
reviewed period/metric correspondences, without rewriting legacy definitions or
certifying publication. Use that view to expose the actual coverage gaps before
expanding acquisition.
