# Phase 2 — Free-source pilot findings

Evidence collected December 10, 2026 (India). Subsequent membership/corporate-action advances are in the
[evidence follow-up](phase-2-evidence-followup.md) and [financial coverage extension](phase-2-financial-coverage-extension.md); the counts below describe the initial batch. The bounded acquisition and reconciliation experiment is
finished; **Phase 2 acceptance remains partial**. This is not a historical financial database or a validated
backtest input. No D/V/M/G scores, weights, rankings or multibagger results have been calculated.

## Pilot coverage

- Ten-company matrix: nine active symbols and historical DHFL, selected for data failure cases rather than performance.
- Thirteen recorded, bounded NSE queries returned 101 filing metadata records: nine recent-company windows
  in 2026 and four legacy windows in 2021. This does not establish continuous five-year coverage.
- Eleven original PDF byte streams preserved from 18 catalogued artifact attempts; seven failed or timed out.
  “Original” here means downloaded bytes, not certification that they are the first published version.
- Thirty-seven manually reviewed facts across five issuers, with source URL, SHA-256, PDF page, period,
  consolidated basis, reported amount/unit and explicit crore conversion. Bajaj's press release is retained,
  but no NBFC fact was validated. TCS, Tata Steel, Yes Bank and DHFL have no preserved PDF in this batch.
- All 37 facts have `public_available_at: null` and `point_in_time_ready: false`. Exact-file publication
  lineage remains unproven. A current annual-report comparative cannot be assigned an older publication date.

Evidence: [company coverage](pilot/coverage.csv), [filing metadata](pilot/metadata-discovery.json),
[artifact manifest](pilot/artifact-manifest.json), [source catalog](pilot/source-catalog.json),
[curated facts](pilot/curated-financial-facts.json), [integrity checks](pilot/validation.json).
Raw artifacts are hash-addressed under ignored `data/dvmg/raw/`; keep that local directory with the manifests
when backing up the research. Git alone does not preserve it. Metadata reports are current-run summaries;
rerunning collection can replace those summaries while retaining previously hashed raw bytes.

## Filing reconciliation

Amounts use explicit reported units: APAR and Suzlon crore; KEI and Polycab million. Million-to-crore is 0.1;
lakh-to-crore is 0.01. Missing amounts remain missing. EPS/ratios cannot use the money conversion routine.
Annual versus quarterly flows remain separate; no TTM or three-year ratio has been inferred.

| Check | Observed result | Limit |
|---|---|---|
| APAR FY26 consolidated assets minus equity and liabilities | 0.00 crore | Selected balance-sheet identity only |
| KEI FY26 consolidated assets minus equity and both liability categories | 0.00 million | Selected identity only |
| Polycab FY26 consolidated assets minus equity and both liability categories | 0.00 million | Includes non-controlling interests |
| APAR June quarter current PDF versus September PDF comparative | Revenue 6,591.06; PAT 467.45 crore agree | Later comparative does not prove original vintage |
| KEI June revised PDF versus September PDF comparative | Revenue 31,853.42; PAT 2,741.40 million agree | Original numerical revision chain unavailable |

Relevant PDF pages were rendered and visually checked. Polycab consolidated pages 8/10/11 differ from its
standalone pages 16–19; Suzlon cash-flow columns contain both bases. These were explicitly separated.
HDFC's interest earned and profit after minority interest were captured as banking fields; industrial revenue,
CFO and ROCE conventions were not imposed. Bajaj's full NBFC statements remain unvalidated.

A material APAR source discrepancy requires quarantine: the exchange-rendered June consolidated HTML
labels parent profit as -13,856 lakh (the OCI figure), while the signed PDF reports parent profit of 467.45 crore.
Net profit itself agrees at 46,745 lakh. Raw XBRL was not recovered, so a tagging/rendering mapping problem is
suspected, not established. This is not evidence of fraud or a financial restatement. Do not import that HTML
field automatically. [Exchange rendering](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_177995_24072026183426_iXBRL_WEB.html).

## Real revisions and publication clocks

- KEI standalone June 2026: original sequence 181927, August 3 at 20:48:35 IST; revised sequence 181957,
  creation/revision clock 22:20:25 IST, with missing broadcast time. The exchange remark says figures were
  inadvertently left blank. The issuer's revised PDF is preserved; both original and revised structured files
  could not be downloaded. **No complete before/after numerical version chain is claimed.** The reviewed
  consolidated figures do not by themselves validate this standalone revision.
- Yes Bank standalone March 2026: revised sequence 179164, July 28 creation 15:57:05 IST. Its remark concerns
  omitted related-party borrowing disclosure involving SBI London, with no other change stated. Do not label
  this a profit revision. Its document was unavailable in the artifact batch.
- DHFL March 2021 standalone: broadcast June 7 00:06:49 IST versus dissemination June 16 17:33:41 IST,
  a gap of 840,412 seconds. Consolidated clocks likewise diverge. Preserve both; taking their maximum is
  a conservative metadata convention, not proof of original public availability.

