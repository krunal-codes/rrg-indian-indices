import { useEffect, useMemo, useState } from 'react';
import { readApiJson } from '../data/apiResponse';
import type { StrategyStatus, VlrtSnapshotPayload, VlrtStockRow } from '../types/strategy';
import { STATUS_META, buildVlrtCsv, downloadCsv, formatInrCr } from '../utils/strategyHelpers';
import { StrategyComparisonPanel } from './StrategyComparisonPanel';
import { StrategyDetailModal } from './StrategyDetailModal';
import './StrategyViews.css';

export function VlrtStrategyView() {
  const [data, setData] = useState<VlrtSnapshotPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [showCompare, setShowCompare] = useState(false);

  const [statusFilter, setStatusFilter] = useState<string>('ACTIVE');
  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [minScore, setMinScore] = useState<string>('');
  const [search, setSearch] = useState('');

  const loadSnapshot = () => {
    setLoading(true);
    setError(null);
    fetch('/api/strategies/vlrt')
      .then((r) => readApiJson<{ ok: boolean; payload: VlrtSnapshotPayload }>(r))
      .then((res) => setData(res.payload))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load VLRT snapshot'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadSnapshot();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await fetch('/api/strategies/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runBacktest: false }),
      });
      await readApiJson(res);
      loadSnapshot();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Refresh failed');
    } finally {
      setRefreshing(false);
    }
  };

  const sectors = useMemo(() => {
    if (!data) return [];
    return Array.from(new Set(data.stocks.map((s) => s.sector))).sort();
  }, [data]);

  const filtered = useMemo(() => {
    if (!data) return [];
    const q = search.trim().toLowerCase();
    const minSc = minScore ? Number(minScore) : null;
    return data.stocks.filter((row: VlrtStockRow) => {
      if (statusFilter === 'ACTIVE') {
        if (!['ENTRY_SIGNAL', 'WATCH', 'HOLD', 'EXIT_PENDING'].includes(row.status)) return false;
      } else if (statusFilter !== 'ALL' && row.status !== (statusFilter as StrategyStatus)) {
        return false;
      }
      if (priorityFilter !== 'ALL' && row.priority !== priorityFilter) return false;
      if (sectorFilter !== 'ALL' && row.sector !== sectorFilter) return false;
      if (minSc !== null && (row.score === null || row.score < minSc)) return false;
      if (q && !row.symbol.toLowerCase().includes(q) && !row.name.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [data, statusFilter, priorityFilter, sectorFilter, minScore, search]);

  if (loading && !data) return <div className="strategy-shell">Loading Quant-inspired VLRT Engine…</div>;
  if (error && !data) return <div className="strategy-shell" style={{ color: '#f87171' }}>{error}</div>;
  if (!data) return null;

  return (
    <div className="strategy-shell">
      <div className="strategy-header">
        <div className="strategy-title-block">
          <h2>Quant-Inspired VLRT Strategy ({data.ruleVersion})</h2>
          <div className="strategy-subtitle">
            Dynamic top-down (V 25% · L 25% · R 20% · T 30%) · Stage 2 variant: <code>{data.stage2Variant}</code> · As of {data.asOfDate}
          </div>
        </div>
        <div className="strategy-actions">
          <button type="button" className="strategy-btn" onClick={() => setShowCompare((v) => !v)}>
            {showCompare ? 'Hide Overlap & Backtest' : 'Overlap & Backtest'}
          </button>
          <button
            type="button"
            className="strategy-btn"
            onClick={() => downloadCsv(`vlrt-signals-${data.asOfDate}.csv`, buildVlrtCsv(filtered))}
          >
            Export CSV
          </button>
          <button type="button" className="strategy-btn primary" onClick={handleRefresh} disabled={refreshing}>
            {refreshing ? 'Refreshing…' : 'Refresh Signals'}
          </button>
        </div>
      </div>

      <div className="strategy-cards-grid">
        <div className="strategy-card">
          <div className="strategy-card-label">Market Regime</div>
          <div className="strategy-card-value">{data.regime}</div>
          <div className="strategy-card-sub">{data.rawRegimeLabel}</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Entry Signals</div>
          <div className="strategy-card-value" style={{ color: '#34d399' }}>{data.counts.ENTRY_SIGNAL ?? 0}</div>
          <div className="strategy-card-sub">Early Stage 2 + VLRT Pass</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Watchlist</div>
          <div className="strategy-card-value" style={{ color: '#60a5fa' }}>{data.counts.WATCH ?? 0}</div>
          <div className="strategy-card-sub">Pre-Stage 2 / Setup</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Held / Exit Pending</div>
          <div className="strategy-card-value">{data.counts.HOLD ?? 0} / <span style={{ color: '#f87171' }}>{data.counts.EXIT_PENDING ?? 0}</span></div>
          <div className="strategy-card-sub">200 DMA Mandatory Exit</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Simulated Cash</div>
          <div className="strategy-card-value">{data.portfolio ? formatInrCr(data.portfolio.cashInr) : '—'}</div>
          <div className="strategy-card-sub">NAV: {data.portfolio ? formatInrCr(data.portfolio.navInr) : '—'}</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Data Incomplete</div>
          <div className="strategy-card-value" style={{ color: '#fbbf24' }}>{data.counts.DATA_INCOMPLETE ?? 0}</div>
          <div className="strategy-card-sub">Evaluated: {data.totalEvaluated}</div>
        </div>
      </div>

      <div className="strategy-filters">
        <input placeholder="Search symbol or name…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="ACTIVE">Active (Entry / Watch / Hold / Exit)</option>
          <option value="ALL">All Evaluated ({data.totalEvaluated})</option>
          <option value="ENTRY_SIGNAL">Entry Signal</option>
          <option value="WATCH">Watchlist</option>
          <option value="HOLD">Hold</option>
          <option value="EXIT_PENDING">Exit Pending</option>
          <option value="DATA_INCOMPLETE">Data Incomplete</option>
          <option value="NOT_ELIGIBLE">Not Eligible</option>
        </select>
        <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
          <option value="ALL">All RRG Priorities</option>
          <option value="P1">P1 (M:Imp + W:Imp)</option>
          <option value="P2">P2 (M:Imp + W:Lead)</option>
          <option value="P3">P3 (M:Lead + W:Imp)</option>
          <option value="P4">P4 (M:Lead + W:Lead)</option>
          <option value="Unclassified">Unclassified</option>
          <option value="Other">Other</option>
        </select>
        <select value={sectorFilter} onChange={(e) => setSectorFilter(e.target.value)}>
          <option value="ALL">All Sectors</option>
          {sectors.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <input type="number" placeholder="Min Score" value={minScore} onChange={(e) => setMinScore(e.target.value)} style={{ width: 95 }} />
        <span className="strategy-card-sub">Showing {filtered.length} stocks</span>
      </div>

      <div className="strategy-table-wrap">
        <table className="strategy-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Status</th>
              <th>VLRT</th>
              <th>V / L / R / T</th>
              <th>Priority (Group)</th>
              <th>Stage</th>
              <th>Price</th>
              <th>SMA200 (% Dist)</th>
              <th>RS12 / Accel</th>
              <th>MCap (Cr)</th>
              <th>Last Q</th>
              <th>Why Now / Failed Checks</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 200).map((row) => {
              const meta = STATUS_META[row.status];
              return (
                <tr key={row.symbol} onClick={() => setSelectedSymbol(row.symbol)}>
                  <td>
                    <strong>{row.symbol}</strong>
                    <div className="strategy-card-sub">{row.name}</div>
                  </td>
                  <td>
                    <span className={`strategy-badge ${meta.className}`}>
                      {meta.shortIcon} {meta.label}
                    </span>
                  </td>
                  <td><strong>{row.score ?? '—'}</strong></td>
                  <td>{row.vScore ?? '-'} / {row.lScore ?? '-'} / {row.rScore ?? '-'} / {row.tScore ?? '-'}</td>
                  <td>
                    <strong>{row.priority}</strong>
                    <div className="strategy-card-sub">{row.rrgGrouping}: {row.rrgGroupName}</div>
                  </td>
                  <td>{row.stageLabel}</td>
                  <td>₹{row.price.toFixed(2)}</td>
                  <td>{row.sma200 ? `₹${row.sma200.toFixed(1)} (${row.distSma200Pct ?? 0}%)` : '—'}</td>
                  <td>{row.rs12 ?? '-'}% / {row.acceleration ?? '-'}</td>
                  <td>{row.marketCapCr ? `₹${row.marketCapCr.toFixed(0)}` : '—'}</td>
                  <td>{row.latestQuarterPeriod ?? '—'}</td>
                  <td style={{ maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {row.whyNow || row.failedChecks[0] || row.missingFields[0] || '—'}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="strategy-disclosure">
        <strong>Methodology Disclosure:</strong> {data.benchmarkBasis}. Transparent rules-based V1 hypothesis; scores do not guarantee future returns. Liquidity proxies (RVOL/ValueTrend) measure activity, not institutional buy/sell flows.
      </div>

      {showCompare && <StrategyComparisonPanel onSelectSymbol={setSelectedSymbol} />}
      {selectedSymbol && (
        <StrategyDetailModal
          symbol={selectedSymbol}
          onClose={() => setSelectedSymbol(null)}
          onEvidenceSaved={loadSnapshot}
        />
      )}
    </div>
  );
}
