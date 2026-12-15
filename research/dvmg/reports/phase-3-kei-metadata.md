# Phase 3 - KEI metadata admission and source OCR reconstruction

Completed December 11, 2026 (India). Eleven separate metadata claims support the
selected old KEI observations: seven FY2026 annual/instant fields, two revised
June-quarter fields and two September-quarter fields. All 202 financial rows,
missing stored metadata, provenance and first knowledge clocks remain unchanged.

[Open report](phase-3/kei-metadata/current.html) /
[JSON](phase-3/kei-metadata/current.json) /
[Source review and reconstruction recipes](phase-3/kei-metadata-review/review.json).

## Source findings

Eight full pages from the three already preserved primary PDFs were rendered
and visually checked: annual pages 5/6/7/8, revised Q1 pages 4/5, Q2 pages 5/8.
Every selected amount is in INR millions; conversion to crore divides by ten.
Annual profit-and-loss uses the fourth of five columns; quarter statements use
the first of four/six columns. Balance-sheet facts use March 31 instants; annual
cash flow and profit-and-loss use the full year. Quarter dates and comparative
columns are explicitly checked. The notes disclose consolidated Ind AS; model
classification is labelled research evidence from Cables & Wires/EPC segments.

The revised Q1 embedded text is materially corrupted. Ordinary-resolution OCR
also misread a digit. No guessed correction was used. A fresh 5000-pixel source
render with Tesseract 5.5.1 PSM 4 recovered the selected original values and agreed
with the visually checked full page; PSM 3 independently agreed on those cells.
Notes use the full 2600-pixel page and PSM 6. The review preserves source hashes,
render hashes, OCR text hashes, engine/version and exact transformation recipes.
Each offline reconstruction regenerates the selected renders and OCR and refuses
changed output rather than silently accepting a new reading.

## Admission and validation

The shared metadata layer checks exact frozen old rows, original source keys,
reported units, decimal amounts and periods before atomic event admission.
Cutoff-aware views require frozen batch/inputs and visible financial evidence;
conflicting or missing evidence and explicit supersession withhold annotations.
No metric-name aliases or source definitions are merged by this metadata review.
Original-vintage mode remains empty and actual CLI replay preserves first reports.

Actual rebuilt dry run, live import, audit, CLI replay and all **21 batch
reconstructions/rebuild/replays** pass. Full Python suite: **357 passed** (271
existing warnings). The 41 JS/TS tests and build passed during this metadata
implementation; no frontend source changed. Eight new synthetic cases verify
unit conversion, correct annual/quarter columns, phone-number/date separation,
wrong scope/standard refusal and distinct equity versus equity-and-liabilities
rows. Browser verified all eleven stored/reviewed metadata rows. Server stopped.

```sh
python3 scripts/audit_dvmg_kei_metadata.py
python3 scripts/dvmg_kei_metadata.py validate
python3 scripts/audit_dvmg_kei_metadata_admission.py
python3 scripts/check_dvmg_phase3.py
```

Readiness retains **44 stored metadata gaps**, with **24 validated separate
supports** and **20 pending** (POLYCAB 8, RECLTD 7, SUZLON 5). Definitions pending
104; all 27 selected balance contexts remain supported. No original-publication,
complete-history, financial-comparability or Phase 4 certification follows.

First admission: `2026-12-11T13:45:38.447493Z`.
Backup: `data/dvmg/backups/evidence-before-kei-metadata-scope-2026-12-11T134538419806Z.sqlite`.
Store: 202 financial observations, 92 events, five issues, 207 sources,
166 artifacts and 529 securities. Digest:
`5d53a45f1c62d1e1cc8098ce92891057ba22db3b1f1f0c813e726a30902d7686`.

No new provider call, download, payment or dependency-file change was required.
The existing local Poppler/Tesseract tools supplied the source transformations.
Continuing automatically to POLYCAB's eight old PDF metadata targets, then RECLTD
and SUZLON, with NBFC accounting retained separately.
