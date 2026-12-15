# Phase 3 reviewed financial admission

December 11, 2026 (India). Admitted the bounded source-checked FY2026 sample to
the local research evidence store. This increment remains in Phase 3; it does
not calculate features, scores, historical returns or production analytics.

## Admitted evidence

The immutable [review batch](phase-3/reviewed-admission/batch.json) contains **60
cross-checked reported values and three explicit unavailable fields**, across
BSE, POWERINDIA, POLYCAB, IDEA, INDHOTEL, LODHA, RECLTD, SHREECEM and UNITDSPR.
Each value was recomputed from preserved original exchange bytes and compared
with the captured provider response before import. The three unavailable fields
remain null, with primary/provider availability recorded separately. They are
not zero and do not receive a convenient substitute.

The importer rechecks input hashes, exact source URL, ISIN, symbol, reporting
basis, annual window and all comparison results against the review batch. Both
original and vendor files are linked, with the frozen batch as curation evidence.
Reported INR and normalized INR crore amounts remain distinct. Source concepts,
numeric context IDs, filing ISIN, missing states and quality flags are retained.

VAML is excluded from numeric admission because its reviewed pre-demerger scope
requires separate treatment. The source identity review remains preserved in the
earlier report. No historical ISIN/series validity interval is inferred: the new
observations carry a filing ISIN but no certified historical security link.

UNITDSPR's reported revenue includes excise duty, with a different net segment
basis retained in its source notes. Other revenue definitions remain explicitly
unverified for cross-company comparisons. Financial query groups now include
`metric_definition`, so different definitions cannot collapse into one group.
Legacy observations with unspecified scope remain separate; no old facts were
rewritten or silently merged with this cross-check.

RECLTD retains the NBFC accounting model. Its accounting-regime label remains
unverified rather than inferred from an ordinary non-financial template. Missing
owners' profit and the unavailable exact NBFC vendor revenue field stay visible.
These checks establish selected reported values, not financial reliability,
statement completeness or comparability for scoring.

## Clocks, backup and reproducibility

First admission occurred at `2026-12-11T04:58:01.095518Z` (10:28:01 India).
No filing date, financial year end or previous source retrieval was used to
backdate local database knowledge. An aware cutoff one microsecond before
admission returns the original 109 financial observations and none of this batch.
After admission the store contains **172 financial observations: 169 numeric
and three unavailable**. Original-vintage mode still returns zero.

SQLite created a consistent pre-admission backup:
`data/dvmg/backups/evidence-before-reviewed-2026-12-11T045801063886Z.sqlite`.
Every previous evidence row remains unchanged. Re-import is idempotent and
preserves the first admission report/clock. Raw originals, frozen artifacts,
backups, database and snapshot are ignored local data and need joint backup.

Current logical digest:
`81692bb25acd4ad6d955320deb37485ff45fa15936b924933bd811478a108e6a`.
The store contains 100 sources, 83 artifacts and 529 security references; no new
historical security mapping was created. All 300 XML revision facts, membership,
event, price and quarantine observations remain unchanged.

```sh
python3 scripts/import_dvmg_reviewed.py validate
python3 scripts/import_dvmg_reviewed.py import
python3 scripts/audit_dvmg_reviewed.py
python3 scripts/query_dvmg_evidence.py financial --as-of now --summary
```

`prepare` created the fixed batch once and refuses to overwrite it. Validation
and import use preserved evidence only, with no provider or network requests.
The current audit checks row retention, cutoffs, null states, zero original-vintage
results, fresh logical rebuild and repeat import using a temporary rebuilt copy.
Earlier stage-specific audits/reports retain their original baseline counts and
digests; use this increment's audit for the expanded current store.

- [First import and backup record](phase-3/reviewed-admission/import-validation.json)
- [Current-store verification](phase-3/reviewed-admission/store-validation.json)

## Verification and remaining work

Four new synthetic-fixture tests cover tampering before admission, all-or-nothing
rollback, knowledge/review clocks, missing values, independent metric definitions
and repeat import. Synthetic values enter tests only. **194 Python tests passed**
(271 existing pandas warnings), **41 JS/TS tests passed**, production build passed.
The real batch passed a dry run on a rebuilt copy before live import, then passed
integrity, row-preservation, cutoff and rebuild checks. The existing localhost
preview remains blank in the in-app browser; no frontend code changed or visual
pass is claimed.

No provider calls, payments or new dependencies were required. Zero financial
observations have certified original-publication availability. Historical
identity validity, original-byte publication/version lineage and broader uniform
period coverage remain Phase 3 work. The next increment should establish bounded
identity-event records and admission rules before expanding financial history.
No Phase 4 work has started.
