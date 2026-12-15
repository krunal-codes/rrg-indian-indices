# Saved Stocks: Analyze with ChatGPT

User selected this workflow on December 13, 2026: use their existing ChatGPT account and connected Screener.in MCP. No embedded paid API connection was requested or configured.

## How to use

1. Open Saved Stocks and click **Analyze with ChatGPT** for a stock.
2. Review/edit the prepared prompt if needed, then click **Copy prompt**.
3. Click **Open ChatGPT**, paste the prompt into a chat with Screener.in MCP available, and send it.

The dashboard prepares a request, not an AI verdict. It does not automatically submit a ChatGPT message or claim MCP analysis has already run. Clipboard failure offers manual selection/copy of the editable prompt. The destination is https://chatgpt.com/ without stock data embedded in its URL.

## What the prompt contains

- Only the selected stock, its actual current Stage and price-source date, daily 200-SMA chart observation, days above SMA, and recent observed volume spike if available.
- Both weekly and monthly stock and sector RRG-style context, real benchmarks, series dates, short-window/partial status and selected dashboard timeframes. Missing rotation is unavailable; no Nifty 50 fallback is invented. A saved stock may have left Stage 2.
- Dated Screener positive-card evidence, explicitly labelled as a partial shortlist rather than a full financial review. Separate Trendlyne DVM scores, if available, retain provider attribution, retrieval date and freshness status; they are not fundamental evidence.
- Instructions to use the connected Screener.in MCP to verify financial statements, source-reported TTM sales/profit growth, current P/E, business-appropriate profitability/returns/debt/cash flow, FII/DII and promoter holdings, pledges/dilution, exceptional income/tax effects and material red flags. Fundamentals remain Screener-only under FUNDAMENTALS_DATA_POLICY.md.

The prompt requests source dates, periods, consolidated/standalone basis and unavailable-data disclosures. It preserves Screener-reported growth definitions rather than reconstructing growth from rounded quarterly PAT. It instructs slow requests (10/minute maximum, six-second spacing) and respect for provider cooldowns. This handoff does not control ChatGPT's tool scheduler; the dashboard's own collector independently enforces its persistent quota.

## Requested output

A roughly 250-word research triage: Investigate further / Watch / Caution / Insufficient data; key source TTM growth and valuation figures; strongest verified positives and material red flags; sector/stock/Stage relationship; upside conditions and thesis invalidation; evidence confidence, missing facts and direct Screener links. No guaranteed returns, invented price targets or unsupported probabilities. Volume spikes are not proof of institutional buying, and holding changes are not verified trading flows.

## Implementation

Prompt template and context builder: `src/data/stockAnalysisPrompt.ts`. Handoff UI: `src/components/StockAnalysisButton.tsx`, rendered only in Saved Stocks by `Stage2View.tsx`. The prompt is frozen when the dialog opens; later cache polling does not silently replace text under review. Other saved stocks are excluded. Tests cover current Stage 3, real benchmarks, partial rotation, source rules and stock-context isolation.
