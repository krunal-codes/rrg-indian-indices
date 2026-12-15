# India & Global RRG — Relative Strength Terminal

> **Philosophy:** *Think globally, invest locally.* India is the primary investment universe; global markets, macro liquidity, and FPI/DII flows serve as cycle and regime intelligence.

A local market intelligence, Relative Rotation Graph (RRG-style), and equity screening terminal built with **React + TypeScript + Vite** and a **Python** quantitative & data-pipeline backend (`yfinance`, `niftyindices.com`, NSE/NSDL, AMFI, FRED).

---

**Continuing this work:** read [ANTIGRAVITY_HANDOFF.md](ANTIGRAVITY_HANDOFF.md) first. It records the current NSE 22 / 59 / 197 hierarchy, verified fixes, setup, source policies and remaining work. Older module inventory and historical statistics below may describe earlier snapshots.

## Core Modules (Top-Down Investor Workflow)

The navigation bar is organized around a top-down institutional decision workflow:

1. **Risk Regime** (`src/components/RiskRegimeModule.tsx`, `scripts/risk_regime_engine.py`)
   - 4-instrument Monthly & Weekly RRG (`Risk Appetite`, `Cyclicals`, `Defensives`, `Gold BeES` vs `Nifty 50 TRI`; Silver excluded).
   - `-8` to `+8` composite regime score, `Nifty 50 TRI 10M SMA` / `Nifty 500 >200-DMA` / `India VIX` confirmations, divergence alerts, interactive weight/threshold simulator, and `200`-month (`Apr 2010–Nov 2026`) backtest.
2. **Stress & Breadth** (`src/components/MarketRiskView.tsx`, `src/components/MarketBreadthChart.tsx`)
   - 5 Risk-Off Stress Triggers (`US CBOE VIX`, `US HY Credit Spread`, `India VIX`, `Nifty 50 Drawdown`, `USD/INR 3M`).
   - 10-Year `200-DMA` Stock Breadth across `Nifty 500`, `Nifty 50`, `Nifty Midcap 150`, and `Nifty Smallcap 250` (`%` and stock count, `<20%` deep oversold accumulation zone).
   - NSE Index Valuations (`PE`, `PB`, `Div Yield`).
3. **Macro & Flows** (`src/components/MacroFlowsDashboard.tsx`)
   - 3-Chart FPI Pulse (`NSE FII vs DII Cash`, `NSDL Daily Net FPI Equity MTD`, `Monthly Net FPI Equity`).
   - NSDL 24-Sector Diverging Flow Radar (`1F`, `1M`, `3M`, `6M`, `1Y`) paired with live India RRG Weekly Quadrant badges and a 23-fortnight sector histogram.
   - 4 Global FII Tide Cards (`US Net Liquidity`, `US 10Y Real Yield`, `DXY`, `USD/INR`).
4. **Nifty 500 Phase** (`src/components/Nifty500PhaseView.tsx`)
   - Daily Nifty 500 close vs `200-Day SMA` with zero-lookahead classification into **Sideways Market**, **Trending Market**, **Distribution Phase**, and **Downtrend** (`6M`–`10Y` chart + `50-DMA` toggle).
5. **🇮🇳 India RRG** (`src/App.tsx`, `src/components/RrgChart.tsx`, `src/components/RrgSidebar.tsx`, `src/components/SectorRotationIntel.tsx`, `src/components/SectorInspectorCard.tsx`)
   - `138` INR instruments (`103` NSE indices, `Gold BeES`, `Silver BeES`, `33` sector-leader `.NS` stocks) + `94` granular Nifty 500 sub-industries (`src/data/nifty500SubIndustries.json`).
   - Canonical **RRG-style** math (`10/30 SMA` RS-Ratio, `9 SMA` RS-Momentum), Top-Down Funnel (`1. Asset Class`, `2. Market Cap`, `3. Sub-Industries (All 94)`), Weekly Rotation Research Shortlist (clockwise heading angle `North = 0°`, speed, acceleration, `6W` tail distance, NE persistence, 5 rotation patterns), `SectorInspectorCard`, and `Stocks →` sub-industry drilldown.
