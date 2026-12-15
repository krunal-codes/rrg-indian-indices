# PROJECT: Proprietary DVMG Scoring Engine and High-Recall Multibagger Discovery System for Indian Equities

## 1. Role and project context

Act as a senior quantitative investment researcher, Indian equity market specialist, fundamental analyst, financial data engineer, statistical researcher and software architect.

We already have an Indian equity research platform containing:

- Relative Rotation Graphs (RRG).
- Market regime analysis.
- Sector rotation analysis.
- Individual stock relative strength analysis.
- Stage-2 stock screener.
- All-time-high breakout screener.
- 200-day simple moving average-based exit framework.

We want to integrate our own proprietary, transparent, percentile-based DVMG scoring engine into this existing platform.

Inspect the existing repository, architecture, data sources and implemented features before making changes.

Do not unnecessarily rebuild existing functionality.

---

# 2. Primary investment research philosophy

Our objective is not to identify a small number of stocks with the highest probability of becoming multibaggers at the expense of missing other potential multibaggers.

Our objective is:

**Maximum future multibagger capture with a manageable research universe.**

We are comfortable with false positives.

We are not comfortable with unnecessary false negatives.

Definitions:

- True positive: A shortlisted stock that subsequently becomes a multibagger.
- False positive: A shortlisted stock that does not subsequently become a multibagger.
- False negative: A rejected stock that subsequently becomes a multibagger.
- True negative: A rejected stock that does not subsequently become a multibagger.

False negatives are substantially more costly to our research process than false positives.

A false positive can be eliminated through further fundamental research.

A false negative may cause us to completely miss an exceptional investment opportunity.

Therefore, prioritize recall over precision.

### Illustrative example

Assume Nifty 500 contains 50 future multibaggers.

Model A:

- Shortlists 50 companies.
- Captures 25 future multibaggers.
- Misses 25 future multibaggers.
- Eliminates 90% of the universe.
- Recall: 50%.

Model B:

- Shortlists 100 companies.
- Captures 48 future multibaggers.
- Misses only 2 future multibaggers.
- Eliminates 80% of the universe.
- Recall: 96%.

Model B is preferable for our research objective.

These are hypothetical examples, not actual backtesting results.

---

# 3. Primary and secondary objectives

## Primary objective

Capture the maximum possible number of future multibaggers within the eligible universe.

Research targets:

- Multibagger recall above 90%, where achievable.
- Aspirational recall of 95% or higher.
- Minimize missed exceptional compounders.
- Identify potential multibaggers before their major price appreciation.

These are aspirational research targets, not guaranteed outcomes.

## Secondary objective

Eliminate approximately 80–85% of unsuitable stocks.

For example:

| Initial eligible universe | Target research universe |
|---|---:|
| 500 companies | 75–100 |
| 750 companies | 113–150 |
| 1,000 companies | 150–200 |
| 2,000 companies | 300–400 |

However, do not force these shortlist sizes.

If retaining 120 companies instead of 100 significantly improves multibagger recall, retain 120 companies.

If retaining 150 companies materially reduces false negatives, report that trade-off.

The priority order is:

1. Maximize multibagger recall.
2. Avoid permanent capital destruction.
3. Maintain a manageable research universe.
4. Improve shortlist precision.

Do not optimize precision at the expense of materially reducing recall.

---

# 4. Problems with existing scoring systems

Existing factor-based scoring systems such as Trendlyne DVM and Sharpely QVMG provide useful starting points.

However, we want to investigate and avoid the following potential weaknesses:

- Small businesses receiving exaggerated scores because of low-base effects.
- Weak businesses receiving high scores because other businesses perform even worse.
- Excessive dependence on relative percentiles.
- Poor cash flow quality being overlooked.
- Temporarily inflated earnings.
- Negative valuation ratios being incorrectly interpreted as cheap.
- Excessive duplication of correlated financial metrics.
- Insufficient industry-relative valuation analysis.
- Insufficient historical valuation analysis.
- Failure to identify earnings acceleration.
- Excessive dependence on historical CAGR.
- Failure to identify business transformations.
- Excessive dependence on current momentum.
- Sector-based exclusion of exceptional individual companies.
- Arbitrary feature weights.
- Lack of transparency.
- Missing-data distortions.
- Survivorship bias.
- Look-ahead bias.
- Historical overfitting.

These are research concerns, not established findings about any provider's proprietary methodology.

Do not blindly replicate existing scoring systems.

Build our own independently explainable and eventually historically validated methodology.

---

# 5. Mandatory eligibility criteria

A company must satisfy BOTH conditions:

- Market capitalization ≥ ₹500 crore.
- Latest completed annual revenue ≥ ₹100 crore.

For financial businesses, use the appropriate annual total income or equivalent operating revenue definition.

Additional requirements:

- Listed on NSE or BSE.
- Deduplicate companies listed on both exchanges.
- Exclude ETFs, mutual funds and other non-company securities.
- Identify suspended and illiquid securities.
- Use consolidated financial statements wherever appropriate and available.
- Maintain consistent financial reporting definitions.

Apply eligibility criteria before calculating percentiles.

Companies failing eligibility criteria must be marked as Not Eligible rather than assigned zero scores.

Maintain a separate eligibility report showing the number of companies excluded and the reasons.

The ₹500 crore and ₹100 crore thresholds are fixed for the initial implementation.

Future research may evaluate alternative thresholds, but do not change them without approval.

Our recall objective applies to the eligible universe. Separately report future multibaggers missed because they were below the eligibility thresholds.

---

# 6. Four completely independent scores

Calculate:

- D: Durability — 0 to 100.
- V: Valuation — 0 to 100.
- M: Momentum — 0 to 100.
- G: Growth — 0 to 100.

Never create a combined DVMG score.

Never calculate an overall average of D, V, M and G.

Each score must independently communicate a different characteristic.

For example:

| Company type | D | V | M | G |
|---|---:|---:|---:|---:|
| Quality compounder | 95 | 65 | 80 | 90 |
| Expensive quality business | 95 | 25 | 85 | 90 |
| Early accumulation opportunity | 85 | 80 | 35 | 90 |
| Mature quality business | 95 | 80 | 60 | 30 |
| Emerging growth business | 65 | 70 | 55 | 95 |
| Speculative company | 25 | 70 | 95 | 95 |
| Potential value trap | 30 | 95 | 20 | 25 |
| Financial turnaround | 45 | 65 | 70 | 90 |

These are hypothetical scores.

Do not allow strong Growth or Momentum to artificially increase Durability.

Do not allow excellent Durability to artificially increase Valuation.

A company with poor Momentum must remain eligible for fundamental research.

---

# 7. Separate scoring universes

## Universe A: Non-financial businesses

Include manufacturing, IT, software, FMCG, pharmaceuticals, chemicals, automobiles, capital goods, metals, infrastructure, consumer businesses and other non-financial companies.

Use a common fundamental scoring framework across comparable non-financial businesses.

## Universe B: Financial businesses

Include:

- Banks.
- Lending NBFCs.
- Housing finance companies.
- Life insurance companies.
- General insurance companies.
- Asset management companies.
- Stock exchanges.
- Brokers.
- Other financial services companies.

Create accounting-appropriate submodels where necessary.

Banks, lending NBFCs, insurers and AMCs must not be forced into an identical fundamental scoring model.

Do not compare industrial debt-to-equity, ROCE or operating cash flow directly with lending institutions.

