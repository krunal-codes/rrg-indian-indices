# Phase 3 removed-cohort issuer name history

December 11, 2026 (India). Applied the original-source identity workflow to LODHA,
one of the previously verified Nifty 100 removals. Index removal is distinct from
delisting. This bounded 2025 name-history check introduces no financial features,
scores or production-series changes.

## Separate name domains

Preserved two exact primary PDFs and visually reviewed their first pages:

- The [issuer disclosure](https://nsearchives.nseindia.com/corporate/LODHA_16062025180300_Lodha_Change_of_name_to_LDL_16062025.pdf)
  reports Registrar of Companies approval of the change from Macrotech Developers
  Limited to Lodha Developers Limited with effect from June 16, 2025. It is stored
  as an issuer assertion about registry approval, not an independently retrieved
  registry record or historical-publication certification.
- The [NSE circular](https://nsearchives.nseindia.com/content/circulars/CML68976.pdf)
  separately announces the exchange name change effective July 11, 2025. Its table
  retains the symbol LODHA. The source does not state that the symbol changed.

The two dates belong to different domains and are not automatically treated as
contradictory. Each claim retains its domain, authority and effective date.
Parsers bind the date to the effective-date wording rather than accepting a
document date as sufficient evidence. Neither PDF prints the equity ISIN, so
neither claim invents one; original daily rows establish sampled ISIN identity
separately.

## Original daily name observations

Four exact NSE CM UDiFF files were preserved and validated. All four target rows
have symbol LODHA, ISIN INE670K01029, instrument type STK and series EQ. Their
instrument names are retained exactly, including capitalization and abbreviation:

| Session | Name printed in original daily row |
|---|---|
| June 13, 2025 | MACROTECH DEVELOPERS LTD |
| June 16, 2025 | MACROTECH DEVELOPERS LTD |
| July 10, 2025 | MACROTECH DEVELOPERS LTD |
| July 11, 2025 | LODHA DEVELOPERS LIMITED |

The daily labels match the sampled boundary of the exchange name change. The
June 16 row demonstrates why the legal-name assertion must not immediately
rewrite an exchange display name. The parser now accepts an explicit target
symbol/ISIN and optional raw-name retention; its default VAML behaviour and
previous batches remain unchanged.

The name view returns the exact label only for a locally known, verified sampled
date. An unobserved July 9 remains unavailable, without inferring a name from
nearby observations or a current company table. Conflicting session evidence
returns no selected name; conflicting claims within one domain remain explicit.
No full name-validity interval or predecessor financial continuity is certified.

## Ambiguous vendor alias

One DalalOS `resolve_names` call checked both old and current company names.
The old-name answer is explicitly ambiguous: it offers an unlisted candidate
and a renamed candidate pointing to LODHA, with no dated source references.
The current-name answer points to the listed security. The ambiguity remains
preserved as an evidence issue with **no selected candidate**. Confidence labels
do not override that state or authorize an automatic name-only join.

The full response is retained with a capture hash. In the evidence store it is
a candidate supporting source. Primary document/session checks are independent
of choosing a vendor candidate. The name view always keeps name-only joins and
historical backtest permission false.

## Admission and verification

Imported six event observations (two claims and four daily names) and one
ambiguity issue. All earlier records remain unchanged. First admission was
`2026-12-11T07:31:35.595840Z` (13:01:35 India); a cutoff one microsecond earlier
sees none of the new names or claims. Original-vintage results remain empty.

Current store: 32 events, four evidence issues, 172 financial observations,
300 XML revision facts, two membership snapshots and two price observations.
There are 131 sources, 113 artifacts and 529 security references. Financial,
price and security counts are unchanged; the VAML 11-session plan still passes.
No quote amounts, new financials, alias rewrites or new security mappings were
admitted.

Logical digest:
`45bd91e6423619eb638ccef220ffe36b8f7e93a442a30580fbb162344c7211df`.
Pre-admission backup:
`data/dvmg/backups/evidence-before-rename-2026-12-11T073135530416Z.sqlite`.
Keep raw originals, frozen artifacts, snapshot and backups together.

```sh
python3 scripts/dvmg_renamed_issuer.py query --as-of now --session-date 2025-07-10
python3 scripts/audit_dvmg_rename.py
```

- [Primary documents and daily-file retrievals](phase-3/lodha-identity/retrieval-manifest.json)
- [Vendor capture manifest](phase-3/lodha-identity/capture-manifest.json)
- [Reviewed batch](phase-3/lodha-identity/batch.json)
- [First admission and backup](phase-3/lodha-identity/import-validation.json)
- [Current-store validation](phase-3/lodha-identity/store-validation.json)

Three synthetic-fixture tests cover generalized exact-identity parsing, original
name retention, separate effective-date domains, missing names, unobserved dates,
knowledge cutoffs and conflicting session names. **208 Python tests passed**
(271 existing pandas warnings), **41 JS/TS tests passed**, production build passed.
Final focused tests and original-source audit passed after tightening effective-date
parsing. Actual dry run/import, source hashes, old-row retention, cutoffs, rebuild
and repeat admission passed. Browser opened the original circular but exposed no
PDF text; content was checked through local rendering. No frontend code changed
or new localhost visual-pass claim was made.

One DalalOS call and six public downloads; no provider payment, subscription
change or new dependency. Total credits are not fully measured. Phase 3 historical
publication certification, complete universe history and uniform financial
windows remain incomplete. No Phase 4 work has started.

Next within Phase 3: consolidate the growing admission/audit workflow and expose
an overall coverage ledger so issuer/date/source gaps can guide acquisition.
Investigate original-file publication lineage separately; name continuity and
matching daily ISINs do not by themselves establish point-in-time financial data.
