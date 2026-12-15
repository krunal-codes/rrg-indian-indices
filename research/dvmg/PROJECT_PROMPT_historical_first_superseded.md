# PROJECT: Build an Evidence-Driven DVMG Scoring and Multibagger Discovery Engine for Indian Equities

## 1. Your role

Act as a senior quantitative investment researcher, financial data engineer, Indian equity market specialist, statistical researcher and software architect.

We already have an investment research platform containing:

- Relative Rotation Graphs (RRG).
- Market regime analysis.
- Sector rotation analysis.
- Stage-2 stock screener.
- All-time-high breakout screener.
- 200-day simple moving average-based exit framework.

We now want to build our own proprietary DVMG scoring engine and eventually integrate it into this platform.

Do not blindly implement the assumptions mentioned below. Treat proposed metrics, weights and thresholds as research hypotheses that must be validated using historical data.

---

# 2. Problem statement

Existing stock scoring systems, such as Trendlyne's DVM, can potentially produce misleading results.

The issues we want to investigate and avoid include:

1. Very small microcap companies receiving exceptionally high financial scores because of low-base effects.
2. Companies with weak absolute financial performance receiving high relative scores.
3. Companies with poor profitability, ROCE, ROE or cash flow potentially receiving high durability scores.
4. Companies appearing cheap because their earnings are temporarily inflated.
5. Companies with negative earnings or unreliable financial ratios receiving misleading valuation scores.
6. Excessive reliance on relative ranking without checking absolute financial quality.
7. Extreme growth rates distorting the scoring distribution.
8. Correlated financial metrics receiving excessive combined weight.
9. Lack of transparency about why a company receives a particular score.
10. Potential biases arising from market-cap classification.
11. Potential biases arising from industry classification.
12. Strong individual companies being overlooked because their sectors are currently weak.
13. Arbitrarily selected feature weights without sufficient historical validation.
14. Historical backtests suffering from look-ahead bias, survivorship bias and overfitting.

These are concerns to investigate, not proven findings about Trendlyne's proprietary methodology.

We do not want to simply reverse-engineer or replicate Trendlyne. We want to develop a more transparent, statistically robust and independently validated scoring system.

---

# 3. Primary objective

Our primary objective is:

**Maximum multibagger capture with minimum research universe.**

For example, if we start with the Nifty 500 universe, we want to eliminate approximately 400–450 unsuitable companies and retain approximately 50–100 high-potential companies for deeper fundamental research.

We do not expect the scoring engine to predict every future multibagger.

Instead, it should significantly improve the probability of discovering exceptional businesses while reducing the amount of manual research required.

The model should:

- Identify financially strong businesses.
- Identify sustainable earnings compounders.
- Identify reasonably valued opportunities.
- Identify emerging individual stock strength.
- Avoid financially weak businesses.
- Avoid value traps.
- Avoid misleading low-base growth.
- Avoid excessive valuations.
- Identify potential multibaggers before their major price appreciation.
- Retain exceptional businesses even when their sectors are underperforming.
- Identify businesses in accumulation before they enter Stage 2.

The system should prioritize multibagger capture rather than unnecessarily aggressive elimination.

A model that shortlists 100 companies and captures 80% of future multibaggers is preferable to a model that shortlists 20 companies but captures only 30%.

These percentages are research objectives, not guaranteed results.

---

# 4. Four completely independent scores

Build four independent scores:

- D: Durability — 0 to 100.
- V: Valuation — 0 to 100.
- M: Momentum — 0 to 100.
- G: Growth — 0 to 100.

## Non-negotiable requirement

DO NOT create a combined DVMG score.

DO NOT calculate an overall weighted average of D, V, M and G.

DO NOT allow strong growth or momentum to compensate for poor durability.

Each score must communicate a different dimension of the business.

For example:

| Company | D | V | M | G |
|---|---:|---:|---:|---:|
| Quality growth company | 90 | 80 | 85 | 95 |
| Expensive quality company | 95 | 25 | 85 | 90 |
| Mature cash-rich company | 95 | 80 | 60 | 30 |
| Speculative company | 25 | 70 | 95 | 95 |
| Potential value trap | 30 | 95 | 20 | 25 |
| Early accumulation opportunity | 85 | 85 | 40 | 90 |

These are hypothetical examples.

The user must be able to independently filter, sort and analyze each score.

---

# 5. Stock universe

Initially focus on:

- Historical Nifty 500.
- Historical Nifty 750.

Eventually expand to all eligible NSE/BSE-listed Indian equities.

Proposed initial eligibility criteria:

- Market capitalization of at least ₹500 crore.
- Annual revenue of at least ₹100 crore for non-financial companies.
- Sufficient historical financial data.
- Sufficient trading liquidity.
- Reliable financial disclosures.

However, these thresholds are not finalized.

Backtest alternative eligibility thresholds:

### Market capitalization

- ₹100 crore.
- ₹250 crore.
- ₹500 crore.
- ₹750 crore.
- ₹1,000 crore.

### Annual revenue

- ₹25 crore.
- ₹50 crore.
- ₹100 crore.
- ₹200 crore.
- ₹500 crore.

Test combinations of market capitalization and revenue thresholds.

Determine which combinations best balance:

- Multibagger capture.
- Financial data reliability.
- Liquidity.
- Low-base distortions.
- Wealth destruction avoidance.
- Research universe size.

Do not arbitrarily exclude emerging businesses that later become exceptional companies.

Also test whether positive earnings, positive cumulative operating cash flow and minimum financial history should be eligibility gates or score-level risk flags.

Do not permanently exclude turnaround opportunities without studying the historical consequences.

---

# 6. Market-cap neutrality