Momentum should use a common price-based scoring universe across all eligible companies.

Scores from different fundamental models represent relative strength within their applicable reference universes. Do not assume that identical scores across structurally different models imply identical absolute financial risk.

---

# 8. Market-cap neutrality

Do not create separate scoring models merely because companies are classified as:

- Large cap.
- Mid cap.
- Small cap.
- Microcap.

For comparable businesses, use:

- Identical feature definitions.
- Identical scoring methodology.
- Identical feature weights.
- Identical applicable percentile reference universe.

Market capitalization is an eligibility condition and dashboard filter.

It must not automatically increase or decrease a company's score.

Do not recalculate percentiles when a user changes market-cap or index filters.

---

# 9. Industry and sector neutrality

Do not automatically reward companies belonging to leading sectors.

Do not automatically penalize companies belonging to lagging sectors.

An exceptional individual business may outperform despite its sector underperforming.

Industry-relative financial comparisons are useful and should be included where economically appropriate.

Examples:

- Company PE versus industry median PE.
- Company EV/EBITDA versus industry median EV/EBITDA.
- Company growth versus industry median growth.
- Company profitability versus industry profitability.
- Individual stock performance versus industry performance.

However, industry comparison must not become an industry exclusion rule.

Keep the following independent:

- Sector RRG.
- Stock RRG.
- Market regime.
- Sector allocation.
- Stage-2 confirmation.
- ATH breakout status.

A company can receive excellent DVMG scores even when its sector is lagging.

---

# 10. Feature-level percentile scoring methodology

Every individual financial or technical feature must first be normalized into a percentile score from 0 to 100.

For higher-is-better features:

Feature Score = 100 × (Average Rank − 1) / (Number of Valid Observations − 1).

Rank observations in ascending order.

For lower-is-better features:

Feature Score = 100 × [1 − (Average Rank − 1) / (Number of Valid Observations − 1)].

Use average ranks for tied observations.

Define explicit treatment for insufficient observations.

Examples:

- Higher ROCE is generally better.
- Higher ROE is generally better.
- Higher interest coverage is generally better.
- Lower valid debt-to-equity is generally better.
- Lower valid PEG is generally better.
- Higher sustainable EPS growth is generally better.
- Higher individual relative strength is generally better.

Not every metric has a monotonic relationship with investment attractiveness.

Some metrics may have:

- Optimal ranges.
- Diminishing returns.
- Nonlinear relationships.
- Invalid values.
- Industry-dependent interpretations.

Handle these explicitly.

Calculate percentiles using the complete applicable eligible reference universe.

Do not recalculate percentiles based on the user's selected dashboard filters.

---

# 11. Percentile score versus absolute financial quality

A major weakness of pure percentile scoring is that a relatively good company can still be absolutely weak.

For example:

A company with ROCE of 8% could receive a very high percentile if most other companies have ROCE below 8%.

That does not necessarily make it a financially exceptional business.

Therefore, maintain:

1. Raw percentile-based score.
2. Absolute financial quality indicators.
3. Data confidence.
4. Configurable score safeguards.

The initial production methodology must remain percentile-based.

Initially display absolute financial weaknesses as warnings rather than automatically excluding companies.

Research whether absolute score caps improve wealth destruction avoidance without materially reducing multibagger recall.

Do not introduce arbitrary hard financial gates without historical evidence.

---

# 12. Durability score — non-financial businesses

## Objective

Measure:

- Financial strength.
- Business profitability.
- Capital efficiency.
- Cash flow quality.
- Balance sheet resilience.
- Financial consistency.
- Capital allocation discipline.

Do not directly include revenue growth, profit growth or EPS growth in Durability.

A mature company growing at 5% can still have excellent Durability.

## Initial feature-family weights

| Feature family | Weight |
|---|---:|
| Profitability and capital efficiency | 30% |
| Cash flow and earnings quality | 25% |
| Balance sheet strength | 20% |
| Working capital efficiency | 10% |
| Financial consistency | 10% |
| Capital allocation discipline | 5% |
| Total | 100% |

These are configurable research starting points.

## Candidate metric library

### Profitability and capital efficiency

- Latest annual ROCE.
- Three-year average ROCE.
- Five-year average ROCE.
- ROE.
- Three-year average ROE.
- Five-year average ROE.
- ROIC.
- ROA.
- Gross profit divided by average total assets.
- Operating profit margin.
- Net profit margin.
- Asset turnover.
- Return on incremental invested capital.

### Cash flow and earnings quality

- Latest annual CFO/PAT.
- Three-year cumulative CFO/PAT.
- Five-year cumulative CFO/PAT.
- Five-year cumulative operating cash flow.
- Operating cash flow divided by assets.
- Operating cash flow margin.
- Free cash flow generation.
- Free cash flow consistency.
- Free cash flow conversion.
- Accrual ratio.
- Cash earnings versus accounting earnings.
- Cash flow volatility.

Three-year cumulative CFO/PAT:

Sum of operating cash flow over three years divided by sum of net profit over three years.

Do not interpret negative or near-zero denominators as excellent cash conversion.

### Balance sheet strength

- Debt-to-equity.
- Net debt-to-equity.
- Net debt/EBITDA.
- Interest coverage ratio.
- Debt/CFO.
- Debt maturity profile where available.
- Cash reserves.
- Current ratio where appropriate.
- Quick ratio where appropriate.
- Financial leverage.
- Contingent liabilities.

Do not automatically penalize productive debt when capital returns comfortably exceed financing costs.

### Working capital efficiency

- Cash conversion cycle.
- Receivable days.
- Inventory days.
- Payable days.
- Three-year working capital trends.
- Receivables growth relative to sales growth.
- Inventory growth relative to sales growth.
- Working capital divided by revenue.

Negative working capital is not automatically bad or good. Interpret the underlying business model.

### Financial consistency

- Frequency of profitable years.
- Frequency of positive operating cash flow.
- ROCE stability.
- ROE stability.
- Operating margin stability.
- Net profit margin stability.
- Frequency of financial losses.
- Financial distress history.

### Capital allocation discipline

- Equity dilution.
- Growth in shares outstanding.
- Debt growth relative to operating profit.
- Capital expenditure efficiency.
- Historical reinvestment efficiency.
- Return on incremental capital.
- Acquisition discipline where measurable.

## Initial absolute quality reference points

| Metric | Preferred | Warning |
|---|---:|---:|
| ROCE | Above 20% | Below 10% |
| Three-year average ROCE | Above 18% | Below 10% |
| ROE | Above 18% | Below 10% |
| Interest coverage | Above 5x | Below 1.5x |
| Three-year CFO/PAT | Above 80% | Below 50% |
| Net debt/EBITDA | Below 2x | Above 4x |
| Five-year cumulative CFO | Positive | Negative |

These are research references, not mandatory exclusion criteria.

Do not include every candidate metric in the final production model.

Select representative, non-redundant metrics within each feature family.

---

# 13. Valuation score — non-financial businesses

## Objective

Measure valuation from multiple perspectives:

- Absolute valuation.
- Historical valuation.
- Industry-relative valuation.
- Growth-adjusted valuation.
- Profitability-adjusted valuation.

We want to identify companies with potential for both earnings compounding and valuation re-rating.

## Initial feature-family weights

| Feature family | Weight |
|---|---:|
| Historical valuation | 30% |
| Industry-relative valuation | 25% |
| Absolute valuation | 25% |
| Growth and profitability-adjusted valuation | 20% |
| Total | 100% |