The next observed local official Nifty 50 index sessions after the conservative APAR July 24 and KEI August 3
after-hours clocks are July 27 and August 4 respectively. This illustrates timing handling only: the cache is
not a certified exchange trading calendar. DHFL's apparent June 17 next session is not an executable stock
trade; suspension/delisting must be checked separately. None of these metadata clocks is attached to the
curated PDF bytes as a certified availability timestamp.

## Identity and membership

DHFL legacy exchange metadata identifies ISIN INE202B01012 and BSE code 511072. It is kept distinct from
current Piramal Finance. A [June 9 issuer clarification](https://nsearchives.nseindia.com/corporate/DHFL_09062021105829_1960_clarification__regarding_resolution_plan_status_dt_09062021.pdf)
describes proposed capital extinguishment following an oral order; that is not sufficient evidence of the
completed terminal payoff. The [June 2021 exchange circular](https://www.msei.in/SX-Content/Circulars/2021/June/Circular-10536.pdf)
records suspension of permitted trading from June 15 after primary-exchange suspension. Final outcome,
terminal proceeds and dated identifier history remain incomplete; neither zero recovery nor successor returns
are inserted into the price series.

Phase 1 located the [official January 2016 change notice](https://www.niftyindices.com/Press_Release/ind_prs11012016.pdf):
publication January 11, effective January 18, STRTECH removed and SCHNEIDER added. The pilot's local PDF
download timed out; a complete adjacent membership anchor was not obtained. **Historical membership
reconstruction fails the pilot acceptance criterion at present.** No interpolated daily universe is supplied.

Two free projects were inspected as leads, without executing or installing their code:

- [nifty-pit-universe](https://github.com/prathmeshgupta/nifty-pit-universe) declares MIT. Its older-period
  reconstruction assigns equal benchmark weights in `reverse_engine.py`; its historical resolver permits
  prefix matching against later identifier maps. Mutual-fund holdings and assumed disclosure deadlines are
  not complete, actual-publication index membership. Do not adopt its generated weights/identities as verified facts.
- [Nifty500_Pit_data](https://github.com/ShubhN05/Nifty500_Pit_data) discloses adjacent/long-gap interpolation
  and sparse archived anchors. A verified reuse licence was not established. Useful discovery lead only.

## Price and corporate-action audit

[Observed cache coverage](pilot/price-coverage.json) records first/last nonmissing observations and counts,
without filling. Nine current names have adjusted-price observations ending December 4, 2026; Polycab starts
April 16, 2019. DHFL has none. This current-universe cache does not validate historical membership,
corporate-action factors, raw/adjusted parity, merger comparability, trade eligibility or delisting proceeds.
Corporate-action reconciliation and a survivor-safe historical return sample remain unmet acceptance items.

## Credit usage and access

Provider payments: **₹0**. DalalOS authenticated requests/credits: **0**. No subscription or package installed.
Recorded collection comprises 13 metadata queries and 18 artifact attempts, in addition to a metadata preflight
and archive access probes. It is not a complete HTTP-request ledger for all research/browser traffic.

Requests were serial and bounded. The artifact batch encountered 403 for TCS, Tata Steel and BSE-hosted
Yes Bank, 406 for DHFL and a membership-document timeout. The first batch tried three Tata Steel URLs;
subsequent collector behavior now stops remaining URLs on that host after 401/403/429, while allowing
independent issuer hosts. That stop behavior is tested, not retroactively asserted for the saved first batch.
NSE archive failures were recorded; no challenge bypass or authentication workaround was used.

## Limitations and next scope

| Acceptance item | Status |
|---|---|
| Raw originals, hashes, retrieval provenance and missing states | Demonstrated on the bounded sample |
| Unit/basis reconciliation and annual balance-sheet identities | Demonstrated on selected facts |
| Annual plus two quarters for every sampled accounting class | Partial; banking/NBFC/cyclical and inaccessible issuers incomplete |
| Complete original/revision numerical chain and certified file availability | Unmet |
| Adjacent membership anchors, removals and historical security mapping | Unmet |
| Corporate-action and terminal-outcome reconciliation | Unmet |
| Five-year company history, historical feature coverage and backtest readiness | Unmet |

Next work stays within Phase 2: recover one complete revision pair with its exact bytes and clocks, establish
one dated membership anchor plus adjacent change reconciliation, and validate one corporate-action/terminal
outcome case. Use accessible original sources or an explicitly authorized optional provider smoke test;
failed source access must remain unavailable. Report those results before proposing Phase 3 expansion.
No paid service is necessary to review the present pilot.

## Validation and reproduction

`python3 scripts/dvmg_pilot.py --help` documents the two collection modes. Recollection makes real requests;
it is not required to inspect saved reports and may return newer/changed source content. The collector does
not extract all PDF facts automatically; the curated sample is a separate, visibly reviewed evidence set.

135 Python tests, 41 JS/TS tests and production build passed. The 271 pandas warnings predate this change.
All 24 preserved raw JSON/PDF hashes and byte counts, 37 fact conversions/source hashes/page bounds and
three balance-sheet identities were checked. Browser verification confirmed KEI's issuer results page links
the revised first-quarter and second-quarter files used here. No production UI changed; the earlier blank
local-app preview issue remains unresolved.