6. **🌐 World RRG** (`src/App.tsx`, `scripts/generate_world_rrg_data.py`)
   - `51` global macro, commodity, bond, FX, and equity instruments with `USD | Local` currency normalization and `Global Macro Proxies` quick-load.
7. **Stage 2 Screener** (`src/components/Stage2View.tsx`, `scripts/generate_stage2_stocks.py`)
   - `1,362` NSE stocks (`Nifty 500` + expanded `>₹500 Cr` market-cap universe via `data/nse_expanded_constituents.csv`).
   - Weinstein Stage 1–4 classification, `200-DMA` Respect & Trend Smoothness (`R²` + anti-whipsaw cross count), **Path B (Fresh Base Breakout)**, **Stage 2 pullback hysteresis** (stocks holding above a rising `200-DMA` do not prematurely reset `Days S2`), Weekly RRG overlay, deferred search & progressive table rendering (`100` initial rows), and CSV export.
   - **Screener.in Fundamental → Stage 2 Live Checker**: Paste a multi-page Screener.in screen URL, upload a Screener.in CSV, or paste `.NS`/`.BO` symbols to run live Stage 2 + Weekly RRG checks via `/api/india/check-custom-stocks`.
8. **ATH Breakout** (`src/components/AthBreakoutView.tsx`, `scripts/generate_ath_breakouts.py`)
   - Monthly All-Time High Breakout screener across the `1,362`-stock universe using unadjusted `Close` (`auto_adjust=False`), `≥6M` consolidation base, `Volume Ratio vs 12M Avg`, `Near-ATH Coil` watchlist, and Monthly/Weekly RRG alignment.

---

## Global UX & Performance Features
- **Separate refresh controls**: `Refresh Market Data` runs the six market pipelines, followed by verified Top-Down calculations. `Refresh Fundamentals & Scores` uses the existing paced Screener consolidated-fundamentals and Trendlyne DVM collectors. Each has independent persistent progress and successful observation/update times. `Refresh Everything` is in the topbar menu and runs market data before paced sources. Failed attempts preserve prior dates and cached observations; source warnings and sign-in requirements remain explicit. Opening a stock card reads saved fundamentals without starting provider collection.
- **Incremental data refresh**: saved history is reused; only behind/new series request data, with a short correction overlap. Current data is skipped and unchanged caches are not rewritten. [Source behavior and verification](docs/INCREMENTAL_REFRESH.md).
- **Command Palette (`⌘K` / `Ctrl+K`)** (`src/components/CommandPalette.tsx`): Jump to any module, India instrument, or sub-industry.
- **Light & Dark Design System** (`src/index.css`): Semantic tokens, tabular numerals (`tabular-nums`), sticky table headers, `React.lazy` + `Suspense` module loading, and `prefers-reduced-motion` support.

---

## Repository Structure

