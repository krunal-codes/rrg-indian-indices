# Phase 3 - APARINDS annual metadata admission

Six separately timed metadata claims were admitted December 11, 2026 (India).
All 202 financial observations, old missing metadata fields, original provenance
and first knowledge clocks remain unchanged.

[Open annual metadata report](phase-3/apar-annual-metadata/current.html) /
[JSON](phase-3/apar-annual-metadata/current.json).

The preserved annual PDF and full rendered pages 185/186/187 support exact
consolidated statement headings, six selected amounts, Ind AS notes and explicit
business-model research classification. Assets, equity and liabilities use
March 31, 2026 instants; revenue, profit and net operating cash flow use the
April 1, 2025-March 31, 2026 annual period. Model classification comes from
disclosed operations; it is distinct from a source-reported literal model tag.

The new metadata layer validates exact frozen target rows/source keys, source
bytes and values, then appends events. Its cutoff-aware view requires visible
financial evidence and hash-checked frozen batch/inputs. Missing/conflicting
claims, missing evidence and explicit source supersession withhold annotations.
Working notes or batch edits cannot rewrite an admitted view. Original-vintage
mode remains empty; first admission reports survive actual CLI replay.

Readiness keeps 44 stored incomplete-scope rows and separately counts six
supported metadata reviews, leaving 38 pending. The source inventory and queues
use validated annotations rather than raw event counts. No financial grouping,
source name alias or historical availability is silently normalized.

Offline source reconstruction, rebuilt dry run, atomic live admission, actual
CLI replay, cutoff/retention/readiness audits and all 18 batch replays pass.
Full Python suite: 330 passed (271 existing warnings); JS/TS: 41 passed;
production build passed. Browser verified six separate stored/reviewed metadata
rows. No RRG application UI changed. Publication, history, comparability and
Phase 4 readiness remain uncertified.

```sh
python3 scripts/audit_dvmg_apar_metadata.py
python3 scripts/dvmg_apar_annual_metadata.py validate
python3 scripts/audit_dvmg_apar_metadata_admission.py
python3 scripts/check_dvmg_phase3.py
```

First admission: `2026-12-11T13:23:32.378318Z`.
Backup: `data/dvmg/backups/evidence-before-apar-annual-metadata-scope-2026-12-11T132332348405Z.sqlite`.
Store at this increment: 202 financial observations, 74 events, five issues,
176 sources, 141 artifacts, 529 securities. Digest:
`fcee695466b144da4524835bed4f0647926585359a63d3bf9ec1acca66c51118`.

No new provider call, download, payment or dependency-file change. Continuing
automatically to the five quarterly APARINDS targets, with standalone/quarter/
half-year columns kept distinct.
