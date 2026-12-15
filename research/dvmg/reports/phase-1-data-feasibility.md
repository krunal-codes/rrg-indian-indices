# Phase 1 — Data feasibility and source selection

Checked December 10, 2026 (India). User authorized Phase 1 and explicitly welcomed free resources and
open-source projects. This is a feasibility investigation, not a validated dataset or completed pilot.

## Decision

Proceed with a free-first exchange-filings pilot. Keep DalalOS as an optional internal-research adapter,
subject to authenticated validation. Do not buy a plan yet. No source investigated here establishes a
complete 10–15-year, survivor-safe, original-vintage financial dataset for the requested universe.

## Evidence levels

- **Observed:** successfully retrieved public machine-readable material or inspected the live browser.
- **Documented:** publisher describes a capability; it has not been authenticated/tested by us.
- **Unresolved:** insufficient evidence, access, or historical coverage.

The distinction applies to every finding below. Website sample responses are vendor examples, not our API tests.

## DalalOS pricing and limits

Published monthly table, also confirmed in the live browser:

| Plan | INR/month | REST credits/month | MCP credits/month | REST requests/minute | REST concurrency |
|---|---:|---:|---:|---:|---:|
| Free | 0 | 50 | 500 | 10 | 2 |
| Plus | 199 | 500 | 5,000 | 60 | 10 |
| Pro | 699 | 20,000 | 20,000 | 120 | 15 |
| Business | 2,499 | 150,000 | 150,000 | 120 | 15 |
| Business+ | 4,999 | 400,000 | 400,000 | 120 | 15 |