```text
├── src/
│   ├── App.tsx                        # Main shell, grouped navigation, India/World RRG, separate refresh controls
│   ├── index.css                      # Unified Light/Dark design tokens, sticky tables, skeletons
│   ├── components/
│   │   ├── RrgChart.tsx               # Hero SVG RRG canvas, trails, zoom/fullscreen, playback
│   │   ├── RrgTable.tsx               # RRG readings & sortable analytics table
│   │   ├── RrgSidebar.tsx             # Top-down funnel, 94 sub-industries, instrument search
│   │   ├── SectorInspectorCard.tsx    # Contextual sector drilldown card
│   │   ├── SectorRotationIntel.tsx    # Weekly Rotation Research Shortlist & heatmap
│   │   ├── RiskRegimeModule.tsx       # 4-instrument Risk Regime RRG, gauge, simulator, backtest
│   │   ├── MarketRiskView.tsx         # Stress triggers, 10Y 200-DMA breadth, valuations
│   │   ├── MarketBreadthChart.tsx     # 10Y 4-index 200-DMA breadth SVG chart
│   │   ├── MacroFlowsDashboard.tsx    # FPI/DII charts, NSDL 24-sector radar, global tide cards
│   │   ├── Nifty500PhaseView.tsx      # Daily Nifty 500 vs 200-DMA 4-stage classifier
│   │   ├── Stage2View.tsx             # 1,362-stock Weinstein Stage 2 + Screener.in live checker
│   │   ├── AthBreakoutView.tsx        # Monthly ATH Breakout screener (≥6M base)
│   │   └── CommandPalette.tsx         # ⌘K quick navigation
│   ├── data/                          # Generated JSON snapshots & TS data helpers
│   └── types/                         # TypeScript interfaces
├── scripts/
│   ├── api_server.py                  # Local HTTP API (:8787) for refreshes, screeners & drilldowns
│   ├── rrg_math.py                    # Canonical 10/30 SMA RS-Ratio & 9 SMA RS-Momentum engine
│   ├── generate_rrg_data.py           # India RRG pipeline
│   ├── generate_world_rrg_data.py     # World RRG pipeline
│   ├── generate_terminal_intelligence.py # Macro, FPI/DII, Market Risk & Nifty 500 Phase pipeline
│   ├── risk_regime_engine.py          # 4-instrument Risk Regime engine & custom simulation
│   ├── generate_stage2_stocks.py      # 1,362-stock Stage 2 + Screener.in URL/symbol analyzer
│   ├── generate_ath_breakouts.py      # Monthly ATH Breakout pipeline
│   ├── nifty500_screener.py           # 501-stock, 20-industry & 94-sub-industry RRG screener
│   ├── sector_stocks_drilldown.py     # Index-to-stock drilldown builder
│   └── mcp_rrg_server.py              # Full-terminal MCP server (`India-RRG-Terminal`, 12+ tools)
├── data/                              # Constituents CSVs & FPI/FII historical CSV caches
├── tests/
│   ├── test_rrg_math.py               # Python math, screener & MCP handshake tests
│   └── rrgHelpers.test.ts             # TypeScript quadrant, alignment & regime simulation tests
├── AGENTS.md                          # Coding agent rules & key paths
├── ARCHITECTURE.md                    # System architecture notes
├── RRG_METHODOLOGY.md                 # RRG-style calculation methodology
├── DATA_SOURCES.md                    # Free/open-source provider catalog
├── MCP_GUIDE.md / MCP_SETUP.md        # MCP server tool reference & client setup
├── PROGRESS.md                        # Phase-by-phase build log
└── KNOWN_ISSUES.md                    # Known data lags, PR/TR notes, and constraints
```

---

## Local Setup & Running

### 1. Prerequisites
- **Node.js** (v20+ recommended) & `npm`
- **Python 3.11+** & `uv`

### 2. Install Frontend Dependencies
```bash
npm install
```

### 3. Start the Python API Server (`:8787`)
```bash
uv run --with yfinance --with requests --with curl-cffi --with beautifulsoup4 --with pandas --with numpy python3 scripts/api_server.py
```

### 4. Start the Vite Frontend (`:5175`)
```bash
npm run dev -- --port 5175
```
Open `http://localhost:5175/dashboard`. Vite proxies `/api/*` requests to `http://127.0.0.1:8787`.

### 5. Optional: Run the MCP Server
```bash
# stdio transport
npm run mcp:stdio

# streamable-http transport (http://127.0.0.1:8000)
npm run mcp:http
```

---

## API Endpoints (`scripts/api_server.py`)

- `GET /api/health` — Server health check
- `POST /api/refresh-jobs/start` — Start `{ "mode": "market" | "slow" | "everything" }`; returns immediately with HTTP 202, or 409 for a duplicate job.
- `GET /api/refresh-jobs/status` — Separate durable market/source progress and successful timestamps.
- `GET /api/refresh-jobs/result` — Latest current files for the completed market job.
- `POST /api/refresh-all` — Legacy synchronous compatibility route for the 6 market pipelines (`India RRG`, `World RRG`, `Risk Regime`, `Terminal Intelligence`, `Stage 2`, `ATH Breakout`)
- `POST /api/refresh` / `POST /api/world/refresh` / `POST /api/terminal/refresh` / `POST /api/risk-regime/refresh` — Per-module refreshes
- `POST /api/risk-regime/recalculate` — Custom weights & thresholds simulation
- `POST /api/india/check-custom-stocks` — Live Stage 2 + Weekly RRG check for `.NS`/`.BO` symbols or a Screener.in URL
- `GET /api/india/sub-industries-rrg` / `GET /api/india/sub-industry-stocks` / `GET /api/india/industry-stocks` — Granular sub-industry & stock RRG drilldowns

