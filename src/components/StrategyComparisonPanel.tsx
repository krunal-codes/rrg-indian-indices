import { useEffect, useState } from 'react';
import { readApiJson } from '../data/apiResponse';
import type { ComparisonPayload } from '../types/strategy';
import { STATUS_META, formatInrCr } from '../utils/strategyHelpers';

interface Props {
  onSelectSymbol: (sym: string) => void;
}

export function StrategyComparisonPanel({ onSelectSymbol }: Props) {
  const [data, setData] = useState<ComparisonPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [runningBt, setRunningBt] = useState(false);

  const load = () => {
    setLoading(true);
    fetch('/api/strategies/comparison')
      .then((r) => readApiJson<{ ok: boolean; payload: ComparisonPayload }>(r))
      .then((res) => setData(res.payload))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRunBacktest = async () => {
    setRunningBt(true);
    try {
      const res = await fetch('/api/strategies/backtest', { method: 'POST' });
      const parsed = await readApiJson<{ ok: boolean; payload: ComparisonPayload }>(res);
      setData(parsed.payload);
    } finally {
      setRunningBt(false);
    }
  };

  if (loading && !data) return <div className="strategy-panel">Loading strategy comparison & backtest…</div>;
  if (!data) return null;

  return (
    <div style={{ marginTop: 18, display: 'grid', gap: 14 }}>
      <div className="strategy-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <h4 style={{ margin: 0 }}>Strategy Overlap & Model Portfolio Comparison (As of {data.asOfDate})</h4>
          <button type="button" className="strategy-btn" onClick={handleRunBacktest} disabled={runningBt}>
            {runningBt ? 'Running Backtest…' : 'Re-run Historical Backtest'}
          </button>
        </div>

        <div className="strategy-cards-grid" style={{ marginBottom: 10 }}>
          <div className="strategy-card">
            <div className="strategy-card-label">VLRT Portfolio NAV</div>
            <div className="strategy-card-value">{formatInrCr(data.vlrtPortfolio.navInr)}</div>
            <div className="strategy-card-sub">Cash: {formatInrCr(data.vlrtPortfolio.cashInr)} · Pos: {data.vlrtPortfolio.positionsCount}/{data.vlrtPortfolio.maxPositions}</div>
          </div>
          <div className="strategy-card">
            <div className="strategy-card-label">Bandhan Portfolio NAV</div>
            <div className="strategy-card-value">{formatInrCr(data.bandhanPortfolio.navInr)}</div>
            <div className="strategy-card-sub">Cash: {formatInrCr(data.bandhanPortfolio.cashInr)} · Pos: {data.bandhanPortfolio.positionsCount}/{data.bandhanPortfolio.maxPositions}</div>
          </div>
          <div className="strategy-card">
            <div className="strategy-card-label">Active Overlap</div>
            <div className="strategy-card-value">{data.overlapCount}</div>
            <div className="strategy-card-sub">Stocks active in both engines</div>
          </div>
        </div>

        {data.overlap.length > 0 && (
          <div className="strategy-table-wrap" style={{ maxHeight: 260, overflowY: 'auto' }}>
            <table className="strategy-table">
              <thead>
                <tr>
                  <th>Symbol</th>
                  <th>Sector</th>
                  <th>VLRT Status</th>
                  <th>VLRT Score</th>
                  <th>Priority</th>
                  <th>Bandhan Status</th>
                  <th>Quality</th>
                  <th>Routes</th>
                </tr>
              </thead>
              <tbody>
                {data.overlap.slice(0, 60).map((row) => (
                  <tr key={row.symbol} onClick={() => onSelectSymbol(row.symbol)}>
                    <td><strong>{row.symbol}</strong></td>
                    <td>{row.sector}</td>
                    <td><span className={`strategy-badge ${STATUS_META[row.vlrtStatus].className}`}>{STATUS_META[row.vlrtStatus].shortIcon} {STATUS_META[row.vlrtStatus].label}</span></td>
                    <td>{row.vlrtScore ?? '—'}</td>
                    <td>{row.vlrtPriority}</td>
                    <td><span className={`strategy-badge ${STATUS_META[row.bandhanStatus].className}`}>{STATUS_META[row.bandhanStatus].shortIcon} {STATUS_META[row.bandhanStatus].label}</span></td>
                    <td>{row.bandhanQualityTier}</td>
                    <td>{row.bandhanRoutes.join(', ') || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {data.backtest && (
        <div className="strategy-panel">
          <h4>Historical Replay ({data.backtest.window.start} to {data.backtest.window.end}) · Dev 2021–2023 vs Eval 2024+</h4>
          <div className="strategy-table-wrap">
            <table className="strategy-table">
              <thead>
                <tr>
                  <th>Strategy / Benchmark</th>
                  <th>Full CAGR %</th>
                  <th>Max DD %</th>
                  <th>Sharpe (6.5% Rf)</th>
                  <th>Dev 21-23 CAGR %</th>
                  <th>Eval 24+ CAGR %</th>
                  <th>Hit Rate %</th>
                  <th>2x Captures</th>
                  <th>Avg Cash %</th>
                </tr>
              </thead>
              <tbody>
                {data.backtest.strategies.map((st) => {
                  const f = st.fullPeriod as Record<string, number | null>;
                  const d = st.devPeriod_2021_2023 as Record<string, number | null>;
                  const e = st.evalPeriod_2024_plus as Record<string, number | null>;
                  return (
                    <tr key={st.strategy}>
                      <td><strong>{st.strategy}</strong></td>
                      <td>{f.cagrPct ?? '—'}%</td>
                      <td>{f.maxDrawdownPct ?? '—'}%</td>
                      <td>{f.sharpeRatio ?? '—'}</td>
                      <td>{d.cagrPct ?? '—'}%</td>
                      <td>{e.cagrPct ?? '—'}%</td>
                      <td>{f.hitRatePct ?? '—'}%</td>
                      <td>{f.multibaggerCount ?? 0}</td>
                      <td>{f.avgCashPct ?? '—'}%</td>
                    </tr>
                  );
                })}
                {Object.entries(data.backtest.benchmarks).map(([bname, bm]) => (
                  <tr key={bname}>
                    <td><em>{bname}</em></td>
                    <td>{String(bm.cagrPct ?? '—')}%</td>
                    <td>{String(bm.maxDrawdownPct ?? '—')}%</td>
                    <td>{String(bm.sharpeRatio ?? '—')}</td>
                    <td>—</td>
                    <td>—</td>
                    <td>—</td>
                    <td>—</td>
                    <td>0%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data.backtest.unavailableHistoricalInputs.length > 0 && (
            <div className="strategy-disclosure">
              <strong>Recorded Historical Data Gaps & Limitations:</strong>
              <ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>
                {data.backtest.unavailableHistoricalInputs.map((g, i) => (
                  <li key={i}>{g}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
