import { useEffect, useMemo, useState } from 'react';
import { ArrowUpRight, ChevronDown, Download, RefreshCw, Search } from 'lucide-react';
import { readApiJson } from '../data/apiResponse';
import type { StrategyStatus, VlrtSnapshotPayload, VlrtStockRow } from '../types/strategy';
import { STATUS_META, buildVlrtCsv, downloadCsv, formatInrCr } from '../utils/strategyHelpers';
import { StrategyComparisonPanel } from './StrategyComparisonPanel';
import { StrategyDetailModal } from './StrategyDetailModal';
import './StrategyViews.css';
import './VlrtStrategyView.css';

const PAGE_SIZE = 50;
const QUICK_FILTERS = [
  { status: 'ACTIVE', label: 'Active shortlist' },
  { status: 'ENTRY_SIGNAL', label: 'Entry signals' },
  { status: 'WATCH', label: 'Watchlist' },
  { status: 'AWAITING_VALUATION', label: 'Awaiting valuation' },
] as const;
const ACTIVE_STATUSES: StrategyStatus[] = ['ENTRY_SIGNAL', 'WATCH', 'HOLD', 'EXIT_PENDING', 'AWAITING_VALUATION'];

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
  const [visibleLimit, setVisibleLimit] = useState(PAGE_SIZE);

  const loadSnapshot = () => {
    setLoading(true);
    setError(null);
    return fetch('/api/strategies/vlrt')
      .then((r) => readApiJson<{ ok: boolean; payload?: VlrtSnapshotPayload; error?: string }>(r))
      .then((res) => {
        if (!res.ok || !res.payload) throw new Error(res.error || 'VLRT snapshot unavailable');
        setData(res.payload);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load VLRT snapshot'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadSnapshot();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    setError(null);
    try {
      const res = await fetch('/api/strategies/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runBacktest: false }),
      });
      const result = await readApiJson<{ ok: boolean; error?: string }>(res);
      if (!res.ok || !result.ok) throw new Error(result.error || 'VLRT refresh failed');
      await loadSnapshot();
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
        if (!ACTIVE_STATUSES.includes(row.status)) return false;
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

  const resetFilters = () => {
    setStatusFilter('ACTIVE');
    setPriorityFilter('ALL');
    setSectorFilter('ALL');
    setMinScore('');
    setSearch('');
    setVisibleLimit(PAGE_SIZE);
  };

  if (!data) {
    return (
      <div className="strategy-shell vlrt-shell">
        {error ? (
          <div className="vlrt-empty" role="alert">
            <strong>Unable to load VLRT</strong>
            <p>{error}</p>
            <button type="button" className="strategy-btn" onClick={loadSnapshot}>Try again</button>
          </div>
        ) : <p role="status">Loading VLRT signals…</p>}
      </div>
    );
  }

  const allocation = data.allocation;
  const context = data.liveContext;
  const coverage = context?.stockCoverage;
  const confirmedSectors = context ? Object.values(context.sectors).filter((item) => item.trigger && item.confirmation).length : 0;
  const filtersChanged = statusFilter !== 'ACTIVE' || priorityFilter !== 'ALL' || sectorFilter !== 'ALL' || minScore !== '' || search !== '';
  const marketLabel = context?.market.state === 'confirmed' ? 'Market confirmed'
    : context?.market.state === 'opposing' ? 'Market opposes new signals' : 'Market confirmation pending';

  return (
    <div className="strategy-shell vlrt-shell">
      <header className="vlrt-header">
        <div>
          <h2>VLRT Stock Signals</h2>
          <p>
            {data.universe && <><a href={data.universe.sourceUrl} target="_blank" rel="noreferrer">AMFI Small Cap</a> · </>}
            {data.benchmark === 'NIFTY_SMALLCAP_250_TRI' ? 'Nifty Smallcap 250 TRI' : data.benchmark} · <time dateTime={data.asOfDate}>{data.asOfDate}</time>
          </p>
        </div>
        <div className="strategy-actions">
          <button type="button" className="strategy-btn" aria-expanded={showCompare} aria-controls="vlrt-overlap" onClick={() => setShowCompare(!showCompare)}>
            {showCompare ? 'Hide Strategy Overlap' : 'Strategy Overlap'}
          </button>
          <button type="button" className="strategy-btn" disabled={!filtered.length}
            onClick={() => downloadCsv(`vlrt-signals-${data.asOfDate}.csv`, buildVlrtCsv(filtered))}>
            <Download size={15} aria-hidden="true" /> Export CSV
          </button>
          <button type="button" className="strategy-btn primary" onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw size={15} aria-hidden="true" /> {refreshing ? 'Refreshing…' : 'Refresh Signals'}
          </button>
        </div>
      </header>

      {error && <p role="alert" className="vlrt-notice">{error}</p>}
      {coverage && coverage.asOf !== coverage.benchmarkAsOf && (
        <p className="vlrt-notice">
          <strong>Stock data through {coverage.asOf}.</strong> Only {coverage.latestSessionMatchedStocks.toLocaleString()} AMFI {coverage.latestSessionMatchedStocks === 1 ? 'stock had' : 'stocks had'} a close and volume on {coverage.benchmarkAsOf}.
        </p>
      )}

      <section className="vlrt-context" aria-label="Market and sector context">
        <div className="vlrt-context-heading">
          <div>
            <h3>{context ? marketLabel : 'Market evidence unavailable'}</h3>
            <p>{context ? context.market.pending || context.market.trigger?.text : 'Refresh signals to evaluate the current framework.'}</p>
          </div>
          {context && <p><strong>{confirmedSectors}</strong> confirmed sectors</p>}
        </div>
        <div className="vlrt-context-panels">
          {context && <>
            <details>
              <summary>Market evidence <ChevronDown size={15} aria-hidden="true" /></summary>
              <ul className="vlrt-evidence-list">{context.market.evidence.map((item) => (
                <li key={item.text} data-direction={item.direction}>
                  <strong>{item.text}</strong><small>{item.asOf} · {item.source}</small>
                </li>
              ))}</ul>
              {context.market.missing.length > 0 && <p className="vlrt-muted">Unavailable · {context.market.missing.join(' · ')}</p>}
            </details>
            <details>
              <summary>Sector evidence <ChevronDown size={15} aria-hidden="true" /></summary>
              <ul className="vlrt-evidence-list">{Object.entries(context.sectors).map(([name, sector]) => (
                <li key={name}>
                  <strong>{name} · {sector.trigger && sector.confirmation ? 'Confirmed' : 'Pending'}</strong>
                  {sector.evidence.map((item) => <small key={item.text}>{item.text} · {item.asOf}</small>)}
                  {!sector.hasSectorFlow && <small>Dated sector FPI flow unavailable</small>}
                </li>
              ))}</ul>
            </details>
          </>}
          {allocation && (
            <details>
              <summary>Simulated allocation · {allocation.regime} <ChevronDown size={15} aria-hidden="true" /></summary>
              <div className="vlrt-allocation">
                <p><strong>Target</strong> · {allocation.targetEquityPct}% equity / {allocation.targetCashPct}% cash</p>
                <p><strong>Actual</strong> · {allocation.actualEquityPct ?? '—'}% equity / {allocation.actualCashPct ?? '—'}% cash</p>
                <p><strong>Entry budget</strong> · {formatInrCr(allocation.availableForEntriesInr)}</p>
                {data.portfolio && <p><strong>Simulated cash</strong> · {formatInrCr(data.portfolio.cashInr)} · NAV {formatInrCr(data.portfolio.navInr)}</p>}
                <p>{allocation.reason}</p>
                <ul className="vlrt-evidence-list">
                  <li>Monthly Smallcap 250 rotation · {allocation.smallcapRotation.quadrant ?? 'Unavailable'} · {allocation.smallcapRotation.asOfDate}
                    {allocation.smallcapRotation.laggingToImprovingDate && <small>Lagging → Improving on {allocation.smallcapRotation.laggingToImprovingDate}</small>}
                  </li>
                  <li>Broad market risk · {allocation.marketRegime ?? 'Unavailable'}{allocation.marketAsOfDate && ` · ${allocation.marketAsOfDate}`}</li>
                  <li>Monthly sectors Improving or Leading · {allocation.sectorBreadth.supportiveCount}/{allocation.sectorBreadth.coveredCount}
                    {allocation.sectorBreadth.coveredCount < allocation.sectorBreadth.minimumCount && ' · Insufficient coverage'}
                  </li>
                </ul>
                <details>
                  <summary>Equity and cash targets by regime</summary>
                  <ul className="vlrt-evidence-list">{Object.entries(allocation.equityTargetsPct).map(([regime, equity]) => (
                    <li key={regime}>{regime} · {equity}% equity / {100 - equity}% cash</li>
                  ))}</ul>
                </details>
              </div>
            </details>
          )}
        </div>
      </section>

      <div id="vlrt-overlap">{showCompare && <StrategyComparisonPanel onSelectSymbol={setSelectedSymbol} />}</div>
      <section className="vlrt-shortlist" aria-labelledby="vlrt-shortlist-heading" aria-busy={loading || refreshing}>
        <div className="vlrt-shortlist-heading">
          <h3 id="vlrt-shortlist-heading">Stock shortlist</h3>
          <span className="vlrt-muted" role="status">Showing {Math.min(visibleLimit, filtered.length).toLocaleString()} of {filtered.length.toLocaleString()} stocks</span>
        </div>

        <div className="vlrt-quick-filters" role="group" aria-label="Quick status filters">
          {QUICK_FILTERS.map(({ status, label }) => (
            <button key={status} type="button" aria-pressed={statusFilter === status}
              onClick={() => { setStatusFilter(status); setVisibleLimit(PAGE_SIZE); }}>
              {label}
              <span>{(status === 'ACTIVE'
                ? ACTIVE_STATUSES.reduce((sum, item) => sum + (data.counts[item] ?? 0), 0)
                : (data.counts[status] ?? 0)).toLocaleString()}</span>
            </button>
          ))}
        </div>

        <div className="vlrt-filters">
          <label className="vlrt-search">
            <Search size={16} aria-hidden="true" />
            <input type="search" aria-label="Search stocks" placeholder="Search symbol or name" value={search}
              onChange={(event) => { setSearch(event.target.value); setVisibleLimit(PAGE_SIZE); }} />
          </label>
          <select aria-label="VLRT status" value={statusFilter}
            onChange={(event) => { setStatusFilter(event.target.value); setVisibleLimit(PAGE_SIZE); }}>
            <option value="ACTIVE">Active shortlist</option>
            <option value="ALL">All evaluated ({data.totalEvaluated.toLocaleString()})</option>
            <option value="ENTRY_SIGNAL">Entry signals</option>
            <option value="WATCH">Watchlist</option>
            <option value="HOLD">Hold</option>
            <option value="EXIT_PENDING">Exit pending</option>
            <option value="AWAITING_VALUATION">Awaiting valuation</option>
            <option value="DATA_INCOMPLETE">Data incomplete</option>
            <option value="NOT_ELIGIBLE">Not eligible</option>
          </select>
          <select aria-label="Sector" value={sectorFilter}
            onChange={(event) => { setSectorFilter(event.target.value); setVisibleLimit(PAGE_SIZE); }}>
            <option value="ALL">All sectors</option>
            {sectors.map((sector) => <option key={sector} value={sector}>{sector}</option>)}
          </select>
          <select aria-label="RRG priority" value={priorityFilter}
            onChange={(event) => { setPriorityFilter(event.target.value); setVisibleLimit(PAGE_SIZE); }}>
            <option value="ALL">All RRG priorities</option>
            <option value="P1">P1 (M:Imp + W:Imp)</option>
            <option value="P2">P2 (M:Imp + W:Lead)</option>
            <option value="P3">P3 (M:Lead + W:Imp)</option>
            <option value="P4">P4 (M:Lead + W:Lead)</option>
            <option value="Unclassified">Unclassified</option>
            <option value="Other">Other</option>
          </select>
          <input type="number" aria-label="Minimum stock score" min={0} max={100} placeholder="Min. score" value={minScore}
            onChange={(event) => { setMinScore(event.target.value); setVisibleLimit(PAGE_SIZE); }} />
          {filtersChanged && <button type="button" className="strategy-btn vlrt-reset" onClick={resetFilters}>Clear filters</button>}
        </div>

        {filtered.length === 0 ? (
          <div className="vlrt-empty">
            <strong>{statusFilter === 'ENTRY_SIGNAL' && !data.counts.ENTRY_SIGNAL ? 'No confirmed entry signals' : 'No matching stocks'}</strong>
            <p>{filtersChanged ? 'Change or clear the filters to see other stocks.' : 'Stocks will appear here when a snapshot is available.'}</p>
          </div>
        ) : (
          <div className="vlrt-table-wrap">
            <table className="vlrt-table" role="table" aria-label="VLRT stock shortlist">
              <thead><tr>
                <th scope="col">Stock</th><th scope="col">Signal</th><th scope="col">Score</th>
                <th scope="col">Price</th><th scope="col">Setup</th><th scope="col">Signal evidence</th>
              </tr></thead>
              <tbody>{filtered.slice(0, visibleLimit).map((row) => {
                const meta = STATUS_META[row.status];
                const signal = row.liveSignal;
                const blocker = row.failedChecks[0] || row.missingFields[0];
                return (
                  <tr key={row.symbol} role="row">
                    <td className="vlrt-stock-cell" role="cell">
                      <button className="vlrt-stock-link" type="button" aria-label={`Open ${row.symbol} details`} onClick={() => setSelectedSymbol(row.symbol)}>
                        {row.symbol} <ArrowUpRight size={13} aria-hidden="true" />
                      </button>
                      <small>{row.name}</small>
                      <small>{row.sector}</small>
                    </td>
                    <td className="vlrt-status-cell" role="cell"><span className={`strategy-badge ${meta.className}`}>{meta.label}</span></td>
                    <td role="cell"><span className="vlrt-mobile-label">Score</span><strong>{row.score ?? '—'}</strong></td>
                    <td role="cell"><span className="vlrt-mobile-label">Price</span><strong>₹{row.price.toFixed(2)}</strong></td>
                    <td className="vlrt-setup-cell" role="cell"><span className="vlrt-mobile-label">Setup</span>{row.stageLabel}<small>{row.priority} · {row.rrgGroupName}</small></td>
                    <td className="vlrt-evidence-cell" role="cell">
                      <strong>{signal?.trigger?.text || row.whyNow || 'Trigger pending'}</strong>
                      {signal?.trigger && <small>Trigger observed {signal.trigger.asOf}</small>}
                      {blocker && <small className="vlrt-blocker">{blocker}</small>}
                      <details>
                        <summary>{signal?.confirmations.length ? `${signal.confirmations.length} confirmations` : 'Signal details'} <ChevronDown size={14} aria-hidden="true" /></summary>
                        {signal?.confirmations.length ? (
                          <ul className="vlrt-evidence-list">{signal.confirmations.map((item) => (
                            <li key={item.text}>{item.text}<small>{item.asOf} · {item.source}</small></li>
                          ))}</ul>
                        ) : <p className="vlrt-muted">No confirmations recorded.</p>}
                        <dl className="vlrt-row-metrics">
                          <div><dt>V / L / R / T</dt><dd>{[row.vScore, row.lScore, row.rScore, row.tScore].map((value) => value ?? '—').join(' / ')}</dd></div>
                          <div><dt>RS12 / acceleration</dt><dd>{row.rs12 ?? '—'}% / {row.acceleration ?? '—'}</dd></div>
                          <div><dt>SMA200 / distance</dt><dd>{row.sma200 ? `₹${row.sma200.toFixed(1)} / ${row.distSma200Pct ?? '—'}%` : '—'}</dd></div>
                          <div><dt>Market cap / last quarter</dt><dd>{row.marketCapCr ? `₹${row.marketCapCr.toLocaleString()} cr` : '—'} / {row.latestQuarterPeriod ?? '—'}</dd></div>
                        </dl>
                      </details>
                    </td>
                  </tr>
                );
              })}</tbody>
            </table>
          </div>
        )}
        {filtered.length > visibleLimit && (
          <button type="button" className="strategy-btn vlrt-more"
            onClick={() => setVisibleLimit((limit) => limit + PAGE_SIZE)}>Show more stocks</button>
        )}
      </section>
      <details className="vlrt-method">
        <summary>Coverage and calculation</summary>
        {data.universe && <p>AMFI classification {data.universe.asOfDate} · {data.universe.matchedNseEquities.toLocaleString()} NSE equities matched by ISIN · {data.totalEvaluated.toLocaleString()} evaluated.</p>}
        <p>{data.benchmarkBasis}. Liquidity and timing ranks use stocks that meet the traded-value floor. Entry signals require market and sector confirmation, current stock observations, positive relative strength and acceleration, and complete stock checks. Rules {data.ruleVersion}.</p>
      </details>
      {selectedSymbol && <StrategyDetailModal symbol={selectedSymbol} onClose={() => setSelectedSymbol(null)} onEvidenceSaved={loadSnapshot} />}
    </div>
  );
}