## Candidate metric library

### Historical valuation

- Current PE versus three-year historical median PE.
- Current PE versus five-year historical median PE.
- Current PE versus ten-year historical median PE where available.
- Historical PE percentile.
- Historical EV/EBITDA percentile.
- Current EV/EBITDA versus historical median.
- Historical price-to-book percentile where appropriate.
- Historical price-to-sales percentile.
- Historical free cash flow yield percentile.

Historical PE discount:

1 − Current PE / Historical Median PE.

### Industry-relative valuation

- Company PE versus industry median PE.
- Company EV/EBITDA versus industry median EV/EBITDA.
- Company EV/EBIT versus industry median.
- Company price-to-sales versus industry median.
- Company price-to-book versus industry median where appropriate.
- Company FCF yield versus industry median.
- Company earnings yield versus industry median.

Industry-relative PE:

Company PE divided by industry median PE.

Calculate the percentile of this relative ratio across the applicable eligible universe.

Use robust industry medians rather than simple averages distorted by extreme values.

Exclude invalid valuation multiples.

Require a sufficient number of economically comparable peers.

Where reliable peers are unavailable, mark the feature unavailable.

### Absolute valuation

- PE.
- Earnings yield.
- EV/EBITDA.
- EV/EBIT.
- Price-to-sales.
- Price-to-book where appropriate.
- Free cash flow yield.
- Operating cash flow yield.
- Enterprise value relative to operating cash flow.

### Growth-adjusted valuation

- PEG ratio using sustainable EPS growth.
- Valuation relative to historical earnings growth.
- Valuation relative to sustainable revenue growth.
- Valuation relative to expected growth where reliable estimates exist.
- Price-to-book adjusted for sustainable ROE.
- Valuation relative to ROIC.
- Valuation relative to normalized earnings.

## Mandatory valuation safeguards

- Negative PE is not cheap.
- Negative PEG is not attractive.
- Negative EBITDA must not create an attractive EV/EBITDA score.
- Negative book value must not create a misleading PB score.
- Handle near-zero denominators.
- Identify exceptional income.
- Normalize earnings where reliable data permits.
- Investigate through-cycle earnings for cyclical businesses.
- Identify temporarily inflated profits.
- Do not automatically interpret a falling PE as an opportunity.

A company trading at a high PE can still become a multibagger if its earnings compound sufficiently.

Therefore, do not use a universal maximum PE as a mandatory initial exclusion rule.

Do not directly add Durability or Growth scores into Valuation.

---

# 14. Growth score — non-financial businesses

## Objective

Identify businesses capable of sustainable revenue growth, earnings compounding, earnings acceleration and business transformation.

Growth is especially important for discovering potential multibaggers.

## Initial feature-family weights

| Feature family | Weight |
|---|---:|
| Long-term growth | 35% |
| Recent earnings and revenue growth | 25% |
| Earnings and revenue acceleration | 15% |
| Growth consistency | 10% |
| Margin expansion and operating leverage | 10% |
| Industry-relative growth | 5% |
| Total | 100% |

## Candidate metric library

### Long-term growth

- One-year sales growth.
- Three-year sales CAGR.
- Five-year sales CAGR.
- Three-year operating profit CAGR.
- Five-year operating profit CAGR.
- Three-year profit CAGR.
- Five-year profit CAGR.
- Three-year EPS CAGR.
- Five-year EPS CAGR.
- Book value per share growth where relevant.
- Operating cash flow growth.
- Free cash flow growth.

### Recent financial growth

- Latest quarterly sales growth YoY.
- Latest quarterly operating profit growth YoY.
- Latest quarterly net profit growth YoY.
- Latest quarterly EPS growth YoY.
- TTM sales growth YoY.
- TTM operating profit growth YoY.
- TTM net profit growth YoY.
- TTM EPS growth YoY.

### Growth acceleration

- Latest quarterly revenue growth versus previous quarter's YoY growth.
- Latest quarterly earnings growth versus previous quarter's YoY growth.
- TTM EPS growth versus previous TTM EPS growth.
- Recent growth versus three-year CAGR.
- Recent growth versus five-year CAGR.
- Revenue acceleration over multiple quarters.
- Earnings acceleration over multiple quarters.

### Growth consistency

- Percentage of quarters with positive YoY revenue growth.
- Percentage of quarters with positive YoY earnings growth.
- Percentage of years with positive sales growth.
- Percentage of years with positive EPS growth.
- Frequency of sustained earnings growth.
- Variability of historical growth rates.

### Margin expansion and operating leverage

- Gross margin expansion.
- Operating margin expansion.
- EBITDA margin expansion.
- Net profit margin expansion.
- Operating profit growth relative to revenue growth.
- Incremental operating margin.
- Incremental return on invested capital.

### Industry-relative growth

- Revenue growth versus industry median.
- EPS growth versus industry median.
- Operating profit growth versus industry median.
- Margin expansion versus industry median.
- Market share growth where available.

## Low-base growth safeguards

A company increasing profit from ₹1 crore to ₹5 crore should not automatically be considered a superior compounder to a company increasing profit from ₹100 crore to ₹135 crore.

Investigate:

- Starting earnings base.
- Absolute revenue expansion.
- Absolute profit expansion.
- Exceptional income.
- Negative starting earnings.
- Near-zero denominators.
- Acquisition-driven growth.
- Equity dilution.
- One-time business events.
- Growth supported by cash flow.
- Growth consistency.

Do not calculate conventional CAGR using zero or negative starting earnings.

Create separate turnaround indicators for loss-to-profit transitions.

Do not automatically exclude businesses with insufficient three-year or five-year growth history.

An emerging business may have exceptional recent growth despite a weak historical CAGR.

Create alternative discovery routes for such companies.

---

# 15. Forward-looking business growth indicators

Reported financial growth is backward-looking.

To discover potential multibaggers earlier, investigate supplementary leading indicators:

- Order book growth.
- Order book divided by annual revenue.
- Capital expenditure growth.
- Capital work in progress.
- Capacity expansion.
- Capacity utilization.
- New manufacturing facilities.
- New product launches.
- New customer additions.
- Export growth.
- Market share gains.
- Earnings estimate revisions.
- Management guidance revisions.
- Operating leverage potential.
- Return on incremental capital.
- Business model transformation.
- Industry structural tailwinds.
- Regulatory changes.
- Import substitution.
- Improving product mix.

These metrics may be industry-specific.

Do not force order book metrics onto FMCG companies or manufacturing capacity metrics onto software businesses.

Maintain a separate business intelligence and emerging opportunity layer.

Initially, use these indicators as supplementary discovery signals rather than mandatory DVMG components.

Only integrate them into production scores after verifying data reliability and incremental predictive value.

---

# 16. Momentum score — common across all businesses

## Objective

Identify individual stock strength, accumulation, trend continuation and improving market recognition.

Momentum is primarily a technical opportunity and entry-timing indicator.

It must not become a mandatory condition for initial fundamental discovery.

## Initial feature-family weights

| Feature family | Weight |
|---|---:|
| Market-relative strength | 30% |
| Absolute trend strength | 25% |
| Risk-adjusted momentum | 15% |
| Volume and accumulation | 15% |
| Industry-relative strength | 10% |
| Proximity to price highs | 5% |
| Total | 100% |

## Candidate metric library

### Market-relative strength

