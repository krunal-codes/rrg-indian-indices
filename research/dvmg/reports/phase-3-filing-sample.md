# Phase 3 additions/removals filing sample

December 11, 2026 (India). Queried the five additions and five removals from the
adjacent Nifty 100 cohort, using exact returned ISINs. This is one FY2026 filing
coverage check per security and reporting basis, without scoring or broad collection.

## Coverage

| Cohort role | Security | Consolidated FY2026 | Separate standalone request |
|---|---|---|---|
| Addition | BSE | One period | Not requested |
| Addition | POWERINDIA | No returned period | One period |
| Addition | POLYCAB | One period | Not requested |
| Addition | VAML | No returned period | One period |
| Addition | IDEA | One period | Not requested |
| Removal | INDHOTEL | One period | Not requested |
| Removal | LODHA | One period | Not requested |
| Removal | RECLTD | One period | Not requested |
| Removal | SHREECEM | One period | Not requested |
| Removal | UNITDSPR | Tool connection failed | Not requested |

Nine securities return a period covering April 1, 2025 through March 31, 2026:
seven consolidated and two explicitly requested standalone. No automatic fallback
was allowed. Empty consolidated responses for POWERINDIA/VAML identify standalone
coverage; their generic `awaiting_first_filing` reason must not imply that no
filing exists on another basis. UNITDSPR remains unavailable for this attempt;
its connection failure is preserved, without classifying it as absent financials.

## Original-source checks

Preserved the exact [BSE issuer filing on NSE](https://nsearchives.nseindia.com/corporate/xbrl/INTEGRATED_FILING_INDAS_1664534_07052026062426_WEB.xml)
returned by DalalOS. Parsed context-aware XML confirms ISIN INE118H01025, symbol
BSE and consolidated basis. Seven fields match exactly in INR: revenue from
operations, group net profit, owners' net profit, assets, liabilities, owners'
equity and operating cash flow. Annual duration and closing instant contexts are
checked separately; neighbouring quarter values and other units cannot qualify.
Group profit and owners' profit remain distinct, as do owners' and total equity.
This validates these selected values, without certifying every field or first publication.

Preserved the exact [VAML standalone filing on BSE](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_544780_1662026154041_IFIndAs.html).
Its printed ISIN INE1CDF01017, symbol VAML, standalone basis and FY2026 dates
match the response. Browser inspection independently displayed those fields.
The filing's notes state the demerger became effective May 1, 2026 and listing
occurred June 15, 2026; another note states the company had no operations at the
time of these statements. These notes are retained verbatim in local evidence
with explicit pre-demerger/pre-listing and operating-continuity flags.

The FY2026 VAML period therefore must not be treated as a comparable full year
of the later operating business or spliced to its parent's history. Numeric
inline-XBRL transforms were not implemented or validated here. The audit reads
identity text only; no VAML numeric facts were admitted. Listing/de-merger dates
remain issuer assertions in this document, without an independently verified
exchange validity interval or historical publication certification.

DalalOS's `as_filed`, `filed_at`, source links and listing metadata are useful
evidence leads, not certification of historical original bytes. A source URL that
works today cannot establish what was served when the filing first appeared.
Zero facts were added to the evidence database and its logical digest remains
`a0f0418553ec178759d99593a9e6523ac9ab9495565dc157325452a63334d062`.

## Artifacts and validation

- [Validation and coverage by security/basis](phase-3/filing-sample/validation.json)
- [Provider response capture manifest](phase-3/filing-sample/capture-manifest.json)
- [Primary retrieval manifest](phase-3/filing-sample/primary-retrieval.json)

Complete tool envelopes, including the failed request, are retained alongside
these manifests. Hashes, exact identity, basis, annual window and pagination
termination are checked offline. Primary originals reside in ignored local
`data/dvmg/raw/`; preserve them with the manifests and backups. Manifest creation
is a conservative local capture clock, without backdating to a financial period.

```sh
python3 scripts/audit_dvmg_filing_sample.py
```

Twelve DalalOS calls: ten consolidated requests and two separate standalone
requests. Two exact primary downloads succeeded. No provider payment, subscription
change or new dependency. Total credits are not fully measured. No production
cache, database row, score or UI was changed.

Four new synthetic-fixture tests cover failed/stale envelopes, wrong identity,
basis fallback, wrong windows, incomplete pages, conflicting inline identity,
annual-versus-quarter context, currency and explicit numeric differences.
Validation: **179 Python tests passed** (271 existing pandas warnings), **41 JS/TS
tests passed**, and production build passed. Browser verification of the original
VAML identity/basis/notes succeeded. Prior localhost preview remains an unresolved
separate issue; this increment makes no new app visual-pass claim.

Next within Phase 3: recover UNITDSPR's failed request in a later bounded attempt;
validate primary originals for the other seven returned periods; obtain explicit
identity validity evidence and version/publication lineage. VAML requires separate
post-demerger scope review. Broad historical coverage and all original-publication
certification remain incomplete; no Phase 4 work has started.