Published prices include applicable taxes. Checkout totals were not inspected: no signed-in billing session
or purchase was started. Earlier assumptions that Free offers 500 REST credits or Plus 5,000 REST credits
are incorrect. Beta pricing can change. [Official pricing](https://dalalos.in/pricing).

Free history is three years, Plus five, and Pro/Business “all available” is server-capped at ten years.
Actual coverage is shorter: the publisher reports annual records from FY2018–19 for about 2,250 companies
and FY2021–22 for about 3,900. Range pricing counts fiscal years with records: `max(1, years - 1)`;
eight held fiscal years cost seven credits per statement call. Check clipping and charged-credit metadata.
Announcements/document continuation pages are documented as free with valid cursors; their cursors expire
after 24 hours. These rules are not proof of completeness. [History contract](https://dalalos.in/docs/history-and-credits).

Most calls cost one credit, financial trends four, and bulk routes including constituents scale roughly
one per 25 requested rows, minimum two. Read the returned charged-credit header rather than assuming one
call equals one credit. The API is beta and self-serve plans have no contractual uptime commitment.
[Service contract](https://dalalos.in/docs/service-availability).

## Financial statements and point-in-time reconstruction

The statements route documents quarterly/annual/half-yearly periods, explicit statement basis and range
queries. Ranged requests allow up to 40 periods; the served basis is reported. Its public sample exposes
period start/end, currency, flow basis, filing time and source-document linkage. A document-check status can
remain unconfirmed. Quarterly cash-flow coverage must be checked independently; do not infer it from an
income statement response. [Statement contract](https://dalalos.in/docs/rest-api/financials-and-peers/stocks-q-financials).

The point-in-time offering describes version timestamps, revision kinds and field changes. It explicitly
does **not** return a complete statement as of a date and offers no `as_of` on that route. A period's first
stored version has no preceding delta; “original” means the first version held, not independently proven
first public disclosure. Public examples include backfilled rows with untrusted latency. Therefore a
timestamp plus a delta is insufficient evidence of recoverable original values for every feature.
[Point-in-time overview](https://dalalos.in/data-api/point-in-time-fundamentals).

The version route permits `period_end` and up to 50 versions, but no general historical range parameter.
Its response reports counts/truncation, parser version and payload hash. Test period-by-period completeness
and availability of all changed fields; do not silently accept a truncated list.
[Version route](https://dalalos.in/docs/rest-api/financials-and-peers/stocks-q-financials-versions).

The change feed distinguishes company revisions from parser corrections and orders arrivals by provider
availability. Its absolute cursor can resume indefinitely; initial `since` has a 30-day window. The per-company
version scan is bounded at 400 ledger rows; narrowing to a single period is the documented completion method.
This feed is useful for incremental maintenance but cannot be assumed to bootstrap all older filings.
[Revision contract](https://dalalos.in/docs/changes-and-revisions).

Our required experiment: choose an original filing and a real later revision; recover complete values at
cutoffs before the original, after the original and after the revision, then compare each to exchange documents.
Keep exchange-public and vendor-delivery clocks separate. Parser corrections are not company revisions;
an exchange-original reconstruction may parse the original artifact today, while a historical vendor-delivery
simulation must respect when the usable extraction actually existed. Neither should overwrite the other's evidence.

Coverage documentation says NSE-only historical backfill is still incomplete and missing responses distinguish
unsupported securities from awaiting first filing. Derived quarters can lack a single source document.
SMEs may report half-yearly. Delisted-company completeness and original-vintage cash-flow/balance-sheet history
remain unverified. [Coverage](https://dalalos.in/docs/coverage).

## Price, valuation and market-cap limits

| Data | Documented capability | Consequence |
|---|---|---|
| Price history | Up to 1,825 lookback days; split/bonus adjustment; daily requests over 750 rows coarsen to weekly | Reject coarsened rows for daily 200-SMA research. The inspected public schema has no `from`/`to` on this route, so the earlier “split into older windows” suggestion is unproven. |
| Raw security history | Date bounds; unadjusted NSE rows; documented storage from November 8, 2021 | Candidate daily alternative, with separate corporate-action adjustment and truncation checks. |
| Valuation | Up to 1,825 days; as-filed TTM basis; daily output can coarsen over 750 points | Validate original inputs, execution dates and price basis. Not ten years of valuations. |
| Market cap | NSE PR bundle published since February 1, 2024; sample actual coverage begins later | Historical eligibility before coverage needs shares/corporate-action reconstruction; publication start is not actual stored coverage. |

Sources: [price tool](https://dalalos.in/tools/get-price-history),
[raw security history](https://dalalos.in/tools/get-security-history),
[valuation tool](https://dalalos.in/tools/get-valuation-history),
[valuation sample](https://dalalos.in/docs/rest-api/prices-and-charts/stocks-q-valuation-history),
[market-cap route](https://dalalos.in/docs/rest-api/prices-and-charts/market-cap).
Split/bonus-adjusted prices are not evidence of dividend-reinvested total returns. Retain separate price-return
and total-return experiments, explicit distribution handling and comparable benchmark definitions.

## Historical universe

DalalOS documents Nifty 500/Nifty 50 membership from July 1, 2021 in its December 6 demonstration, with
pre-coverage errors and no historical market cap in constituent responses. Other index history needs its own
verified start and completeness checks. Current Nifty Total Market historical coverage is unconfirmed.
Use effective dates for membership, publication dates for what was known; pending changes are not effective
members. [Historical membership documentation](https://dalalos.in/data-api/historical-index-constituents).

For this project, the proposed 750-stock index means **Nifty Total Market**, which combines Nifty 500 and
Nifty Microcap 250. Its official launch was October 13, 2021. Its earlier base date does not establish a
contemporaneously available membership archive. Pre-launch research must label a reconstructed rule-based
universe separately. [Official launch release](https://www.niftyindices.com/Press_Release/ind_prs13102021.pdf),
[official index description](https://www.niftyindices.com/indices/equity/broad-based-indices/nifty-total-market).

NSE Indices provides monthly report downloads and an old press-release archive. We retrieved the currently
linked November 2026 capitalisation/weightage ZIP: HTTP 200, 920,248 bytes, seven PDFs, **no Nifty 500 or Total
Market file**. Thus this ZIP alone does not solve our universe. Full archive coverage remains unmeasured.
[Monthly downloads](https://www.niftyindices.com/reports/monthly-reports).

An accessible January 11, 2016 release explicitly replaces Sterlite Technologies with Schneider Electric
Infrastructure in Nifty 500 effective January 18. This establishes that at least some pre-2021 changes are
publicly recoverable, not that the full change chain is complete. Anchor membership, every intervening notice,
correction and corporate action must reconcile before claiming survivor-safe membership.
[Official 2016 notice](https://www.niftyindices.com/Press_Release/ind_prs11012016.pdf).

## Free sources and open-source candidates

| Resource | Useful role | Evidence and limitation |
|---|---|---|
| NSE legacy results and integrated filings | Filing discovery, period/basis metadata, original structured/PDF links | Public pages opened; live financial rows/full historical extraction not established. [Legacy](https://www.nseindia.in/companies-listing/corporate-filings-financial-results), [integrated](https://www.nseindia.in/companies-listing/corporate-integrated-filing). |
| NSE filing circular | Explains the 2025 format transition | April 2, 2025 circular specifies integrated financial XBRL and old utility discontinuation. Historical parser needs multiple formats. [Circular](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NSE_Circular_02042025_0.pdf). |
| BSE results and company investor relations | Original statements, reports, revisions | BSE results page inaccessible to web reader in this run; SEBI points to it as the official route. Manual/normal browser sample remains for pilot. [SEBI directory](https://www.sebi.gov.in/curation/corporate_filings.html). |
| NseIndiaApi (`nse`) | Candidate legacy/integrated metadata adapter | GPL-3.0 code. Documentation covers broadcast-window filters and paginated integrated records; not a normalized historical financial database. Assess licence obligations before distribution. [Repository](https://github.com/BennyThadikaran/NseIndiaApi), [API docs](https://bennythadikaran.github.io/NseIndiaApi/api.html). |
| Arelle | XBRL parsing/validation candidate | Apache-2.0 project; Indian taxonomy/financial model mapping still needs tests. No automatic guarantee of usable feature data. [Repository](https://github.com/Arelle/Arelle). |
| india-xbrl-filings | Discovery/provenance design reference | MIT software, but publisher says personal/educational use only; normalization is out of scope. Do not adopt it as a commercial-data solution. [Package](https://pypi.org/project/india-xbrl-filings/). |
| Existing yfinance integration | Secondary price/corporate-action checks | Already in project; its authors direct users to Yahoo's data terms and describe personal use. It is not a point-in-time financial source. [Repository](https://github.com/ranaroussi/yfinance). |
| TradeEntry index tracker documentation | Lead for archive reconstruction methods | Third-party descriptions suggest monthly snapshots plus change notices. Public source-code licence and completeness were not established; not adopted as an open-source dependency. [Documentation](https://docs.tradeentry.in/docs/developer/packages/nseeod/nseeod-index-members). |

No package was installed or copied. Free access and open-source code do not imply unrestricted data reuse.
Respect provider restrictions; record access failures rather than route around them. No fabricated financial
records or inferred audit opinions are acceptable. PDF extraction is a fallback requiring table/unit/context
validation, not a substitute for original filing timestamps.

## Retention and public-product boundary

DalalOS terms dated December 10 permit indefinite local retention and internal derivation after cancellation.
They prohibit redistribution and using its output/corrections as ground truth for a competing dataset/feed/product.
That boundary needs explicit clarification before using it to develop a competing public data product; vendor
evaluation for purchase is separately allowed. No vendor was contacted. [Terms](https://dalalos.in/terms).

Business+ permits specified filings-data display with attribution. Prices, valuations, indices and data derived
from exchange data stay internal on all plans absent separate rights. Business+ is not a blanket licence for
public custom M/V scores. Public datasets/exports are restricted. Keep the immediate pilot private and obtain
clarity on derived-score display before public integration. [Display policy](https://dalalos.in/docs/display-rights).

## Cost scenarios and unresolved questions

The earlier 19,600-credit estimate is not a verified complete acquisition budget. A hypothetical 750-company,
eight-held-fiscal-year snapshot pull costs `750 × (7 annual + 7 quarterly) = 10,500` credits before versions,
sources, prices, constituents, retries and coverage expansion. Add eight annual and 32 quarterly per-period
version requests per company at an assumed one credit each: another 30,000, or **40,500 credits** before other
data. This arithmetic is a planning scenario, not measured usage or confirmed version-route pricing. One
20,000-credit month cannot be promised to reconstruct complete history. Scope both financial bases separately.

A full 500-member constituent response may cost roughly 20 credits under the bulk rule, rather than one.
Use targeted evidence dates during the free pilot. Final costs must use observed charged headers and actual
period/version/pagination counts. Missing history lowers charges but also lowers research coverage.

Unresolved: checkout terms, real per-company coverage, original-version reconstruction, annual cash flow,
delisted identifiers, Total Market history, full older exchange archive, exact version/bulk pricing, and derived
public score rights. No one-time historical-dump price or offer was established.

## Recommendation and next phase

Approve the pilot described in [phase-2-pilot-plan.md](phase-2-pilot-plan.md). Prioritize free original exchange
filings and dated membership evidence. Add a strictly budgeted DalalOS free-key comparison only when credentials
are configured securely and its internal-research use fits the intended scope. Full five-year feature warm-up
plus five-year forward outcomes cannot be validated from a short membership window alone; reserve genuinely
unseen chronological data and treat immature outcome horizons as censored.

## Verification record

- Live public OpenAPI fetched HTTP 200 (534,624 bytes), with hash and selected parameters recorded in
  `phase-1-public-probes.json`. This confirms the public interface, not authenticated payload accuracy.
- Official monthly ZIP fetched and inspected in memory; member names and hash recorded, no bulk dataset published.
- Published pricing table verified in the browser; no checkout or sign-in performed.
- Source/documentation changes only; baseline suite/build results are recorded in progress. No score generated.
