import { formatDisplayDate } from '../data/displayDate';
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

  if (loading && !data) return <div className="strategy-panel">Loading strategy overlap…</div>;
  if (!data) return null;

  return (
    <div style={{ marginTop: 18, display: 'grid', gap: 14 }}>
      <div className="strategy-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <h4 style={{ margin: 0 }}>Strategy Overlap & Model Portfolio Comparison (As of {formatDisplayDate(data.asOfDate)})</h4>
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

    </div>
  );
}
