# CUB primary annual history — current research review

Three official annual reports reproduce 18 reviewed monetary cells, yielding four reported annual endpoints FY2023–FY2026. The adjacent FY2024 and FY2025 overlap cells match exactly. Source PDFs, native text and full-page render hashes are recorded in `current-primary-cub-history.json`; secondary comparisons are diagnostics only. No source series was merged.

**Not certified as a homogeneous growth series.** The FY2025 annual report, PDF page177/printed169, note15, explicitly identifies a change in investment accounting from April1,2024 and says the corresponding FY2024 period is not comparable. Matching amounts across reports do not remove that break. No adjusted history is inferred.

Current-0.8 uses this finding only as a conservative exclusion for CUB growth windows crossing FY2024/FY2025. NII/PAT acceleration and NII consistency are withheld; latest FY2026/FY2025 YoY remains available. Long-term growth remains unavailable. All D/V/M results are unchanged. The current review date is not an original filing knowledge clock.

Remaining requirements: explicit twelve-month flow-start evidence, comparable restated investment-policy history if available, consistent NII/PAT definitions and entity perimeter, and the existing minimum-five valid reference population before publishing newly populated growth features. This staging audit does not certify a backtest, complete bank coverage or production historical admission.

Reproduce: `python3 scripts/audit_dvmg_primary_lender_history.py --claims data/dvmg/current/nifty500/annual-history-staging/CUB-claims.json`. Current release checks: `python3 scripts/audit_dvmg_current_comparability.py`.
