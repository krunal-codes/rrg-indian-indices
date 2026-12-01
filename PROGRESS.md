# PROGRESS.md

## Completed
- **Baseline**: India RRG (103 NSE indices + Gold BeES from `2019-01-01`), World RRG (19 global markets + GLD from `2020-01-01`), Weekly & Monthly timeframes, quadrant-sorted table, uniform grid chart, `/api/*refresh`.
- **Phase 1 Remediation**:
  - Initialized root Git repository and created baseline commit (`b255bf1`).
  - Extracted shared `scripts/rrg_math.py` (`classify_quadrant`, `compute_rrg_style_series`, `convert_to_usd`).
  - Added USD FX normalization (14 FX pairs) + **USD | Local** currency toggle and `auto_adjust=True` to World RRG.
  - Replaced synthetic `Stock` mock data with 10 real Nifty 50 `.NS` stocks (`auto_adjust=True` INR).
  - Fixed `RrgTable.tsx` & `RrgSidebar.tsx` date alignment via `resolveSeriesWindow()`.
  - Removed third-party branding/trademark attributions; added `PR`/`TR`/`ETF`/`<39p` provenance badges.
  - Added automated `pytest` (`tests/test_rrg_math.py`) and Node/TS (`tests/rrgHelpers.test.ts`) tests plus project docs.

## Next
- Await user approval to begin **Phase 2: Extend World RRG**.
