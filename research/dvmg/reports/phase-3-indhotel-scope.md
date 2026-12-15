# Phase 3 - INDHOTEL exact-source balance-sheet scope review

Completed December 11, 2026 (India). Three separately timed claims now support
the exact source instant scopes for INDHOTEL's FY2026 balance-sheet observations.
All **202 financial observations remain unchanged**, including original values,
stored scopes, evidence provenance and first knowledge clocks.

Open the [scope report](phase-3/indhotel-scope/current.html) or
[JSON view](phase-3/indhotel-scope/current.json). These are dated research exports;
the temporary localhost server is stopped after browser verification.

## Exact source finding

The preserved [BSE inline-XBRL filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_500850_11052026080338_IFIndAs.html)
has SHA-256
`d69c5c59b36b057c24840273f23522aa0a6987539038dcdfdc797262722c0f19`.
The 292,743 source bytes were captured earlier in Phase 3 at
`2026-12-11T04:48:56.867986+00:00`; no new download or provider call was needed.

| Stored metric | INR crore | Stored scope | Reviewed source scope |
| --- | ---: | --- | --- |
| `total_assets` | 20,296.98 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `total_liabilities` | 5,357.66 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `equity_attributable_to_parent` | 13,052.29 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |

The review checks symbol INDHOTEL, ISIN INE053A01029, scrip code 500850 and
consolidated basis. All three concepts have the expected financial namespace,
exact entity identifier under the BSE ScripCode scheme, one March 31, 2026
instant and INR monetary measure. Duration substitutions, extra/dimensioned
contexts, ambiguous matches, wrong identities and non-INR units are refused.
Context names alone never determine scope. Inline numeric sign and scale are
preserved before conversion to crore.

Owners' equity remains distinct from total equity. These three selected fields
do not form a complete balance sheet or establish financial quality, ratios,
feature comparability or any score.

## Admission and cutoff-aware view

`scripts/dvmg_indhotel_scope.py` reconstructs the three claims from preserved
source bytes and frozen legacy rows. The inline parser now accepts explicit
issuer identity parameters while retaining IDEA defaults and earlier replay
behavior. BSE admission/view helpers are reused with INDHOTEL's explicit entity,
scope and source-key prefix. The synthetic tests refuse cross-issuer sources
and roll back a batch containing a wrong issuer target.

Atomic admission creates a consistent backup, checks original target rows and
source links, rejects future review clocks and appends three scope events.
The read-only view requires visible financial evidence, one supported claim
and hash-checked frozen curation. Missing/conflicting evidence, ambiguous claims
or explicit supersession withhold annotations. Working-batch edits cannot
rewrite the admitted view.

One microsecond before admission, the claims are hidden; original-vintage mode
returns no rows. Original annual labels and first knowledge clocks remain
unchanged. This review does not certify original publication or historical
backtest eligibility.

## Readiness change

| Measure | Before | After |
| --- | ---: | ---: |
| Financial observations | 202 | 202 |
| Stored balance-scope candidates | 27 | 27 |
| Validated separate instant supports | 9 | 12 |
| Pending balance-scope reviews | 18 | 15 |
| Issuers with pending balance reviews | 6 | 5 |

The matrix uses validated scoped views rather than raw claim-event counts.
There are still 44 observations with incomplete required scope metadata and
104 pending definition reviews after five validated supports. These categories
overlap. Two reviewed selected-field three-period windows do not establish
complete history or Phase 4 readiness. No issuer is ready for feature research.

The next bounded context review is `pilot:LODHA`'s three balance-sheet fields.
RECLTD retains its separate NBFC accounting worklist; unresolved identity and
publication history are not inferred from these source contexts.

## Validation and reproduction

```sh
python3 scripts/dvmg_indhotel_scope.py validate
python3 scripts/dvmg_indhotel_scope.py view
python3 scripts/audit_dvmg_indhotel_scope.py
python3 scripts/audit_dvmg_readiness_matrix.py
python3 scripts/check_dvmg_phase3.py
uv run --with-requirements requirements-api.txt --with pytest pytest -q
node --experimental-strip-types --test tests/*.test.ts tests/*.test.mjs
npm run build
```

Actual rebuilt dry run, live import and CLI replay passed. Previous table rows,
financial values and clocks are retained unchanged. Actual CLI replay preserves
the first admission report. All **12 admitted batches** reconstruct/rebuild/replay.
**286 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Nine new synthetic cases cover exact
issuer isolation, semantic instant scope, wrong identity/unit/duration/basis,
extra context rejection, cutoff-aware admission, unchanged financials, frozen
curation, replay, future-review refusal and atomic rollback.

Browser verification confirmed the three amounts, stored annual labels, reviewed
instant scopes, exact source dates and separate claim timestamps. No RRG
application UI changed. Documentation and generated readiness/coverage exports
were updated; no dependency file was changed.

First admission: `2026-12-11T12:43:06.398022Z` (18:13:06 India).
Backup:
`data/dvmg/backups/evidence-before-indhotel-scope-2026-12-11T124306384069Z.sqlite`.

Current store: 202 financial observations (199 numeric/three unavailable),
53 events, five evidence issues, 159 sources, 130 artifacts and 529 securities.
Membership, price and revision counts remain two, two and 300. Certified
publication observations remain zero. Logical digest:
`6b6ff39f318964887c2ed2cceb99bc53bcf92edf06b341410156f852a39670c5`.

No new provider call, download or payment was needed. Phase 3 remains incomplete;
Phase 4 has not started.
