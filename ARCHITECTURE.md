# ARCHITECTURE.md

## Strict 4-Tab Architecture ("Ride the Whale")
- **`src/App.tsx`**: Top-level navigation with **4 tabs** (`India RRG`, `World RRG`, `Macro & Flows`, `Market Risk`).
- **RRG Core**: `src/components/RrgChart.tsx`, `src/components/RrgTable.tsx`, `src/components/RrgSidebar.tsx`, `src/types/rrg.ts`.
- **Macro & Market Risk Panels**: `src/components/MacroFlowsDashboard.tsx`, `src/components/RegimeStressReplay.tsx` (to be evolved in Phases 3–6 for Institutional Capital Tracker, Economic Cycle, 9 Cross-Asset Ratios, Valuation/Breadth, 5-level Regime Classifier & Historical Replay).
- **Backend (`scripts/`)**: `rrg_math.py`, `registry.py`, `generate_rrg_data.py`, `generate_world_rrg_data.py`, `generate_multi_asset_and_ratios.py`, `generate_terminal_intelligence.py`, `api_server.py`.
