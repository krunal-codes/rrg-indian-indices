# Phase 3 - Polycab three-year source audit

Completed December 11, 2026 (India). The second-issuer audit covers Polycab India,
ISIN INE455K01017, BSE scrip 542652, on an explicit consolidated basis for
FY2024-FY2026. **All 21 selected values match the linked BSE source bytes.**
Seven FY2026 values and their source bytes also match existing reviewed evidence.
No database observations were added or rewritten.

## Bounded financial window

The seven fields are operating revenue, group profit after tax, owners' profit,
total assets, total liabilities, owners' equity and net operating cash flow.

| Year ended | Operating revenue, INR crore | Group PAT, INR crore | Owners' PAT, INR crore | Net operating cash flow, INR crore |
| --- | ---: | ---: | ---: | ---: |
| March 31, 2024 | 18,039.444 | 1,802.9172 | 1,784.0452 | 1,296.2404 |
| March 31, 2025 | 22,408.313 | 2,045.537 | 2,019.990 | 1,808.534 |
| March 31, 2026 | 28,883.792 | 2,708.427 | 2,672.033 | 3,810.667 |

These are reported selected fields from current source bytes, without normalized
earnings, complete-statement certification, financial ratios or scores. Three
annual observations span two growth intervals; they do not support a three-year
CAGR.

One DalalOS call explicitly requested the three annual consolidated periods.
The response reports two credits charged, with no provider payment. It reports a
three-year history limit and clipping from December 11, 2023, even though the
returned FY2024 duration starts April 1, 2023. Preserve both facts without
assuming complete within-year coverage. The full price-bearing vendor response
remains in ignored raw storage; only financial evidence is exported here.

All three exact linked BSE URLs returned HTTP 200:

- [FY2024 XML](https://www.bseindia.com/XBRLFILES/FourOneUploadDocument/Main_Ind_As_542652_1052024161745.xml)
- [FY2025 inline filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_542652_106202521834_IFIndAs.html)
- [FY2026 inline filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_542652_652026164526_IFIndAs.html)

The retrieval manifest preserves hashes, lengths, URLs and capture clocks. The
FY2026 hash is unchanged from its earlier source capture:
`b47246bbcb404bad3dc35901a235f6743fded6af74e7644679a7e151533b5789`.
Repeated current bytes do not establish first publication or a complete version
chain.

## Overlap and scope finding

The seven matching FY2026 observations are from the existing reviewed-admission
batch. Each exact payload and original-source link was also checked against the
current store. This review does not merge the separate older PDF observations.

Three existing reviewed balance-sheet records use `period_kind=annual` with an
April 1, 2025 duration start. Their original XBRL contexts are March 31, 2026
**instants**:

| Field requiring separately timed scope review | Reported FY2026, INR crore |
| --- | ---: |
| Total assets | 20,476.190 |
| Total liabilities | 8,349.422 |
| Equity attributable to owners | 12,008.575 |

The amounts are source-matched; the stored scope labels require review. The
audit preserves the mismatch and a no-automatic-rewrite flag. It does not update
immutable old records, duplicate them under another scope, or certify historical
comparability. Other issuers' old scope labels were not assessed in this bounded
increment.

The next admission unit has **14 earlier-period candidate values**, seven each
for FY2024 and FY2025. The FY2026 overlap should remain existing evidence, with
separately timed scope claims for the three balance-sheet labels. This report
does not itself perform that admission.

## Missing comparative and publication evidence

The later machine-readable files provide no eligible prior-year annual contexts
for the seven fields, leaving all 14 comparative checks explicitly unavailable.
This is limited to those inspected files; it does not assert that comparatives
are absent from annual-report PDFs or every other disclosure. No adjacent
quarter or segment value substitutes for a missing context.

Original publication, full revision history, historical identifier validity,
revenue comparability and uniform feature inputs remain uncertified. Equal
amounts and repeated bytes do not remove these limits. No original-vintage
selection or backtest permission is granted.

## Reproducibility and validation

The existing collector now accepts two explicit issuer choices; TCS remains its
default. The shared bounded audit accepts explicit symbol/ISIN/scrip identity
parameters and keeps the existing TCS defaults and output unchanged. No general
name matching, provider search or identity inference was added.

```sh
python3 scripts/audit_dvmg_polycab_window.py
python3 scripts/check_dvmg_phase3.py
```

`phase-3/polycab-window/retrieval.json` preserves the one-shot collection;
`validation.json` contains 21 field comparisons, 14 unavailable comparative
checks, seven matched overlap records and three explicit scope-review flags.
The consolidated checker now reconstructs both issuer windows and still replays
all eight admitted batches.

**247 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Two new synthetic cases check explicit
second-issuer identity, wrong-issuer rejection, basis fallback, zero values and
numeric-context isolation from the TCS defaults. Existing TCS source/definition
reconstructions and all eight batch replays pass. Browser inspection of the
actual FY2025 source confirmed identity, consolidated basis, quarter versus
year-to-date columns and millions-to-crore normalization. No frontend UI changed.

The store remains at 188 financial observations across 18 issuers, with digest
`98674c11352c38679a2518393b7ccec976b3882ef4e08e82ae33dafc7164598d`.
One provider call and three public downloads; no payment or new dependencies.
Phase 3 remains incomplete and Phase 4 has not started.

Next within Phase 3: prepare the bounded 14-value admission and separately timed
scope-review claims for the existing FY2026 balance-sheet observations, retaining
their original stored labels and knowledge clocks.
