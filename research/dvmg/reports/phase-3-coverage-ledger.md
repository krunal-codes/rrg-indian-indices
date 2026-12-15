# Phase 3 consolidated coverage ledger

December 11, 2026 (India). Added one offline current-store check and a coverage/gap
ledger. Earlier stage reports remain unchanged. No provider calls, imports, scores
or production analytics were added by this increment.

## Current evidence coverage

| Measure | Current result | What it means |
|---|---:|---|
| Financial observations | 172 | Selected reported fields across sources, not complete statements |
| Numeric financial observations | 169 | Includes zero where explicitly reported |
| Unavailable financial observations | 3 | Null, never substituted or scored |
| Financial issuers | 18 | Across the cohort and supplementary pilot/stress cases |
| Two-date cohort identities | 105 | Union of vendor-claimed Nifty 100 September 29/30 snapshots |
| Cohort identities with symbol-matched financials | 13 | Candidate symbol association, not certified historical ISIN joins |
| Cohort identities without symbol-matched financials | 92 | Explicit acquisition gaps |
| Cohort financial observations | 117 | Counts selected fields, including unavailable fields |
| Supplementary issuers / financial observations | 5 / 55 | Preserved outside the two-date cohort |
| Certified original-vintage financial observations | 0 | No historical publication certification |
| Complete statements independently verified | 0 | No completeness inferred from selected-field checks |
| Certified full historical security mappings | 0 | Sampled identity evidence remains narrower |

The supplementary issuers are APARINDS, DHFL, KEI, SUZLON and YESBANK. Keeping
them visible preserves the failure/turnaround and revision stress cases; they
are not relabelled as members of the sampled large-cap cohort.

The per-issuer ledger lists observation counts, independent original-source keys,
metrics with values or unavailable fields, period/basis groups, explicit annual
scopes, quality flags, revision facts and exact-session identity dates. Multiple
source observations for one period do not become multiple years of history.
An explicit annual scope still contains selected fields, not an accepted complete
annual statement. Legacy missing accounting metadata remains missing.

Raw revision observations remain separate from PDF/reviewed financial facts.
The ledger reports query-group status as well as raw counts, preserving conflicts,
consistent observations and missing states rather than converting them to scores.

## Cohort and knowledge cutoffs

The ledger assembles both cohort snapshots directly from their captured provider
responses, checking hashes, index/date/count and page termination. It does not
rely on the older CSV's stale financial counts. Cohort membership remains unavailable
before the conservative local capture clock; that clock does not certify historical
public availability or a complete independent primary universe.

Financial/event/source visibility comes from the store's aware knowledge cutoff.
The ledger matches an issuer only by the exact vendor-returned symbol and labels
the association as a candidate. A symbol shared by multiple cohort ISINs is
marked ambiguous and is not used to attach financial history to either identity.
No fuzzy names, current-name backfill, alias guessing or current-symbol historical
join was added.

The issue ledger distinguishes three unresolved records from one record with
linked recovery evidence:

- Quarantined document identity mismatch from the DHFL/PEL source review: unresolved.
- UTI candidate membership table date/scope: unresolved.
- Ambiguous LODHA legacy-name provider lookup: unresolved.
- VAML original listing document: recovery recorded through the official ZIP;
  the original failed PDF attempt remains intact.

Recovery evidence does not certify trading eligibility, publication history or
every related claim. It is visible only after its own local observation cutoff.

## One current-store check

```sh
python3 scripts/check_dvmg_phase3.py
```

This command:

1. Reconstructs and validates all five reviewed Phase 3 admission batches from
   their preserved inputs: financial admission, identity claims, sampled sessions,
   bounded session window and renamed-issuer history.
2. Compares each preserved pre-admission snapshot's rows with the current store
   and verifies admission keys/knowledge clocks.
3. Checks SQLite integrity, foreign keys and every registered artifact's hash/size.
4. Rebuilds a temporary database and replays all five reviewed batches, requiring
   an unchanged logical digest after each replay.
5. Checks current VAML window and LODHA name cases, then writes the coverage ledger
   and acquisition-gap list without changing the live evidence database.

The earlier pilot foundation is covered by current integrity/artifact/retained-row
checks; it is not represented as a sixth reviewed batch. Older bounded-stage
audits may assert their original counts or sparse dates, so this command provides
the consolidated current-state entry point without rewriting their reports.

For a fixed knowledge cutoff, generate a separate ledger destination:

```sh
python3 scripts/dvmg_coverage_ledger.py --as-of 2026-12-11T04:00:00Z --output /tmp/dvmg-earlier-coverage
```

- [Current detailed ledger](phase-3/coverage-ledger/coverage.json)
- [105-row cohort CSV](phase-3/coverage-ledger/cohort-coverage.csv)
- [Acquisition gaps and work queue](phase-3/coverage-ledger/acquisition-gaps.json)
- [Consolidated checks](phase-3/coverage-ledger/checks.json)

The acquisition list is a research work queue, not stock rankings. It prioritizes
one bounded original-publication/version-lineage case, then a uniform statement
window and additional historical identity coverage before broad acquisition.
The first suggested case reuses the already-preserved KEI original/revised pair;
no automatic point-in-time promotion or new bulk collection is authorized by a
ledger entry itself.

## Validation and phase status

Four new synthetic-fixture tests cover duplicate-source/period counts, literal
zero versus missing, candidate-symbol collisions, before-capture visibility and
recovery clocks. **212 Python tests passed** (271 existing pandas warnings),
**41 JS/TS tests passed**, production build passed. Final four focused tests,
CSV/JSON consistency and consolidated source/rebuild/replay checks passed.

The live database remains at logical digest
`45bd91e6423619eb638ccef220ffe36b8f7e93a442a30580fbb162344c7211df`:
32 events, four evidence issues, 172 financial observations, 300 XML revision
facts, two membership snapshots, two price observations, 131 sources, 113 artifacts
and 529 security references. No live database rows or source timestamps changed.
The existing localhost preview remains blank in the in-app browser; no frontend
code changed and no visual-pass claim is made.

No provider calls, payments or dependencies were required. The ledger explicitly
keeps Phase 4 readiness false: original financial publication vintages, uniform
historical windows, full universe coverage, complete statements and identity/
financial comparability remain incomplete. No features, scoring or backtests
have started.
