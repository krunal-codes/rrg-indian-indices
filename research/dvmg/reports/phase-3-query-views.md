# Phase 3 conflict-aware evidence queries

December 11, 2026. This increment adds read-only financial, XML revision and
exact-date membership views within the approved evidence-store phase.

## Selection rules

Financial groups preserve issuer, reporting basis, accounting regime/model,
period, metric and normalized unit. Missing accounting scope is marked incomplete
and isolated by original source. Current results contain 109 groups: 72 explicit
and 37 incomplete. Selection does not certify reliability or statement completeness;
existing quality flags, including the DHFL disclaimer, remain attached.

Different values remain conflicts with no selected value. Retrieval time alone
never determines a winner. A supported version relationship can retire an earlier
candidate only when the relationship and its original, comparison and metadata
sources are available at the knowledge cutoff. Cycles produce version conflicts.
Nil, empty and explicitly removed facts never fall back to earlier numbers.

XML selection preserves full parsed aspects and observed filing basis; unknown
or incompatible bases cannot be joined by revision edges. Removal requires an
explicit comparison change. This remains a bounded flat-XML parser without
taxonomy validation or a general XBRL processor.

Membership requires both an aware knowledge cutoff and an exact vendor-claimed
date. September 29 and 30 each return 501 components; September 28 is unavailable.
Conflicting snapshots return conflict rather than a union. No interpolation,
tradability or historical alias certification is inferred; the dummy remains.

## Migration and validation

Schema v2 adds `version_link_observations` with a relationship observation clock
and evidence hash. Legacy relationships lacked this clock, so migration records
when the new software observed them without backdating. Every existing fact,
source, artifact, security, evidence-link, membership and version-link row remains
unchanged. Only the schema marker changes in the legacy metadata table.

Before migration, SQLite backed up the live database to
`data/dvmg/backups/evidence-v1-2026-12-11T042439847005Z.sqlite`.
The relationship clock is `2026-12-11T04:24:39.847005Z` (09:54:39 India).
One microsecond earlier, real KEI results contain 148 consistent groups and two
conflicts. Afterward, 150 revised facts are selected. All 300 raw facts remain.
This is local knowledge, not proof of historical exchange publication.

[Query validation](phase-3/query-validation.json) records unchanged legacy tables,
source hashes, integrity checks, exact membership dates and v1/v2 rebuilds.
Current logical digest:
`a0f0418553ec178759d99593a9e6523ac9ab9495565dc157325452a63334d062`.
The earlier [v1 validation](phase-3/store-validation.json) is retained unchanged.
Read-only queries and repeat import into a rebuilt copy preserve the digest.
Databases, snapshots, migration backups and raw/frozen evidence are ignored local
data; keep them together for recovery. Logical equality is not binary-file equality.

Ten new synthetic-fixture tests cover conflicts, scopes, late relationship
knowledge, nil/zero/removals, cycles, exact membership dates, migration/rebuild
compatibility and original evidence requirements. Synthetic values enter tests
only. **172 Python tests passed** (271 existing pandas warnings), **41 JS/TS
tests passed**, and production build passed. The existing localhost preview
still displays blank in the in-app browser; no visual pass is claimed. No
frontend code changed.

## Commands

Run from the repository root:

```sh
python3 scripts/import_dvmg_pilot.py import-pilot
python3 scripts/query_dvmg_evidence.py financial --as-of now --summary
python3 scripts/query_dvmg_evidence.py revision --as-of now --summary
python3 scripts/query_dvmg_evidence.py membership --as-of now --claimed-date 2026-09-29 --summary
python3 scripts/query_dvmg_evidence.py financial --as-of now --mode original-vintage --summary
python3 scripts/audit_dvmg_views.py
```

Omit `--summary` to inspect dimensions, candidates, selected sources and flags.
Use a timestamp with timezone instead of `now` for a fixed knowledge cutoff.
The audit requires the preserved migration backup; it tests repeat import on a
temporary rebuilt copy, keeping the live database read-only.

Zero financial observations have certified original-publication availability;
schema v2 still prohibits setting it. Broad historical Nifty 100/500/750 identity
and availability coverage, uniform statement windows and publication certification
remain outstanding Phase 3 work. No features, scores or backtests were added.
No provider requests, payments or new dependencies were required.
