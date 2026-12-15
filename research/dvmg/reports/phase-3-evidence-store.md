# Phase 3 — local evidence-store foundation

Implemented December 11, 2026 (India), after the user's approval to continue from the concrete
Phase 2 acceptance review. This completes the first bounded Phase 3 increment. Broad historical
coverage, certified original-vintage data and Phase 4 feature engineering remain outstanding.

## Result

The offline SQLite importer stores the reviewed pilot without creating historical availability.
Default local database: `data/dvmg/evidence.sqlite`. Snapshot: `data/dvmg/evidence-snapshot.json`.
Both remain inside the existing ignored research-data directory; no new provider call, subscription,
hosted service, production cache update or score calculation.

| Stored observations | Count |
| --- | ---: |
| Selected PDF-derived financial facts | 109 |
| Separate flat-XML revision facts | 300 |
| Adjacent vendor membership snapshots | 2 |
| Events: dummy inclusion/exclusion, suspension/proposal/later findings, split | 8 |
| Actual-session price/missing-price observations | 2 |
| Quarantined or candidate evidence issues | 2 |

The store has 64 distinct artifact hashes, 81 source records, one version link, 1,002 membership
rows and 529 security references. Of those security references, 528 are the union of index-component
identifiers and one is DHFL old equity. An index component is not automatically a listed/tradable
equity. Nine issuers' selected financial facts remain issuer observations without inferred historical
security mappings; the explicitly supplied DHFL old ISIN can be linked directly.

## Availability rules

`first_observed_at` records the actual first local database import of each observation.
`available_observed_at` cannot precede it, the linked sources' observed/retrieval times or an explicit
review time. Dates claimed inside a filing or historical membership response remain in its payload.
The original 37 facts lack individual review timestamps, so no earlier review time was invented.
This conservative policy also avoids treating older reviewed source files as independent proof of
the database's historical first observation.

The `observed` query answers which recorded research observations were locally available by a
timezone-aware instant. It does not assert that old reporting periods were knowable back then,
or that an event already took effect at that instant. An announced future-effective event and
its knowledge time are separate concepts. It returns observation records, not deduplicated
latest-company financial statements or an executable strategy universe.

The `original-vintage` mode requires certified public availability. Schema v1 deliberately requires
that column to remain NULL; neither importer payload flags nor vendor timestamps can certify it.
All current original-vintage queries return zero records, even at a future cutoff. Certification needs
a reviewed future schema migration and appropriate publication evidence, not a command-line override.

## Provenance and identity controls

- Original hashes/lengths are verified before import; financial source URL/issuer/units/pages and
  the DHFL PDF-to-ZIP member relationship are checked. Derived curation reports are frozen into
  content-addressed local copies, so a later edit cannot destroy the old snapshot's evidence.
- Sources distinguish verified bytes, unavailable requests and quarantined exports. A byte-verified
  source is not a certificate of original publication, legal data rights or financial accuracy.
  SQL rejects a quarantined/unavailable source linked as original evidence.
- Observations, source records and evidence links are append-only. Each evidence link has its own
  first-observed time; `evidence_at()` filters later supporting evidence out of earlier queries.
  Adding support does not duplicate an unchanged original fact; changed vendor snapshots remain
  distinct even if the member count stays the same.
- Version links retain both exact XML source hashes, the original metadata linkage and the real
  differences. XML nil/empty/zero states survive unchanged; no taxonomy validation is implied.
- Security references require ISIN, series and instrument kind. Membership stores resolved vendor
  symbols as returned with their caveat. DHFL equity uses EQ and its old ISIN; debt rows are not
  substituted. Missing suspended prices, proposed versus confirmed cash, audit disclaimers,
  period-heading conflicts and incomplete accounting metadata remain visible quality states.
- Imports run in a transaction. Failed evidence admission rolls back database records. Hash-valid
  immutable copies written before a rollback can remain unreferenced locally; they do not become
  admitted observations. Development databases created during implementation were preserved
  separately under the ignored `data/dvmg/development/` directory.

## Commands

Run from the repository root with Python 3.11+ and the existing Poppler `pdfinfo`/`pdftotext` tools.
SQLite uses Python's standard library; no new Python or npm dependency was added.

```sh
python3 scripts/import_dvmg_pilot.py import-pilot
python3 scripts/import_dvmg_pilot.py verify
python3 scripts/import_dvmg_pilot.py query --as-of now --kind financial --count
python3 scripts/import_dvmg_pilot.py query --as-of 2026-08-03T23:59:59+05:30 --kind financial --count
python3 scripts/import_dvmg_pilot.py query --as-of 2030-01-01T00:00:00Z --kind financial --mode original-vintage --count
python3 scripts/import_dvmg_pilot.py rebuild --snapshot data/dvmg/evidence-snapshot.json --database data/dvmg/rebuilt.sqlite
```

Rebuild requires a new destination and preserves existing databases. Snapshot hashes are integrity
checks of a local trusted research capture, not an independent timestamp/signature attestation.
Backup must include the snapshot and all referenced original/frozen artifacts, not just SQLite or
the tracked code. The verifier fails when referenced bytes are missing or changed.

Implementation: `scripts/dvmg_store.py`, `scripts/import_dvmg_pilot.py`,
`research/dvmg/schema/001_evidence.sql`. Database/schema operations are research-only; no API or
dashboard routes have been connected.

## Validation and remaining scope

`phase-3/store-validation.json` records the final logical digest, counts and actual checks:
current observed financial facts = 109; before first import = 0; historical 2021 observations = 0;
future original-vintage financial facts = 0. A second import produced the same logical digest;
a fresh rebuild produced the same logical digest and passed SQLite integrity/foreign-key checks.
This is deterministic logical content, not a claim that SQLite files have identical binary page layout.

Ten new synthetic-fixture tests cover cutoffs/timezones, review times, idempotence/immutability,
quarantine/certification refusal, transaction rollback/hash failure, instrument identity, nil versus
zero, snapshot rebuild/tampering, frozen reports and later evidence visibility. Full validation:
**162 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests passed**, production
build passed. No fabricated values entered the real imported observations.

Browser check of the existing app at port 5183 remained blank after reload/screenshot, with no
captured console errors, consistent with the earlier in-app preview limitation. It is not reported
as a UI visual pass; no frontend code changed.

Next within Phase 3: expand only after establishing historical identity/availability coverage,
starting with a bounded Nifty 100 feasibility cohort. Add a separately evidenced publication
certification process before any original-vintage research. Nifty 500/750 breadth, public data-use
rights, uniform statement windows and terminal/alias completeness remain unresolved. No Phase 4
features, scoring weights or backtests have been approved or implemented here.
