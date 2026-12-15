# Proposed Phase 2 — Free-first acquisition pilot

Prepared December 10, 2026; subsequently authorized by the user. Bounded collection has now run: see
[findings and acceptance gaps](phase-2-pilot-findings.md). This remains the original scope/acceptance plan.
No paid plan is required for the free exchange track.

## Company matrix

| Company | Current local symbol | Model/test emphasis |
|---|---|---|
| Apar Industries | APARINDS | Long growth history, cash conversion |
| KEI Industries | KEI | Compounding and working capital |
| Polycab | POLYCAB | Listing-history limits, growth, dilution |
| TCS | TCS | Mature profitability and cash flow |
| HDFC Bank | HDFCBANK | Banking statements, merger comparability |
| Bajaj Finance | BAJFINANCE | NBFC accounting and shares |
| Tata Steel | TATASTEEL | Cyclical/exceptional earnings |
| Suzlon | SUZLON | Turnaround, negative/zero earnings bases |
| Yes Bank | YESBANK | Wealth destruction, recapitalisation |
| DHFL | Unresolved historical listing | Delisting, predecessor/successor identity and terminal outcome |

First nine symbols/ISINs can seed identity discovery from the local constituent file; this does not establish
historical identifier validity. Never resolve DHFL automatically to a successor company's current history.
The sample was selected to test data failures, not estimate model performance.

## Track A — Free original-source evidence

1. Discover one recent and one older filing for each accounting class through official results pages or company
   investor relations. Record legacy vs integrated format and permitted access.
2. Preserve fetched original artifact bytes in an ignored raw directory with URL, hash, retrieval time, period,
   statement basis, original publication/dissemination time and version relationship. A copied annual-report
   comparative is not automatically the original vintage of an older year.
3. Extract one annual and two quarterly periods for non-financials; include balance sheet and annual cash flow.
   For banks/NBFCs capture their reported statements without forcing industrial CFO/ROCE definitions.
4. Find a real revised filing. Compare the original and revision, showing what a researcher could know before
   and after publication. If none is found in the ten, add a documented revision case rather than invent one.
5. Recover an official dated Nifty 500 change notice and adjacent membership anchor. Reconcile names/identifiers,
   announced/effective times, removals and additions. Expand historical dates only after this works.
6. Audit price/corporate-action samples using available local data and original exchange evidence. Do not fill
   missing sessions, delisting proceeds or share counts from today's values.

Start narrow, then expand to five years per company where original artifacts exist. Record coverage by company,
year, statement type and publication/version evidence. A missing original is a failed coverage cell, not a zero.

## Track B — Optional DalalOS free REST smoke test

Credential: a DalalOS dashboard API key, sent only as `Authorization: Bearer …` to
`https://mcp.dalalos.in/v1`. Configure `DALALOS_API_KEY` in the backend process environment or a local ignored
secret file loaded by the future research client. Do not use a `VITE_` variable, command-line key argument,
tracked config, frontend bundle or logged headers. Do not paste the key into chat. Tell the agent when it is
configured; a future client should check presence without printing its value.

No key has been created, read or requested for transmission in Phase 1. No client is implemented by this plan.

Assuming a fresh 50-credit REST allowance, use at most **40 credits**, retaining ten for discrepancies:

| Batch | Intended calls | Provisional credits |
|---|---|---:|
| Identity | Local verified IDs first; provider search only when needed | 0 initially |
| Ten companies | Latest annual + latest quarterly, no deep range, explicit basis | 20 |
| Version evidence | One selected period each for two companies | 2 |
| Price evidence | One 365-day daily request, check actual cadence | 1 |
| Constituents | One historical Nifty 500 request for 250 rows; verify truncation, not full membership | About 10 |
| Targeted follow-up | Seven credits held for missing scope, revisions or cash flow | Up to 7 |
| Reserved | Stop and report rather than spend | 10 |

These are allocations, not measured charges. A 250-row constituent response is deliberately partial and
must never be represented as the full universe. Check current remaining credits first using the documented
account route. Recalculate before sending every bulk/ranged call. Cancel the batch if expected cost is unknown
or the allowance is smaller; shrink scope rather than upgrade. Use a single request at a time, at most one
start every seven seconds, observe provider `Retry-After`, and stop on authentication/access/quota failures.

Free depth cannot test the full historical objective. First establish that correct raw statements, source
documents and version relationships are recoverable; defer deep history until coverage and budget are proven.

## Reconciliation and acceptance

For each sampled fact, record the provider/original value, INR unit conversion, sign, period length,
consolidated/standalone scope, cumulative/discrete flow basis and reconciliation status. Preserve reported
precision; define tolerance by original rounding, not a blanket percentage. Missing and not applicable differ.

For financial versions require complete original facts or a reproducibly reversible version chain against
known source documents. Delta-only history without a base snapshot fails point-in-time reconstruction.
For after-hours results, demonstrate the next eligible trading session using a verified exchange calendar.

Produce `pilot-coverage`, `filing-reconciliation`, `identity-and-membership`, `credit-usage` and
`limitations-and-next-scope` reports. Every row must have evidence or an explicit unavailable reason.
Data quality and licence/access failures are separate from company financial quality.

## Before scaling

- Establish sufficient original-vintage periods for candidate features; exclude unavailable scores explicitly.
- Report cohort membership and delisted/merged coverage rather than a single misleading “years covered” number.
- Decide whether older Nifty 500 reconstruction is feasible; keep pre-launch Total Market work separately labelled.
- Estimate credits using measured calls, true historical unique companies, revisions, pages and both bases.
- Report pilot findings before any expenditure or Phase 3 database expansion.
