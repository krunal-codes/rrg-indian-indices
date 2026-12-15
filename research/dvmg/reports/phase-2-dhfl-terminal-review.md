# Phase 2 — DHFL suspension and terminal-event review

Reviewed December 11, 2026 (India). Contemporary shareholder and exchange evidence is now
preserved, with suspension separated from cancellation, delisting and later implementation claims.
No assumed sale, successor splice or historical score has been generated.

## Shareholder consideration evidence

The [issuer clarification](https://nsearchives.nseindia.com/corporate/DHFL_09062021105829_1960_clarification__regarding_resolution_plan_status_dt_09062021.pdf)
is dated June 8, 2021, with a displayed June 9 signature date. Its two physical pages were rendered
and visually checked. It describes the approved plan, based on an oral NCLT order, as proposing
cancellation of existing equity without payment to shareholders. It also says the written order
was still awaited and the disclosures remained subject to it.

The curated record therefore stores **proposed plan consideration = ₹0 per old equity share**.
This is not a confirmed cash receipt, an observed market quote or a completed cancellation on
June 7/8/9. The later preserved September 2023 SEBI finding supports completed extinguishment,
but does not supply a contemporaneous share-cancellation timestamp or settlement register.
Confirmed terminal cash and the exact old-share extinguishment date remain null.

## Suspension and actual session observations

The original [NSE CML48571 circular](https://nsearchives.nseindia.com/content/circulars/CML48571.pdf),
dated June 11, suspends DHFL equity from June 14, 2021, after June 11 closing hours. Its original
PDF is preserved and the complete page visually checked.

Two original NSE bhavcopy ZIPs were retrieved and hashed:

| Session | Old equity (EQ, INE202B01012) | Same-ticker non-equity rows |
| --- | --- | ---: |
| June 11, 2021 | Close ₹16.70; 2,454,074 traded shares; 7,853 trades | 9 |
| June 14, 2021 | No equity row; observed equity close unavailable | 11 |

June 11's open/high/low/close all equal ₹16.70. Reported volume and a closing price do not certify
that a hypothetical order could fill. June 14 debt rows remain under ticker DHFL with other ISINs
and series. A ticker-only collector could incorrectly substitute those prices for suspended equity.
The new audit requires the exact equity series and old ISIN and refuses stale-price carry-forward.
No June 14 or later exit is fabricated from the last equity close or a debenture price.

## Later dates and source-admission limits

The [NSE delisting circular CML49771](https://nsearchives.nseindia.com/content/circulars/CML49771.pdf)
withdraws the equity listing; September 29, 2021 is reported in the dated circular/mirror and BSE
notice reviewed through the web reader. Its local bytes under that URL remain uncertified.
The [November 11 PEL results](https://nsearchives.nseindia.com/corporate/PEL_SE_BM_Outcome_11112021_signed_11112021151854.pdf),
physical page 7/note 7, report resolution consideration paid September 28 and acquisition/merger
implementation September 30. Those creditor/acquisition amounts are not old-shareholder proceeds,
and that implementation date is not substituted for the precise capital-cancellation date.

All four bounded urllib PDF requests timed out. Browser export recovered the clarification and
suspension PDFs. A requested PEL export returned a one-page DHFL delisting circular instead of
the 77-page results filing; those bytes are preserved in quarantine and are not admitted under
the PEL URL or relabelled as certified NSE-delisting bytes. Primary/mirror delisting exports also
reported unavailable cache content. Matching file type or an intended URL alone is insufficient provenance.

## Reproducibility and remaining gaps

Run `python3 scripts/audit_dvmg_terminal.py`. It verifies accepted PDF identities and raw hashes,
exact bhavcopy dates/series/ISIN, missing equity states and quarantine bytes. The derived ledger
`pilot-dhfl-terminal/terminal-reconciliation.json` separates proposed and confirmed cash,
document dates, suspension, web-only later disclosures and the later regulator finding.

All historical publication timestamps remain uncertified. No exact registrar/depository cancellation
entry, confirmed equity settlement reconciliation, complete later litigation/outcome history or
executable strategy exit is claimed. ₹0 provider payments, no vendor calls, no production changes.

Validation: 152 Python tests passed (271 existing pandas warnings), 41 JS/TS tests passed and
production build passed. New regression checks cover debt/equity identity collisions, stale or
suspended quotes, proposed versus confirmed cash and mismatched PDF identity. Raw hashes,
accepted PDF content identity, session-row absence, JSON states and tracked diff whitespace checks
passed. Browser document export was used; source content was visually checked in local rendered
pages because the browser viewer exposed a blank accessibility tree.