We do not want separate scoring methodologies merely because companies have different market capitalizations.

For comparable businesses:

- Use the same feature definitions.
- Use the same feature weights.
- Use the same percentile reference universe.
- Use the same scoring methodology.

A company with ₹800 crore market capitalization and another with ₹80,000 crore market capitalization should receive the same feature score if their relevant financial metrics are identical and they belong to the same comparable scoring universe.

Market capitalization should primarily be a screening filter, not a scoring advantage or penalty.

Do not recalculate scores when the user changes a market-cap filter in the dashboard.

We can display performance separately across market-cap categories for research purposes.

However, do not artificially normalize away the superior growth of emerging businesses.

---

# 7. Industry and sector neutrality

We want to discover exceptional individual businesses regardless of their sector.

Do not automatically reward companies because their sectors are leading on RRG.

Do not automatically penalize companies because their sectors are lagging on RRG.

A future multibagger may belong to a currently underperforming industry.

An individual company showing strong relative strength while its sector is lagging could indicate:

- Market share gains.
- Capacity expansion.
- Superior management execution.
- Business transformation.
- New product opportunities.
- Improving profitability.
- Institutional accumulation.
- Company-specific earnings growth.

Therefore:

- Sector RRG must remain independent of DVMG.
- Stock RRG must remain independent of DVMG.
- Market regime must remain independent of DVMG.
- Sector strength must not become a mandatory stock selection criterion.
- Industry classification should not automatically determine eligibility.

For comparable financial metrics, use a common market-wide percentile universe.

Industry-relative metrics may be displayed as supplementary information or tested as alternative valuation features, but should not automatically override superior absolute performance.

### Structural accounting exceptions

Create separate financial models where the underlying accounting and business models are genuinely different:

- Banks.
- NBFCs.
- Insurance companies.
- Other specialized financial businesses where necessary.

For example, debt-to-equity, operating cash flow and ROCE cannot be interpreted for a bank in the same way as a manufacturing company.

This separation is an accounting necessity, not a sector allocation preference.

Avoid unnecessary industry-specific models for every ordinary non-financial industry unless historical evidence demonstrates a clear benefit.

---

# 8. Feature-level percentile scoring

We want to investigate calculating each individual financial feature using percentiles.

For example:

- ROCE percentile.
- ROE percentile.
- Debt-to-equity percentile.
- Interest coverage percentile.
- CFO/PAT percentile.
- EPS growth percentile.
- Sales growth percentile.
- PE percentile.
- Relative strength percentile.

Each feature should receive a normalized score from 0 to 100.

For a higher-is-better feature:

Feature score = 100 × percentile rank.

For a lower-is-better feature:

Feature score = 100 × (1 − percentile rank).

Percentile rank must be expressed between 0 and 1 in these formulas.

Use a documented tie-handling methodology, such as average ranks, and define behavior for small sample sizes.

For example:

- Higher ROCE is generally better.
- Higher ROE is generally better.
- Higher interest coverage is generally better.
- Lower debt-to-equity is generally better.
- Lower positive PE may be better, subject to business quality.
- Higher sustainable EPS growth is generally better.

Do not assume every feature has a simple linear or monotonic relationship with future performance.

Some metrics may have:

- Optimal ranges.
- Diminishing returns.
- Nonlinear relationships.
- Invalid values.
- Context-dependent interpretations.

Investigate these relationships empirically.

Percentiles must be calculated using only eligible companies and information available on the historical scoring date.

---

# 9. Problem with pure percentile scoring

Pure percentile scoring can produce misleading results.

For example, suppose five companies have ROCE values of:

- 8%.
- 6%.
- 4%.
- 2%.
- 1%.

The company with 8% ROCE could receive a very high percentile despite having weak absolute profitability.

Being better than financially weak businesses does not necessarily make a company financially strong.

Therefore, test the following methodologies independently for each score:

### Model A: Absolute scoring

Use predefined financial benchmarks.

### Model B: Pure percentile scoring

Use feature-level percentile ranks.

### Model C: Hybrid scoring

Combine relative percentile scores with absolute financial scores.

For example:

Feature score = 70% relative percentile + 30% absolute score.

### Model D: Percentile scoring with absolute quality gates

Use percentiles, but apply score caps or disqualification rules for critically weak financial metrics.

### Model E: Historically optimized feature weights

Use constrained statistical optimization.

### Model F: Machine-learning-assisted feature research

Use machine learning to investigate predictive relationships and feature importance.

Do not automatically use machine learning as the final production scoring model.

The production system should remain interpretable and explainable.

Test different relative-versus-absolute scoring weights, including:

- 100:0.
- 90:10.
- 80:20.
- 70:30.
- 60:40.
- 50:50.
- 0:100.

Do not assume that the same scoring methodology is optimal for all four scores.

Durability may require stronger absolute benchmarks, whereas momentum may benefit more from relative ranking.

---

# 10. Durability score

Durability should measure financial strength, business quality, profitability, financial resilience and cash flow reliability.

It should not directly reward high revenue or earnings growth.

A mature business growing at 5% can still have exceptional durability.

Investigate the following candidate features:

| Feature | Initial hypothesis weight |
|---|---:|
| Latest ROCE | 15% |
| Three-year average ROCE | 10% |
| ROE | 10% |
| Debt-to-equity | 10% |
| Interest coverage ratio | 10% |
| Three-year cumulative CFO/PAT | 15% |
| Free cash flow consistency | 10% |
| Operating margin stability | 10% |
| Working capital efficiency | 5% |
| Profitability consistency | 5% |

These weights are starting hypotheses only.

Also investigate:

