# TESTING.md

## Automated Tests
1. **Python RRG Math, Multi-Asset, Ratios, Macro/Stress/Regime & Crisis Payloads**:
   ```bash
   uv run --with pytest --with pandas --with numpy pytest -q tests/test_rrg_math.py
   ```
2. **TypeScript Helpers & Structural Invariants**:
   ```bash
   node --experimental-strip-types --test tests/rrgHelpers.test.ts
   ```
3. **Production Type-Check & Singlefile Vite Build**:
   ```bash
   npm run build
   ```

## Browser Smoke Verification
With Vite (`http://localhost:5175/`) and `scripts/api_server.py` (`127.0.0.1:8787`) running:
- **India RRG**: Verify `Nifty 50` weekly chart, CSV export & PNG snapshot buttons, `Transition` & direction arrows in table.
- **World RRG**: Verify `MSCI ACWI` monthly chart, **USD | Local** currency toggle, and 13 category watchlists.
- **Multi-Asset**: Verify **Global Multi-Asset (USD)** (including `Global 60:40`) and **Indian Multi-Asset (INR)** modes.
- **Ratios**: Verify all 14 cross-asset ratio cards and interactive SVG SMA spotlight chart.
- **Macro & Flows**: Verify macro sparklines + explicit Unavailable table, NSE FII/DII cash table, and ETF turnover table.
- **Regime & Crisis**: Verify Market Regime evidence, 8 Stress Monitor gauges, and 10 Crisis Replays with gated `Reveal Subsequent Outcomes` toggle.
- **Portfolio & AI**: Verify holdings ledger, drift, correlations, 9 stress scenarios, Deterministic Weekly CIO Brief, and `0` console/network errors.
