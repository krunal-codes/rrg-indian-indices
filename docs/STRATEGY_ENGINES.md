# Independent Strategy Engines: VLRT & Bandhan GARP (V1 Research Hypotheses)

> **Disclosure:** Both strategies are transparent, rules-based V1 research hypotheses inspired by published frameworks—not replicas of any AMC's proprietary algorithm or actual manager decisions. Scores do not guarantee future returns.

## 1. Architecture & File Paths

- **Core & Portfolio Simulator**: `scripts/strategy_common.py`
  - Versioned configs: `config/vlrt_strategy.json`, `config/bandhan_strategy.json`
  - SQLite persistence: `data/strategies/strategies.db` (`daily_signal_history`, `portfolio_state`, `portfolio_positions`, `portfolio_trades`)
- **Screener.in Consolidated Parser**: `scripts/screener_fundamentals.py`
  - Parses `data/business-fundamentals/raw/*.html.gz` into `data/strategies/fundamentals_parsed.db`
  - Enforces consolidated-only statements, undefined growth when denominator ≤ 0, separate `qTurnaroundFlag`, YoY quarterly comparisons, and point-in-time `as_of_date` slicing (45-day quarterly / 60-day annual conservative lag when exchange filing dates are absent).
- **Quant-Inspired VLRT Engine**: `scripts/vlrt_engine.py`
- **Bandhan-Inspired GARP Engine**: `scripts/bandhan_engine.py` (analyst evidence stored in `data/strategies/analyst_evidence.json`)
- **Point-in-Time Backtest Engine**: `scripts/strategy_backtest.py`
- **Pipeline & API**: `scripts/strategy_pipeline.py`, `scripts/api_server.py`
  - `GET /api/strategies/vlrt`, `/api/strategies/bandhan`, `/api/strategies/comparison`, `/api/strategies/stock?symbol=SYM`, `/api/strategies/config`
  - `POST /api/strategies/refresh`, `/api/strategies/evidence`, `/api/strategies/backtest`
- **Frontend UI**:
  - `src/components/VlrtStrategyView.tsx`, `src/components/BandhanStrategyView.tsx`
  - `src/components/StrategyDetailModal.tsx`, `src/components/StrategyComparisonPanel.tsx`
  - `src/types/strategy.ts`, `src/utils/strategyHelpers.ts`

## 2. Shared Technical Rules (`strategy_stage2_v1`)

Implemented as a separate versioned variant so existing `scripts/generate_stage2_stocks.py` (which retains pullback hysteresis) is unchanged:

```python
sma50 = close.rolling(50).mean()
sma150 = close.rolling(150).mean()
sma200 = close.rolling(200).mean()
slope200 = sma200 / sma200.shift(20) - 1
stage2 = (close > sma200) & (close > sma150) & (sma50 > sma150) & (slope200 > 0)
```

- **Pre-Stage 2** (Watchlist only): `close > sma200` (not full Stage 2), or `close` within 5% below `sma200` with improving RS and flattening/rising `sma200`.
- **Early Stage 2**: `stage2` became `True` within the last 30 trading sessions after at least one `False` session, and `close <= 1.15 * sma200`.
- **Mandatory Exit**: First daily close strictly below `sma200` (`close < sma200`; exact equality does not exit). Sets `EXIT_PENDING` and executes at next tradable open (or carries forward if untradeable).

## 3. Exact Strategy Formulas

### VLRT (`vlrt_v1.0`)
- Cross-sectional percentile with average tie-breaking: `100 * (rank_asc - 1) / (N - 1)` (`N >= 10`, else broader peer group; no neutral defaults).
- **V (25%)**: `0.60 * inverse_peer_pct + 0.40 * inverse_own_3y_pct` (P/E for non-financials, P/B for banks/NBFCs, ≥12 month-end PIT observations).
- **L (25%)**: `0.50 * pct(RVOL) + 0.50 * pct(ValueTrend)` where `RVOL = mean(vol[-5:]) / mean(vol[-65:-5])` and `ValueTrend = mean(val[-20:]) / mean(val[-80:-20])`.
- **R (20%)**: `0.50 * market_score + 0.50 * group_score` (`Risk-On=100, Mild Risk-On=75, Neutral=50, Risk-Off=0`; `P1=100, P2=90, P3=75, P4=60, Unclassified=75, Other=0`).
- **T (30%)**: `0.60 * pct(RS12) + 0.40 * pct(Acceleration)` vs Nifty 50 TRI on completed weekly bars (`RS12 > 0, Acceleration > 0`).
- `vlrt_score = 0.25*V + 0.25*L + 0.20*R + 0.30*T`.

