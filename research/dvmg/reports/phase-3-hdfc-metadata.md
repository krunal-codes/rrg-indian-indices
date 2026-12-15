# Phase 3 - HDFCBANK banking metadata admission

Completed December 11, 2026 (India). Two separately timed claims support the
banking metadata for the selected consolidated July-September 2026 observations.
All 202 financial observations, missing stored fields, provenance and clocks
remain unchanged.

[Open report](phase-3/hdfc-metadata/current.html) /
[JSON](phase-3/hdfc-metadata/current.json).

## Exact source and accounting distinction

The original [HDFCBANK financial results PDF](https://www.hdfc.bank.in/tamil/content/dam/hdfcbankpws/in/en/pdf/about-us/financial-results/2026-2027/quarter-2/financial-results-for-the-quarter-ended-sep-30-2026.pdf)
was already preserved with SHA-256
`7e9df95fb8f4bedaf9fe5873d20aa0f99aede0ae2cc212719737f85c18dec531`.
Full PDF pages 8 and 11 were rendered and visually checked. The statement date
columns separate the current quarter, comparatives, half-year and annual period.
The selected current-quarter interest earned is 95,131.63 crore; profit after
minority interest is 20,700.03 crore. A source-layout diagnostic checks profit
before minority interest minus minority interest against the selected endpoint.
No new metric definition or alias is admitted.

The consolidated note cites Accounting Standards under Section 133, the Banking
Regulation Act, RBI directions and applicable IRDAI provisions for insurance
entities. The separate regime label preserves that group caveat:
`AS / Banking Regulation Act / RBI / applicable IRDAI`.
It is not replaced with APARINDS's Ind AS tag. The bank model is an explicit
research classification from disclosed banking identity/regulatory evidence.
This does not certify a uniform model for every consolidated subsidiary.

The preserved OCR layer uses uppercase O for zero in some numeric cells. The
parser converts only numeric-cell/date tokens, checked against rendered pages;
source prose is never globally rewritten. All six date/amount columns and the
exact selected old amounts are checked.

## Separate annotation and validation

The shared metadata importer checks frozen old rows and original source keys,
source hashes, values, scope and review clocks. Atomic admission appends events;
it never rewrites the financial rows. Frozen curation and source input checks,
financial conflicts, missing evidence and explicit supersession gate the view.
Original-vintage mode stays empty; actual CLI replay preserves first reports.

Readiness now displays recorded and separately supported model labels in separate
columns. HDFCBANK's old recorded label remains Unrecorded; its separate supported
bank model triggers the specialized accounting flag. Five entities now require
specialized models through recorded or separately validated evidence. Raw
metadata event counts in the coverage ledger never substitute for view validation.

Actual rebuilt dry run, live import, CLI replay, retention/cutoff/readiness audit
and all **20 batch reconstructions/rebuild/replays** pass. Full Python suite:
**349 passed** (271 existing warnings). The 41 JS/TS tests and production build
passed during the metadata implementation; no frontend source changed.
Browser verified the two-row report and separate Unrecorded/bank readiness cells.
Temporary server stopped. No RRG application UI change.

```sh
python3 scripts/audit_dvmg_hdfc_metadata.py
python3 scripts/dvmg_hdfc_metadata.py validate
python3 scripts/audit_dvmg_hdfc_metadata_admission.py
python3 scripts/check_dvmg_phase3.py
```

First admission: `2026-12-11T13:35:58.860853Z`.
Backup: `data/dvmg/backups/evidence-before-hdfcbank-metadata-scope-2026-12-11T133558846133Z.sqlite`.
Current store: 202 financial observations, 81 events, five issues, 191 sources,
153 artifacts and 529 securities. Logical digest:
`cd25a4cef7ad497a924612f52aa0845c0166c525002a4be517392c95a27f8bc3`.

Stored incomplete metadata remains 44 rows, with 13 separately supported and 31
pending. Definitions pending 104; all 27 selected balance contexts still supported.
No original-publication, complete-history, uniform-feature or Phase 4 certification.
No new provider call, download, payment or dependency-file change was required.
Continuing automatically to KEI's preserved-source metadata worklist.