- Twelve-month momentum excluding the latest month.
- Twelve-month relative strength versus Nifty 50.
- Six-month relative strength.
- Three-month relative strength.
- One-month relative strength.
- Relative strength acceleration.

### Absolute trend strength

- Price relative to 200 DMA.
- 200 DMA slope.
- Price relative to 50 DMA.
- Moving average alignment.
- Trend consistency.
- Percentage of trading days above 200 DMA.

Use the 200-day simple moving average, not EMA.

### Risk-adjusted momentum

- Momentum divided by realized volatility.
- Risk-adjusted relative returns.
- Trend persistence.
- Drawdown characteristics.
- Downside volatility.

### Volume and accumulation

- Volume accumulation.
- Up-volume versus down-volume.
- Relative volume.
- Volume expansion during advances.
- Volume contraction during consolidation.
- Accumulation/distribution indicators.

Use explicit and reproducible formulas.

### Industry-relative strength

- Stock performance versus its industry index.
- Stock relative strength versus industry peers.
- Stock strength despite sector weakness.

### Proximity to highs

- Distance from 52-week high.
- Distance from all-time high.
- Relative strength line near highs.

Do not automatically reward extremely extended prices above moving averages.

Investigate whether excessive price extension should receive diminishing additional points or a separate entry-risk warning.

Keep Stage-2, ATH breakout, RRG and market regime outside the Momentum score.

---

# 17. Financial businesses — banks and lending NBFCs

Create separate accounting-appropriate models for banks and lending NBFCs where necessary.

## Durability feature families

| Feature family | Initial weight |
|---|---:|
| Profitability and operating efficiency | 30% |
| Asset quality and credit risk | 30% |
| Capital adequacy | 15% |
| Funding and liquidity strength | 15% |
| Financial consistency | 10% |
| Total | 100% |

Candidate metrics:

- ROA.
- Three-year average ROA.
- ROE.
- Three-year average ROE.
- Gross NPA ratio.
- Net NPA ratio.
- Gross NPA trend.
- Net NPA trend.
- Credit cost.
- Slippage ratio.
- Provision coverage ratio.
- Capital adequacy ratio.
- CET1 capital ratio where applicable.
- Net interest margin.
- Cost-to-income ratio.
- Funding costs.
- CASA ratio for applicable banks.
- Liquidity coverage.
- Funding concentration.
- Asset-liability maturity mismatch.
- Profitability consistency.

## Valuation feature families

| Feature family | Initial weight |
|---|---:|
| Historical valuation | 30% |
| Industry-relative valuation | 25% |
| Absolute valuation | 25% |
| Profitability-adjusted valuation | 20% |
| Total | 100% |

Candidate metrics:

- Current price-to-book.
- Price-to-book versus three-year historical median.
- Price-to-book versus five-year historical median.
- Historical PB percentile.
- Current PE.
- Historical PE comparison.
- PB versus industry median.
- PE versus industry median.
- PB adjusted for sustainable ROE.
- Earnings yield.
- PEG where valid.

## Growth feature families

| Feature family | Initial weight |
|---|---:|
| Long-term business growth | 35% |
| Recent financial growth | 25% |
| Earnings acceleration | 15% |
| Growth consistency | 10% |
| Operating efficiency improvement | 10% |
| Industry-relative growth | 5% |
| Total | 100% |

Candidate metrics:

- Loan book growth.
- AUM growth.
- Deposit growth where applicable.
- Net interest income growth.
- Operating profit growth.
- Profit CAGR.
- EPS CAGR.
- Quarterly NII growth YoY.
- Quarterly profit growth YoY.
- TTM EPS growth.
- Earnings acceleration.
- Growth consistency.
- Fee income growth.
- Industry-relative growth.

Aggressive loan growth accompanied by deteriorating asset quality must generate a warning.

Do not directly apply conventional industrial debt-to-equity, ROCE or CFO/PAT metrics to lending businesses.

---

# 18. Specialized financial businesses

## Life insurance

Durability candidates:

- Solvency ratio.
- Persistency ratio.
- VNB margin.
- ROE.
- Expense efficiency.
- Financial consistency.

Valuation candidates:

- Price-to-embedded-value.
- Historical price-to-embedded-value.
- Industry-relative price-to-embedded-value.
- PE where meaningful.
- Valuation relative to VNB growth.

Growth candidates:

- Annualized premium equivalent growth.
- Value of new business growth.
- Embedded value growth.
- Premium growth.
- Earnings growth.
- Growth consistency.

## General insurance

Durability candidates:

- Combined ratio.
- Claims ratio.
- Solvency ratio.
- Underwriting profitability.
- ROE.
- Expense ratio.

Valuation candidates:

- PE.
- PB.
- Historical valuation.
- Industry-relative valuation.
- Profitability-adjusted valuation.

Growth candidates:

- Gross written premium growth.
- Net earned premium growth.
- Underwriting profit growth.
- EPS growth.
- Market share growth.

## Asset management companies

Durability candidates:

- ROE.
- Operating margin.
- Cash flow quality.
- Profitability consistency.
- Revenue yield on AUM.
- AUM concentration.

Valuation candidates:

- PE.
- Historical PE.
- Industry-relative PE.
- FCF yield.
- PEG.

Growth candidates:

- AUM growth.
- Net fund inflows.
- Revenue growth.
- EPS growth.
- Market share growth.
- Operating leverage.

## Other financial businesses

Create appropriate configurations for exchanges, brokers, financial infrastructure companies and diversified financial businesses.

Use relevant metrics such as:

- Transaction volume growth.
- Market share.
- Revenue growth.
- Operating margins.
- Capital efficiency.
- Regulatory capital where applicable.
- Cash flow quality.
- Historical valuation.
- Industry-relative valuation.

Do not fabricate unavailable specialized metrics.

If a reliable model cannot be constructed, display the relevant score as unavailable and retain the company in an insufficient-data research queue.

---

# 19. Final score calculation

For each independent score:

Final Score = Sum of Weighted Feature Percentile Scores / Sum of Applicable Feature Weights.

For example:

| Feature | Percentile | Weight | Contribution |
|---|---:|---:|---:|
| Feature A | 90 | 30% | 27 |
| Feature B | 80 | 25% | 20 |
| Feature C | 70 | 25% | 17.5 |
| Feature D | 85 | 20% | 17 |

Final independent score = 81.5.

Calculate feature-family scores internally to control redundancy.

Then calculate D, V, M and G independently.

Never create a combined DVMG score.

The weighted average of feature percentiles is a factor score, not necessarily the company's final percentile rank.

If useful, display the percentile rank of each completed independent score as a separate field.

---

# 20. Avoid feature duplication and excessive complexity

More metrics do not necessarily produce better results.

Maintain a comprehensive candidate feature library, but select a manageable production feature set.

Examples of correlated metrics:

- ROCE and ROIC.
- ROE and ROA.
- PE and earnings yield.
- Three-year and five-year EPS growth.
- Profit growth and EPS growth.
- Historical PE discount and historical PE percentile.
- Three-month and six-month momentum.
- Price above 200 DMA and moving average alignment.
- CFO/PAT and accrual measures.

Use feature-family weight limits to prevent one financial characteristic from receiving excessive influence.

Perform:

- Spearman correlation analysis.
- Feature clustering.
- Redundancy analysis.
- Ablation testing.
- Incremental predictive-power analysis.
- Information coefficient analysis.
- Out-of-sample feature validation.

