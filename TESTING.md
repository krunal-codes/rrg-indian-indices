# TESTING.md

## Automated Tests
1. **Python Engine & Payloads**:
   ```bash
   uv run --with pytest --with pandas --with numpy pytest -q tests/test_rrg_math.py
   ```
2. **TypeScript Helpers & Invariants**:
   ```bash
   node --experimental-strip-types --test tests/rrgHelpers.test.ts
   ```
3. **Production Type-Check & Build**:
   ```bash
   npm run build
   ```

## Browser Smoke Checks (`http://localhost:5175/` + `127.0.0.1:8787`)
- **4 Tabs Only**: Confirm `India RRG`, `World RRG`, `Macro & Flows`, `Market Risk`.
- **India RRG**: `Gold BeES`, `Silver BeES` + Feb/Mar 2025 slider continuity + 6 non-signal Research Watchlists.
- **World RRG**: `Global Macro Proxies` watchlist + `USD | Local` toggle.
- **Macro & Flows**: Liquidity (`US Net Liq`, `ECB M2`, `DFII10`), Capital Tracker (`1W–1Y` bars, FII/DII, Bulk/Block/PIT/Shareholding), Cycle, and 9 Ratios.
- **Market Risk**: `Moderate risk-on`, 5 pillars (Stress, Breadth, P/E Valuations), 10 Q&A assessment, and 5 Historical Crises (`2008–2022`).