- Five-year average ROCE.
- Five-year average ROE.
- ROIC.
- Net debt/EBITDA.
- Debt repayment capacity.
- Cash reserves.
- Cash conversion cycle.
- Receivable days.
- Inventory days.
- Payable days.
- Operating cash flow consistency.
- Cumulative five-year operating cash flow.
- Cash flow volatility.
- Earnings quality.
- Accrual ratios.
- Equity dilution.
- Profit margin consistency.
- Financial leverage.
- Return on incremental invested capital.
- Historical loss frequency.
- Financial distress indicators.

Do not include every feature merely because it is available.

Identify redundant features and remove those that do not improve out-of-sample performance.

### Example absolute ROCE benchmarks

- Negative ROCE: very weak.
- 0–10%: weak.
- 10–15%: moderate.
- 15–20%: good.
- 20–25%: strong.
- Above 25%: exceptional.

These are illustrative benchmarks and must be validated.

### Cash flow quality

Calculate:

Three-year cumulative CFO/PAT = Sum of operating cash flow over three years ÷ Sum of net profit over three years.

Test whether CFO/PAT above 80% or 100% provides useful discrimination.

Handle negative or near-zero denominators explicitly.

Do not interpret invalid ratios as excellent financial performance.

---

# 11. Valuation score

Valuation should answer:

Is the company reasonably priced relative to its earnings, cash flows, growth and historical valuation?

Investigate:

| Feature | Initial hypothesis weight |
|---|---:|
| Current PE versus three-year median PE | 20% |
| Current PE versus five-year median PE | 15% |
| PEG ratio | 20% |
| EV/EBITDA | 15% |
| Free cash flow yield | 10% |
| PE relative to comparable businesses | 10% |
| Price-to-book adjusted for ROE | 10% |

These weights are not finalized.

Also investigate:

- Earnings yield.
- EV/EBIT.
- Price-to-sales.
- Price-to-operating-cash-flow.
- Historical valuation percentile.
- Historical valuation discount.
- Normalized earnings valuation.
- Through-cycle earnings valuation.
- Valuation relative to sustainable growth.

Historical valuation is particularly important.

For example, if a company historically traded at a median PE of 40 and currently trades at 25, investigate whether this represents a genuine opportunity or deteriorating fundamentals.

A falling PE should not automatically receive a high valuation score.

### Mandatory safeguards

- Negative PE must not be treated as cheap.
- Negative PEG must not be treated as attractive.
- Temporarily inflated earnings must be identified.
- Exceptional income must be normalized where possible.
- Cyclical earnings peaks must be considered.
- Near-zero denominators must be handled.
- Historical PE must be calculated using earnings publicly available at that time.

Valuation should remain independent of Durability and Growth.

Where valuation features mathematically require growth, such as PEG, document that dependency clearly.

Do not directly add the Growth score into the Valuation score.

---

# 12. Momentum score

Momentum should measure individual stock strength and technical trend quality.

It should not depend on whether the stock's sector is currently leading or lagging.

Investigate:

| Feature | Initial hypothesis weight |
|---|---:|
| Price above 200 DMA | 20% |
| Rising 200 DMA | 15% |
| Relative strength versus Nifty 50 | 20% |
| Stage-2 trend structure | 15% |
| Six-month relative performance | 10% |
| Volume accumulation | 10% |
| Distance from 52-week high | 10% |

Also investigate:

- One-month relative strength.
- Three-month relative strength.
- Six-month relative strength.
- Twelve-month relative strength.
- Risk-adjusted momentum.
- Momentum consistency.
- Relative strength line near highs.
- Distance from all-time high.
- Price consolidation.
- Breakout strength.
- Volume expansion.
- Accumulation indicators.
- Volatility contraction.
- Moving average alignment.
- Moving average slope.
- Drawdown from recent highs.

Use the 200-day simple moving average, not EMA.

Test different momentum lookback periods and avoid excessive duplication of correlated price features.

Momentum is primarily intended to help identify entry timing.

A fundamentally exceptional company with low momentum must remain eligible for the fundamental watchlist.

Do not require strong momentum during the initial fundamental screening process.

---

# 13. Growth score

Growth should independently measure sustainable business expansion and earnings compounding potential.

Investigate:

| Feature | Initial hypothesis weight |
|---|---:|
| Three-year sales CAGR | 15% |
| Five-year sales CAGR | 10% |
| Three-year profit CAGR | 15% |
| Three-year EPS CAGR | 15% |
| Five-year EPS CAGR | 10% |
| Latest quarterly sales growth YoY | 10% |
| Latest quarterly profit growth YoY | 10% |
| Growth consistency | 10% |
| Operating profit growth | 5% |

Also investigate:

- Quarterly EPS growth YoY.
- TTM revenue growth.
- TTM EPS growth.
- Earnings acceleration.
- Revenue acceleration.
- Operating profit acceleration.
- Growth consistency across quarters.
- Growth consistency across financial years.
- Organic growth where identifiable.
- Margin expansion.
- Incremental capital efficiency.
- Growth supported by operating cash flow.

Clearly distinguish:

- YoY growth.
- QoQ growth.
- TTM growth.
- Three-year CAGR.
- Five-year CAGR.

Do not confuse these metrics.

### Low-base safeguards

A company growing from ₹1 crore profit to ₹5 crore profit should not automatically receive a superior score to a company growing from ₹100 crore to ₹135 crore.

Investigate:

- Minimum revenue base.
- Minimum earnings base.
- Normalized earnings.
- Exceptional income adjustments.
- Growth caps.
- Growth consistency.
- Absolute revenue and earnings expansion.
- Acquisition-driven growth.
- Equity dilution.
- Turnaround-specific treatment.

