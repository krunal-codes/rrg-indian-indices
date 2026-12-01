# AGENTS.md — Instructions for AI Coding Agents

## Core Rules
- **Philosophy**: Think globally, invest locally. India is the primary investment universe; international markets serve as macro/liquidity/cycle intelligence.
- **No fabricated data**: Never synthesize or mock production analytics. Mark delayed, stale, short-window, or unavailable data explicitly.
- **Phased execution**: Work one phase at a time; run tests (`pytest`, TS tests, `npm run build`), verify in the browser, update `PROGRESS.md` / `KNOWN_ISSUES.md`, and wait for user approval before advancing.
- **Keep costs near \$0**: Use free/open-source providers (`yfinance`, `niftyindices.com`, AMFI, FRED, RBI DBIE, MOSPI).
- **Attribution**: Label our engine as **RRG-style** (`10/30 SMA` RS-Ratio and `9 SMA` RS-Momentum). Do not add third-party trademarks or branding.

## Key Paths
- Frontend: `src/App.tsx`, `src/components/RrgChart.tsx`, `src/components/RrgTable.tsx`, `src/components/RrgSidebar.tsx`, `src/types/rrg.ts`, `src/data/rrgData.ts`
- Python engine & scripts: `scripts/rrg_math.py`, `scripts/generate_rrg_data.py`, `scripts/generate_world_rrg_data.py`, `scripts/api_server.py`
- Config & caches: `rrg-indian-indices/config/markets.yaml`, `world-rrg/config/markets.yaml`, `rrg-indian-indices/data/processed/`, `world-rrg/data/processed/`
- Tests: `tests/test_rrg_math.py`, `tests/rrgHelpers.test.ts`
