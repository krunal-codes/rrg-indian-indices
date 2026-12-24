# AGENTS.md — Instructions for AI Coding Agents

## Core Rules
- **Philosophy**: Think globally, invest locally. India is the primary investment universe; international markets serve as macro/liquidity/cycle intelligence.
- **No fabricated data**: Never synthesize or mock production analytics. Mark delayed, stale, short-window, or unavailable data explicitly.
- **Fundamentals source — user instruction, December 13, 2026**: Use **Screener.in only** for company fundamentals and business-positive panels. Preserve Screener-reported ratios, precision, financial basis and periods; do not substitute independently reconstructed growth for its reported Growth ratios. No Yahoo, Trendlyne or AI-generated fundamental fallback. See [FUNDAMENTALS_DATA_POLICY.md](FUNDAMENTALS_DATA_POLICY.md). Existing market-price/technical data and separately labelled Trendlyne DVM scores remain distinct; do not silently rewrite historical DVMG evidence.
- **Phased execution**: Work one phase at a time; run tests (`pytest`, TS tests, `npm run build`), verify in the browser, update `PROGRESS.md` / `KNOWN_ISSUES.md`, and advance automatically after verification under the user's December 11, 2026 continuation instruction. Pause only for a concrete blocker, required user input or consequential action outside the authorized scope.
- **Keep costs near \$0**: Use free/open-source providers (`yfinance`, `niftyindices.com`, AMFI, FRED, RBI DBIE, MOSPI).
- **Attribution**: Label our engine as **RRG-style** (`10/30 SMA` RS-Ratio and `9 SMA` RS-Momentum). Do not add third-party trademarks or branding.

- **Screener pacing — user instruction, December 13, 2026**: Never scrape fast. Persist an internal limit of 10 requests per rolling minute with at least 6 seconds between requests, including fallbacks. Use one worker, honor provider Retry-After/cooldowns, and pause on 401/403/429 without bypass.

- **Date display — user instruction, 24-12-2026**: Use DD-MM-YYYY for full calendar dates in the UI, displayed evidence and user-facing exports. Keep machine-readable dates in their original ISO form for APIs, storage and comparisons. Use the shared `src/data/displayDate.ts` formatter.

## Key Paths
- Frontend: `src/App.tsx`, `src/components/RrgChart.tsx`, `src/components/RrgTable.tsx`, `src/components/RrgSidebar.tsx`, `src/types/rrg.ts`, `src/data/rrgData.ts`
- Python engine & scripts: `scripts/rrg_math.py`, `scripts/generate_rrg_data.py`, `scripts/generate_world_rrg_data.py`, `scripts/api_server.py`
- Config & caches: `rrg-indian-indices/config/markets.yaml`, `world-rrg/config/markets.yaml`, `rrg-indian-indices/data/processed/`, `world-rrg/data/processed/`
- Tests: `tests/test_rrg_math.py`, `tests/rrgHelpers.test.ts`

## DVMG Project Context
- December 12, 2026: the complete revised brief requires a current-data engine first. The user explicitly deferred backtesting and allowed Screener MCP, yfinance and other free sources. Historical Phase 3/4 readiness does not block the separately labelled current-data implementation. Preserve historical evidence unchanged.
- Before working on DVMG research or implementation, read [DVMG_PROJECT_PROMPT.md](DVMG_PROJECT_PROMPT.md), which preserves the complete user project brief.
- The brief supersedes earlier DVMG proposals: calculate four independent D, V, M and G scores; never create a combined score. Treat candidate weights and thresholds as research hypotheses.

## Autonomous DVMG continuation
- The user authorized moving directly from each completed step to the next on December 11, 2026. Do not wait for another “next” or ask again for routine research/implementation approval.
- Read [research/dvmg/CONTINUATION.md](research/dvmg/CONTINUATION.md) at the start of a resumed run. Update it before mutations and after each verified increment, recording the current task, last verified state, unfinished commands/artifacts, blockers and exact next action.
- If interrupted by a rate limit or execution stop, resume from that checkpoint on the next available run. Check the actual database/admission reports and running processes before retrying; never duplicate admissions or overwrite first knowledge clocks. A saved checkpoint does not schedule or guarantee an automatic new chat run.
- Preserve phase acceptance gates and evidence standards. Automatic continuation does not authorize payments, fabricated evidence, unsupported backtests or publication certification.

- **Consolidated-only fundamentals (December 13, 2026):** Dashboard company fundamentals and ChatGPT research handoffs must use verified Screener consolidated statements/ratios. No standalone fallback; if consolidated data is unavailable, mark it unavailable. Preserve historical raw evidence unchanged.

- **India RRG classification scope — user instruction, December 14, 2026:** Replace India RRG classification groups with current official NSE Sector → Industry → Basic Industry. Keep its source/config independent (`config/india_rrg.json`); classification replacements/refreshes must not change Top-Down or other modules unless requested.

- **India RRG stock universe — user instruction, December 14, 2026:** Include the remaining NSE main-board and SME equities and published REIT/InvIT members, rather than limiting classifications to the earlier saved/Nifty 500 universe. Verify membership at all three classification levels; retain unpriced and unclassified identities visibly. No default market-cap restriction for this import; keep the expanded source and prices confined to India RRG.