Extreme growth rates should not dominate the entire score.

For example, test whether growth above 30%, 40% or 50% should receive diminishing additional points.

Do not calculate ordinary CAGR when starting earnings are negative or zero. Create a separate turnaround representation.

---

# 14. Independent score calculation

For each of D, V, M and G:

1. Calculate raw financial or technical features.
2. Validate the underlying data.
3. Determine whether the feature is applicable.
4. Handle missing and invalid values.
5. Calculate the feature percentile.
6. Calculate absolute benchmark scores where applicable.
7. Apply the selected feature scoring methodology.
8. Apply validated feature weights.
9. Apply any evidence-supported risk caps.
10. Calculate the independent score out of 100.

General formula:

Independent score = Sum of weighted feature scores ÷ Sum of applicable feature weights.

However, missing-data weight redistribution must not allow companies with incomplete financial disclosures to receive artificially high scores.

Define:

- Minimum feature coverage.
- Mandatory features.
- Missing-data penalties where justified.
- Data confidence levels.
- Non-applicable feature treatment.
- Invalid feature treatment.

Keep data confidence separate from DVMG.

Display the exact reason whenever a score is unavailable or capped.

---

# 15. Governance and data reliability

Maintain separate indicators for:

- Governance risk.
- Financial reporting quality.
- Data confidence.
- Financial statement completeness.
- Liquidity risk.

Investigate flags such as:

- Qualified auditor opinions.
- Auditor resignations.
- Material financial restatements.
- Unexplained cash flow discrepancies.
- Significant promoter pledging.
- Excessive equity dilution.
- Unusual related-party transactions.
- Regulatory or insolvency concerns.

Only generate flags where reliable supporting data exists.

Do not fabricate governance findings.

Do not classify a company as fraudulent merely because a financial metric is unusual.

Serious verified issues may justify exclusion, but the rules must be explicit.

---

# 16. Historical backtesting objective

The backtest is the most important part of this project.

We do not want to arbitrarily assign weights to financial metrics.

We want historical evidence to determine:

- Which features are predictive.
- Which features are redundant.
- Which features identify future multibaggers.
- Which features identify future wealth destroyers.
- Which feature combinations work across different market cycles.
- Which percentile thresholds are effective.
- Whether absolute scoring improves results.
- Whether hybrid scoring improves results.
- Whether hard financial quality gates improve results.
- How many companies we can eliminate without missing too many future multibaggers.

The target historical period is ideally 10–15 years, subject to verified data availability.

Include multiple market environments:

- Economic slowdowns.
- Broad bull markets.
- Small-cap corrections.
- COVID crash.
- Post-COVID recovery.
- Sector rotation.
- Small-cap and mid-cap rallies.
- Recent market conditions.

Do not claim 15-year coverage unless the actual data supports it.

---

# 17. Point-in-time data requirements

This is non-negotiable.

At every historical scoring date, use only information that was publicly available at that time.

For example:

If March 2021 financial results were published in May 2021, those results cannot be used to calculate a score on 1 April 2021.

Store:

- Financial period start.
- Financial period end.
- Original announcement date and time.
- Original financial values.
- Subsequent revisions.
- Revision publication dates.
- Consolidated or standalone classification.
- Data source.
- Source filing reference.
- Data ingestion timestamp.

Do not confuse the financial period ending date with the announcement date.

Do not use today's restated financial figures retrospectively if the original values were different.

Use original announcement dates and realistic execution timing.

If a result is published after market hours, ensure the strategy cannot trade on that information before the next eligible trading session.

---

# 18. Historical stock universe

Use actual historical Nifty 500 and Nifty 750 constituents wherever possible.

Do not take today's index constituents and retrospectively backtest them as if they were historical members.

Include:

- Companies subsequently removed from indices.
- Delisted companies.
- Bankrupt companies.
- Merged companies.
- Suspended companies.
- Historical wealth destroyers.
- Companies that changed names or symbols.

Use permanent company identifiers where possible.

Handle corporate actions:

- Stock splits.
- Bonus issues.
- Rights issues.
- Dividends.
- Mergers.
- Demergers.
- Symbol changes.
- Delisting proceeds.

If complete historical constituent data is unavailable, clearly disclose the limitation and quantify the resulting universe coverage.

Do not silently substitute today's constituents.

---

# 19. Backtest individual features first

Before building final DVMG scores, study every candidate feature independently.

For example:

Divide the eligible stock universe into percentile groups:

- 0–20.
- 20–40.
- 40–60.
- 60–80.
- 80–100.

Also test deciles where sample sizes permit.

For each feature and percentile group, calculate:

- Average forward returns.
- Median forward returns.
- One-year returns.
- Three-year returns.
- Five-year returns.
- Multibagger frequency.
- Wealth destruction frequency.
- Maximum drawdown.
- Benchmark-relative returns.
- Return distribution.
- Sample size.
- Statistical confidence.
- Stability across market cycles.

Determine whether the relationship is:

- Monotonic.
- Nonlinear.
- U-shaped.
- Unstable.
- Statistically insignificant.
- Dependent on other features.

Do not assume that higher ROCE, lower PE or higher growth always produces better subsequent stock returns.

Test the evidence.

---

# 20. Feature correlation and redundancy

Perform correlation and redundancy analysis.

Examples of potentially overlapping features:

- ROCE and ROIC.
- ROE and ROCE.
- Profit growth and EPS growth.
- Three-year and five-year growth.
- Three-month and six-month momentum.
- Historical PE discount and PE percentile.

Use appropriate methods such as:

- Spearman correlation.
- Pearson correlation where appropriate.
- Feature clustering.
- Ablation testing.
- Permutation importance.
- Information coefficient analysis.
- Conditional feature analysis.

Remove or reduce the weights of redundant features.

A financial characteristic should not receive excessive influence simply because it can be expressed using multiple similar ratios.

---

# 21. Define future multibaggers

Test multiple forward-return categories.

| Category | Three-year CAGR required | Five-year CAGR required |
|---|---:|---:|
| 2-bagger | 26.0% | 14.9% |
| 3-bagger | 44.2% | 24.6% |
| 5-bagger | 71.0% | 38.0% |
| 10-bagger | 115.4% | 58.5% |

Analyze:

- One-year exceptional performers.
- Three-year multibaggers.
- Five-year multibaggers.
- Benchmark-relative compounders.
- Companies delivering strong returns with controlled drawdowns.

Distinguish between:

- Stocks reaching a multibagger price at any point during the period.
- Stocks retaining multibagger returns at the end of the period.
- Returns achievable under our actual entry and exit rules.

Do not assume that a temporary intraperiod price spike represents an achievable strategy return.

Also study companies that subsequently lost:

- 30% or more.
- 50% or more.
- 70% or more.

Include permanent capital loss where identifiable.

---

# 22. Primary model evaluation metrics

The most important evaluation metric is multibagger capture relative to shortlist size.

Calculate:

### Universe elimination rate

Rejected companies ÷ Total eligible companies.

### Multibagger capture rate

Future multibaggers shortlisted ÷ Total future multibaggers in the universe.

### Shortlist success rate

Future multibaggers shortlisted ÷ Total shortlisted companies.

### Multibagger concentration improvement

Shortlist multibagger frequency ÷ Original universe multibagger frequency.

### Wealth destroyer elimination rate

Rejected future wealth destroyers ÷ Total future wealth destroyers.

Also calculate:

- False positives.
- False negatives.
- Precision.
- Recall.
- Precision-recall curves.
- Maximum drawdown.
- Benchmark-relative returns.
- Turnover.
- Transaction costs.
- Liquidity-adjusted strategy performance.

### Hypothetical example

Total Nifty 500 stocks: 500.

Actual future multibaggers: 50.

Our shortlisted stocks: 80.

Future multibaggers captured: 40.

Results:

- Universe elimination: 84%.
- Multibagger capture: 80%.
- Shortlist success rate: 50%.
- Original multibagger frequency: 10%.
- Multibagger concentration improvement: 5x.

This is an illustrative example, not an actual historical result.

---

# 23. Research targets

Investigate whether we can achieve:

- Elimination of approximately 80–90% of the original universe.
- Retention of approximately 50–100 companies from Nifty 500.
- Multibagger capture above 75%.
- Wealth destroyer elimination above 90%.
- Meaningful improvement over random selection.
- Meaningful improvement over simple financial screeners.
- Stable results across multiple market cycles.

These are ambitious research targets.

Do not optimize excessively merely to reach these numbers.

If the data shows that these targets are unrealistic, report the actual achievable trade-off.

Test shortlist sizes of:

- 25 stocks.
- 50 stocks.
- 75 stocks.
- 100 stocks.
- 125 stocks.
- 150 stocks.

Create a capture-versus-elimination curve.

We want to understand how many future multibaggers are lost as the shortlist becomes smaller.

---

# 24. Independent scoring optimization

Optimize each score independently.

Do not use a combined DVMG score even during production ranking.

### Durability optimization

Evaluate whether higher Durability scores predict:

- Financial resilience.
- Profitability consistency.
- Lower financial distress.
- Lower permanent capital loss.
- Better downside protection.

### Valuation optimization

Evaluate whether higher Valuation scores predict:

- Better subsequent returns.
- Lower valuation-related drawdowns.
- Improved entry attractiveness.
- Reduced value-trap exposure.

### Momentum optimization

Evaluate whether higher Momentum scores predict:

- Trend continuation.
- Better entry timing.
- Relative outperformance.
- Successful breakouts.

### Growth optimization

Evaluate whether higher Growth scores predict:

- Future earnings compounding.
- Revenue expansion.
- Sustainable profit growth.
- Higher multibagger frequency.

After independent optimization, test combinations of score thresholds.

For example:

D ≥ 70 AND G ≥ 75.

Or:

D ≥ 75 AND G ≥ 80 AND V ≥ 60.

These are screening rules, not a composite score.

---

# 25. Avoid overfitting and data leakage

Use chronological training, validation and testing.

Implement:

- Walk-forward validation.
- Out-of-sample testing.
- Purged time-series validation where necessary.
- Embargo periods where forward-return windows overlap.
- Market-cycle-specific testing.
- Robustness testing.
- Sensitivity analysis.
- Bootstrap confidence intervals where appropriate.

Never optimize on the entire historical dataset and report the same dataset as independent validation.

For three-year and five-year outcomes, ensure that the complete forward-return period has elapsed.

Recent observations without complete forward outcomes must be excluded from those specific outcome tests.

Do not repeatedly tune the model using the final holdout dataset.

Prefer simple, interpretable models if they perform similarly to more complex models.

---

# 26. Screening and watchlist architecture

Maintain separate watchlists.

### Fundamental watchlist

Objective: Identify approximately 50–100 high-potential businesses.

Initial research thresholds:

- Durability ≥ 65.
- Growth ≥ 65.
- No mandatory momentum requirement.

### Opportunity watchlist

Objective: Identify fundamentally strong companies at reasonable valuations.

Initial research thresholds:

- Durability ≥ 70.
- Growth ≥ 70.
- Valuation ≥ 60.

### Entry watchlist

Objective: Identify technically confirmed opportunities.