### Bandhan GARP (`bandhan_v1.0`)
- **4 Routes**: `GARP Compounder`, `Earnings Acceleration`, `Business Transformation` (requires dated catalyst evidence), `Financial Re-rating` (separate Bank & NBFC tests).
- **5-Dim Quality (0–50)**: Returns on capital (0–10), Growth (0–10), Earnings reliability (0–10), Execution (0–10, analyst-entered), Governance/Cap Alloc (0–10, analyst-entered). `L1 >= 40`, `L2 25–<40`, `L3 < 25`.
- **4-Year Doubling**: `price_multiple = (1 + g)**4 * (exit_mult / current_mult)` across Bear, Base (`>= 2.0x`), and Bull; Bear must be `>= 0.75x`.
- **Ranking**: `0.50 * (quality/50*100) + 0.30 * pct(base_cagr) + 0.20 * pct(roce_or_roe_improvement)`.

## 4. Backtest Results & Known Historical Limitations (2021-01-01 to 2026-12-17)

- **VLRT (T+Stage2 PIT, 20 bps)**: Full CAGR `22.93%`, MaxDD `-31.85%`, Sharpe `0.90` (Rf 6.5%), Dev 2021–2023 CAGR `54.38%`, Eval 2024+ CAGR `-2.64%`, Hit Rate `31.0%`, 2x Captures `21`.
- **VLRT (T+Stage2 PIT, 50 bps)**: Full CAGR `22.60%`, MaxDD `-34.04%`, Sharpe `0.88`.
- **Bandhan GARP (PIT, 20 bps)**: Full CAGR `14.01%`, MaxDD `-22.74%`, Sharpe `0.55`, Dev 2021–2023 CAGR `13.40%`, Eval 2024+ CAGR `14.68%`, Hit Rate `26.3%`, 2x Captures `10`.
- **Stage 2 Only (Baseline)**: Full CAGR `22.18%`, MaxDD `-25.20%`, Sharpe `0.91`.
- **Benchmarks**: `NIFTY_SMALLCAP_250_TRI` CAGR `20.69%` (MaxDD `-26.61%`, Sharpe `0.78`); `NIFTY_50_TRI` CAGR `11.98%` (MaxDD `-16.44%`, Sharpe `0.42`).

### Unavailable Historical Inputs (Recorded Gaps)
1. Historical daily **Open** prices are not stored in `nse_expanded_adj_daily.csv.gz`; historical replay on local cache uses next-session close proxy (OHLC next-open is supported and unit-tested).
2. Historical point-in-time market-cap series is unavailable; current-only market-cap filter was intentionally omitted from historical replay to prevent lookahead leakage.
3. Delisted NSE securities are absent from the local active-symbol price cache.
4. Screener.in `#quarters` retains ~13 trailing quarters (from ~Sep 2023); 2021–2023 Bandhan backtest relies on annual `#profit-loss` / `#ratios` with conservative 60-day lag.
5. Historical analyst qualitative Execution & Governance scores are unavailable historically and omitted from automated replay.

## 5. Verification
- Python tests: `42 passed` (`tests/test_strategy_engines.py`, `tests/test_rrg_math.py`, `tests/test_stage2_conditions.py`, `tests/test_risk_regime_engine.py`, `tests/test_ers_engine.py`).
- TypeScript tests: `82 passed` (`npm test`).
- Production build: `npm run build` (`tsc -b && vite build`) passed.
