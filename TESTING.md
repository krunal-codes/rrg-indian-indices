# TESTING.md

## Automated Tests
1. **Python RRG Math & Data Integrity**:
   ```bash
   uv run --with pytest --with pandas --with numpy pytest -q tests/test_rrg_math.py
   ```
2. **TypeScript Helpers (`getQuadrant`, `resolveSeriesWindow`)**:
   ```bash
   node --experimental-strip-types --test tests/rrgHelpers.test.ts
   ```
3. **Production Type-Check & Vite Build**:
   ```bash
   npm run build
   ```

## Browser Smoke Verification
With Vite (`http://localhost:5175/`) and `scripts/api_server.py` (`127.0.0.1:8787`) running:
- Verify India RRG (`Nifty 50`, `Weekly candle`), `Stock` tab real `.NS` stocks, `ETF` tab (`Gold BeES` 2019+ history), and `Zone` / `Animate` / `Refresh data`.
- Verify World RRG (`MSCI ACWI`, `Monthly candle`), **USD | Local** currency toggle, `S&P 500 (US)` self-benchmark rendering, and `0` console/network errors.
