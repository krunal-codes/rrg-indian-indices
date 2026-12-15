# Phase 3 - TCS legacy source-definition review

Completed December 11, 2026 (India). Five candidate definition claims now explain
the source scope of the five reconciled legacy TCS FY2026 observations. The
annual-report pages and BSE filing support the current-period line items below.
**No claim has been admitted to the evidence store or used to overwrite a legacy
definition.** Historical uniformity and original publication remain uncertified.

## Supported current-period scopes

All five observations are consolidated, Ind AS, non-financial accounting. Annual
flows cover April 1, 2025 to March 31, 2026; total assets is a March 31, 2026 instant.

| Stored metric | Source-supported meaning | FY2026, INR crore | PDF page / printed page |
| --- | --- | ---: | --- |
| `revenue_from_operations` | Reported revenue from operations, with other income separately presented | 267,021 | 168 / 197 |
| `profit_after_tax` | Consolidated profit for the year, including non-controlling interests | 49,454 | 168 / 197 |
| `profit_attributable_to_parent` | Share of annual profit attributable to shareholders of the Company | 49,210 | 168 / 197 |
| `cash_flow_from_operations` | Net operating cash flow after taxes paid net of refunds | 52,094 | 173 / 202 |
| `total_assets` | Consolidated current and non-current assets at the balance-sheet date | 182,372 | 167 / 196 |

The PDF's group profit, owners' profit and comprehensive-income lines are
distinct. Revenue from operations is distinct from total income. The cash-flow
definition names the net endpoint, not an earlier operating subtotal.

These are line-item scope descriptions. They do not review every accounting
policy or note, normalize exceptional items, or establish equivalent treatment
across issuers and historical periods.

## Cash-flow layout reconciliation

The PDF and BSE layouts have different pre-tax operating subtotals. The BSE file
shows the operating interest/dividend adjustments below its subtotal; the PDF
subtotal already reflects them. The preserved signed amounts reconcile exactly:

| BSE presentation diagnostic | INR crore |
| --- | ---: |
| Cash flows from operations subtotal | 70,367 |
| Displayed operating interest adjustment | -3,854 |
| Displayed operating dividend adjustment | -35 |
| Corresponding PDF cash-generated subtotal | 66,478 |
| Taxes paid, net of refunds | -14,384 |
| Shared net operating cash-flow endpoint | 52,094 |

The script checks both arithmetic paths with decimals and exact source contexts.
These diagnostic amounts are not new production financial observations. No
subtotal alias, cause of the layout choice, accounting-error claim or general
cash-flow classification rule is inferred.

## Preserved evidence and limits

- Source PDF: the already preserved annual-report mirror, SHA-256
  `d0bdc7fe1ae741b07bb76a158019cae05ab18abd2c2eeda43177d367bef24eb8`.
  All three complete relevant pages were rendered and visually inspected. The
  mirror's primary-host byte identity remains unverified.
- Source BSE inline filing: the already preserved FY2026 exact source, SHA-256
  `0a8811cf7f373055f97eed29e139d64e7fe70dacb6c03f91695ba654950e6c0f`.
  Identity, consolidated basis, exact annual contexts and INR units are checked
  by the existing source-window audit. Browser inspection confirmed the source
  labels, signed cash-flow adjustments and net endpoint.
- `phase-3/tcs-definitions/review.json` freezes five candidate claims, exact
  observation references, source labels, page references, definitions and review
  clock, plus source/manifest/batch hashes. Three hash-verified rendered pages
  remain in ignored raw storage. The original files and old reports are unchanged.

The annual report visibly contains FY2025 comparative columns. The previously
reported 14 unavailable comparative checks refer specifically to absent eligible
prior-year contexts in the later machine-readable files; they do not mean that
comparatives are absent from every document. This bounded definition review does
not admit those PDF comparative values or certify a complete revision chain.

The current reconciliation view still flags five unrecorded stored definitions.
That remains correct until separately timed definition-review observations are
admitted and exposed as an additional layer. Candidate files must not silently
change an earlier query result. No global metric-name merge or uniform feature
input certification is granted by this review.

## Reproduction and verification

```sh
python3 scripts/audit_dvmg_tcs_definitions.py validate
python3 scripts/check_dvmg_phase3.py
```

The offline audit requires the already installed Poppler `pdftotext` command.
It verifies source hashes and current observations, extracts exact selected-page
rows with ambiguity rejection, reconstructs BSE comparisons, checks signed
cash-flow arithmetic, and writes `phase-3/tcs-definitions/validation.json`.
Preparing the review refuses to overwrite an existing review. Revalidation does
not require the temporary render directory; it uses preserved render hashes.

**241 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, and the production build passed. Five new synthetic cases verify
row/column extraction, duplicate/missing-row rejection, matching net endpoints
with different subtotals, signed adjustments, tax mismatches and duplicate source
contexts. All seven admitted batches still reconstruct/rebuild/replay, and the
consolidated checker now validates the five candidate definition claims too.
No frontend code changed.

Database unchanged: 188 financial observations, 18 issuers, and digest
`87ee5c86498d7815d19adb3cdd6adc843e2863e001272881407f5a00a8334585`.
No new provider calls, payments or dependencies. Existing source files were
reused. Phase 3 remains incomplete; Phase 4 has not started.

Next within Phase 3: admit these as separately timed definition-review claims
and show their scope beside the unchanged legacy definitions. Preserve the
distinction between a supported FY2026 line item and certified historical
comparability.
