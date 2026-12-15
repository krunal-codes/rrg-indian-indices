# Phase 3 - APARINDS quarterly metadata admission

Completed December 11, 2026 (India). Five separate metadata claims complete the
11-row APARINDS metadata worklist beside the six annual claims. All 202 financial
observations, original missing fields, provenance and first knowledge clocks
remain unchanged.

[Open quarterly report](phase-3/apar-quarterly-metadata/current.html) /
[JSON](phase-3/apar-quarterly-metadata/current.json).

## Source review

The original Q1 and Q2 PDFs were already preserved. Full statement page 3 and
notes page 5 were rendered and visually checked in each. The consolidated
auditor reports on Q1 page 8 and Q2 page 10 were checked separately from the
standalone reports. Six relevant full-page render hashes, original PDF hashes
and exact frozen old observation/source keys are preserved in
[the source review](phase-3/apar-quarterly-review/review.json).

The parser requires the exact consolidated date-column order and expected four
Q1/six Q2 columns before each source label. It selects the first consolidated
quarter value, excluding half-year/year comparatives and standalone figures.
The accounting regime is supported by the consolidated notes/review reports.
The model remains an explicit research classification supported by disclosed
engineering/manufacturing operations in annual PDF page 187. No earlier public
availability or historical model classification is inferred.

| Selected old metric | Quarter | INR crore |
| --- | --- | ---: |
| Operating revenue | April-June 2026 | 6,591.06 |
| Profit after tax | April-June 2026 | 467.45 |
| Profit attributable to parent | April-June 2026 | 467.45 |
| Operating revenue | July-September 2026 | 6,931.19 |
| Profit after tax | July-September 2026 | 447.32 |

The parent-profit field is matched to its original selected owner row, without
merging it with group profit. The source layout has separate owner, OCI and
comprehensive-income rows; this metadata review does not certify a new metric
definition or create a global alias.

## Admission and validation

The existing metadata admission/view layer is reused. Each claim is tied to the
exact old row, original evidence and frozen review inputs. Cutoffs, conflicts,
missing evidence and explicit supersession gate annotations. The old financial
grouping and missing metadata remain unchanged. The report exporter now filters
to each batch's exact targets, keeping annual and quarterly views distinct.

Actual rebuilt dry run, atomic live admission, actual CLI replay, cutoff and
retention audits passed. First admission report/clock preserved. All **19
batches** reconstruct/rebuild/replay. **340 Python tests** passed (271 existing
warnings); 41 JS/TS tests and production build passed in this increment's
verification. Browser reports verified annual six and quarterly five rows;
temporary server stopped. No RRG application UI changed.

The new regression cases include quarter/standalone/half-year column isolation,
exact date ordering, wrong review basis/date, ambiguous rows, late atomic
rollback and explicit later source supersession.

```sh
python3 scripts/audit_dvmg_apar_quarterly_metadata.py
python3 scripts/dvmg_apar_quarterly_metadata.py validate
python3 scripts/audit_dvmg_apar_quarterly_admission.py
python3 scripts/check_dvmg_phase3.py
```

## Current limits and next action

Readiness retains **44 stored incomplete metadata observations**, with **11
validated separate supports** and **33 pending reviews**. There are still 104
pending definition reviews. All 27 selected balance-context annotations remain
separately supported. No publication/history/comparability/Phase 4 certification.

First quarterly admission: `2026-12-11T13:29:37.073668Z`.
Backup: `data/dvmg/backups/evidence-before-apar-quarterly-metadata-scope-2026-12-11T132937046260Z.sqlite`.
Store: 202 financial observations, 79 events, five issues, 186 sources,
149 admitted artifacts and 529 securities. Digest:
`f076cf0cdfc5fd5cb3bad0e38fb8312cac65b29970524d98dcee92ca4c1ad4e4`.

No new provider call, download, payment or dependency-file change was needed.
Continuing automatically to the remaining accounting-metadata queue; HDFCBANK
must use banking-specific evidence, with no assumed Ind AS or ordinary
non-financial model.