Initial research thresholds:

- Strong Durability.
- Strong Growth.
- Acceptable Valuation.
- Strong Momentum.
- Stage-2 confirmation or validated breakout.

These thresholds and watchlist sizes are not finalized.

Allow the user to customize them.

Also support separate strategies:

- Quality growth.
- Growth at reasonable price.
- Early accumulation.
- Quality value.
- Stage-2 breakout.
- ATH breakout.
- Turnaround.
- Sector divergence.

A stock should not be rejected from the fundamental watchlist merely because its momentum is currently weak.

---

# 27. Sector divergence screener

Build a separate sector divergence research feature.

Compare individual stock strength against:

- Nifty 50.
- Its own sector.
- Broader eligible stock universe.

Possible classifications:

| Stock RRG | Sector RRG | Interpretation |
|---|---|---|
| Leading | Leading | Sector tailwind |
| Leading | Lagging | Exceptional individual strength |
| Leading | Weakening | Potential company-specific opportunity |
| Improving | Lagging | Potential early opportunity |
| Lagging | Leading | Individual underperformance |
| Lagging | Lagging | Broad weakness |

Backtest whether stocks demonstrating strength despite weak sectors subsequently outperform.

Do not assume the divergence is automatically bullish.

Sector divergence should remain an independent research indicator and must not alter the four DVMG scores.

---

# 28. Integration with existing investment strategy

Our broader research workflow is:

1. Identify the eligible stock universe.
2. Calculate four independent DVMG scores.
3. Create fundamental watchlists.
4. Investigate business quality and growth drivers.
5. Evaluate valuation.
6. Examine market regime and sector context.
7. Examine individual stock relative strength.
8. Identify accumulation or Stage-2 entry.
9. Identify ATH breakout opportunities.
10. Apply the 200-day simple moving average exit framework.

Backtest the fundamental scoring engine independently from the technical execution strategy.

Then test their combination.

We want to know separately:

- Whether DVMG identifies good businesses.
- Whether Stage-2 improves entry timing.
- Whether the 200 DMA exit improves risk-adjusted performance.
- Whether RRG provides additional predictive value.

Do not confuse fundamental stock selection performance with trading strategy performance.

---

# 29. Data acquisition strategy

The biggest challenge is reliable point-in-time historical financial data.

We want to minimize expenditure.

Investigate the following sources:

### Primary free sources

- NSE corporate financial filings.
- NSE integrated filings.
- BSE financial results.
- Original XBRL filings.
- Company annual reports.
- Exchange corporate announcements.
- Historical index constituent archives.

### Secondary sources

- Screener.in.
- Trendlyne.
- Yahoo Finance.

Use secondary sources for verification or supplementary data where their terms permit.

Do not assume that currently displayed historical financial statements are point-in-time accurate.

### Paid data alternatives

- DalalOS.
- IndianAPI.
- EODHD.
- CMIE Prowess/ProwessDX.
- Capitaline.
- Ace Equity.

Our preference is to avoid expensive institutional subscriptions unless genuinely necessary.

Investigate whether a one-time historical data dump is available.

---

# 30. DalalOS investigation

DalalOS appears to be a promising low-cost candidate based on its published documentation.

Website:

https://dalalos.in/

Point-in-time fundamentals documentation:

https://dalalos.in/data-api/point-in-time-fundamentals

Historical index constituents documentation:

https://dalalos.in/data-api/historical-index-constituents

REST API documentation:

https://dalalos.in/docs/rest-api/financials-and-peers

MCP endpoint:

https://mcp.dalalos.in/mcp

Historical published pricing discussed:

- Free: 500 monthly credits.
- Plus: approximately ₹199/month.
- Pro: approximately ₹699/month.
- Pro: approximately 20,000 monthly credits.

There have been inconsistencies across published pricing pages.

Verify the latest official pricing, credits, plan limits and actual checkout terms.

Do not assume the above pricing remains accurate.

### Reported capabilities to verify

- Historical annual financial statements.
- Historical quarterly financial statements.
- Balance sheets.
- Cash flow statements.
- Consolidated financial statements.
- Historical stock prices.
- Historical valuation.
- Shareholding data.
- Corporate actions.
- Historical index membership.
- Original financial filing dates.
- Financial statement version history.
- REST API.
- MCP server.

### Point-in-time fields to investigate

- period_end.
- filed_at.
- first_seen_at.
- revision_kind.
- changed.

Determine whether these fields allow us to reconstruct exactly what financial information was publicly available on a given historical date.

Do not assume that a revision-history endpoint automatically provides complete historical point-in-time data.

### Known potential limitations to verify

- Maximum financial history may be capped at ten years.
- Actual historical coverage may be shorter.
- Historical valuation coverage may be limited.
- Market-cap history may be limited.
- Long daily price requests may return weekly observations.
- Historical returns may exclude dividends.
- Financial revision history may contain only changed values.
- Delisted companies may have incomplete coverage.
- Some NSE-only companies may have incomplete financial statements.
- Historical index membership may have limited coverage.
- Data storage and redistribution may be restricted.

The previously discussed estimate of approximately 19,600 credits for an initial 750-company dataset is only a rough hypothesis.

Recalculate actual API credit requirements using verified documentation and pilot API calls.

Include:

- Pagination.
- Retries.
- Historical financial versions.
- Daily price windows.
- Missing-data recovery.
- Historical constituent changes.
- Corporate actions.
- Additional companies that were historical index members.

### REST API versus MCP

Use REST API for bulk historical data acquisition and reproducible data pipelines.

Use MCP for interactive research and exploratory queries where appropriate.

Do not assume MCP is the most efficient method for bulk historical data collection.

