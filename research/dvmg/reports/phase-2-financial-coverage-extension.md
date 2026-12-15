# Phase 2 — Financial coverage extension and signed-in source check

December 10, 2026 (India). Extends the [initial pilot](phase-2-pilot-findings.md) and
[membership/corporate-action follow-up](phase-2-evidence-followup.md). No scores, fitted weights,
historical database expansion or backtest has started. Provider payments: ₹0; DalalOS calls: zero.

## Financial coverage

Added 54 visually checked facts to the initial 37: **91 selected facts across nine active issuers**.
The initial report incorrectly described 37 facts as spanning six issuers; the actual count was five,
now corrected without changing the evidence. All nine active companies in the original ten-name matrix
now have selected curated financial facts. DHFL still has metadata/outcome evidence but no validated financial
statement facts. This does not establish uniform annual/quarterly windows or five-year coverage.

| Issuer | Curated facts | Scope represented |
|---|---:|---|
| APARINDS | 11 | Selected annual/quarterly financials |
| KEI | 11 | Selected annual/quarterly financials |
| POLYCAB | 8 | Selected annual financials |
| TCS | 16 | Annual balance sheet, income, profit attribution, exceptions and cash flow |
| HDFCBANK | 2 | Selected consolidated bank quarterly fields |
| BAJFINANCE | 16 | Annual NBFC balance sheet, income, profit attribution, exception and cash flow |
| TATASTEEL | 12 | Annual financials plus March-quarter income/profit attribution |
| SUZLON | 5 | Selected annual/quarterly financials |
| YESBANK | 10 | Bank September-quarter and half-year income/profit attribution |
| DHFL | 0 | Financial facts unavailable; historical outcome case retained |

Evidence: [extended company coverage](pilot-coverage-extension/coverage.csv),
[new curated facts and equations](pilot-coverage-extension/curated-financial-facts.json),
[reproducible validation and observation times](pilot-coverage-extension/validation.json).
INFY is an additional discovery/cross-check case with zero curated facts; it is not counted as a tenth
financially validated issuer.

## Source provenance and access

Preserved five additional PDFs from seven bounded attempts: TCS annual report, Yes Bank quarterly results,
Bajaj placement document, Bajaj annual consolidated statements and Tata Steel annual-results filing.
The Bajaj documents are issuer-hosted. The other three are mirrored copies of issuer/exchange filings,
discovered through public original-document viewer links. Their bytes, URLs and retrieval timestamps are
preserved; equivalence to a separately downloaded primary-host file was not proved. A mirror's listing date
is not a certified publication timestamp. The later Bajaj placement compilation is retained for discovery;
curated Bajaj facts cite the issuer's annual financial statements instead.

Source pages and manifests:

