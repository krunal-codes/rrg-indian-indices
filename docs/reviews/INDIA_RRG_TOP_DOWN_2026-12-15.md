# India RRG and Top-Down Opportunities review

Reviewed December 15, 2026. Code, saved source data, live API, production build and browser were checked together. No bulk provider refresh or fundamental collection was started during this review.

## Corrected findings

| Severity | Finding | Correction |
| --- | --- | --- |
| High | NSE basket coordinates were calculated only against Nifty 50 TRI, but the selector allowed other benchmark labels without changing the coordinates. | Offer only benchmarks calculated for every selected item; explicit unsupported series produce no points. Stock drilldowns retain their three calculated benchmark choices. |
| High | Stock drilldowns could pair an older stock quote with the benchmark’s later period-end session. Short-history status could also be overwritten by stale status. | Align actual stock and benchmark sessions before calculating completed periods. Preserve short-window status and show actual observation date and coverage warning. |
| High | Loading constituent stocks removed NSE basket objects and replaced checks belonging to other asset tabs. Returning to Index could leave a blank chart. | Retain catalog objects and preserve checks for other asset types. Select All changes only the current view. Initial stock selection uses members with usable points. |
| Medium | All counts and legends included groups without usable points for the selected timeframe. | Count and show only available points; retain catalog entries with explicit “No monthly signal” labels. |
| Medium | Reversed/nonfinite numeric filters silently hid stocks; search included accidental surrounding spaces. | Validate enabled bounds, show a concise error, reject nonfinite required observations and trim search text. |
| Medium | Historical step-back used a stored “latest” sentinel rather than the displayed end, leaving the date unchanged after loading a classification. | Step from the clamped displayed index. Browser verified November → October → November. |
| Medium | Technical filters and India RRG grid overflowed the phone viewport. The sticky refresh toolbar covered much of the display. | Contain expanded filters, use a shrinkable grid, keep methodology help within the card and let the phone toolbar scroll away. Desktop behavior is preserved. |
| Low | Help repeated membership, priority, basket coverage and market-cap explanations. Offscreen candles could distort the evidence chart’s price scale. | Consolidate methodology text and calculate candle scale only from the displayed date window. |

## Data reconciliation

All 3,273 stocks have a classification mapping. 2,965 have observed prices; 308 have none. Mapping provenance remains explicit: NSE 3,259, BSE 11 and provider-reported Screener 3. The latter are not represented as exchange-verified assignments.

| Level | Catalog | With members | Weekly signals | Monthly signals | Priority groups |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sector | 22 | 22 | 21 | 18 | 0 |
| Industry | 59 | 58 | 54 | 43 | 1 |
| Basic industry | 197 | 188 | 147 | 94 | 3 |

Exact category codes and full memberships agree, along with all **377 confirmed monthly/weekly coordinate, quadrant and date checks**. The live service finished recalculating with no recalculation error and “India RRG matched.” Fingerprint: `07dbf58472fe4102fff6df0a2a63cf9bc0f99c2075226f4e5ff740b1462642f0`.

No sector currently passes the combined monthly/weekly priority gate. Industry IT - Services has P2 and qualifying SAGILITY (Pre-Stage 2). Basic industries have IT Enabled Services P2 (SAGILITY), Exchange and Data Platform P4 (no qualifying stock) and Public Sector Bank P4 (BANKBARODA, Early Stage 2). Counts use unique tickers; there is no duplicate flat stock table.

## Verification

- Full Python suite: **726 passed**. Existing pandas deprecation warnings remain nonfatal.
- Frontend suite: **77 passed**. The filesystem-watcher test requires host filesystem event access; the unrestricted complete run passed.
- Production TypeScript/Vite build and whitespace check passed.
- Browser: monthly default and tail 6; all three NSE modes; monthly counts 18 / 43 / 94 and weekly 21 / 54 / 147; supported benchmark choices and changing stock coordinates; stock/index return navigation; unavailable labels; history step controls; matching coverage; P1–P4 toggles; stage and text filters; optional cap validation/reset; expandable tables; BANKBARODA evidence drawer and chart; cleaned help; calculation-only refresh; mobile 390×844 and desktop 1440×900; no captured JavaScript errors. Temporary viewport overrides were reset.
- Mobile page content fits the viewport, including expanded technical filters and RRG methodology help. Wide analytical tables scroll inside their containers.

## Remaining availability limits

The catalog count is not a claim that every group has a calculable signal. One industry and nine basic industries have no admitted mapped constituents. Other groups have singleton membership, short history or coverage gaps; absent observations are not filled or invented. The four sectors without monthly signals are Media Entertainment & Publication, Services, Utilities and Diversified. Monthly warmup requires 39 completed, aligned periods; tail length 6 only controls the displayed trail.

Many latest-session stock quotes remain unavailable. Saved observed history and actual dates are retained. Full collection outcomes and incremental cache behavior are documented separately in `docs/INCREMENTAL_REFRESH.md`. This review does not establish historical point-in-time membership, backtest validity, guaranteed provider availability or certified total-return stock histories.
