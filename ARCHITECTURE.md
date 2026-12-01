# ARCHITECTURE.md

## Frontend (`src/`)
- `src/App.tsx`: Top-level 7-module navigation (`India RRG`, `World RRG`, `Multi-Asset`, `Ratios`, `Macro & Flows`, `Regime & Crisis`, `Portfolio & AI`), CSV export, PNG snapshot download, zone/timeframe/currency controls.
- `src/components/RrgChart.tsx`: Responsive SVG spline chart (`860×560` viewBox) with adaptive gridlines, drag-to-zoom, hover tooltips, white-halo labels.
- `src/components/RrgTable.tsx`: Quadrant-sorted metrics table with Transition (`prev -> current`), RS/Momentum direction arrows (`↗`/`↘`), provenance badges (`PR`/`TR`/`ETF`/`FUT`/`FX`/`<39p`).
- `src/components/RrgSidebar.tsx`: Searchable selector, World 13 category chips, `localStorage` custom watchlists.
- `src/components/MultiAssetView.tsx`: Global Multi-Asset (`USD`) & Indian Multi-Asset (`INR`) RRG workspace reusing `RrgChart` and `RrgTable`, including monthly-rebalanced `60:40` benchmarks and CSV/PNG exports.
- `src/components/RatiosDashboard.tsx`: 14 USD/INR cross-asset ratio cards + spotlight SVG chart with 10W/40W SMAs and historical percentiles.
- `src/components/MacroFlowsDashboard.tsx`: Macro sparkline cards (FRED/Yahoo), NSE FII/DII daily cash table, ETF turnover intensity, and explicit unavailable tables.
- `src/components/RegimeStressReplay.tsx`: Rule-based Market Regime summary, 8-factor Stress Monitor, and 10 point-in-time Crisis Replays (`<= cutoff date` isolation with gated forward returns).
- `src/components/PortfolioAiPanel.tsx`: `localStorage` holdings ledger + CSV import/export + CAGR/Vol/MaxDD/Sharpe/Sortino/HHI/correlation/drift/9 stress tests + zero-token Deterministic Weekly CIO Brief + optional `/api/ai/analyze`.
- `src/types/rrg.ts`, `src/types/terminal.ts`, `src/data/rrgData.ts`, `src/data/terminalData.ts`.

## Backend & Generators (`scripts/`)
- `scripts/rrg_math.py`: Shared `SMA(10)/SMA(30)*100` RS-Ratio, `Ratio/SMA(9)*100` RS-Momentum, `classify_quadrant`, `convert_to_usd`.
- `scripts/registry.py`: Central symbol registry (`WORLD_SPECS`, `FX_TICKERS`) and incremental `yfinance` fetcher.
- `scripts/generate_rrg_data.py`, `scripts/generate_world_rrg_data.py`, `scripts/generate_multi_asset_and_ratios.py`, `scripts/generate_terminal_intelligence.py`.
- `scripts/api_server.py`: Local `ThreadingHTTPServer` (`127.0.0.1:8787`, Vite `/api` proxy) exposing `/api/refresh`, `/api/world/refresh`, `/api/multi-asset/refresh`, `/api/terminal/refresh`, `/api/ai/analyze`.
