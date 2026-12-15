# Phase 2 — KEI numerical revision evidence

Reviewed December 11, 2026 (India). A concrete numerical revision is now reproducible from two
preserved official NSE XML instances. Original-publication timing of their exact bytes remains
uncertified; no historical point-in-time scores or Phase 3 expansion.

## Recovered evidence

Two bounded requests to the exact URLs in the already-preserved NSE metadata succeeded. The
40,759-byte original-labelled XML and 40,777-byte revision-labelled XML have different SHA-256
hashes and are retained as immutable local raw artifacts. `pilot-kei-revision/xml-retrieval.json`
records the URLs, byte counts, hashes, response types and current retrieval timestamps.

- Original metadata sequence 181927: [official XML](https://nsearchives.nseindia.in/corporate/xbrl/INTEGRATED_FILING_INDAS_1707263_03082026084835_WEB.xml), exchange broadcast/dissemination August 3, 2026 at 20:48:35 IST.
- Revision metadata sequence 181957: [official XML](https://nsearchives.nseindia.in/corporate/xbrl/INTEGRATED_FILING_INDAS_1707294_03082026102024_WEB.xml), dissemination August 3, 2026 at 22:20:25 IST; broadcast missing.

Both identify KEI, ISIN INE878B01027, BSE 517569, standalone reporting, and the April–June 2026
quarter. Exact raw source bytes are preserved; a label or filename alone is not a first-vintage certificate.

## What changed

The comparator parsed 150 flat facts in each instance, including context dimensions and units.
148 facts are unchanged under that comparison; two `FundsUtilised` facts and their reported
rounding precision changed. These belong to the QIP proceeds-use disclosure, not the P&L.

| Use-of-proceeds object | Original XML, INR | Revised XML, INR | Revised, INR crore |
| --- | ---: | ---: | ---: |
| Repayment / prepayment of borrowings | 0 | 2,759,890,000 | 275.989 |
| General corporate purposes | 0 | 2,396,440,000 | 239.644 |

The original XML contains explicit zero values, not absent or nil facts, although the issuer's
metadata remark describes figures inadvertently left blank. Do not rewrite these zeros as
observed blanks. The raw XML unit is INR; the corresponding HTML displays INR lakh. The
`decimals` attribute changes from −6 to −4 for both facts; this is rounding precision, not a
scaling factor to multiply into the amounts.

The [original display](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_181927_03082026204835_iXBRL_WEB.html)
and [revised display](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_181957_03082026222025_iXBRL_WEB.html)
were checked in the in-app browser. Their funds-use rows show the same difference. Headline
revenue and profit agree across both instances, consistent with the earlier headline-only review.
That earlier observation never established equality of every field. No fraud or misuse finding
is inferred from a correction to disclosed utilisation amounts.

## Reproducibility and limits

Run `python3 scripts/audit_dvmg_revision.py`. It checks both source hashes, metadata URL linkage,
issuer, reporting scope and selected period/entity identifiers, then compares concept + context
tree + unit tree + language. QName positions are resolved; arbitrary context/unit ID renames do
not create financial changes. Duplicate fact aspects, unresolved references, DTD/entities,
namespace rebinding and non-finite numbers are rejected. Nil, empty and explicit zero remain distinct.
Changed amount and rounding precision are both retained. This is a bounded flat-instance
comparator, not XBRL taxonomy/schema validation or a general filing parser.

Outputs `facts-181927.json`, `facts-181957.json` and `comparison.json` retain the parsed snapshots,
all detected changes and underlying contexts/units. Applying the detected changes backwards to
the complete revised parsed snapshot reproduces the observed original parsed facts. This is
fact-level reversibility, not reconstruction of XML serialization or historical publication bytes.

The exact bytes were retrieved on December 11, after the August filing dates. Existing exchange
metadata distinguishes versions, but no contemporary capture proves that these URLs served the
same bytes at first publication. Original-vintage certification therefore remains false. This closes
the narrower gap of having no preserved numerical revision pair; it does not close historical
availability, complete revision-history, membership or terminal-settlement acceptance gaps.

These 300 parsed XML fact observations remain a separate revision-evidence dataset. They are
not added to the 109 selected PDF-derived pilot financial facts and do not silently replace them.
Two exchange downloads; no vendor calls or provider payment; no production cache/UI change.

Validation: 146 Python tests passed (271 existing pandas warnings), 41 JS/TS tests passed,
production build passed and both source displays verified in the browser. After strengthening
the UTF-8/encoded-DTD guard, all four revision tests passed again. Source hash checks, exact
changed-field/state checks, parsed-fact reverse reconstruction, saved JSON parsing and tracked
diff whitespace checks passed. No historical scores generated.
