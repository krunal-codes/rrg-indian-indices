# Phase 3 identity-event claims

December 11, 2026 (India). Added a bounded VAML identity-event evidence layer,
using existing issuer filing notes, two DalalOS history requests and two exact
NSE circular references. This remains Phase 3: claims are not certified identity
validity intervals, executable prices or historical signals.

## What the evidence establishes

The preserved issuer filing states a May 1 demerger effective date and June 15
listing date. These are two separate **issuer assertions**, linked to a filing
that prints VAML and ISIN INE1CDF01017. The FY2026 pre-demerger/no-operation
exception remains active; no parent financial history or pre-listing price is
spliced into this company.

The [NSE June 15 circular](https://nsearchives.nseindia.com/content/circulars/CML74703.pdf)
announces a BE-to-EQ series transfer effective June 30, 2026. Original PDF bytes
were preserved, hashed, rendered and visually checked. The notice supplies
symbol and company name but does not print an ISIN. Its claim therefore carries
no claimed ISIN and explicitly records the limited symbol/name association.
It establishes an announced series change, without proving execution or an
uninterrupted trading-validity interval.

The original listing-circular reference, NSE/CML/74659 dated June 11, is cited
by the later circular. Its exact public URL returned HTTP 404. The failed
retrieval is preserved as an **evidence issue**, not proof that listing did not
occur. No guessed URL grid, reference substitution or access bypass was used.

## Provider corroboration and series handling

The first DalalOS query used the supplied ISIN, EQ series and June 12–16 window.
It returned no rows while separately reporting June 15 as the listing/history
start. A second query used VAML, BE series and June 15–16; it returned two rows
with matching ISIN but marked the response stale. Since the identifier, series
and window changed together, these requests do not isolate the cause of the
first empty result. An empty EQ answer is not evidence of no trading.

Both full tool envelopes are retained as ignored local raw evidence, with hashes
in the capture manifest. Their source status in the DB is **candidate**, used as
supporting evidence only. The stale response's exchange-price redistribution
marker is preserved in raw storage; this report does not export its prices.
No quote from either response was imported as a price or executable fill.

## Store and query behaviour

Imported three typed `identity_event_claim` observations and one missing-source
issue into the existing append-only schema. No SQL migration or new security
mapping was required. Source hierarchy is explicit:

| Claim | Evidence level | ISIN supplied by source | Consequence |
|---|---|---|---|
| Demerger effective date | Issuer statement | Yes, filing header | Assertion only |
| Listing date | Issuer statement | Yes, filing header | Assertion only |
| BE-to-EQ transfer | Exchange announcement | No | Announced change only |

The read-only identity view retains original source keys and quality flags.
Different assertions of the same event remain a conflict, without automatic
latest-source preference. Every view returns `validity_interval: null`,
`trading_eligibility: unresolved` and `allow_historical_join: false`. Financial
or price joins cannot be justified by these claims alone.

First admission: `2026-12-11T05:05:02.481279Z` (10:35:02 India). A cutoff one
microsecond earlier sees zero identity claims. Original-vintage mode remains
empty; printed dates are never substituted for first local observation time.

Current store: 11 events, three evidence issues, 172 financial observations,
300 XML revision facts, two membership snapshots and two price observations.
All previous rows remain unchanged; financial, price and 529 security-reference
counts are unchanged. There are 106 sources and 88 artifacts. Logical digest:
`33ee61ec3421a52fab3307f873b6babcdfdcf34a5cd76c5ca349b2337cdb5d8f`.

The pre-admission backup is
`data/dvmg/backups/evidence-before-identity-2026-12-11T050502407996Z.sqlite`.
Retain raw evidence, frozen artifacts, snapshot and backups together.

## Reproduction and validation

```sh
python3 scripts/dvmg_identity_events.py query --as-of now
python3 scripts/audit_dvmg_identity.py
```

`prepare` created the fixed review batch once and refuses overwrite. `import`
validates the original evidence again, backs up the DB and admits the batch
transactionally. Replay is idempotent and preserves the first import report.

- [Reviewed batch and source distinctions](phase-3/identity-events/batch.json)
- [Capture manifest](phase-3/identity-events/capture-manifest.json)
- [Primary retrieval and failed original URL](phase-3/identity-events/primary-retrieval.json)
- [First admission record](phase-3/identity-events/import-validation.json)
- [Current-store audit](phase-3/identity-events/store-validation.json)

Four new synthetic tests cover knowledge cutoffs, idempotence, candidate-source
restrictions, conflicting assertions, rollback/tampering and notice parsing.
**198 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, production build passed. Actual dry run, import, retained-row checks,
fresh rebuild and repeat import passed. Browser opened the original circular but
exposed no PDF text; content was checked through local rendering, not a claimed
browser visual pass. The prior localhost preview issue remains separate; no
frontend code changed.

Two DalalOS calls and two exact public download attempts; one PDF recovered.
No provider payment, subscription change or new dependency. Total credits are
not fully measured. VAML still has zero admitted financial observations and no
new price observations.

Next within Phase 3: obtain the original admission notice or an independently
verifiable listing record, then check actual before/after series observations
against original exchange rows. Any later interval model needs explicit start,
end, series, identity and availability evidence, with gaps/conflicts retained.
No certified historical join or original-publication financial history is yet
available. Phase 4 remains unstarted.
