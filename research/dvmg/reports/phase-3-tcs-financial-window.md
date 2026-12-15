# Phase 3 — TCS FY2024–FY2026 financial window

Checked December 11, 2026 (India). This bounded acquisition and offline source
audit covers three consolidated annual periods for the already reviewed TCS
issuer, ISIN INE467B01029. **All 21 selected monetary values match the linked BSE
filings exactly.** These are reviewed candidate observations, with zero new
database admissions and no original-publication certification.

The seven fields are revenue from operations, group profit after tax including
non-controlling interests, profit attributable to owners, total assets, total
liabilities, equity attributable to owners and operating cash flow. Group and
owners' profit remain distinct. The comparator selects exact annual duration or
year-end instant contexts, reporting entity and INR units; quarter columns and
dimensioned contexts cannot substitute for the annual field.

| Consolidated year ended | Revenue from operations, ₹ crore | Group PAT, ₹ crore | Owners' PAT, ₹ crore | Operating cash flow, ₹ crore |
| --- | ---: | ---: | ---: | ---: |
| March 31, 2024 | 240,893 | 46,099 | 45,908 | 44,338 |
| March 31, 2025 | 255,324 | 48,797 | 48,553 | 48,908 |
| March 31, 2026 | 267,021 | 49,454 | 49,210 | 52,094 |

These are reported figures from current source bytes, not normalized earnings,
financial-quality conclusions or scores. Three annual observations provide two
growth intervals; they do not support a three-year CAGR.

## Sources and retrieval

One DalalOS annual-financial call explicitly requested consolidated FY2024–26.
It returned exactly those three periods without pagination or basis fallback.
The response reports **two credits charged**; no provider payment was made.
The vendor cache clock is December 10, 2026, its stale flag is false, and its
latency-trusted flag is false. Those vendor flags do not certify publication.
Its history metadata reports a three-year plan limit and clipping to December
11, 2023; the returned FY2024 duration still starts April 1, 2023. Preserve both
the returned period and the limit, without assuming complete within-year history.

The exact linked originals were retrieved successfully with HTTP 200:

- [FY2024 BSE XML](https://www.bseindia.com/XBRLFILES/FourOneUploadDocument/Main_Ind_As_532540_1242024205945.xml)
- [FY2025 BSE inline filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_532540_1062025191644_IFIndAs.html)
- [FY2026 BSE inline filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_532540_942026234049_IFIndAs.html)

The first local collection failed DNS resolution in the network-restricted
sandbox, without receiving exchange HTTP responses. Those failures remain in
`phase-3/tcs-window/retrieval.json`. A separately recorded, explicitly authorized
network recovery fetched all three URLs, with no HTTP access denial or bypass.
`phase-3/tcs-window/network-recovery.json` preserves URL, byte length, hash and
retrieval clocks. Successful retrievals were around 13:31:06 India time.
The web reader also failed to open the FY2024 XML; it supplied no source bytes.

Full vendor envelopes, including incidental price-bearing blocks, remain in
ignored raw storage. The review report exports only selected financial fields.
No additional provider call was used for the network recovery.

## Original versus comparative presentation

All three primary files independently identify TCS, scrip 532540, its ISIN and
consolidated basis. The older XML uses the observed BSE 2020 financial namespace;
the two inline files use explicit SEBI 2025 and 2026 namespaces. Only those
observed namespaces and the existing restricted numeric transform are supported.
This is not a general taxonomy validator.

The FY2025 and FY2026 machine-readable files have no eligible prior-year annual
contexts for these seven fields. All **14 later-comparative checks are
unavailable**. Their displayed columns are the current quarter and the current
year to date; browser inspection of FY2025 confirmed that distinction and its
annual revenue/PAT/cash-flow figures. No neighbouring quarter was borrowed.
Missing comparative contexts do not establish equality, absence of revisions or
absence of comparatives in other documents.

Vendor filing-time claims are retained separately for each period. Neither
filenames nor current bytes certify first public availability or a complete
revision chain. No original-vintage selection, historical security join or
backtest permission follows from this audit.

## Implementation and validation

`scripts/collect_dvmg_tcs_window.py` preserves one-shot attempts and allows a
separate recovery only for the recorded local DNS failures. It stops on exchange
401/403/429 responses. `scripts/audit_dvmg_tcs_window.py` reconstructs the window
offline from hash-verified source bytes and writes `phase-3/tcs-window/validation.json`.
The existing comparator now accepts explicit period dates and an explicit,
allowlisted older inline namespace; its previous FY2026 defaults are unchanged.

The consolidated check now reconstructs this candidate window alongside the six
admitted batches. It verifies all 21 matches and all 14 unavailable comparative
checks without importing them. Reproduce with:

```sh
python3 scripts/audit_dvmg_tcs_window.py
python3 scripts/check_dvmg_phase3.py
```

Validation passed: **226 Python tests** (271 existing pandas warnings), **41
JS/TS tests** and the production build. Ten new test cases check incorrect annual
scopes, basis fallback, naive clocks, duplicate/missing periods, pagination,
explicit namespace support, zero values and context isolation. The JS/TS suite
initially hit sandbox localhost restrictions; all tests passed with authorized
localhost access. The actual FY2025 BSE presentation was checked in the browser.
No frontend code changed.

The database remains at 172 financial observations across 18 issuers. Logical
digest remains `36da2dd4c6bfcd05e3236440420048dbf957c39c12981240ba9960d4f10f8c36`.
No financial/revision/price/security records were added or overwritten. No new
dependencies or payments. Phase 3 remains incomplete and Phase 4 has not started.

Next within Phase 3: prepare the bounded admission batch with period-specific
definitions and source clocks, reconcile the already admitted FY2026 TCS
observations without duplication, and preserve the missing comparative and
publication evidence. Source-byte matching alone will not certify those gaps.
