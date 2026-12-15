# Phase 3 Nifty 100 feasibility cohort

Reviewed December 11, 2026 (India). This is a bounded historical coverage audit,
not a scoring universe or a backtest. Two DalalOS tool calls supplied complete
vendor-claimed September 29 and September 30 membership snapshots. Both contain
100 unique ISINs; their union retains 105 identities, including all five removals.

## Evidence and findings

The exact-ISIN differences match all five inclusions and five exclusions in the
[official August 10 rebalance notice](https://niftyindices.com/Press_Release/ind_prs10082026.pdf),
effective September 30 after September 29 close. Physical pages 3 and 4 of the
previously preserved, hash-verified PDF were rendered and visually reviewed again.

| Check | Result | Interpretation |
|---|---:|---|
| Members per date | 100 / 100 | Complete returned pages; no trimming or interpolation |
| Union of adjacent snapshots | 105 | Removed companies remain in the audit |
| Official transition | 5 additions / 5 removals | Exact symbol differences match the notice |
| Subset of saved Nifty 500 snapshots | 100 / 100 | Exact ISIN subset check on both dates |
| Current local ISIN/symbol agreement | 105 / 105 | Current mapping agreement only |
| Identities with existing financial candidates | 5 / 105 | Exact returned-symbol association only |
| Existing financial candidates | 54 | Selected facts, without uniform windows |
| Identities with adjusted-price candidates | 104 / 105 | Cache observations, without historical join certification |
| Certified historical identities | 0 | No security lineage promoted by this audit |
| Certified original-vintage financial facts | 0 | No historical scoring acceptance |

The additions are BSE, POWERINDIA, POLYCAB, VAML and IDEA; removals are INDHOTEL,
LODHA, RECLTD, SHREECEM and UNITDSPR. The notice verifies the changes, not either
complete starting set. A full independent primary membership anchor is still
needed. DalalOS reports history starting July 1, 2021; this audit tests only the
two requested dates and does not validate that entire history.

The financial candidates are TCS (16 facts), BAJFINANCE (16), TATASTEEL (12),
POLYCAB (8) and HDFCBANK (2). They are the existing locally observed evidence,
not filings proven available on either September membership date. Four cover
March 2026; HDFCBANK covers September 2026. Counts must not be interpreted as
complete statements, time series or inputs available for a September 29 signal.
The other 100 cohort identities lack curated pilot financial candidates.

VAML has no column in the inspected adjusted cache. Other symbol columns contain
finite positive observations, but their date bounds/counts do not prove complete
sessions, liquidity, trade execution or correct adjustments. No zero, nonfinite,
negative, missing or stale carried-forward value was admitted as a new price.
No historical ISIN-to-price join was certified. All existing production caches
and the evidence database remain unchanged.

## Reproduction and artifacts

```sh
python3 scripts/audit_dvmg_cohort.py
```

- [Detailed coverage and source hashes](phase-3/nifty100/coverage.json)
- [Compact 105-identity coverage table](phase-3/nifty100/coverage.csv)
- [Capture manifest and conservative local clock](phase-3/nifty100/capture-manifest.json)
- Complete provider tool envelopes are retained alongside the manifest.

The manifest timestamp is a conservative local capture clock recorded after
both responses, not a historical public-availability date. Provider responses,
the primary notice and inspected inputs are hash-checked or hashed. No inferred
membership between dates, synthetic weights, fuzzy identities or fact values
were created. Current source mapping and historical membership remain distinct.

Three new synthetic-fixture tests reject wrong-index/partial pages, ambiguous or
incomplete notice tables, and invalid price cells/dates. Validation: **175 Python
tests passed** (271 existing pandas warnings), **41 JS/TS tests passed**, production
build passed. Offline cohort audit passed and verified the database digest was
unchanged. The existing localhost preview remains blank in the in-app browser;
no visual pass is claimed and no frontend changes were made.

Two DalalOS calls, no provider payment or subscription change. Measured credit
consumption is not exposed, so the calls are not described as zero-credit.
No further provider calls or new dependencies were required.

## Next acquisition priorities within Phase 3

1. Preserve a bounded filing/identity sample for newly included BSE, POWERINDIA,
   POLYCAB, VAML and IDEA, using DalalOS document/financial metadata where useful
   and original exchange bytes for verification. Handle unavailable VAML prices
   explicitly rather than assigning another company's history.
2. Sample removed INDHOTEL, LODHA, RECLTD, SHREECEM and UNITDSPR alongside them.
   Do not restrict later history to current survivors. Keep the separate DHFL
   terminal-event stress evidence, since this adjacent large-cap cohort does not
   cover delisted failures.
3. Establish explicit ISIN/series validity intervals and original-file publication
   evidence before broad statement collection or any historical score. Bank and
   NBFC statements retain their separate accounting models.

This increment completes the feasibility audit only. Broader Phase 3 coverage
and certification remain incomplete; no Phase 4 features, custom scores or
backtests have been started.
