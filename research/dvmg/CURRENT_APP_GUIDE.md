# Current-data DVMG app

The app keeps four independent 0–100 scores and a separate financial-risk decision. It never averages D, V, M and G. Its purpose is to remove explicit financial weaknesses from the research shortlist while retaining several paths to potential upside. Scores and thresholds are research hypotheses; no backtesting or return prediction is included.

## Reading the dashboard

- **Upside candidates:** retained by the configured risk checks and matched at least one discovery route.
- **Retained for research:** no configured exclusion or review trigger was found in available evidence. This is not a declaration of safety.
- **Needs review:** a financial concern, ownership flag, unsupported accounting model or insufficient D/V/G evidence remains.
- **Excluded by rules:** failed the fixed eligibility criteria or triggered a severe financial-risk combination. The four scores are retained for explanation rather than replaced with zeros.

Click a company risk badge for the evidence and reasons. Click any factor for raw observations, formulas, family weights, percentiles, reference sizes, dates and source links. Filters do not recalculate the reference population. CSV export includes every filtered result, independent scores, coverage, route matches and risk reasons.

## Supported scoring inputs

### Durability: non-financial businesses

Profitability (30%): latest ROCE, three-year/five-year average ROCE, ROCE improvement and operating EBIT margin.

Cash quality (25%): three-year operating cash flow/reported net profit and explicit source FCF margin.

Balance sheet (20%): debt/equity, interest cover, leverage improvement and interest-cover improvement. Improvement cannot replace the current level; both share the family budget.

Working capital (15%): debtor days, inventory days and cash conversion cycle.

Consistency (10%): profitable-year and positive operating-cash-flow consistency.

### Valuation: non-financial businesses

Historical comparisons (30%): current PE versus three-year and five-year fiscal-year-end median PE. These are annual snapshots, not daily historical medians.

Industry comparison (25%): positive PE relative to eligible peers, with matching period and reporting scope.

Absolute valuation (25%): positive current PE, explicit FCF yield and operating cash-flow yield. Cash-flow yield is not assumed to equal distributable owner cash flow.

Growth-adjusted valuation (20%): historical-growth PEG with positive, non-low-base EPS growth. This is not forecast PEG.

Banks and lending NBFCs use a separate PB valuation profile: current PB, industry-relative PB and three-year/five-year year-end PB comparisons. It does not establish complete financial quality or profitability-adjusted fair value.

### Momentum: all eligible models with sufficient price history

Market strength (30%): six-month/twelve-month price-relative strength versus Nifty50 and three-month adjusted stock return.

Trend (25%): price relative to SMA200 and the slope of SMA200. Large price extensions are clipped for scoring while the observed extension remains visible.

Risk-adjusted return (15%): return divided by observed annualized volatility; this is not a risk-free-rate-adjusted Sharpe ratio.

Volume (15%): up/down volume and recent relative volume. Split-affected or unknown split metadata withholds the affected volume features.

Industry strength (10%) and proximity to the observed one-year adjusted high (5%) complete the profile. Drawdown is displayed as supporting risk context.

Price-only relative strength excludes cash dividends on both stock and index sides. Absolute return features use Yahoo adjusted closes. Windows use exact observed dates without forward-filling. Yahoo's calendar is not independently certified as every exchange session.

### Growth: non-financial businesses

Long-term growth (35%): three-year/five-year revenue and EPS CAGR. Five-year CAGR requires six contiguous annual endpoints.

Recent growth (25%): quarterly revenue and EPS year-on-year growth.

Acceleration (15%): changes in those quarterly year-on-year growth rates.

Consistency (10%): annual revenue and EPS growth consistency.

Operating improvement (10%): annual operating-margin expansion.

Industry growth (5%): annual revenue growth relative to eligible comparable peers.

Loss-to-profit transitions are separate observations; conventional CAGR is not assigned to nonpositive starting values. Small starting bases receive safeguards. Current provider histories may include restatements or corporate actions and are not independently certified homogeneous histories.

## Financial-risk rules

Fixed eligibility is market capitalization of at least INR500 crore and completed annual revenue or supported financial-business income of at least INR100 crore. Non-company securities fail eligibility. Unknown identity, income duration or stale data goes to review.

Industrial exclusions include:

- Nonpositive reported equity capital plus reserves.
- Debt/equity at least2 together with operating interest cover below1.
- Debt/equity at least1 together with nonpositive three-year operating cash despite positive cumulative reported profit.
- Debt/equity at least1 together with three consecutive annual losses.

Review flags include weak cash conversion, thin interest coverage, low absolute ROCE, negative latest profit/cash flow, material other income, valuation/growth mismatches, repeated zero-volume sessions, explicit promoter pledge flags and material flagged quarterly promoter holding declines.

Screener analysis flags do not establish the absence of other pledges or governance problems. Promoter changes can reflect transactions or share-count changes. Their underlying filing date is not inferred from an overview retrieval date. Low promoter ownership alone is not a rejection rule.

Weak momentum and historical drawdown are timing notes, not automatic fundamental exclusions. Position sizing, diversification and exits remain separate decisions.

## Opportunity routes

Quality growth, GARP, improving quality and turnaround-watch routes do not require strong momentum. A separate strong-growth/trend route can use M. Routes use OR logic: a company need not satisfy every pattern. A risk exclusion cannot be overridden by a high G score or route match.

## Sources and limitations

Only preserved Screener.in MCP responses and yfinance price/volume/action data feed this release. A frozen local company list supplies identity/classification metadata; it is not certified current index membership or a complete all-India universe. Earlier provider responses, issuer PDFs and regulatory overlays remain archived and do not enter this source-only release.

The permitted outputs do not establish complete accounting-appropriate bank/NBFC Durability and comparable NII Growth inputs. Those D/G scores remain unavailable. Other specialized financial models also remain explicitly unsupported where appropriate. They are retained for review rather than given industrial substitutes.

Publishing a standard score requires at least80% feature-weight coverage, mandatory inputs and a minimum reference population. Missing values are not zeros. Quantile strength is complemented by absolute financial-risk checks.

The supplied feature-attribution study was used to prioritize cash-flow yield and financial improvement measures. SHAP percentages, third-party predictions and trained models were not imported.

## Refresh and verification

`npm run dvmg:refresh` collects a new isolated source vintage, builds the four scores, audits source provenance and risk decisions, then activates only after passing. It uses the configured Screener MCP connection and yfinance. Collection is paced by the provider client, can take substantial time for the full universe, and stops on access/rate restrictions. It does not scrape directly, buy data or run a backtest.

The dashboard's **Reload saved snapshot** button reloads the last activated snapshot. It does not imply new market data was downloaded.

Release verification: `python3 scripts/audit_dvmg_allowed.py --directory <snapshot-directory>`. Tests cover source restrictions, reporting-scope mismatches, historical endpoint requirements, financial-risk independence and CSV formula injection. Production analytics never use synthetic test fixtures.
