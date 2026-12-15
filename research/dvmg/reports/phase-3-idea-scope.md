# Phase 3 - IDEA exact-source balance-sheet scope review

Completed December 11, 2026 (India). Three separately timed claims support the
source instant scopes for IDEA's FY2026 balance-sheet observations. All **202
financial observations remain unchanged**, including stored scopes, values,
original provenance and first knowledge clocks.

Open the [scope report](phase-3/idea-scope/current.html) or
[JSON view](phase-3/idea-scope/current.json). These are dated research exports;
the temporary localhost verification server is stopped.

## Exact source finding

The preserved [BSE inline-XBRL filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_532822_1652026185745_IFIndAs.html)
has SHA-256
`765aa5741bb06340bed2035b677232135446cb49bd5f69eee615e72456bcb63c`.
It was captured earlier in Phase 3; no new download or provider call was needed.

| Stored metric | INR crore | Stored scope | Reviewed source scope |
| --- | ---: | --- | --- |
| `total_assets` | 191,638 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `total_liabilities` | 227,396 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |
| `equity_attributable_to_parent` | -35,758 | Annual, start April 1, 2025 | `OneI`: March 31, 2026 instant |

The parser checks symbol IDEA, ISIN INE669E01016, scrip code 532822 and
consolidated basis. Selected concepts must have the expected namespace, exact
entity identifier under the BSE ScripCode scheme, one March 31, 2026 instant and
INR monetary unit. Dimensioned/extra contexts, durations, ambiguous matches,
wrong identities and non-INR units are refused. Context identifiers alone never
determine period scope.

Inline numeric sign and scale are preserved before conversion to INR crore.
Negative owners' equity stays negative; it is neither clipped nor filled with
zero. Owners' equity remains distinct from total equity. This review establishes
source scope only, with no financial-quality inference, ratio or score.

## Admission and cutoff-aware view

`scripts/dvmg_idea_scope.py` reconstructs the three claims against preserved
source bytes and frozen legacy rows. It reuses the BSE admission/view helpers
with explicit issuer, parser, scope and source-key parameters. The BSE defaults,
source keys and previous batch replay remain unchanged; issuer checks prevent
cross-issuer target admission.

Atomic import creates a backup, checks exact targets and original evidence,
rejects future review clocks and appends three scope events. The scoped view
requires visible financial evidence, one supported claim and a hash-checked
frozen batch. Missing/conflicting evidence, ambiguous claims and explicit
supersession withhold annotations. Working-batch edits cannot rewrite the
admitted view. No financial row, old scope or original clock is rewritten.

One microsecond before admission, all three claims are hidden. Original-vintage
mode returns no rows. Separate review clocks do not certify original publication,
historical comparability or backtest eligibility.

## Readiness change

| Measure | Before | After |
| --- | ---: | ---: |
| Financial observations | 202 | 202 |
| Stored balance-scope candidates | 27 | 27 |
| Validated separate instant supports | 6 | 9 |
| Pending balance-scope reviews | 21 | 18 |
| Issuers with pending balance reviews | 7 | 6 |

Readiness uses validated scoped views rather than raw event counts. The matrix
still records 44 observations with incomplete required scope metadata and 104
pending definition reviews after five validated supports. Two selected-field
three-period windows remain insufficient for Phase 4 readiness. The next bounded
queue item is `pilot:INDHOTEL`'s three balance-sheet contexts. Specialized
financial accounting and other metadata gaps stay in separate worklists.

## Validation and reproduction

```sh
python3 scripts/dvmg_idea_scope.py validate
python3 scripts/dvmg_idea_scope.py view
python3 scripts/audit_dvmg_idea_scope.py
python3 scripts/audit_dvmg_readiness_matrix.py
python3 scripts/check_dvmg_phase3.py
```

Actual dry run, live import and CLI replay passed. Earlier rows and the first
admission report/clock are retained. All **11 admitted batches** reconstruct,
rebuild and replay. **277 Python tests**, **41 JS/TS tests** and the production
build passed (271 existing pandas warnings). Ten IDEA synthetic cases cover
semantic instant scope, negative values, identity/basis/currency/context
rejection, immutable financial rows, cutoffs, issuer isolation, replay,
working-batch independence, future-review refusal and atomic rollback.

Browser verification confirmed three rows, including negative equity, old annual
labels, exact source instants and separate claim timestamps. No RRG application
UI changed.

First admission: `2026-12-11T12:36:55.843066Z` (18:06:55 India).
Backup:
`data/dvmg/backups/evidence-before-idea-scope-2026-12-11T123655811922Z.sqlite`.

Current store: 202 financial observations, 50 events, five evidence issues,
157 sources, 129 artifacts and 529 securities. Membership, price and revision
counts remain two, two and 300. Certified publication observations remain zero.
Logical digest:
`1837d877901b8846c16c939527d928775b76c8d51ed9fa56227538fe8d6ff3bf`.

No new provider call, download, payment or dependency was needed. Phase 3 remains
incomplete; Phase 4 has not started.