- [TCS filing discovery](https://financialfilings.com/filings/tata-consultancy-services-ltd/annual-report/2026/46361015/)
  and [first source manifest](pilot-coverage-extension/artifact-manifest.json).
- [Yes Bank filing discovery](https://financialfilings.com/filings/yes-bank-ltd/earnings-release/2026/73774308/).
- [Bajaj issuer download centre](https://www.bajajfinserv.in/finance-digital-annual-report-fy26/index.html),
  [annual consolidated statements](https://www.bajajfinserv.in/finance-digital-annual-report-fy26/bajaj-finance-ltd-ar-2025-26-assets/pdf/consolidated-financial-statements.pdf)
  and [additional source manifest](pilot-coverage-extension/additional/artifact-manifest.json).
- [Tata Steel filing discovery](https://financialfilings.com/filings/tata-steel-limited/interim-quarterly-report/2026/46354209/).

The Yes Bank clarification download timed out. Infosys's issuer-hosted Ind AS PDF returned 403;
no alternative URL on that refused host was attempted. The document remains readable in the web reader,
but its original bytes were not preserved locally, and no numeric facts were promoted from it.
Raw originals remain in ignored `data/dvmg/raw/`; retain them with the manifests outside Git.

## Reconciliation and accounting definitions

Thirteen additional equations reconcile exactly at reported precision: profit attribution, three balance
sheets, two tax identities and two exceptional-item bridges. PDF page bounds, source identifiers/hashes,
units and missing publication flags are checked before reconciliation.

Reported consolidated profit and parent-attributable profit are separate metrics. For example, Bajaj FY26
PAT is ₹19,332.36 crore, including ₹314.97 crore of non-controlling profit; parent-attributable profit is
₹19,017.39 crore. Its negative reported operating cash flow is retained without applying an industrial
CFO/PAT quality rule to an NBFC. Earnings per share is not scaled as a monetary statement total.
Bajaj's annual-statement source pages 13–16 and 19 were visually checked.

TCS reported earnings and exceptional charges are kept separately; no management-adjusted earnings figure
replaces statutory profit. Its source pages 167, 168 and 173 were visually checked, including the annual
operating cash flow. Printed report page numbers differ from physical PDF pages; facts cite physical pages.
Tata Steel's annual and March-quarter columns are separate, with sources on physical pages 19, 20 and 22.
No ordinary growth ratio or turnaround score was inferred from this sample.

Yes Bank source page 15 reports amounts in lakh, not crore. Its quarter and half-year columns remain separate.
The bank reporting framework is labelled Indian GAAP/RBI banking rules rather than automatically assigned
industrial Ind AS accounting. The selected facts distinguish profit before minority interest from profit after
minority interest. No bank CFO/industrial ROCE convention is imposed.

The [Screener cross-check](pilot-coverage-extension/screener-crosscheck.json) fetched a current consolidated
Bajaj snapshot. Its displayed net profit agrees with total PAT at integer precision, rather than parent PAT.
Its revenue and EPS do not reconcile to the selected annual-statement definitions/precision. They remain
unreconciled; the script does not average them, silently replace the reported facts, or call the vendor wrong.
Historical score dates and source financial vintages are not supplied by this cross-check.

## Revision evidence

An [official Yes Bank clarification](https://nsearchives.nseindia.com/corporate/YESBANK_20102026091917_YBL_SE_Intimation_Outcome_FR_Signed.pdf)
corrects its October 17 cover-letter description of an audit opinion to a qualified limited-review conclusion,
with other information unchanged according to the issuer. The original mirrored filing's cover page and
consolidated auditor-report introduction were visually checked. The clarification is readable in the web
reader, but its local download timed out. This is an audit-description correction, not a demonstrated
numerical profit revision. The KEI numerical version-chain gap remains unresolved.

## Trendlyne login check

The user's browser login was verified on the existing Infosys page. Financial tables and results/annual-report
links are accessible. The currently selected table is **standalone**, so it must not be compared directly to
our consolidated sample. Following one results link reached its BSE PDF destination, whose viewer remained
blank; successful PDF content access was not claimed.

The separate Trendlyne document-search connector returned `code 1009` (rate-limiting channel or user not
subscribed) before the browser check. It was not retried. Browser sign-in does not establish connector
entitlements. No cookies, account identifiers or credentials were copied or saved. The existing browser tab
was left available. [Saved browser/access observations](pilot-coverage-extension/trendlyne-browser-check.json).

## Availability policy and remaining phase gate

All 91 facts retain `public_available_at: null` and `point_in_time_ready: false` for **historical original-vintage
research**. The new validator also records a conservative observation availability for the 54 new facts:
the later of source retrieval and human review. This supports honest future observation tracking without
moving today's observations back to an earlier filing date. It does not certify historical versions.

Phase 2 acceptance remains partial: missing original numerical revision pairs, incomplete statement windows,
DHFL financial statements, exact historical availability and the independent pre-change membership anchor
are not filled. The pilot demonstrates useful free-source coverage and explicit rejection of unsafe substitutions;
it is not a complete point-in-time dataset. Continue these evidence checks before Phase 3 expansion.

## Validation

Run offline from the repository root, retaining raw originals and Poppler:

```sh
python3 scripts/audit_dvmg_financials.py
```

The new tests reject backdating to a claimed filing date, timestamps without zones, and reconciliation across
companies, periods, bases or accounting regimes. 140 Python tests, 41 JS/TS tests and production build passed;
271 existing pandas warnings remain. No production UI, caches, collector sessions or provider scores changed.
