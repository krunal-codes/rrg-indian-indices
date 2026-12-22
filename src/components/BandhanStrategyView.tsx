import { useEffect, useMemo, useState } from 'react';
import { readApiJson } from '../data/apiResponse';
import type { BandhanSnapshotPayload, BandhanStockRow, StrategyStatus } from '../types/strategy';
import { STATUS_META, buildBandhanCsv, downloadCsv, formatInrCr } from '../utils/strategyHelpers';
import { StrategyComparisonPanel } from './StrategyComparisonPanel';
import { StrategyDetailModal } from './StrategyDetailModal';
import './StrategyViews.css';

export function BandhanStrategyView() {
  const [data, setData] = useState<BandhanSnapshotPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [showCompare, setShowCompare] = useState(false);

  const [statusFilter, setStatusFilter] = useState<string>('ROUTE_MATCH');
  const [routeFilter, setRouteFilter] = useState<string>('ALL');
  const [tierFilter, setTierFilter] = useState<string>('ALL');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [search, setSearch] = useState('');

  const loadSnapshot = () => {
    setLoading(true);
    setError(null);
    fetch('/api/strategies/bandhan')
      .then((r) => readApiJson<{ ok: boolean; payload: BandhanSnapshotPayload }>(r))
      .then((res) => setData(res.payload))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load Bandhan snapshot'))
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
    return data.stocks.filter((row: BandhanStockRow) => {
      if (statusFilter === 'ACTIVE') {
        if (!['ENTRY_SIGNAL', 'WATCH', 'HOLD', 'EXIT_PENDING'].includes(row.status)) return false;
      } else if (statusFilter === 'ROUTE_MATCH') {
        if (row.routes.length === 0) return false;
      } else if (statusFilter !== 'ALL' && row.status !== (statusFilter as StrategyStatus)) {
        return false;
      }
      if (routeFilter !== 'ALL' && !row.routes.some((r) => r.includes(routeFilter))) return false;
      if (tierFilter !== 'ALL' && row.qualityTier !== tierFilter) return false;
      if (sectorFilter !== 'ALL' && row.sector !== sectorFilter) return false;
      if (q && !row.symbol.toLowerCase().includes(q) && !row.name.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [data, statusFilter, routeFilter, tierFilter, sectorFilter, search]);

  if (loading && !data) return <div className="strategy-shell">Loading Bandhan-inspired GARP Engine…</div>;
  if (error && !data) return <div className="strategy-shell" style={{ color: '#f87171' }}>{error}</div>;
  if (!data) return null;

  return (
    <div className="strategy-shell">
      <div className="strategy-header">
        <div className="strategy-title-block">
          <h2>Bandhan-Inspired GARP &amp; Business Transformation ({data.ruleVersion})</h2>
          <div className="strategy-subtitle">
            Bottom-up fundamental routes + L1/L2/L3 quality + 4Y doubling scenarios · Stage 2 variant: <code>{data.stage2Variant}</code> · As of {data.asOfDate}
          </div>
        </div>
        <div className="strategy-actions">
          <button type="button" className="strategy-btn" onClick={() => setShowCompare((v) => !v)}>
            {showCompare ? 'Hide Overlap & Backtest' : 'Overlap & Backtest'}
          </button>
          <button
            type="button"
            className="strategy-btn"
            onClick={() => downloadCsv(`bandhan-signals-${data.asOfDate}.csv`, buildBandhanCsv(filtered))}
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
          <div className="strategy-card-label">Market Regime (Context)</div>
          <div className="strategy-card-value">{data.regime}</div>
          <div className="strategy-card-sub">{data.rawRegimeLabel}</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Entry Signals</div>
          <div className="strategy-card-value" style={{ color: '#34d399' }}>{data.counts.ENTRY_SIGNAL ?? 0}</div>
          <div className="strategy-card-sub">Route + L1/L2 + 2x + Early Stage 2</div>
        </div>
        <div className="strategy-card">
          <div className="strategy-card-label">Watchlist</div>
          <div className="strategy-card-value" style={{ color: '#60a5fa' }}>{data.counts.WATCH ?? 0}</div>
          <div className="strategy-card-sub">Fundamental Pass / L3</div>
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
          <div className="strategy-card-label">Needs Analyst Evidence</div>
          <div className="strategy-card-value" style={{ color: '#fbbf24' }}>{data.counts.DATA_INCOMPLETE ?? 0}</div>
          <div className="strategy-card-sub">Click row to enter L1/L2/L3 review</div>
        </div>
      </div>

      <div className="strategy-filters">
        <input placeholder="Search symbol or name…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="ACTIVE">Active (Entry / Watch / Hold / Exit)</option>
          <option value="ROUTE_MATCH">Route Matches (incl. Incomplete Evidence)</option>
          <option value="ALL">All Evaluated ({data.totalEvaluated})</option>
          <option value="ENTRY_SIGNAL">Entry Signal</option>
          <option value="WATCH">Watchlist</option>
          <option value="HOLD">Hold</option>
          <option value="EXIT_PENDING">Exit Pending</option>
          <option value="DATA_INCOMPLETE">Data Incomplete</option>
          <option value="NOT_ELIGIBLE">Not Eligible</option>
        </select>
        <select value={routeFilter} onChange={(e) => setRouteFilter(e.target.value)}>
          <option value="ALL">All 4 Routes</option>
          <option value="GARP Compounder">GARP Compounder</option>
          <option value="Earnings Acceleration">Earnings Acceleration</option>
          <option value="Business Transformation">Business Transformation</option>
          <option value="Financial Re-rating">Financial Re-rating</option>
        </select>
        <select value={tierFilter} onChange={(e) => setTierFilter(e.target.value)}>
          <option value="ALL">All Quality Tiers</option>
          <option value="L1">L1 (&ge;40/50)</option>
          <option value="L2">L2 (25–39)</option>
          <option value="L3">L3 (&lt;25)</option>
          <option value="Incomplete">Incomplete</option>
        </select>
        <select value={sectorFilter} onChange={(e) => setSectorFilter(e.target.value)}>
          <option value="ALL">All Sectors</option>
          {sectors.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <span className="strategy-card-sub">Showing {filtered.length} stocks</span>
      </div>

      <div className="strategy-table-wrap">
        <table className="strategy-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Status</th>
              <th>Routes</th>
              <th>Quality (Tier)</th>
              <th>4Y Base (Bear / Bull)</th>
              <th>Stage</th>
              <th>Price</th>
              <th>SMA200 (% Dist)</th>
              <th>ROCE / ROE</th>
              <th>MCap (Cr)</th>
              <th>Issues / Missing</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 200).map((row) => {
              const meta = STATUS_META[row.status];
              const sc = row.scenarios4y;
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
                  <td>{row.routes.length ? row.routes.join(', ') : '—'}</td>
                  <td>
                    <strong>{row.qualityScore ?? '—'}</strong>/50 ({row.qualityTier})
                  </td>
                  <td>
                    {sc.valid
                      ? `${sc.base?.priceMultiple4y}x (${sc.bear?.priceMultiple4y}x / ${sc.bull?.priceMultiple4y}x)`
                      : sc.reason || '—'}
                  </td>
                  <td>{row.stageLabel}</td>
                  <td>₹{row.price.toFixed(2)}</td>
                  <td>{row.sma200 ? `₹${row.sma200.toFixed(1)} (${row.distSma200Pct ?? 0}%)` : '—'}</td>
                  <td>{row.roceLatestPct ?? row.roeLatestPct ?? '—'}%</td>
                  <td>{row.marketCapCr ? `₹${row.marketCapCr.toFixed(0)}` : '—'}</td>
                  <td style={{ maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {row.failedChecks[0] || row.missingFields[0] || 'Ready'}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="strategy-disclosure">
        <strong>Methodology Disclosure:</strong> Transparent rules-based V1 adaptation; not the AMC&apos;s actual decisions. Qualitative Execution &amp; Governance scores are never auto-filled—click any stock to enter dated analyst evidence.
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
