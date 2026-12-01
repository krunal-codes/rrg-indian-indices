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
- **4 Tabs Only**: `India RRG`, `World RRG`, `Macro & Flows`, `Market Risk`.
- **`Macro & Flows`**: Verify 6 core FII drivers, cumulative & daily NSE FII/DII flows, NSE Bulk Deals, collapsed Secondary Context accordion, and NSDL Sector FPI paste/CSV import + `India RRG` dynamic 2 ↔ 6 research filter unlock.
- **`Market Risk`**: Verify 5 risk pillars, 5-level Regime Classifier, Q8 `Gold BeES`/`Silver BeES` RRG summary, and 5 Historical Crises (`2008–2022`).