---

## Testing & Production Build

```bash
# Python test suite (24 tests)
uv run --with pytest --with mcp --with pandas --with numpy --with requests --with pyyaml pytest tests -q

# TypeScript unit tests (5 tests)
node --experimental-strip-types --test tests/rrgHelpers.test.ts

# Production typecheck + split code/data assets
npm run build
```

---

## Notes for Continuing with Codex
- Read **`AGENTS.md`** first for core constraints (no fabricated/mock data, preserve `10/30 SMA` + `9 SMA` RRG-style attribution, keep data providers free/₹0).
- Check **`KNOWN_ISSUES.md`** before changing data pipelines (e.g., NSE Price Return vs Total Return nuances, FRED `INDCPIALLMINMEI` lag, `viteSingleFile()` bundle behavior in `vite.config.ts`).
- Git tag `checkpoint-pre-redesign` marks the pre-redesign baseline (`a196e9c`).


## Current DVMG research

Open `?module=dvmg` for four independent D/V/M/G scores over a bounded500-record current-source universe (495 confirmed eligible). Current-0.10 provides nine configurable OR discovery routes with59 primary candidates, accounting-appropriate lender inputs and 21 reviewed regulatory disclosure cells across eleven banks (capital10/26, liquidity11/26). Missing-data and limited-reference warnings remain explicit; issuer-disclosed accounting breaks withhold affected growth windows. Secondary-source inputs and percentile reference remain provisional; no combined score or backtesting. See [implementation report](research/dvmg/reports/current-nifty500-implementation.md) and [continuation checkpoint](research/dvmg/CONTINUATION.md).


### Current DVMG app — source-only, downside-first

Open **DVMG Research** in the running platform (verified at http://127.0.0.1:5184/?module=dvmg). Current version 1.0.2 provides four independent D/V/M/G scores, explicit exclude/review/retain decisions, 69 retained upside candidates from 501 saved identities, detailed dated explanations and filtered CSV export. Only Screener.in MCP and yfinance supply its analytics; no backtesting. Unsupported financial models remain visibly unavailable. See [the app guide](research/dvmg/CURRENT_APP_GUIDE.md).

Run `npm run dvmg:refresh` for a paced on-demand collection in a new isolated vintage, verified build and activation. It uses the configured local Screener MCP connection and free yfinance, stops on provider access restrictions and preserves prior snapshots. The dashboard's reload button reloads the saved snapshot.


## Top-Down Opportunity Screener

Open **Top-Down Opportunities** in the existing dashboard, or `/?module=top-down`. Sector-first P1–P4 discovery uses completed monthly/weekly RRG-style coordinates against Nifty 50 TRI, then independent 30-week Pre/Early Stage 2 rules. Existing screeners remain separate. See [methodology, files, limitations and verification](docs/TOP_DOWN_SCREENER.md). Rebuild the offline bootstrap with `python3 scripts/top_down.py`; UI refresh reads local caches and Refresh Market Data acquires prices and verifies the derived Top-Down snapshot. Refresh Everything adds paced fundamentals and separately labelled DVM scores afterward.

## Compiled app and subscription readiness

Run `npm run build && npm run serve` to test the compiled app at `http://127.0.0.1:8802/` with its local API. `npm test` runs frontend checks. See [verified work, remaining commercial blockers and launch scope](docs/PRODUCTION_READINESS.md). The app is still a single-user local deployment; accounts, customer isolation, billing and commercial data permissions are not implemented.