Do not include every metric simply because data is available.

Initial production target:

- Durability: approximately 12–18 useful metrics.
- Valuation: approximately 8–12 useful metrics.
- Momentum: approximately 8–12 useful metrics.
- Growth: approximately 12–18 useful metrics.

These are flexible targets, not mandatory feature counts.

---

# 21. Governance and financial risk layer

Maintain a separate risk and governance layer.

Investigate:

- Promoter pledging.
- Rising promoter pledging.
- Significant promoter selling.
- Excessive equity dilution.
- Auditor resignation.
- Qualified audit opinions.
- Material financial restatements.
- Unusual related-party transactions.
- Large contingent liabilities.
- Credit rating downgrades.
- Rising debt with falling ROCE.
- Receivables increasing faster than sales.
- Inventory increasing faster than sales.
- Profit growth unsupported by operating cash flow.
- Significant exceptional income.
- Excessive capitalization of expenses.
- Financial distress indicators.
- Altman Z-score where applicable.
- Beneish M-score where applicable.
- Piotroski F-score where applicable.
- Insolvency or regulatory concerns.

Do not automatically classify a company as fraudulent based on a financial ratio.

Do not fabricate governance information.

Distinguish between:

- Verified critical risk.
- Material warning.
- Potential concern.
- Insufficient information.

Only use automatic exclusions for clearly defined and justified conditions.

A governance warning should generally trigger additional research rather than silently removing the company.

---

# 22. High-recall screening architecture

Do not create one rigid screening rule requiring all four DVMG scores to exceed a fixed threshold.

For example, do not require:

D ≥ 75 AND V ≥ 75 AND M ≥ 75 AND G ≥ 75.

Such a rule could miss:

- Early accumulation opportunities.
- Expensive but exceptional compounders.
- Emerging growth companies.
- Financial turnarounds.
- Companies undergoing business transformations.
- Businesses experiencing temporary earnings weakness.
- Companies belonging to lagging sectors.

Instead, use multiple independent discovery patterns.

A company should qualify for further research if it satisfies ANY validated discovery pattern.

Use OR logic across patterns.

Use appropriate AND logic within individual patterns.

Deduplicate companies qualifying through multiple patterns.

Display all qualification reasons.

---

# 23. Multiple multibagger discovery patterns

## Pattern 1: Quality compounder

Initial research configuration:

- D ≥ 80.
- G ≥ 70.
- V ≥ 35.
- No mandatory Momentum condition.

Objective: Identify financially exceptional businesses capable of long-term compounding.

## Pattern 2: Growth at reasonable price

- D ≥ 65.
- G ≥ 75.
- V ≥ 65.
- No mandatory Momentum condition.

Objective: Identify sustainable growth businesses trading at reasonable valuations.

## Pattern 3: Early accumulation

- D ≥ 65.
- G ≥ 70.
- V ≥ 55.
- No minimum Momentum score.

Display accumulation, consolidation and relative strength improvement indicators separately.

Objective: Identify fundamentally attractive companies before Stage-2 confirmation.

## Pattern 4: Earnings acceleration

- D ≥ 50.
- G ≥ 70 or exceptional earnings acceleration.
- V and M are supplementary.

Objective: Identify businesses whose recent earnings growth is significantly stronger than historical growth.

## Pattern 5: Potential valuation re-rating

- D ≥ 65.
- V ≥ 75.
- G ≥ 60.
- No mandatory Momentum condition.

Objective: Identify companies with improving fundamentals and potential valuation normalization or re-rating.

## Pattern 6: Emerging quality business

- D ≥ 50.
- G ≥ 85.
- Improving capital efficiency.
- Improving cash flow quality where available.
- No mandatory Momentum condition.

Objective: Identify emerging businesses before they achieve mature-company quality scores.

## Pattern 7: Financial turnaround

- Improving profitability.
- Improving operating cash flow.
- Improving balance sheet strength.
- Improving ROCE or ROA.
- Improving margins.
- Improving asset quality where applicable.

Do not require high historical Durability or conventional EPS CAGR.

Objective: Identify businesses recovering from historically weak financial performance.

## Pattern 8: Stage-2 growth breakout

- D ≥ 60.
- G ≥ 65.
- M ≥ 75.
- Stage-2 confirmation.
- Valuation evaluated separately.

Objective: Identify fundamentally improving businesses with technical confirmation.

## Pattern 9: Exceptional individual strength

- Strong individual relative strength.
- Improving business fundamentals.
- Stock outperforming its own industry.
- Sector RRG may be leading, improving, weakening or lagging.

Objective: Identify company-specific opportunities independent of sector performance.

## Pattern 10: Business transformation

Identify businesses experiencing:

- Capacity expansion.
- Major order book growth.
- New product opportunities.
- Structural margin improvement.
- Market share gains.
- Business model transformation.
- New industry opportunities.
- Significant operating leverage.

Do not require exceptional historical CAGR if reliable forward-looking evidence indicates a material business transformation.

## Pattern 11: Premium valuation compounder

- Exceptional Durability.
- Exceptional sustainable Growth.
- Strong cash flow conversion.
- High reinvestment efficiency.
- Low Valuation score permitted.

Objective: Avoid missing exceptional companies simply because they trade at premium valuations.

Keep valuation risk visible.

## Pattern 12: Cyclical recovery

Investigate:

- Improving industry demand.
- Improving capacity utilization.
- Improving operating margins.
- Earnings recovery.
- Balance sheet improvement.
- Normalized valuation.

Do not rely exclusively on conventional PE during cyclical earnings troughs or peaks.

All discovery thresholds are provisional.

Do not claim they are optimal before historical validation.

---

# 24. Borderline candidate and missed-opportunity protection

Create a secondary research queue for companies that narrowly miss primary screening criteria.

Examples:

- Durability slightly below a threshold.
- Strong Growth but expensive valuation.
- Weak historical growth but accelerating recent earnings.
- Weak Momentum but exceptional fundamentals.
- Improving financial health despite a low current Durability score.
- Insufficient historical data but strong recent performance.
- Emerging business transformation.
- Improving individual relative strength despite weak sector performance.

Create configurable near-threshold tolerance bands.

Do not silently discard borderline companies.

Maintain separate classifications:

1. Primary research watchlist.
2. Emerging opportunity watchlist.
3. Turnaround watchlist.
4. Borderline watchlist.
5. Insufficient-data research queue.
6. Rejected universe.

The borderline watchlist should remain manageable and must not become an unstructured list of every rejected company.

Track the combined size and recall of all retained research queues.

---

# 25. Score improvement and change analysis

Current score levels are not sufficient.

Track changes in each independent score over time.

Examples:

- Durability improving from 45 to 65.
- Growth improving from 50 to 85.
- Valuation improving after a correction.
- Momentum improving from 30 to 70.

Investigate:

- One-month score change.
- Three-month score change.
- Six-month score change.
- Twelve-month score change.
- Financial feature acceleration.
- Improvement in absolute financial performance.

A company with Durability improving from 40 to 65 may represent a more interesting emerging opportunity than a mature company consistently scoring 90.

Do not automatically rank score improvement above absolute financial quality.

Display both.

This requires historical score snapshots or reproducible point-in-time recalculation.

---

# 26. Missing-data handling

Never treat missing data as zero.

Distinguish:

- Missing data.
- Invalid financial ratio.
- Structurally non-applicable feature.
- Insufficient historical data.
- Genuine zero financial value.

