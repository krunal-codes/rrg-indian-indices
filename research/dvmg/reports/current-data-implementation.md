# Current-data DVMG implementation — December 12, 2026 (India)

The December 12 complete brief replaces the historical-first plan. The user's follow-up explicitly defers backtesting and authorizes Screener MCP, yfinance and other free sources. Existing historical evidence remains untouched. This report describes a working **bounded Nifty 50 pilot**, not complete Indian-equity coverage or final production certification.

## Reused architecture

The React 19 / TypeScript / Vite application now has a DVMG Research module. The existing Python local API serves a saved snapshot at `/api/india/dvmg`. Opening, searching, sorting or filtering this module never makes a provider request or recalculates percentiles. Existing RRG-style, Stage-2, ATH, saved-stock and third-party DVM components remain independent. Source data stays in ignored local `data/dvmg/current/`; no provider dataset is embedded in the production build.

`config/dvmg/current.json` centralizes fixed ₹500 crore market capitalization and ₹100 crore completed annual revenue/income gates, feature formulas, weights/families, reference sizes, coverage, mandatory inputs, warnings, discovery patterns and version. `scripts/dvmg_current_engine.py` is the independent-score engine; `scripts/build_dvmg_current.py` normalizes preserved MCP responses. `scripts/refresh_dvmg_current_prices.py` retrieves free current-vintage adjusted closes and reported volumes through yfinance. No outcome/return-label/backtest code was added.

## Verified inputs and definitions

- Complete 50-company current Nifty 50 source snapshot: quote ratios and market capitalizations dated December 11, 2026. This is an explicitly named pilot reference population, not a dashboard index filter over an all-market score.
- Screener MCP returned five annual P&L periods, cash-flow and ratio tables and eight discrete quarters for all 50 names. TTM stays separate and is never substituted for annual eligibility. Nonstandard labels such as `Mar 2024 15m` and `(S)` are withheld from comparable annual calculations. They are not annualized or relabelled.
- Full-analysis Screener calls returned HTTP 405; smaller financial-statement and quarterly tools worked. DalalOS initially hit a rate limit; retained successful current financial responses are separately preserved. No challenge bypass or subscription purchase.
- Financial-business eligibility uses the explicitly labelled `income.total_revenue` annual total-income line, INR divided by 10,000,000. HDFC Bank's source total income is distinct from Screener's interest-income/revenue line. SBI Life has no consolidated annual response; explicit standalone income is labelled and used only for income eligibility. Its fundamental scores remain unavailable.
- yfinance supplied all 50 stock histories and Nifty 50 benchmark, ending December 10. This one-session delay relative to quote ratios is explicit. Adjusted prices are current vintage; no forward filling or price repair. Missing benchmark endpoints withhold the corresponding relative-return feature.
- Source borrowings retain source lease treatment. Screener's `Total Liabilities` presentation is not used as a debt alias. Net investing cash flow is never treated as capex/free cash flow. Source-labelled FCF is separately caveated; capex definition remains independently unverified.

## Scoring and confidence

Feature percentile is `100*(average_rank-1)/(n-1)`, reversed for lower-is-better. Ties use average ranks. Fewer than five valid observations withhold a feature. Eligibility precedes percentiles. Momentum shares all eligible companies; D/V/G use separate accounting models. Exact ISIN duplicates are deduplicated and conflicting inputs require review. Market capitalization affects eligibility only.

The initial nonfinancial D model has 11 features across six configured families; V uses four nonredundant perspectives (historical, industry, absolute and growth-adjusted); G uses nine features across six families; M uses eight features. Counts are deliberately flexible. Configured family weights follow the new brief. Scores normalize valid features within families and represented family weights, with 80% total feature-weight coverage and mandatory features. Configured family caps apply before missing-data normalization; missing entire families remain visible in coverage/explanations. No arbitrary financial quality caps are applied. All weights/thresholds are provisional research hypotheses.

Negative/zero PE, negative or unavailable conventional growth bases, small-base comparisons, inadequate peer counts and short reporting windows are unavailable rather than cheap/strong/zero. Conventional growth requires positive endpoints; three-year CAGR requires four contiguous annual endpoints. Annual normalized ROCE and margin stay distinct from growth. Cash conversion requires three contiguous cash/PAT observations and a positive denominator above INR 0.01 crore.

Industry medians exclude the company, require at least three eligible same-model/same-subindustry peers, and exclude invalid multiples. Historical valuation is explicitly an approximation from **three fiscal-year-end PE or PB observations**, not a daily three-year median. Missing specialized bank/NBFC asset-quality, liquidity and capital inputs do not receive industrial substitutes. Insurer/exchange/other-financial D/V/G stay unavailable until reliable specialized models/inputs exist. Score changes require comparable dated snapshots and are currently unavailable.

Every factor explanation shows formula, raw value, unit, direction, weight, family, percentile, contribution, exact valid/eligible reference counts, source, reporting date and missing-input reasons. Announcement dates remain unavailable unless explicitly supplied; retrieval is not publication. Confidence is separate from scores. Original source verification, complete governance coverage and corporate-action EPS certification remain incomplete.

## Actual pilot output

All **50** meet both eligibility gates on the stated source definitions. Standard-score coverage: **D 37, V 13, M 50, G 32**. Missing observations are not zeros; partial values are visibly labelled and do not qualify discovery routes.

The five active provisional OR routes are quality compounder, growth at reasonable price, early accumulation, earnings acceleration and valuation re-rating. **1 primary**, **4 borderline**, **38 insufficient-data**, **7 not shortlisted**, **0 not eligible**. Combined retained research queues contain **43 unique companies**, not just the primary name. This large retained universe reflects data gaps, not demonstrated recall. The dashboard exposes exact requirements and gaps for every nonmatch. Remaining business-transformation, turnaround, premium, Stage-2 and other signal routes require additional source-supported inputs; they are explicitly pending rather than invented.

## Manual source reconciliation and limitations

TCS annual Screener sales ₹267,021 crore and group PAT ₹49,454 crore agree with preserved DalalOS FY2026 values. Three-year CFO/PAT uses `(44,338 + 48,908 + 52,094)/(46,099 + 48,797 + 49,454) = 1.0069`, not a mean of annual ratios. Operating margin uses `(72,398 - 5,560)/267,021 = 0.2503`, excluding other income. HDFC Bank eligibility uses explicit as-filed annual total income ₹495,462.81 crore; bank CFO/ROCE/debt ratios are not used as industrial quality inputs. SBI Life standalone income ₹101,286.104 crore is explicit, not a consolidated fallback silently relabelled. Source disagreements in other lines are not globally merged or corrected.

These are bounded cross-checks, not every-cell verification. Large-cap-only coverage and sparse eligible industry peers make this pilot unsuitable as the requested broad multibagger discovery universe. Next work expands inputs across the current Nifty 500. Financial submodels, source/auditor/governance verification, specialized signals, more historical valuation observations, score-change history and a current all-NSE/BSE eligibility census remain incomplete. Historical recall/backtesting is deferred by user instruction.

## Verification

- Python: **456 passed**, 271 existing warnings, including 34 new current-engine cases.
- JS/TS: **41 passed**. Two initial sandbox integration failures needed local socket/watcher permissions; rerun with access passed.
- `npm run build`: passed.
- Browser: real API-backed module, 50-company coverage, TCS independent scores and full source/weight explanations, HDFC unavailable D, independent minimum filter and reset verified; no console errors.
- Historical evidence DB remains byte-identical: SHA256 `70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603`. Existing 202 financial facts and original knowledge clocks were not rewritten.
