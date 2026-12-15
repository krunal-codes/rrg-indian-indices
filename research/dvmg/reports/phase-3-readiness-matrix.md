# Phase 3 - cross-issuer evidence readiness matrix

Completed December 11, 2026 (India). A read-only matrix now inventories stored
scope labels, separately validated scope/definition annotations, selected history
coverage and missing metadata across all visible pilot entities. It supplies
bounded acquisition worklists without generating stock scores, financial-quality
rankings or automatic provider requests.

Open the [browser matrix](phase-3/readiness-matrix/readiness.html),
[CSV export](phase-3/readiness-matrix/readiness.csv),
[full JSON](phase-3/readiness-matrix/readiness.json) or
[acquisition queue](phase-3/readiness-matrix/acquisition-queue.json).
These are dated research exports. The temporary localhost verification server
was stopped after inspection.

## Current findings

| Evidence dimension | Current result |
| --- | ---: |
| Visible pilot entities | 19 |
| Issuers with financial observations | 18 |
| Financial observations | 202 |
| Observations missing required accounting/period metadata | 44 |
| Observations without an explicit stored metric definition | 109 |
| Separately validated definition supports | 5 |
| Remaining missing-definition observation reviews | 104 |
| Balance-sheet scope-label candidates | 27 |
| Separately validated source-instant supports | 3 |
| Pending balance-sheet context reviews | 24 across 8 issuers |
| Explicitly reviewed three-period selected-field windows | 2 |
| Entities with recorded specialized accounting models | 4 |
| Issuers certified ready for Phase 4 | 0 |

Counts refer to observations, not distinct complete statements or independent
business histories. Categories overlap and must not be added into a quality
score. A recorded metric definition can itself require additional interpretation
or comparability research; a missing definition means missing stored metadata,
not absence of a definition in the underlying disclosure.

The two bounded selected-field windows are TCS and Polycab, with 21 reviewed
cells each. They do not certify complete statements, uniform feature inputs,
historical security joins or original-publication availability. No issuer is
marked ready for feature research or historical backtests.

## Remaining scope reviews

Known balance-sheet concepts (`Assets`, `Liabilities` and owners' equity) flag
stored non-instant labels as **candidates for exact-source review**. The matrix
does not infer or certify a source context from a concept name alone.

| Issuer evidence key | Pending balance-sheet observations |
| --- | ---: |
| `pilot:BSE` | 3 |
| `pilot:IDEA` | 3 |
| `pilot:INDHOTEL` | 3 |
| `pilot:LODHA` | 3 |
| `pilot:POWERINDIA` | 3 |
| `pilot:RECLTD` | 3 |
| `pilot:SHREECEM` | 3 |
| `pilot:UNITDSPR` | 3 |

The three Polycab stored annual labels remain present in the 27 candidates.
Its validated, separately timed source-instant annotations reduce pending work
by three; they do not rewrite the old financial groups. This distinction is
visible in separate matrix columns.

Required accounting/period metadata is incomplete on 44 observations: APARINDS
11, HDFCBANK 2, KEI 11, Polycab 8, RECLTD 7 and SUZLON 5. The first five legacy
groups other than RECLTD lack recorded model/regime/period-kind fields; RECLTD's
seven records lack the accounting regime. The JSON lists exact missing-field
counts. Existing source labels and unresolved metadata remain unchanged.

Four entities currently have recorded bank/NBFC models: BAJFINANCE, DHFL,
RECLTD and YESBANK. This is a metadata inventory, not a classification inferred
from current company names. For example, HDFCBANK's two stored observations lack
the required model metadata and remain flagged rather than treated as ordinary
non-financial data. Specialized financial models remain separate in the queues.

## Knowledge-cutoff and validation rules

The matrix uses only observations and source links visible at the requested
cutoff. It reuses the existing frozen, cutoff-aware TCS and Polycab views to
validate annotations. A raw scope-claim or definition-event count never upgrades
a financial observation. Missing, conflicting or unavailable evidence withholds
the support count and leaves the review pending.

The admission-boundary audit compares one microsecond before the Polycab
admission with the admission itself: 14 new financial observations become visible,
three validated scope annotations appear, and pending scope candidates fall by
three. Later legitimate admissions do not invalidate this fixed boundary check.
The boundary exports omit cohort claims explicitly; they compare pilot evidence
only.

The current matrix separately labels two-date cohort candidate associations and
retains ambiguous-symbol refusal from the coverage ledger. The cohort still has
105 identities, 13 candidate financial matches and 92 without financial evidence.
No current-symbol association is promoted to a historical ISIN join.

## Implementation and checks

```sh
python3 scripts/dvmg_readiness_matrix.py
python3 scripts/dvmg_readiness_matrix.py --as-of 2026-12-11T10:22:18.361311Z --output /tmp/dvmg-readiness-before
python3 scripts/audit_dvmg_readiness_matrix.py
python3 scripts/check_dvmg_phase3.py
```

The writer emits HTML, CSV, JSON and an acquisition queue. The read-only audit
checks summary arithmetic, value-state counts, cutoff behavior and unchanged
database digest. The consolidated checker now regenerates and checks the matrix
alongside all nine admission-batch reconstructions/rebuild/replays.

**257 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Five new synthetic cases cover zero
versus missing values, incomplete metadata, unvalidated claim events, specialized
model separation, ambiguous cohort symbols, admission-timed validated overlays,
read-only behavior and consistent exports. Five final focused matrix tests pass
after improving explicit missing-model labels. Browser verification confirmed all
19 rows, separate supported/pending counts, unrecorded-model labels and the
uncertified-readiness notice. No RRG application UI changed.

The database remains unchanged at digest
`a2b56d2d1ac771fb98fbb7599187852b0f869797ebf3aaefa55da8f70a7393e0`.
No new provider call, payment, dependency or database admission was required.
Phase 3 remains incomplete; Phase 4 has not started.

## Bounded next work

The worklists are alphabetical within evidence categories, without financial
ranking. The next bounded unit is `pilot:BSE`: review its three preserved
balance-sheet contexts before preparing separately timed scope claims. Missing
accounting metadata and source-definition reviews have their own queues. Banks
and NBFCs stay in their recorded specialized models; missing model metadata is
reviewed before pooling or further expansion.

Publication work requires a new independently verifiable witness before
repeating exhausted KEI recapture/archive probes. The queue does not authorize
bulk collection of the 92 uncovered cohort names or promote any existing fact
to a certified original vintage.