Initially require approximately 80% applicable feature-weight coverage before publishing a standard score.

Make this threshold configurable.

Define mandatory features for each model.

Do not allow missing weak metrics to artificially inflate scores through unrestricted weight redistribution.

For companies with insufficient data:

- Display available raw metrics.
- Display partial score only if clearly labeled.
- Display missing features.
- Display data confidence.
- Retain promising companies in an insufficient-data research queue.

Missing financial data must not automatically mean the business is poor.

Do not fabricate missing values.

---

# 27. Data confidence

Maintain data confidence separately from DVMG.

Consider:

- Financial statement completeness.
- Source reliability.
- Reporting freshness.
- Availability of consolidated statements.
- Availability of historical data.
- Availability of original filing dates.
- Data consistency across sources.
- Availability of industry peer information.
- Corporate action accuracy.

Display:

- Data coverage percentage.
- Missing features.
- Last financial reporting period.
- Last announcement date.
- Last market data update.
- Data source.
- Confidence classification.

Do not combine data confidence into a fifth investment attractiveness score.

---

# 28. Data acquisition strategy

Inspect our existing data infrastructure first.

Potential data sources:

- DalalOS REST API.
- DalalOS MCP.
- NSE corporate filings.
- BSE corporate filings.
- XBRL financial statements.
- Company annual reports.
- Screener.in.
- Trendlyne.
- Sharpely.
- Existing historical market data.
- Yahoo Finance where appropriate.

Use original exchange filings as authoritative validation sources where practical.

Do not assume historical financial data displayed today represents the exact information available historically.

Follow provider access restrictions and licensing terms.

Do not purchase paid subscriptions without approval.

---

# 29. DalalOS investigation

Investigate DalalOS as a potential low-cost historical financial data provider.

Official website:

https://dalalos.in/

Point-in-time fundamentals:

https://dalalos.in/data-api/point-in-time-fundamentals

Historical index constituents:

https://dalalos.in/data-api/historical-index-constituents

REST API documentation:

https://dalalos.in/docs/rest-api/financials-and-peers

MCP endpoint:

https://mcp.dalalos.in/mcp

Verify current:

- Subscription pricing.
- API credits.
- Credit consumption per endpoint.
- Financial history coverage.
- Original financial announcement dates.
- Financial statement revisions.
- Consolidated financial statements.
- Historical daily prices.
- Historical valuation.
- Historical shares outstanding.
- Historical market capitalization.
- Historical index constituents.
- Delisted company coverage.
- Data storage rights.
- Commercial usage rights.

Previously discussed pricing of approximately ₹699 per month for Pro is not guaranteed to remain accurate.

Use REST API for bulk historical data acquisition where appropriate.

Use MCP for interactive exploration.

Do not assume that a financial revision endpoint guarantees complete point-in-time data reconstruction.

Conduct a pilot using representative companies before purchasing a paid plan.

---

# 30. Historical point-in-time database

Design the architecture so that historical scoring and backtesting can be implemented reliably.

Store:

- Permanent company identifier.
- Historical trading symbol.
- Financial period start.
- Financial period end.
- Original announcement date and time.
- Original financial values.
- Revised financial values.
- Revision announcement dates.
- Consolidated or standalone classification.
- Data source.
- Source filing reference.
- Ingestion timestamp.

Example:

March 2021 financial results published in May 2021 must not be used to calculate a score on 1 April 2021.

Never confuse the financial reporting period with the public announcement date.

If results were published after market hours, ensure that historical execution cannot occur before the next eligible trading session.

Preserve original financial values rather than retrospectively applying today's restated figures.

---

# 31. Historical universe and survivorship bias

For historical research, use actual historical Nifty 500 and Nifty 750 constituents wherever available.

Do not use today's index constituents for all historical dates.

Include:

- Delisted companies.
- Bankrupt companies.
- Merged companies.
- Suspended companies.
- Companies removed from indices.
- Historical wealth destroyers.
- Companies that changed names or symbols.

Handle corporate actions:

- Stock splits.
- Bonus issues.
- Rights issues.
- Dividends.
- Mergers.
- Demergers.
- Delisting proceeds.

If historical universe completeness cannot be established, report the limitation.

Do not silently substitute today's index constituents.

---

# 32. Historical backtesting objective

The initial implementation may use current data.

However, the scoring architecture must eventually support historical validation.

Research:

- Individual feature predictive power.
- Feature-family predictive power.
- Optimal feature weights.
- Absolute financial safeguards.
- Industry-relative valuation effectiveness.
- Growth acceleration effectiveness.
- Financial turnaround detection.
- Sector divergence effectiveness.
- Multiple discovery patterns.
- Multibagger recall.
- Wealth destruction avoidance.

Target 10–15 years of historical data where genuinely available.

Do not claim historical coverage that has not been verified.

---

# 33. Multibagger definitions

Evaluate multiple forward-return outcomes.

| Outcome | 3-year CAGR required | 5-year CAGR required |
|---|---:|---:|
| 2-bagger | 26.0% | 14.9% |
| 3-bagger | 44.2% | 24.6% |
| 5-bagger | 71.0% | 38.0% |
| 10-bagger | 115.4% | 58.5% |

Evaluate:

- One-year exceptional performers.
- Three-year multibaggers.
- Five-year multibaggers.
- Benchmark-relative compounders.
- Multibaggers with controlled drawdowns.

Distinguish:

- Stocks reaching a multibagger price at any point.
- Stocks retaining multibagger returns at the end of the horizon.
- Returns achievable under actual entry and exit rules.

Do not confuse temporary price spikes with achievable investment returns.

Use corporate-action-adjusted data and separately report price returns and total returns.

---

# 34. Recall-first model evaluation

The most important metric is:

Multibagger Recall = Future Multibaggers Shortlisted / Total Future Multibaggers in the Eligible Universe.

Also calculate:

False Negative Rate = Missed Future Multibaggers / Total Future Multibaggers.

Precision = Future Multibaggers Shortlisted / Total Shortlisted Companies.

Universe Elimination Rate = Rejected Companies / Total Eligible Companies.

Multibagger Concentration Improvement = Shortlist Multibagger Frequency / Original Universe Multibagger Frequency.

Wealth Destroyer Elimination Rate = Rejected Future Wealth Destroyers / Total Future Wealth Destroyers.

Evaluate:

- Recall.
- False negative rate.
- Precision.
- False positive rate.
- Shortlist size.
- Multibagger concentration improvement.
- Wealth destroyer elimination.
- Maximum drawdown.
- Benchmark-relative returns.
- Research universe turnover.

Use recall-weighted evaluation metrics such as F2 and F3 scores as supplementary statistical measures.

Investigate asymmetric false-negative penalties.

For example, test false-negative costs of 2x, 5x and 10x relative to false-positive costs.

These are experimental research settings, not fixed assumptions.

Do not maximize a single statistical metric without understanding its economic consequences.

---

# 35. Capture versus shortlist-size optimization

Test shortlist sizes representing:

- Top 5% of the eligible universe.
- Top 10%.
- Top 15%.
- Top 20%.
- Top 25%.
- Top 30%.
- Top 40%.

For Nifty 500, test research universe sizes of:

- 25.
- 50.
- 75.
- 100.
- 125.
- 150.
- 200.

Create a recall-versus-shortlist-size curve.

Report how many additional future multibaggers are captured when the shortlist expands.

For example:

