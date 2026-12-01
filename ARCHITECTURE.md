# ARCHITECTURE.md

## Strict 4-Tab Architecture ("Ride the Whale")
- **Navigation (`src/App.tsx`, `src/types/terminal.ts`)**: `India RRG` | `World RRG` | `Macro & Flows` | `Market Risk`.
- **RRG Core**: `src/components/RrgChart.tsx` (JdK-style `10/30 SMA` + `9 SMA` spline & arrowheads), `src/components/RrgTable.tsx`, `src/components/RrgSidebar.tsx` (India 6 non-signal research watchlists + World `Global Macro Proxies`), `src/types/rrg.ts` (`resolveSeriesWindow`, `pickReferenceEndDate`).
- **`src/components/MacroFlowsDashboard.tsx`**: 4 subsections (`A. Liquidity`, `B. Institutional Capital Tracker`, `C. Economic Cycle`, `D. 9 Cross-Asset Ratios`).
- **`src/components/MarketRiskView.tsx`**: 5 separate risk pillars, transparent 5-level Regime Classifier, 10-question plain-English assessment, and 5 Historical Crisis Replays (`2008–2022`) with gated outcomes.
- **Backend (`scripts/`)**: `rrg_math.py`, `registry.py`, `generate_rrg_data.py`, `generate_world_rrg_data.py`, `generate_multi_asset_and_ratios.py`, `generate_terminal_intelligence.py`, `api_server.py`.