---

# 31. DalalOS pilot before purchasing

Start with a free account or publicly accessible sample data.

Test the following companies:

| Company | Reason |
|---|---|
| Apar Industries | Historical multibagger |
| KEI Industries | Consistent growth |
| Polycab | Growth and valuation |
| TCS | Mature quality business |
| HDFC Bank | Banking accounting |
| Bajaj Finance | NBFC accounting |
| Tata Steel | Cyclical business |
| Suzlon | Turnaround business |
| Yes Bank | Historical wealth destruction |
| DHFL | Delisted company coverage |

Expand the pilot to approximately 20 companies if required.

For each company, verify:

- Earliest available financial year.
- Earliest available quarterly results.
- Financial statement completeness.
- Original announcement dates.
- Original financial values.
- Revision history.
- Historical balance sheets.
- Historical cash flow statements.
- Historical daily prices.
- Corporate actions.
- Historical market capitalization reconstruction.
- Historical index membership.
- Data accuracy against original exchange filings.
- Missing-data frequency.
- API credit consumption.

Do not purchase a paid plan without first reporting the pilot findings and obtaining authorization for expenditure.

If API credentials are required, tell me exactly which credentials are needed and how to configure them securely.

Never expose API keys in frontend code, logs or Git repositories.

---

# 32. Data infrastructure

Prefer a low-cost, open-source architecture.

Candidate stack:

- Python.
- Pandas or Polars.
- NumPy.
- SciPy.
- DuckDB.
- Parquet.
- PostgreSQL where necessary.
- Arelle for XBRL processing.
- PyMuPDF for PDF extraction where appropriate.
- Scikit-learn.
- LightGBM or XGBoost for research experiments.
- VectorBT or a custom backtesting engine.

Inspect the existing RRG platform before selecting technologies.

Reuse the existing architecture wherever practical.

Avoid unnecessary infrastructure and recurring expenses.

### Data pipeline

1. Collect raw data.
2. Preserve original source records.
3. Normalize financial statements.
4. Resolve company identifiers.
5. Store historical filing dates.
6. Preserve revisions.
7. Validate financial values.
8. Calculate financial features.
9. Generate point-in-time snapshots.
10. Calculate feature percentiles.
11. Calculate independent scores.
12. Run historical backtests.
13. Store research results.
14. Integrate validated scores into the existing dashboard.

The pipeline must be reproducible, incremental and auditable.

---

# 33. Raw financial data requirements

Collect raw financial statements rather than relying entirely on precomputed ratios.

### Profit and loss

- Revenue.
- Operating profit.
- EBITDA.
- EBIT.
- Interest expense.
- Depreciation.
- Tax expense.
- Net profit.
- EPS.
- Exceptional items.

### Balance sheet

- Total assets.
- Total liabilities.
- Shareholders' equity.
- Total debt.
- Cash and cash equivalents.
- Inventory.
- Receivables.
- Payables.
- Fixed assets.
- Capital employed.
- Shares outstanding.

### Cash flow

- Operating cash flow.
- Investing cash flow.
- Financing cash flow.
- Capital expenditure.
- Dividend payments.
- Free cash flow.

### Market data

- Daily OHLCV.
- Adjusted prices.
- Corporate actions.
- Historical shares outstanding.
- Historical market capitalization.
- Historical index constituents.
- Benchmark prices.

Maintain clear definitions and units.

Handle Indian financial reporting units correctly, including rupees, lakhs, crores and millions.

Avoid mixing consolidated and standalone financial statements without explicit rules.

---

# 34. Data validation

Data quality is more important than the quantity of data collected.

Validate:

- Balance sheet consistency.
- Financial statement units.
- Duplicate records.
- Missing periods.
- Consolidated versus standalone classification.
- Quarterly versus annual values.
- Cumulative quarterly reporting.
- Restatements.
- Corporate actions.
- Extreme financial values.
- Impossible ratios.
- Near-zero denominators.
- Missing announcement dates.
- Suspicious price discontinuities.

Cross-check representative financial records against original exchange filings.

Create a data coverage report showing:

- Coverage by year.
- Coverage by company.
- Coverage by feature.
- Coverage by financial statement type.
- Coverage by original announcement date.
- Coverage by revision history.
- Historical universe completeness.

Do not fabricate missing financial data.

Do not silently fill missing financial values with zero.

Document every material assumption.

---

# 35. Compare against baseline strategies

Our model must demonstrate improvement over simple alternatives.

Compare against:

- Random stock selection of the same shortlist size.
- Nifty 500 benchmark.
- Simple high-ROCE screeners.
- Simple high-ROE screeners.
- Simple high-EPS-growth screeners.
- Simple low-PE screeners.
- Equal-weighted feature percentiles.
- Momentum-only screeners.
- Basic quality-and-growth screeners.
- Trendlyne DVM where legally accessible historical scores are available.

Do not use today's Trendlyne scores as if they were historical scores.

If historical Trendlyne DVM scores are unavailable, explicitly state that a historical comparison cannot be completed.

Current-data comparison can be performed separately.

---

# 36. Dashboard requirements

After the scoring methodology is validated, integrate it into our existing RRG platform.

Display:

- Durability score.
- Valuation score.
- Momentum score.
- Growth score.
- Market capitalization.
- Annual revenue.
- Stock RRG.
- Sector RRG.
- Stage-2 status.
- ATH breakout status.
- Data confidence.
- Governance risk flags.

The dashboard must allow independent filtering and sorting by each score.

When clicking a score, show:

- Raw financial feature.
- Actual financial value.
- Feature percentile.
- Absolute benchmark score.
- Final feature score.
- Feature weight.
- Contribution to the independent score.
- Data source.
- Financial reporting period.
- Announcement date.
- Missing-data status.
- Reason for any score cap or penalty.

