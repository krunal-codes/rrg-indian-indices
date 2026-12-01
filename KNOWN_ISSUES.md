# KNOWN_ISSUES.md

1. **NSE Indices Price Return (`PR`) vs Total Return (`TR`)**: `niftyindices.com` historical table endpoint currently supplies Price Return closes for the 103 Nifty indices; Total Return (`TRI`) integration is pending evaluation in Phase 2/3.
2. **World RRG Mixed Underlying Return Bases**: `ACWI` and `^GDAXI` include dividends (`TR`), whereas `^GSPC`, `^NSEI`, and several country indices on Yahoo Finance are Price Return (`PR`). Both are clearly tagged with `PR`/`TR` badges in the table.
3. **Full Re-download on Refresh**: `refresh_official_prices` and `refresh_world_prices` currently re-download the full 2019/2020–present window rather than incremental deltas; planned for optimization in Phase 2's provider registry.
4. **Candidate Proxy Gaps Identified for Phase 2/3**:
   - `^TOPX` (TOPIX) returns 404 on Yahoo Finance (`1306.T` or `EWJ` required).
   - `000300.SS` (CSI 300) returns only 1 row on Yahoo Finance (`ASHR` or `000001.SS` required).
   - `LIQUIDBEES.NS` stays pinned at `₹ 1000.00` due to daily IDCW unit payouts; an AMFI liquid growth fund or NSE T-Bill index is needed in Phase 3.
   - Zinc, Nickel, and Iron Ore lack reliable free daily spot history on Yahoo Finance.
5. **Short-History Indices**: `NIFTY_AI_CATALYSTS` has `< 39` monthly observations and uses a proportional shorter smoothing window (`<39p` badge).
