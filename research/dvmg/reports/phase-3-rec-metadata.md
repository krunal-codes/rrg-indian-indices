# Phase 3 - RECLTD regime-only metadata

Completed December 11, 2026 (India). Seven separately timed claims review only `accounting_regime`. Recorded NBFC model, old annual balance labels and the three prior separate instant claims remain distinct. All 202 financial observations, old missing fields and clocks are unchanged.

[Report](phase-3/rec-metadata/current.html) / [JSON](phase-3/rec-metadata/current.json) / [Source review](phase-3/rec-metadata-review/review.json).

The original XBRL has 265 numeric and 61 text facts, with no explicit framework fact. DalalOS located the complete BSE April 28 outcome attachment. Full PDF pages 18/20/22/23 were rendered and inspected; consolidated note 2 states the Ind AS framework. Exact-year table values corroborate the original instance. The annotation freezes both original XBRL and supporting PDF evidence; no standard is inferred from the NBFC taxonomy.

The shared metadata importer/view now accepts a nonempty subset of reviewed fields. Unknown/null fields and conflicts with recorded metadata are refused. Reports label other fields “Not reviewed in this claim.” Readiness and inventory close a row only when every missing required field has support. Frozen inputs, exact original targets, cutoffs, conflicting claims and supersession safeguards remain required.

One original revenue row is unavailable because provider cross-check coverage was absent. Its regime can be supported while the financial value remains null/unavailable; this review does not fill or define it. Existing source values and names are not aliased.

Actual rebuilt dry run/import/audit/CLI replay and all 23 batch reconstruction/rebuild/replays pass. First report/clock preserved. Full Python suite 375 passed (271 existing warnings); earlier 41 JS/TS and build remain applicable with no frontend change. Browser verified seven regime-only rows and unchanged NBFC labels; temporary server stopped.

Stored gaps 44, separate supports 39, pending 5 (SUZLON). Definitions pending 104. First admission `2026-12-11T14:05:50.277874Z`; backup `data/dvmg/backups/evidence-before-rec-metadata-scope-2026-12-11T140550223421Z.sqlite`. Store: 202 financials, 107 events, five issues, 224 sources, 181 artifacts, 529 securities. Digest `175f3f0a2a5477e127b13ef664d67c97be0532bfee6de13ade7592302411e62e`.

Framework discovery for REC and Suzlon used four DalalOS document queries (two zero-credit results queries, two board-meeting queries at one credit each) and three public BSE PDF downloads. No payment. The offline checker makes no provider calls. Original-publication, historical comparability and Phase 4 remain uncertified. Continuing automatically to Suzlon.