For example:

Durability: 85/100.

Show exactly how every feature contributed to that score.

Also provide:

- Historical DVMG score charts.
- Score changes over time.
- Financial feature trends.
- Percentile distribution.
- Historical valuation distribution.
- Backtest performance.
- Multibagger capture statistics.
- False-positive analysis.
- Missed multibagger analysis.
- Sector divergence analysis.
- Watchlist creation.
- Custom score thresholds.

The interface should be clean, premium and research-oriented.

Avoid redundant information.

Do not display an overall combined DVMG score.

---

# 37. Development roadmap

## Phase 0: Existing platform audit

Inspect the existing repository, architecture, data sources and implemented screeners.

Identify what can be reused.

Do not rebuild existing functionality unnecessarily.

## Phase 1: Data feasibility research

Investigate DalalOS and free exchange sources.

Verify pricing, API limits, historical coverage, licensing and point-in-time capabilities.

## Phase 2: Pilot dataset

Collect data for 10–20 representative companies.

Validate against original financial filings.

## Phase 3: Historical database

Build a reproducible point-in-time data pipeline.

Expand to a historical Nifty 100 universe first if necessary.

Then expand to Nifty 500 and Nifty 750.

## Phase 4: Feature engineering

Calculate and validate candidate financial and technical features.

## Phase 5: Individual feature research

Evaluate predictive relationships, percentile distributions and forward returns.

## Phase 6: Feature selection

Identify redundant and weak features.

Select robust candidate features for each independent score.

## Phase 7: Scoring experiments

Compare absolute, percentile, hybrid and quality-gated models.

## Phase 8: Multibagger capture optimization

Evaluate different score thresholds and shortlist sizes.

## Phase 9: Wealth destruction research

Identify features and combinations associated with severe losses.

## Phase 10: Out-of-sample validation

Perform chronological and walk-forward testing.

## Phase 11: Technical strategy integration

Test Stage-2 entries, ATH breakouts, RRG context and 200 DMA exits.

## Phase 12: Dashboard integration

Implement the validated DVMG engine in the existing platform.

## Phase 13: Production maintenance

Implement incremental data updates, score recalculation, monitoring and data quality checks.

---

# 38. Required research deliverables

Provide the following:

1. Existing platform architecture audit.
2. Data source feasibility report.
3. DalalOS API capability and pricing verification.
4. Historical data coverage report.
5. Data acquisition cost estimate.
6. Point-in-time data validation report.
7. Historical universe completeness report.
8. Financial feature definitions and formulas.
9. Feature-level percentile methodology.
10. Individual feature predictive-power report.
11. Feature correlation and redundancy report.
12. Independent Durability scoring research.
13. Independent Valuation scoring research.
14. Independent Momentum scoring research.
15. Independent Growth scoring research.
16. Comparison of alternative scoring methodologies.
17. Multibagger capture versus shortlist-size analysis.
18. Wealth destroyer elimination analysis.
19. Missed multibagger analysis.
20. Market-cap neutrality analysis.
21. Sector neutrality and divergence analysis.
22. Out-of-sample validation results.
23. Final recommended feature weights and score thresholds.
24. Explainable scoring methodology documentation.
25. Dashboard integration plan.
26. Automated data update architecture.
27. Known limitations and unresolved issues.

Store research outputs, datasets, configuration files and reproducible scripts in clearly organized project directories.

---

# 39. Non-negotiable operating principles

- No fabricated data.
- No fabricated backtest results.
- No unsupported claims.
- No look-ahead bias.
- No silent survivorship bias.
- No combined DVMG score.
- No arbitrary market-cap scoring advantage.
- No sector RRG-based exclusion.
- No unnecessary industry classification bias.
- No hidden scoring methodology.
- No arbitrary final feature weights.
- No excessive overfitting.
- No silent missing-data assumptions.
- No expensive subscriptions without approval.
- No unnecessary rebuilding of existing functionality.
- No violation of data provider access restrictions or licensing terms.
- No presenting hypothetical results as actual results.

If a requirement cannot be completed because of missing data, explain exactly what is missing, why it matters and what alternatives exist.

Do not lower research standards merely to complete the project faster.

---

# 40. Immediate instructions

Do not immediately build the complete scoring engine using the hypothetical weights in this prompt.

Start by:

1. Inspecting our existing RRG platform repository.
2. Understanding the existing data infrastructure.
3. Verifying DalalOS's current official API documentation.
4. Verifying its pricing and credit system.
5. Investigating its historical point-in-time financial coverage.
6. Investigating historical Nifty 500 and Nifty 750 constituent availability.
7. Checking whether original financial filings and revisions can be reconstructed.
8. Identifying missing data that must be obtained from NSE/BSE.
9. Designing the pilot data acquisition process.
10. Preparing a detailed implementation and research plan.

Proceed with reversible research and development tasks without repeatedly requesting approval.

Ask for my input only when genuinely necessary, such as missing API credentials, paid subscriptions, material architectural decisions or actions with significant consequences.

Maintain a persistent project progress document containing:

- Completed tasks.
- Current tasks.
- Pending tasks.
- Verified findings.
- Research assumptions.
- Data limitations.
- Technical blockers.
- Next actions.

Our ultimate objective is to build an evidence-driven Indian equity research engine capable of eliminating approximately 80–90% of unsuitable stocks while retaining as many future multibaggers as possible.

The four independent DVMG scores should become the fundamental and technical intelligence layer of our existing investment research platform.

Let historical evidence determine the final model, not our initial assumptions.