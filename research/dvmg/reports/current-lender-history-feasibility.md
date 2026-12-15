# Saved lender history feasibility — December 12, 2026

Current-0.7 remains active. Read-only comparison of saved free source responses; no new provider requests, financial inputs or historical clocks changed.

All59 lenders (26banks/33NBFCs) have at least four saved Screener annual year labels. Labels alone do not certify comparable 12-month flow periods, current-versus-restated treatment, merger perimeters, interest-income definitions or PAT attribution.

Across allthree overlapping annual observations,20lenders have Revenue-minus-Interest within₹1crore of the other provider's explicit NII,31have Net Profit within₹1crore of groupPAT, and onlyfive have both: CUB, IDFCFIRSTB, INDUSINDBK, RBLBANK and YESBANK. Allfive are banks. ZeroNBFCs pass the NII proxy comparison across allthree overlaps. This is a diagnostic tolerance for rounded secondary rows, not a certification threshold. Disagreement can reflect different definitions, revisions or extraction; this audit does not choose a preferred value or assert provider error.

The saved bank and NBFC statements use generic Revenue/Interest/Net Profit labels. Neither a fourth label nor numerical agreement establishes a homogeneous growth series. No older Screener endpoint is spliced into the three-endpoint exchange-XBRL annual series. Existing lenderG coverage and scores remain unchanged; conventional CAGR still requires four comparable endpoints and a positive/non-small base.

The next evidence target is four primary annual NII/PAT observations with explicit bank/group/owners definitions, actual flow start/end dates, scope continuity and merger/restatement review. Start with the five agreeing banks as candidates for reconciliation, not as approved evidence. RBL's2026capitaltransaction and IDFC'smergers require explicit comparability review. No loan/AUM proxy from total assets, no industrial fallback and no relaxed publication gate.

Reproduce using `python3 scripts/audit_dvmg_lender_history.py`. Exact per-issuer observations and source hashes are in `current-lender-history-feasibility.json` (118 source files: two per lender). Snapshot and historical database hashes are preserved. No backtest or recall certification.
