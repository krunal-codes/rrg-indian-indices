# Phase 3 - Incomplete metadata source inventory

Completed December 11, 2026 (India). A read-only cutoff-aware worklist now binds
all 44 incomplete financial observations to their visible original sources,
verified artifact hashes and existing page locators. No metadata claim or new
financial observation was admitted.

[Open HTML worklist](phase-3/metadata-inventory/current.html) or
[JSON with exact source keys and artifact paths](phase-3/metadata-inventory/current.json).
These are dated exports; the temporary browser-verification server is stopped.

## Current coverage

| Issuer | Incomplete observations |
| --- | ---: |
| pilot:APARINDS | 11 |
| pilot:HDFCBANK | 2 |
| pilot:KEI | 11 |
| pilot:POLYCAB | 8 |
| pilot:RECLTD | 7 |
| pilot:SUZLON | 5 |

Thirty-seven observations lack recorded accounting model, accounting regime and
period kind. Seven RECLTD observations have model/period tags but no recorded
accounting regime. These are 44 overlapping row-level gaps, not 118 independent
financial observations. Bank and NBFC model tags must not be guessed from issuer
names.

All 44 rows have exact-source review routes: 37 PDF page references and seven
machine-readable contexts. Eleven unique visible original artifacts were checked
against byte lengths and SHA-256. A preserved page locator is a worklist entry;
it does not establish the missing metadata or document comparability. Wrong
source-hash bindings remain unresolved even if another preserved source exists.
Earlier cutoffs cannot borrow later source evidence or links.

## APARINDS review notes and next step

The next bounded group is six existing APARINDS annual-report observations.
Full PDF pages 185/186/187 were rendered and visually inspected. Source and
render descriptors, frozen old rows and proposed field notes are preserved in
[review notes](phase-3/apar-metadata/review-notes.json). The notes distinguish
source-reported accounting regime and statement headings from the researcher's
business-model classification. Five quarterly APARINDS observations are outside
that annual review and remain pending.

These notes are **not an admitted batch**. Next: implement offline reconstruction
against the exact text, values, page headings and old rows, then separately timed
metadata-claim admission and a cutoff-aware overlay. Keep stored metadata and
first knowledge clocks unchanged. A later classification must not become a
historical model tag automatically. No readiness gap is reduced merely because
review notes exist.

## Verification

Three synthetic regression cases verify late-source cutoffs, wrong source-hash
bindings and tampered artifact refusal while preserving the database digest.
The full Python suite passes **320 tests** (271 existing pandas warnings).
Previously verified 41 JS/TS tests and production build still apply; there was
no frontend change. All **17 admission batches** reconstruct/rebuild/replay;
the consolidated checker now ensures inventory counts equal the readiness
matrix. Browser verification confirmed the 44-row worklist and explicit
unrecorded model labels, including HDFCBANK and RECLTD's separate NBFC tag.

```sh
python3 scripts/dvmg_metadata_inventory.py
python3 scripts/check_dvmg_phase3.py
uv run --with-requirements requirements-api.txt --with pytest pytest -q
```

No provider calls, downloads, payments or dependency-file changes were required.
The evidence store remains at 202 financial observations, 68 events, five issues,
169 sources, 135 admitted artifacts and 529 securities. Three new page renders
are preserved as local review inputs and are not admitted evidence-store rows.
Logical digest remains
`ac3dd42005151f33b3731d1792d397792e78f6ceaa3e3fc7a410347708abaf79`.

The 27-candidate balance-context queue remains separately supported. Missing
metadata remains 44 observations; pending definition reviews remain 104. Neither
complete history nor Phase 4 readiness follows from this inventory.