| Shortlist size | Recall |
|---|---:|
| 50 | 60% |
| 75 | 80% |
| 100 | 92% |
| 125 | 96% |
| 150 | 97% |

These are hypothetical examples.

Identify the point where additional research workload produces diminishing improvements in recall.

Do not achieve shortlist sizes by creating a combined DVMG ranking.

Use independent score thresholds, discovery-pattern configurations and explicit selection rules.

---

# 36. Mandatory missed-multibagger analysis

For every historical future multibagger rejected by the system, investigate why it was missed.

Create a detailed report containing:

- Company name.
- Historical scoring date.
- Historical market capitalization.
- Historical annual revenue.
- Historical D score.
- Historical V score.
- Historical M score.
- Historical G score.
- Relevant raw financial metrics.
- Exact rejection condition.
- Discovery patterns evaluated.
- Missing financial features.
- Subsequent price performance.
- Subsequent earnings growth.
- Subsequent valuation re-rating.
- Business transformation factors.
- Whether the rejection was avoidable using information available at that time.

Classify missed multibaggers by reason:

- Eligibility threshold.
- Weak historical Durability.
- High valuation.
- Weak historical Growth.
- Weak Momentum.
- Missing financial data.
- Low-base treatment.
- Turnaround treatment.
- Business transformation.
- Incorrect industry classification.
- Governance exclusion.
- Data error.
- Inadequate feature selection.
- Excessively restrictive thresholds.
- Genuinely unpredictable subsequent events.

Do not retrospectively invent information that was unavailable at the scoring date.

Do not modify the model merely to capture one specific historical winner.

Only introduce changes supported by broader evidence and independent validation.

This missed-opportunity report is a mandatory research deliverable.

---

# 37. Wealth destruction research

We are comfortable with false positives, but we do not want the research watchlist to become dominated by financially dangerous businesses.

Study companies subsequently experiencing:

- 30% losses.
- 50% losses.
- 70% losses.
- Insolvency.
- Delisting with capital loss.
- Permanent financial deterioration.

Identify financial features associated with severe capital destruction.

Investigate:

- Excessive debt.
- Weak interest coverage.
- Poor cash conversion.
- Persistent negative cash flow.
- Financial distress.
- Aggressive dilution.
- Deteriorating profitability.
- Governance concerns.
- Unsustainable valuations.
- Deteriorating asset quality.

Test whether exclusion rules remove wealth destroyers without unnecessarily removing future multibaggers.

If a risk filter improves precision but materially reduces multibagger recall, report the trade-off before implementing it.

---

# 38. Historical feature research

Before finalizing weights, evaluate each candidate feature independently.

Divide feature percentiles into:

- 0–20.
- 20–40.
- 40–60.
- 60–80.
- 80–100.

Also evaluate deciles where sample sizes permit.

For each group calculate:

- Median forward returns.
- Average forward returns.
- Multibagger frequency.
- Multibagger recall.
- Wealth destruction frequency.
- Maximum drawdown.
- Benchmark-relative performance.
- Sample size.
- Stability across market cycles.

Determine whether each feature's relationship with future outcomes is:

- Monotonic.
- Nonlinear.
- U-shaped.
- Unstable.
- Statistically insignificant.
- Dependent on other features.

Do not assume that higher ROCE, lower PE or higher EPS growth always produces superior subsequent returns.

Let historical evidence determine feature usefulness.

---

# 39. Scoring methodology experiments

Compare:

### Model A

Equal-weighted feature percentiles.

### Model B

Economically justified feature-family-weighted percentiles.

### Model C

Percentile scores with absolute financial warnings.

### Model D

Percentile scores with historically validated financial safeguards.

### Model E

Historically optimized constrained feature weights.

### Model F

Hybrid percentile and absolute scoring, for research comparison only.

### Model G

Machine-learning-assisted feature research.

Use machine learning to investigate feature importance and nonlinear relationships where appropriate.

Do not automatically replace the transparent production scoring engine with a black-box model.

Maintain four independent scores in all production configurations.

---

# 40. Prevent historical overfitting

Implement:

- Chronological training, validation and testing.
- Walk-forward validation.
- Out-of-sample testing.
- Purged time-series validation.
- Appropriate embargo periods for overlapping forward-return windows.
- Market-cycle-specific testing.
- Sensitivity analysis.
- Robustness testing.
- Bootstrap confidence intervals where appropriate.

For three-year and five-year outcomes, only use observations with completed forward-return periods.

Do not optimize on the entire historical dataset and report the same dataset as independent validation.

Do not repeatedly tune the model against the final holdout dataset.

Prefer simple, interpretable models where performance is comparable.

---

# 41. Compare against baseline strategies

Compare our methodology against:

- Random stock selection of identical shortlist size.
- Simple high-ROCE screening.
- Simple high-ROE screening.
- Simple high-EPS-growth screening.
- Simple low-PE screening.
- Basic quality-growth screening.
- Momentum-only screening.
- Equal-weighted feature percentiles.
- Trendlyne DVM where historical scores are legally accessible.
- Sharpely factor scores where historical scores are legally accessible.

Compare recall and shortlist size, not just portfolio returns.

Do not use today's external factor scores as historical scores.

---

# 42. Integration with existing RRG and Stage-2 platform

Our broader investment research workflow is:

1. Apply eligibility criteria.
2. Calculate independent DVMG scores.
3. Identify multiple discovery patterns.
4. Create high-recall fundamental watchlists.
5. Conduct deeper business research.
6. Evaluate valuation and growth drivers.
7. Review market regime.
8. Review stock and sector RRG.
9. Identify accumulation.
10. Identify Stage-2 entry.
11. Identify ATH breakout opportunities.
12. Monitor the 200 DMA exit framework.

Backtest fundamental discovery independently from technical entry and exit.

Then test their combined effectiveness.

Do not confuse:

- Ability to discover good businesses.
- Ability to identify future multibaggers.
- Ability to time entries.
- Ability to manage exits.
- Actual portfolio performance.

---

# 43. Dashboard requirements

Integrate the following into the existing platform:

- Company name.
- NSE/BSE symbol.
- Market capitalization.
- Annual revenue.
- Business classification.
- Durability score.
- Valuation score.
- Momentum score.
- Growth score.
- Score improvement.
- Data confidence.
- Governance warnings.
- Industry median PE.
- Company PE.
- Historical median PE.
- Industry valuation discount.
- Historical valuation discount.
- PEG ratio.
- Stock RRG.
- Sector RRG.
- Stage-2 status.
- ATH breakout status.
- Discovery patterns matched.

Allow independent filtering and sorting by all four scores.

Never display a combined DVMG score.

## Score explanation panel

When clicking an independent score, show:

- Feature name.
- Raw financial value.
- Feature direction.
- Reference universe.
- Reference universe size.
- Feature percentile.
- Feature weight.
- Weighted contribution.
- Feature-family contribution.
- Data source.
- Reporting period.
- Announcement date.
- Missing-data status.
- Applicable warnings.
- Reason for any score cap.

The user must be able to understand exactly why a company received a particular score.

## Watchlist views

Create:

- Primary fundamental research watchlist.
- Quality compounders.
- Growth at reasonable price.
- Early accumulation.
- Earnings acceleration.
- Emerging quality businesses.
- Potential valuation re-rating.
- Financial turnarounds.
- Business transformations.
- Premium valuation compounders.
- Stage-2 opportunities.
- Borderline candidates.
- Insufficient-data candidates.
- Rejected companies.

