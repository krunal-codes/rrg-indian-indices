# PROGRESS.md

## Completed
- **Baseline**: India RRG (103 NSE indices + Gold BeES), World RRG, Weekly & Monthly timeframes, quadrant-sorted table, uniform grid chart, `/api/*refresh`.
- **Phase 1 — Engine Audit & Remediation**:
  - Initialized root Git repository and extracted shared `scripts/rrg_math.py`.
  - Added USD FX normalization + `USD | Local` toggle, `auto_adjust=True`, 10 real `.NS` stocks, `resolveSeriesWindow()` alignment, neutral RRG-style branding, automated tests, and initial documentation.
- **Phase 2 — Extend World RRG (`9155f69`)**:
  - Created `scripts/registry.py` (`WORLD_SPECS`, `FX_TICKERS`, `fetch_yfinance_incremental`) and rebuilt `src/data/worldIndicesBootstrap.json` with **51 global instruments** (equities, precious/industrial metals, energy, sovereign/corporate/EM/TIPS bonds, labeled FX pairs, BTC, global/US REITs) across 13 category watchlists + `localStorage` custom watchlists.
- **Phases 3–11 — Full India-Focused AI Investment Intelligence Terminal**:
  - **Phase 3 (Multi-Asset RRG)**: `scripts/generate_multi_asset_and_ratios.py` + `src/components/MultiAssetView.tsx` supporting **Global Multi-Asset (USD, 15 instruments)** and **Indian Multi-Asset (INR, 14 instruments)** including AMFI Direct Growth proxies (`143269`, `118987`), REITs/InvITs (`NIFTY_REITS_REALTY`), and documented monthly-rebalanced `60:40` synthetic benchmarks (`SYNTH_60_40`, `INDIA_SYNTH_60_40`), plus CSV & PNG export and Transition/Momentum direction arrows in `RrgTable.tsx`.
  - **Phase 4 (Cross-Asset Ratios)**: `14` USD & INR macro/cycle ratios with 10W/40W SMAs, percentile rankings, and interactive spotlight chart (`src/components/RatiosDashboard.tsx`).
  - **Phases 5 & 6 (Macro Intelligence & Capital Flows)**: `src/components/MacroFlowsDashboard.tsx` consuming live FRED CSV series, Yahoo Finance macro gauges, NSE daily FII/FPI & DII cash flows, ETF dollar/INR turnover activity, and explicit unavailable tables for gated feeds.
  - **Phases 7, 8 & 9 (Market Regime, Stress Monitor & Historical Crisis Replay)**: `src/components/RegimeStressReplay.tsx` with evidence/contradiction/limitation breakdown, 8 live systemic stress threshold monitors, and 10 point-in-time crisis replays (1997–2023) with gated forward outcomes preventing look-ahead bias.
  - **Phases 10 & 11 (Portfolio Intelligence & AI CIO Analyst)**: `src/components/PortfolioAiPanel.tsx` with `localStorage` ledger, CSV import/export, HHI/CAGR/Vol/MaxDD/Sharpe/Sortino, pairwise correlation matrix, rebalance drift, 9 deterministic stress scenarios, built-in zero-token Weekly CIO Brief, and optional provider-independent LLM synthesis via `/api/ai/analyze`.
