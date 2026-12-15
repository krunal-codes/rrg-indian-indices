# Phase 3 - BSE issuer exact-source scope review

Completed December 11, 2026 (India). Three separately timed scope claims now
record the exact source contexts for BSE Ltd's FY2026 balance-sheet observations.
All **202 financial observations remain unchanged**, including the three old
annual scope labels, values, original provenance and first knowledge clocks.

Open the [BSE scope report](phase-3/bse-scope/current.html) or
[JSON view](phase-3/bse-scope/current.json). The report shows stored and reviewed
source scopes separately. It is a dated export; the temporary localhost server
was stopped after browser verification.

## Exact source finding

The preserved [NSE-hosted XML filing for the BSE issuer](https://nsearchives.nseindia.com/corporate/xbrl/INTEGRATED_FILING_INDAS_1664534_07052026062426_WEB.xml)
has SHA-256
`4d9d9e6704cf2512038c49692bb5c672c9169535690543159f099e290008b1b2`.
It was already captured earlier in Phase 3; no new download was needed.

| Stored metric | Reported value, INR crore | Stored scope | Exact source context |
| --- | ---: | --- | --- |
| `total_assets` | 13,446.14 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `total_liabilities` | 6,650.64 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `equity_attributable_to_parent` | 6,673.01 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |

The review verifies filing symbol BSE, as-filed ISIN INE118H01025 and consolidated
basis. Each selected fact has the expected financial-concept namespace, numeric
state, INR monetary measure, BSE entity identifier under the source's Symbol
identifier scheme, and a single March 31, 2026 instant. Dimensioned/extra contexts,
duration substitutions, ambiguous matches, wrong identities and non-INR units
are refused. No neighbouring quarter or concept-name convention substitutes for
the original context.

Owners' equity remains distinct from total equity. No new financial measure,
balance-sheet ratio, score, historical identity join or original-publication
certification follows from this scope review.

## Separately timed admission and view

`scripts/dvmg_bse_scope.py` prepares and validates an immutable batch against
source bytes and three frozen old observation rows. Its atomic import checks the
exact target rows and original-source keys, creates a consistent backup, rejects
future review clocks and appends three event observations. Financial records and
their evidence links are not rewritten.

The read-only view requires a visible target financial observation, one scope
claim, verified original evidence and a matching hash-checked frozen batch at the
requested cutoff. It also respects financial conflicts and explicit source
supersession. Missing or ambiguous claims and unavailable/conflicting evidence
withhold the scope annotation; no latest-claim choice is made. A working-batch
edit cannot change the admitted review.

One microsecond before admission, none of these claims is visible. Afterward the
three source-instant annotations are supported while the old annual labels and
first knowledge timestamps remain intact. Original-vintage mode returns no rows.
Historical comparability and original public availability remain uncertified.

## Readiness change

The matrix now validates these BSE claims alongside the existing TCS definition
and Polycab scope views. Raw claim-event counts still do not promote readiness.

| Readiness measure | Before this admission | After |
| --- | ---: | ---: |
| Stored balance-scope candidates | 27 | 27 |
| Validated separate instant supports | 3 | 6 |
| Pending balance-sheet context reviews | 24 | 21 |
| Issuers with pending balance reviews | 8 | 7 |
| Financial observations | 202 | 202 |

The matrix still shows 44 observations with incomplete required scope metadata
and 104 missing-definition observation reviews after five validated supports.
Two reviewed three-period selected-field windows do not establish complete
history or Phase 4 readiness. No issuer is marked ready for feature research.

The next worklist item is now computed from the remaining applicable rows:
`pilot:IDEA`'s three balance-sheet contexts, using preserved sources. Recorded
specialized financial models and incomplete accounting metadata remain separate.

## Validation and reproduction

```sh
python3 scripts/dvmg_bse_scope.py validate
python3 scripts/dvmg_bse_scope.py view
python3 scripts/audit_dvmg_bse_scope.py
python3 scripts/audit_dvmg_readiness_matrix.py
python3 scripts/check_dvmg_phase3.py
```

The actual dry run, live import, actual CLI replay, cutoff checks and temporary
rebuild/replay pass. All previous table rows are retained unchanged. The actual
CLI replay preserves the first admission report and clock. The financial audit
compares rows at this admission's own cutoff, allowing later legitimate financial
admissions without weakening earlier-row retention checks.

**267 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Ten new synthetic cases cover exact
instant identity/currency and zero values, duration/unit/scheme/basis/ISIN/extra-
context rejection, immutable financial rows, late claims, original-vintage
refusal, readiness integration, missing/ambiguous evidence, replay, rollback and
future-review refusal. All **ten admitted batches** reconstruct/rebuild/replay.
Browser verification confirmed three rows with the unchanged annual labels,
`OneI` instant scope, source date and separate claim timestamps. No RRG application
UI changed.

First admission: `2026-12-11T10:37:21.317869Z` (16:07:21 India).
Backup:
`data/dvmg/backups/evidence-before-bse-scope-2026-12-11T103721298557Z.sqlite`.

Current store: 202 financial observations, 47 events, five evidence issues,
155 sources, 128 artifacts and 529 securities. Membership, price and revision
counts remain two, two and 300. Original-publication certifications remain zero.
Logical digest:
`518e1efe1edcb7e83a339b2cd26cb1f5b961a1d578c6f9cae5767e403e4b443f`.

No provider call, new download, payment or dependency was required. Phase 3
remains incomplete; Phase 4 has not started.