For every rejected company, display the exact reason.

Provide an explanation of what would need to improve for it to qualify.

---

# 44. Score interpretation

Use initial classifications:

| Score | Relative classification |
|---|---|
| 90–100 | Exceptional |
| 80–89 | Very strong |
| 70–79 | Strong |
| 60–69 | Above average |
| 40–59 | Average |
| 20–39 | Weak |
| 0–19 | Very weak |

These are factor-strength classifications.

They do not represent the probability of becoming a multibagger.

Use green, amber, neutral and red visual indicators appropriately.

Do not present a score of 90 as a 90% probability of investment success.

---

# 45. Technical architecture

Prefer existing infrastructure and low-cost open-source technologies.

Candidate stack:

- Python.
- Pandas or Polars.
- NumPy.
- SciPy.
- DuckDB.
- Parquet.
- PostgreSQL where necessary.
- Scikit-learn.
- LightGBM or XGBoost for research.
- Existing frontend and backend architecture.

Create centralized, version-controlled scoring configurations containing:

- Eligibility thresholds.
- Company classifications.
- Reference universes.
- Feature definitions.
- Feature formulas.
- Feature direction.
- Feature-family weights.
- Individual feature weights.
- Missing-data policies.
- Absolute safeguards.
- Discovery patterns.
- Score classifications.
- Model version.

Do not hardcode scoring logic throughout the application.

Store:

- Raw financial data.
- Calculated financial features.
- Feature percentiles.
- Independent scores.
- Historical score snapshots.
- Discovery-pattern matches.
- Data confidence.
- Risk indicators.
- Backtesting results.

Maintain reproducibility and auditability.

---

# 46. Testing requirements

Implement automated tests for:

- Eligibility criteria.
- Duplicate listings.
- Financial company classification.
- Percentile calculations.
- Tied observations.
- Insufficient reference universe size.
- Financial ratio calculations.
- Negative valuation ratios.
- Negative equity.
- Near-zero denominators.
- Low-base growth.
- Missing financial data.
- Non-applicable features.
- Score calculations.
- Feature-family weight limits.
- Industry median calculations.
- Historical valuation calculations.
- Corporate action adjustments.
- Discovery-pattern logic.
- Watchlist deduplication.
- Point-in-time financial availability.
- Score reproducibility.

Verify representative companies manually against reliable financial sources.

Do not fabricate test results.

---

# 47. Immediate implementation scope

For the initial working version, focus on current financial and market data.

Do not make completion of historical backtesting a prerequisite for creating the initial engine.

Proceed in this order:

1. Audit the existing repository.
2. Identify available financial and market data.
3. Verify data quality and financial definitions.
4. Apply ₹500 crore market capitalization eligibility.
5. Apply ₹100 crore annual revenue eligibility.
6. Classify financial and non-financial businesses.
7. Build the candidate financial feature library.
8. Select an initial non-redundant production feature set.
9. Calculate feature-level percentiles.
10. Calculate four independent DVMG scores.
11. Implement data confidence.
12. Implement financial risk warnings.
13. Implement multiple discovery patterns.
14. Implement high-recall watchlists.
15. Implement borderline and insufficient-data queues.
16. Integrate score explanations into the dashboard.
17. Validate representative companies manually.
18. Report the actual eligible universe size.
19. Report the actual shortlist size.
20. Report unsupported metrics and data limitations.

Do not claim that current shortlisted companies will become future multibaggers.

Do not claim historical recall until historical validation has been completed.

---

# 48. Subsequent historical research phase

After completing the current-data implementation:

1. Investigate DalalOS and other historical data sources.
2. Validate point-in-time financial data.
3. Build the historical financial database.
4. Reconstruct historical stock universes.
5. Calculate historical feature percentiles.
6. Evaluate individual feature predictive power.
7. Perform feature redundancy analysis.
8. Optimize independent scoring models.
9. Evaluate discovery-pattern recall.
10. Study missed multibaggers.
11. Study wealth destroyers.
12. Optimize shortlist size versus recall.
13. Conduct out-of-sample validation.
14. Validate Stage-2 and 200 DMA execution.
15. Update production configurations only when supported by evidence.

---

# 49. Required deliverables

Provide:

1. Existing architecture audit.
2. Financial data availability report.
3. Eligible company universe report.
4. Financial versus non-financial classification report.
5. Complete financial feature library.
6. Selected production feature set.
7. Feature formulas and definitions.
8. Feature-level percentile methodology.
9. Independent DVMG scoring configurations.
10. Industry-relative valuation methodology.
11. Historical valuation methodology.
12. Missing-data methodology.
13. Governance and risk methodology.
14. Discovery-pattern configurations.
15. Current research watchlists.
16. Borderline candidate report.
17. Rejected company report.
18. Score explanation interface.
19. Automated test results.
20. Historical data feasibility report.
21. Future backtesting plan.
22. Historical recall-versus-shortlist-size report when data becomes available.
23. Missed multibagger analysis when historical validation is completed.
24. Wealth destruction analysis.
25. Known limitations and unresolved issues.

Maintain a persistent project progress document containing completed tasks, pending tasks, blockers, assumptions and next actions.

---

# 50. Non-negotiable requirements

- Minimum market capitalization: ₹500 crore.
- Minimum annual revenue or appropriate financial business income: ₹100 crore.
- Both eligibility conditions mandatory.
- Four independent DVMG scores.
- No combined DVMG score.
- Feature-level percentile-based scoring.
- Separate financial and non-financial fundamental models.
- Accounting-appropriate financial submodels.
- Common Momentum methodology.
- Industry-relative valuation analysis.
- Historical valuation analysis.
- No market-cap scoring bias.
- No sector RRG-based exclusion.
- No mandatory Momentum requirement for fundamental discovery.
- No mandatory institutional ownership requirement.
- No arbitrary maximum PE exclusion.
- No arbitrary exclusion of emerging businesses.
- No automatic exclusion solely because historical CAGR is weak.
- No automatic exclusion solely because financial history is insufficient.
- Multiple independent discovery patterns.
- High-recall screening.
- False negatives are more costly than false positives.
- Multibagger capture takes priority over shortlist precision.
- The 80–85% elimination objective is flexible.
- No fabricated data.
- No fabricated backtest results.
- No look-ahead bias.
- No silent survivorship bias.
- No excessive feature duplication.
- No arbitrary final weights.
- No hidden scoring methodology.
- No paid subscriptions without approval.
- No unnecessary rebuilding of existing functionality.

---

# 51. Final instruction

Start by inspecting the existing platform and identifying the available financial and market data.

Build a transparent, configurable, current-data percentile-based DVMG engine first.

Use the proposed feature-family weights as initial hypotheses, not historically validated conclusions.

Our ultimate objective is not to build a scoring system that looks sophisticated.

Our ultimate objective is to ensure that when an exceptional Indian business begins improving its fundamentals, accelerating its earnings, expanding its capacity, gaining market share or demonstrating exceptional individual strength, our research system has a high probability of identifying it.

We would rather investigate additional false-positive companies than unnecessarily miss future multibaggers.

Maximize discovery. Minimize missed opportunities. Maintain financial discipline. Let historical evidence determine the final methodology.

## December 12, 2026 follow-up instructions

No backtesting for now. Focus on current-data implementation. Screener MCP and other free resources may be used. No paid subscriptions authorized.
