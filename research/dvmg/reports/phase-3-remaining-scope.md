# Phase 3 - Remaining exact-source balance-sheet scope reviews

Completed December 11, 2026 (India). Sequential reviews for LODHA, POWERINDIA,
RECLTD, SHREECEM and UNITDSPR admitted 15 separate scope claims. All 202 financial
observations, stored annual labels, original provenance and first knowledge
clocks remain unchanged. The bounded 27-candidate balance-context queue now has
27 validated separate instant supports and zero pending reviews.

## Source findings

Each source was preserved earlier in Phase 3. The parser checks exact symbol,
ISIN, scrip code, report basis, concept namespace, entity scheme, one March 31,
2026 instant and INR measure. Inline sign/scale and XML decimals are handled
without changing values. Owners' equity remains distinct from total equity.

| Issuer | Basis / model retained | Assets, INR crore | Liabilities | Owners' equity |
| --- | --- | ---: | ---: | ---: |
| LODHA | consolidated / non-financial | 58,936.60 | 35,507.40 | 23,286.20 |
| POWERINDIA | standalone / non-financial | 12,043.72 | 6,867.76 | 5,175.96 |
| RECLTD | consolidated / NBFC | 640,158 | 555,103.59 | 85,054.41 |
| SHREECEM | consolidated / non-financial | 31,475.69 | 8,161.58 | 23,267.53 |
| UNITDSPR | consolidated / non-financial | 14,469.00 | 5,512.00 | 8,953.00 |

All source contexts are `OneI`. The four inline filings use the BSE ScripCode
entity scheme; RECLTD's NBFC XML uses the SEBI ScripCode scheme. These are explicit
issuer profiles, with no inferred conversion of standalone to consolidated or
NBFC to ordinary non-financial accounting. Source-period support does not
resolve missing accounting-regime metadata or permit historical identity joins.

## Separate admissions and reports

`scripts/dvmg_remaining_scope.py` selects an explicit issuer profile; each issuer
has its own immutable batch, frozen legacy rows, original source descriptor,
backup, first admission clock and cutoff-aware view. Old BSE/IDEA defaults and
source keys remain unchanged and all earlier batches replay.

### LODHA

[HTML report](phase-3/lodha-scope/current.html) / [JSON view](phase-3/lodha-scope/current.json).
[Preserved primary source](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_543287_244202621358_IFIndAs.html).
SHA-256: `3bbf327cee3625adc8d8a110feb95a6d24713e1408cb769d1b02b0513fb213b4`.
First admission: `2026-12-11T12:49:18.168987Z`.
Backup: `data/dvmg/backups/evidence-before-lodha-scope-2026-12-11T124918158035Z.sqlite`.

### POWERINDIA

[HTML report](phase-3/powerindia-scope/current.html) / [JSON view](phase-3/powerindia-scope/current.json).
[Preserved primary source](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_543187_25052026102011_IFIndAs.html).
SHA-256: `5894fffa75b4aa22ac956472544e0299d95d9961651e0522f6393d55d481ddd1`.
First admission: `2026-12-11T12:49:19.919314Z`.
Backup: `data/dvmg/backups/evidence-before-powerindia-scope-2026-12-11T124919909015Z.sqlite`.

### RECLTD

[HTML report](phase-3/recltd-scope/current.html) / [JSON view](phase-3/recltd-scope/current.json).
[Preserved primary source](https://www.bseindia.com/XBRLFILES/IFNBFCDuplicateUploadDocument/Integrated_Finance_NBFC532955_28042026081157_IFNBFC.xml).
SHA-256: `044c097a9cfaf97fc540e99ab8193bf4601abef644db28788a5c96c9a990bd6b`.
First admission: `2026-12-11T12:49:22.534129Z`.
Backup: `data/dvmg/backups/evidence-before-recltd-scope-2026-12-11T124922521140Z.sqlite`.

### SHREECEM

[HTML report](phase-3/shreecem-scope/current.html) / [JSON view](phase-3/shreecem-scope/current.json).
[Preserved primary source](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_500387_652026195614_IFIndAs.html).
SHA-256: `63af96779d905e4e8840b1755e1b811e5bc94c66835c563d0786c18403ab8845`.
First admission: `2026-12-11T12:49:23.980628Z`.
Backup: `data/dvmg/backups/evidence-before-shreecem-scope-2026-12-11T124923960285Z.sqlite`.

### UNITDSPR

[HTML report](phase-3/unitdspr-scope/current.html) / [JSON view](phase-3/unitdspr-scope/current.json).
[Preserved primary source](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_532432_1452026212756_IFIndAs.html).
SHA-256: `519ff92cd4ff3870c3f045542649166253bad3544bda7c18fe209e2f53fd17f9`.
First admission: `2026-12-11T12:49:25.553238Z`.
Backup: `data/dvmg/backups/evidence-before-unitdspr-scope-2026-12-11T124925539061Z.sqlite`.

## Validation and limits

Before each admission, a rebuilt temporary store verified exact source/value
reconstruction, unchanged financial rows, three supported claims, a three-item
readiness reduction and idempotent replay. Atomic imports reject future clocks
and wrong issuer targets. Frozen curation, exact targets, original evidence,
conflicts and supersession gate annotations. Claims are hidden before admission;
original-vintage views remain empty. Actual CLI replays preserve first reports.

All **17 batches** reconstruct/rebuild/replay. **317 Python tests**, **41 JS/TS
tests** and the production build passed (271 existing pandas warnings). The 31
new synthetic cases cover explicit profiles, opposite report bases, currency,
entity schemes, ISIN, duration, issuer isolation, frozen curation, replay,
cutoffs, future clocks and atomic rollback. Browser verification confirmed all
five three-row reports, including POWERINDIA's standalone notice. The temporary
server is stopped. No RRG application UI changed.

Reproduce one issuer, substituting another listed symbol as needed:

```sh
python3 scripts/dvmg_remaining_scope.py LODHA validate
python3 scripts/dvmg_remaining_scope.py LODHA view
python3 scripts/audit_dvmg_remaining_scope.py LODHA
python3 scripts/audit_dvmg_readiness_matrix.py
python3 scripts/check_dvmg_phase3.py
```

The 27 original stored candidate labels remain intact. Zero pending reviews
means the selected scope worklist is supported, not that financial history or
statements are complete. There are still 44 observations with incomplete
required scope metadata and 104 pending definition reviews after five validated
supports. Two selected-field windows do not establish Phase 4 readiness. No
original-publication, feature comparability or backtest certification follows.

Current store: 202 financial observations (199 numeric/three unavailable),
68 events, five evidence issues, 169 sources, 135 artifacts and 529 securities.
Membership, price and revision counts remain two, two and 300. Certified original
publication remains zero. Logical digest:
`ac3dd42005151f33b3731d1792d397792e78f6ceaa3e3fc7a410347708abaf79`.

No new provider calls, downloads, payments or dependency-file changes were
needed. Next: exact-source inventory of the 44 incomplete metadata observations,
starting with APARINDS. The user authorized automatic continuation on December
11, 2026; `CONTINUATION.md` records safe resume actions. Phase 4 has not started.
