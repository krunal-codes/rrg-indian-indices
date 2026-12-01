# ARCHITECTURE.md

## Focused 4-Tab Architecture ("Ride the Whale")
- **Navigation (`src/App.tsx`, `src/types/terminal.ts`)**: `India RRG` | `World RRG` | `Macro & Flows` | `Market Risk`.
- **RRG Core**: `src/components/RrgChart.tsx`, `src/components/RrgTable.tsx`, `src/components/RrgSidebar.tsx` (links `localStorage` NSDL sector FPI inflows cleanly to `India RRG` watchlists), `src/types/rrg.ts`.
- **`src/components/MacroFlowsDashboard.tsx`**: 1-page layout with 6 core FII drivers, NSE FII/DII cumulative & daily cash flows, NSDL Fortnightly Sector FPI importer (`parseNsdlSectorFpiText` in `src/data/terminalData.ts`), NSE Bulk Deals, and collapsed secondary macro context.
- **`src/components/MarketRiskView.tsx`**: 5 separate risk pillars, transparent 5-level Regime Classifier, 10-question plain-English CIO assessment, and 5 Historical Crisis Replays (`2008–2022`).
- **Backend (`scripts/`)**: `rrg_math.py`, `registry.py`, `generate_rrg_data.py`, `generate_world_rrg_data.py`, `generate_terminal_intelligence.py`, `api_server.py`.
