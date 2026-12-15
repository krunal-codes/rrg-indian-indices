# Phase 2 — DHFL historical financial review

Reviewed December 10, 2026 (India). This closes the pilot's zero-financial-fact DHFL cell;
Phase 2 overall acceptance remains partial.

## Preserved source and accounting scope

The official NSE FY2019–20 annual-report ZIP was recovered in the preceding evidence collection.
This review uses its exact PDF member, not the inaccessible FY2020–21 successor-host document.
The ZIP and member hashes, lengths, URL, retrieval time and member name are preserved in
`pilot-dhfl/exchange-archive-manifest.json`. The financial-source manifest in
`pilot-coverage-extension/dhfl/artifact-manifest.json` links the PDF bytes to that container.
The offline auditor checks both hashes and exact member-byte equality without extracting paths.

Source: [official NSE archive](https://archives.nseindia.com/annual_reports/AR_18041_DHFL_2019_2020_07012021174942_07012021180006.zip).
The historical security identifiers remain DHFL / INE202B01012 / BSE 511072; no automatic join to a
current successor company's financial or price history is made.

Eighteen consolidated NBFC facts were visually reviewed from physical PDF pages 208–210 (printed
206–208). Amounts are reported in INR lakh and explicitly converted to crore. Balance-sheet facts
refer to March 31, 2020; flow facts use FY2019–20. No EPS or percentage is scaled as a monetary total.

| Selected fact | INR crore |
| --- | ---: |
| Total assets | 85,829.67 |
| Total liabilities | 91,375.81 |
| Total equity | −5,546.14 |
| Revenue from operations | 9,557.96 |
| Total income | 9,578.85 |
| Profit before tax | −18,062.52 |
| Tax expense (credit) | −4,635.67 |
| PAT before associates / joint ventures | −13,426.85 |
| Share of associates / joint ventures | −28.96 |
| PAT, fully attributable to parent as labelled | −13,455.81 |
| Operating cash flow | +12,576.23 |

Seven new exact identities reconcile negative equity, income/expenses, tax credit, associates,
comprehensive income and cash flow. Positive operating cash flow includes ₹8,050.76 crore of net
housing/other-property loan movements; the preceding operating cash-flow subtotal is ₹4,525.47 crore.
This is a lender statement, so industrial cash-conversion rules must not turn that positive value
into a financial-quality conclusion. No ratio or score was generated.

## Source-quality warnings retained on every DHFL fact

- Physical PDF page 199 (printed 197) is the consolidated independent auditor's report headed
  **Disclaimer of Opinion**. It says sufficient appropriate audit evidence was not obtained.
  Physical page 203 (printed 201) repeats the audit-evidence limitation and describes material
  uncertainty related to going concern. Arithmetic agreement does not certify financial reliability.
- The P&L subtitle on physical page 209 says year ended March 31, 2019, while its current-period
  column explicitly says March 31, 2020. The annual-report period, adjacent balance sheet and
  auditor's stated period support FY2020 assignment. This is a documented manual period
  assignment with a heading-conflict flag, not an automatic parser acceptance or amended source.
- June 20, 2020 signature dates and the January 2021 archive filename do not establish the exact
  first-publication timestamp of these bytes. Every fact retains `public_available_at=null` and
  `point_in_time_ready=false`. Each new fact has its own current review timestamp; the earlier
  review timestamp of the other 54 extension facts is preserved.
- The source cannot establish FY2021 results, delisting-date proceeds, executable exit prices or
  successor continuity. The known FY2021 host failure is retained; no repeated retrieval attempted.

## Pilot result and next acceptance gaps

The pilot now contains **109 selected financial facts across ten issuers**, including eighteen DHFL
facts, with twenty exact identities checked in the extension audit. This is selected coverage,
not uniform historical statement windows. Original publication/version chains, an independent
pre-change membership anchor and contemporary terminal settlement remain outstanding.

Files: `pilot-coverage-extension/curated-financial-facts.json`, `coverage.csv`, `validation.json`.
Reproduce with `python3 scripts/audit_dvmg_financials.py`. This review makes no provider requests,
incurs no provider payment, and changes no production analytics or scoring weights.

Validation completed December 11, 2026 (India): 142 Python tests passed (271 existing pandas
warnings), 41 JS/TS tests passed, production build passed, twenty extension identities reconcile
exactly, and tracked diff whitespace checks pass. The two new regression tests verify negative
equity/tax-credit signs and reject a differently preserved PDF even when its own hash is valid.
A fresh browser check could not be completed: Chrome is no longer connected to the browser tool.
No UI changed; this limitation does not affect the local PDF rendering and byte/financial checks.
