# Phase 2 — bounded pilot acceptance review

Reviewed December 11, 2026 (India). The representative ten-company feasibility pilot has enough
evidence to assess its limits. It is **partially accepted**, not a backtest-ready historical dataset.

| Requirement | Evidence | Acceptance |
| --- | --- | --- |
| Representative company/accounting coverage | 109 selected PDF-derived financial facts across ten issuers; industrial, banking and NBFC bases distinguished | Selected coverage passes; uniform windows incomplete |
| Original-source provenance | Hashes, physical pages, explicit units/bases; public-mirror limitations retained | Partial; all exact publication vintages uncertified |
| Financial reconciliation | Twenty extension identities; negative equity, tax credit and parent/NCI distinctions retained | Selected arithmetic checks pass; no general financial reliability certificate |
| Real numerical revision | KEI complete observed flat-XML snapshots: 150 facts each, 148 unchanged/two funds-use changes, reverse reconstruction | Observed pair passes; first-publication lineage unverified |
| Historical membership transition | September 29/30 vendor sets: 501 members each, 27 inclusions/27 exclusions; official notice and HEG dummy evidence | Adjacent vendor transition passes; independent complete pre-event primary anchor missing |
| Corporate action and prices | Tata Steel split versus original bhavcopies; mislabelled local price basis detected | One event passes; broad corporate-action history incomplete |
| Failed-company outcome | DHFL contemporary proposed-zero-consideration and suspension; actual pre/post session bhavcopies; later completed-extinguishment finding | Partial; exact share cancellation/confirmed settlement incomplete |
| Provider feasibility | Working DalalOS MCP; 15/16 selected TCS/Bajaj comparisons match | Partial; PBT difference, history/vintage and pagination-credit gaps retained |
| Original-vintage historical signals | Zero PIT-ready curated financial facts | Fails historical scoring/backtest admission |
| Public deployment/data-use rights | Internal research performed without subscription payments | Unresolved for public derived-score product; no publication authorized |

Evidence reports linked from `research/dvmg/README.md` provide original paths, limitations and
reproduction commands. The sample tests data engineering failures; it is not a representative
performance study and cannot validate any feature weight, threshold or multibagger capture rate.

Latest repository validation: 152 Python tests passed (271 existing pandas warnings), 41 JS/TS
tests passed, production build passed. Evidence audits have source/page-specific checks; browser
viewer/export limitations are recorded in the individual reports. No production UI was changed.

## Concrete next phase proposed for approval

Phase 3 in the saved brief is a reproducible point-in-time database, beginning with a manageable
universe before broader historical expansion. Its first bounded increment should be a **local SQLite
evidence store and strict as-of admission**, using existing pilot evidence:

1. Store immutable artifacts, distinct security/instrument identifiers, statement observations,
   version relationships, membership observations/events and terminal/corporate-action evidence.
2. Separate document date, claimed exchange publication, observed/reviewed time and certified
   availability. Current observations may be queried only from their actual observation/review
   cutoff; uncertified historical availability must never silently become an August/June signal.
3. Import only source-verified pilot records with explicit quality flags; keep quarantined exports,
   unsupported periods, dummy membership and missing settlement states visible. Preserve the
   original raw files and reports; do not reinterpret current vendor aliases as historical tradability.
4. Provide reproducible offline import/audit commands and test no-look-ahead, instrument identity,
   revision linkage, nil versus zero, suspended-price handling and deterministic rebuilds.

This proposed increment does not calculate D/V/M/G, validate weights, bulk-download years of
data, splice successors, publish derived analytics or claim a complete historical universe. Larger
Nifty 100/500/750 acquisition must wait for demonstrated availability/identity coverage and a
measured provider budget. SQLite uses the Python standard library and no hosted service fees.

The user subsequently approved continuation into this bounded Phase 3 increment. Its implementation
and validation are documented in [the evidence-store report](phase-3-evidence-store.md). This does
not waive the failed historical-data admission criteria or authorize Phase 4 scoring/features.
