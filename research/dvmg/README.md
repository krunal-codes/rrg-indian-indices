# Current-data DVMG work — December 12, 2026

The current complete brief is [DVMG_PROJECT_PROMPT.md](../../DVMG_PROJECT_PROMPT.md). Backtesting is deferred by the user's latest instruction. The old historical-first brief is archived, not the active implementation order.

A real-data, configurable current Nifty500 release is integrated into the DVMG Research dashboard. See [current implementation and limitations](reports/current-data-implementation.md), [coverage](reports/current-data-coverage.json) and [continuation state](CONTINUATION.md). The active500-record release has495 confirmed eligible records,4 ineligible and1 pending. See [current Nifty500 report](reports/current-nifty500-implementation.md). It does not establish all-India completeness or validated recall.

Source responses and prices stay local in ignored `data/dvmg/current/`; configuration is `config/dvmg/current.json`. Build: `python3 scripts/build_dvmg_current.py --as-of YYYY-MM-DD`. No scoring filter recomputes percentiles, and no combined DVMG score exists.

---

# DVMG research workspace

The complete specification is [DVMG_PROJECT_PROMPT.md](../../DVMG_PROJECT_PROMPT.md).
Four independent scores only: Durability, Valuation, Momentum and Growth.
No combined score. Candidate metrics, weights, thresholds and target capture rates are hypotheses.

- [APARINDS quarterly source definitions and Bajaj Finance next review](reports/phase-3-apar-quarterly-definitions.md)
- [APARINDS annual source-definition admission](reports/phase-3-apar-annual-definitions.md)
- [Completed metadata worklist and Suzlon admission](reports/phase-3-suzlon-metadata.md)
- [Source-definition inventory and next review queue](reports/phase-3-definition-inventory.md)
- [RECLTD regime-only metadata admission](reports/phase-3-rec-metadata.md)
- [POLYCAB legacy PDF metadata admission](reports/phase-3-polycab-metadata.md)
- [Phase 0 platform audit](reports/phase-0-platform-audit.md)
- [Phase 1 data feasibility](reports/phase-1-data-feasibility.md)
- [Free-first pilot plan](reports/phase-2-pilot-plan.md)
- [Phase 2 pilot findings and acceptance gaps](reports/phase-2-pilot-findings.md)
- [Phase 2 evidence follow-up](reports/phase-2-evidence-followup.md)
- [Phase 2 financial coverage extension](reports/phase-2-financial-coverage-extension.md)
- [Authenticated DalalOS pilot](reports/phase-2-dalalos-pilot.md)
- [DHFL historical financial review](reports/phase-2-dhfl-financial-review.md)
- [KEI numerical revision review](reports/phase-2-kei-revision-review.md)
- [Adjacent historical membership reconciliation](reports/phase-2-membership-transition.md)
- [DHFL suspension and terminal-event review](reports/phase-2-dhfl-terminal-review.md)
- [Phase 2 acceptance review and proposed next increment](reports/phase-2-acceptance-review.md)
- [Phase 3 evidence-store foundation and commands](reports/phase-3-evidence-store.md)
- [Phase 3 store validation](reports/phase-3/store-validation.json)
- [Phase 3 conflict-aware queries and commands](reports/phase-3-query-views.md)
- [Phase 3 migration and query validation](reports/phase-3/query-validation.json)
- [Phase 3 Nifty 100 coverage feasibility](reports/phase-3-nifty100-feasibility.md)
- [Nifty 100 cohort coverage table](reports/phase-3/nifty100/coverage.csv)
- [Phase 3 additions/removals filing sample](reports/phase-3-filing-sample.md)
- [Phase 3 exchange-source verification](reports/phase-3-exchange-verification.md)
- [Phase 3 reviewed financial admission and current-store audit](reports/phase-3-reviewed-admission.md)
- [Phase 3 identity-event claims and current-store audit](reports/phase-3-identity-events.md)
- [Phase 3 recovered listing and exact-session evidence](reports/phase-3-series-sessions.md)
- [Phase 3 bounded session-window coverage and local resolver](reports/phase-3-session-window.md)
- [Phase 3 removed-cohort issuer name history](reports/phase-3-renamed-issuer.md)
- [Phase 3 consolidated coverage ledger and current-store check](reports/phase-3-coverage-ledger.md)
- [Current acquisition-gap list](reports/phase-3/coverage-ledger/acquisition-gaps.json)
- [Phase 3 KEI publication-lineage check](reports/phase-3-kei-publication-lineage.md)
- [Phase 3 TCS three-year financial window](reports/phase-3-tcs-financial-window.md)
- [Phase 3 reviewed TCS financial-history admission](reports/phase-3-tcs-admission.md)
- [Phase 3 cutoff-aware TCS reconciliation view](reports/phase-3-tcs-reconciliation.md)
- [Phase 3 TCS legacy source-definition review](reports/phase-3-tcs-definitions.md)
- [Phase 3 timed TCS definition-claim admission](reports/phase-3-tcs-definition-admission.md)
- [Phase 3 Polycab three-year source audit](reports/phase-3-polycab-financial-window.md)
- [Phase 3 Polycab history admission and scope claims](reports/phase-3-polycab-admission.md)
- [Phase 3 cross-issuer evidence readiness matrix](reports/phase-3-readiness-matrix.md)
- [Phase 3 BSE issuer exact-source scope review](reports/phase-3-bse-scope.md)
- [Phase 3 IDEA exact-source scope review](reports/phase-3-idea-scope.md)
- [Phase 3 INDHOTEL exact-source scope review](reports/phase-3-indhotel-scope.md)
- [Phase 3 remaining exact-source scope reviews](reports/phase-3-remaining-scope.md)
- [Phase 3 incomplete metadata source inventory](reports/phase-3-metadata-inventory.md)
- [Phase 3 APARINDS annual metadata admission](reports/phase-3-apar-annual-metadata.md)
- [Phase 3 APARINDS quarterly metadata admission](reports/phase-3-apar-quarterly-metadata.md)
- [Phase 3 HDFCBANK banking metadata admission](reports/phase-3-hdfc-metadata.md)
- [Phase 3 KEI metadata and source OCR reconstruction](reports/phase-3-kei-metadata.md)
- [Autonomous continuation checkpoint](CONTINUATION.md)
- [Pilot company coverage](reports/pilot/coverage.csv)
- [Evidence validation](reports/pilot/validation.json)
- [Public schema/archive probe evidence](reports/phase-1-public-probes.json)
- [Progress and phase gates](PROGRESS.md)
- [Reproducible local input inventory](reports/local-input-inventory.json)

Regenerate the inventory from the repository root:

```sh
python3 scripts/audit_dvmg_inputs.py > research/dvmg/reports/local-input-inventory.json
```

The inventory reports local file metadata and counts, not financial accuracy or point-in-time validation.
Research reports and small metadata belong here. Future licensed/raw financial data must have a separate,
ignored data directory with provider retention rights checked before collection.

The user explicitly authorized using free resources and open-source projects on December 10, 2026.
Prioritize original exchange evidence and reusable open-source tooling; assess software licences separately
from data access, retention and display rights. Paid services remain optional and require expenditure approval.
