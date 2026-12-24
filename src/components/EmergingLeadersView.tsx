import { formatDisplayDate } from '../data/displayDate';
import React, { useCallback, useDeferredValue, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  BarChart3,
  Download,
  Filter,
  RefreshCw,
  Search,
  Settings,
  SlidersHorizontal,
  X,
  ZoomIn,
  ZoomOut,
  RotateCcw,
} from 'lucide-react';
import type {
  ErsBacktestReport,
  ErsCategory,
  ErsFilterState,
  ErsQuickScreener,
  ErsSnapshotPayload,
  ErsStockDetailPayload,
  ErsStockRow,
} from '../types/ers';
import {
  DEFAULT_ERS_FILTERS,
  buildErsCsv,
  filterErsStocks,
  sortErsStocks,
  type ErsSortKey,
} from '../utils/ersHelpers';
import { readApiJson } from '../data/apiResponse';
import './EmergingLeadersView.css';

const CATEGORY_CLASS: Record<ErsCategory, string> = {
  'Emerging Leader': 'ers-cat-leader',
  'Early Recovery': 'ers-cat-recovery',
  'Losing Momentum': 'ers-cat-losing',
  Underperformer: 'ers-cat-under',
  Neutral: 'ers-cat-neutral',
};

const CATEGORY_COLOR: Record<ErsCategory, string> = {
  'Emerging Leader': '#16a34a',
  'Early Recovery': '#2563eb',
  'Losing Momentum': '#d97706',
  Underperformer: '#dc2626',
  Neutral: '#64748b',
};

const OPTIONAL_COLUMNS = [
  { id: 'marketCapCr', label: 'Market Cap' },
  { id: 'sector', label: 'Sector' },
  { id: 'industry', label: 'Industry' },
  { id: 'subIndustry', label: 'Basic Industry' },
  { id: 'rawRs12w', label: 'Raw 12W RS' },
  { id: 'rsScore', label: 'RS Score' },
  { id: 'weightedAccel', label: 'Raw Accel' },
  { id: 'accelScore', label: 'Accel Score' },
  { id: 'ersChange1w', label: 'ERS Δ 1W' },
  { id: 'ersChange4w', label: 'ERS Δ 4W' },
  { id: 'stage', label: 'Stage' },
  { id: 'dist200DmaPct', label: 'Dist 200-DMA' },
] as const;

type OptionalColId = (typeof OPTIONAL_COLUMNS)[number]['id'];

function fmtNum(v: number | null | undefined, digits = 2, suffix = ''): string {
  if (v == null || !Number.isFinite(v)) return '—';
  return `${v.toFixed(digits)}${suffix}`;
}

function fmtSigned(v: number | null | undefined, digits = 2, suffix = ''): string {
  if (v == null || !Number.isFinite(v)) return '—';
  const sign = v > 0 ? '+' : '';
  return `${sign}${v.toFixed(digits)}${suffix}`;
}

function MiniLineChart({
  data,
  series,
  height = 140,
  yDomain,
}: {
  data: Array<{ date: string; [k: string]: number | string }>;
  series: Array<{ key: string; label: string; color: string }>;
  height?: number;
  yDomain?: [number, number];
}) {
  if (!data.length) return <div className="ers-muted">No historical data available.</div>;
  const w = 640;
  const pad = { l: 42, r: 14, t: 12, b: 22 };
  const iw = w - pad.l - pad.r;
  const ih = height - pad.t - pad.b;

  const vals: number[] = [];
  for (const row of data) {
    for (const s of series) {
      const v = Number(row[s.key]);
      if (Number.isFinite(v)) vals.push(v);
    }
  }
  if (!vals.length) return <div className="ers-muted">No numeric points.</div>;

  let minY = yDomain ? yDomain[0] : Math.min(...vals);
  let maxY = yDomain ? yDomain[1] : Math.max(...vals);
  if (minY === maxY) {
    minY -= 1;
    maxY += 1;
  }

  const xPos = (i: number) => pad.l + (data.length === 1 ? iw / 2 : (i / (data.length - 1)) * iw);
  const yPos = (v: number) => pad.t + ih - ((v - minY) / (maxY - minY)) * ih;

  return (
    <div>
      <svg viewBox={`0 0 ${w} ${height}`} style={{ width: '100%', height }}>
        {[0, 0.5, 1].map((t) => {
          const val = minY + t * (maxY - minY);
          const y = yPos(val);
          return (
            <g key={t}>
              <line x1={pad.l} x2={w - pad.r} y1={y} y2={y} stroke="currentColor" strokeOpacity={0.12} />
              <text x={pad.l - 6} y={y + 4} textAnchor="end" fontSize="10" fill="currentColor" opacity={0.6}>
                {val.toFixed(0)}
              </text>
            </g>
          );
        })}
        {series.map((s) => {
          const pts = data
            .map((d, i) => {
              const v = Number(d[s.key]);
              return Number.isFinite(v) ? `${xPos(i)},${yPos(v)}` : null;
            })
            .filter(Boolean)
            .join(' ');
          return (
            <polyline
              key={s.key}
              fill="none"
              stroke={s.color}
              strokeWidth={2}
              strokeLinejoin="round"
              points={pts}
            />
          );
        })}
        <text x={pad.l} y={height - 4} fontSize="10" fill="currentColor" opacity={0.6}>
          {formatDisplayDate(data[0].date)}
        </text>
        <text x={w - pad.r} y={height - 4} textAnchor="end" fontSize="10" fill="currentColor" opacity={0.6}>
          {data[data.length - 1].date}
        </text>
      </svg>
      <div style={{ display: 'flex', gap: 14, fontSize: 11, marginTop: 4 }}>
        {series.map((s) => (
          <span key={s.key} style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
            <span style={{ width: 10, height: 3, background: s.color, display: 'inline-block' }} />
            {s.label}
          </span>
        ))}
      </div>
    </div>
  );
}

export const EmergingLeadersView: React.FC = () => {
  const [snapshot, setSnapshot] = useState<ErsSnapshotPayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const [filters, setFilters] = useState<ErsFilterState>(DEFAULT_ERS_FILTERS);
  const deferredSearch = useDeferredValue(filters.search);
  const [showFilters, setShowFilters] = useState<boolean>(false);
  const [sortKey, setSortKey] = useState<ErsSortKey>('ersScore');
  const [sortAsc, setSortAsc] = useState<boolean>(false);
  const [page, setPage] = useState<number>(0);
  const pageSize = 30;

  const [visibleCols, setVisibleCols] = useState<Set<OptionalColId>>(
    () => new Set(OPTIONAL_COLUMNS.map((c) => c.id)),
  );
  const [showColMenu, setShowColMenu] = useState<boolean>(false);

  // Matrix controls
  const [matrixTopN, setMatrixTopN] = useState<20 | 50 | 100 | 'ALL'>(50);
  const [matrixTrailWeeks, setMatrixTrailWeeks] = useState<0 | 4 | 8>(4);
  const [matrixZoom, setMatrixZoom] = useState<number>(1);
  const [matrixPan, setMatrixPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [hoveredStock, setHoveredStock] = useState<{ stock: ErsStockRow; x: number; y: number } | null>(null);
  const [highlightSym, setHighlightSym] = useState<string>('');

  // Selected stock detail drawer
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [stockDetail, setStockDetail] = useState<ErsStockDetailPayload | null>(null);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);

  // Settings & Backtest modals
  const [showSettings, setShowSettings] = useState<boolean>(false);
  const [showBacktest, setShowBacktest] = useState<boolean>(false);
  const [backtestReport, setBacktestReport] = useState<ErsBacktestReport | null>(null);
  const [backtestLoading, setBacktestLoading] = useState<boolean>(false);

  // Settings form state
  const [cfgForm, setCfgForm] = useState({
    benchmark: 'NIFTY_500_TRI',
    universe_id: 'india_eq_500_50000',
    min_market_cap_cr: '500',
    max_market_cap_cr: '50000',
    min_liquidity_cr: '0',
    rs_weight: '50',
    accel_weight: '50',
    latest_accel_weight: '70',
    prev_accel_weight: '30',
    ers_high_threshold: '80',
  });
  const [savingCfg, setSavingCfg] = useState<boolean>(false);
  const [cfgError, setCfgError] = useState<string | null>(null);

  const fetchSnapshot = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/ers/snapshot');
      const body = await readApiJson(res);
      if (!res.ok || !body.ok || !body.payload) {
        throw new Error((body.error as string) || 'Failed to load ERS snapshot');
      }
      const payload = body.payload as ErsSnapshotPayload;
      setSnapshot(payload);
      setFilters((prev) => ({ ...prev, highErsThreshold: payload.config.ers_high_threshold }));
      setCfgForm({
        benchmark: payload.config.benchmark,
        universe_id: payload.config.universe_id,
        min_market_cap_cr: payload.config.min_market_cap_cr != null ? String(payload.config.min_market_cap_cr) : '',
        max_market_cap_cr: payload.config.max_market_cap_cr != null ? String(payload.config.max_market_cap_cr) : '',
        min_liquidity_cr: String(payload.config.min_liquidity_cr ?? 0),
        rs_weight: String(Math.round(payload.config.rs_weight * 100)),
        accel_weight: String(Math.round(payload.config.accel_weight * 100)),
        latest_accel_weight: String(Math.round(payload.config.latest_accel_weight * 100)),
        prev_accel_weight: String(Math.round(payload.config.prev_accel_weight * 100)),
        ers_high_threshold: String(payload.config.ers_high_threshold ?? 80),
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to load ERS data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchSnapshot();
  }, [fetchSnapshot]);

  const handleRefresh = async () => {
    setRefreshing(true);
    setError(null);
    try {
      const res = await fetch('/api/ers/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refreshBenchmark: true, backfillWeeks: 156 }),
      });
      const body = await readApiJson(res);
      if (!res.ok || !body.ok || !body.payload) {
        throw new Error((body.error as string) || 'ERS refresh failed');
      }
      setSnapshot(body.payload as ErsSnapshotPayload);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'ERS refresh failed');
    } finally {
      setRefreshing(false);
    }
  };

  const openStockDetail = async (symbol: string) => {
    setSelectedSymbol(symbol);
    setDetailLoading(true);
    setStockDetail(null);
    try {
      const res = await fetch(`/api/ers/stock?symbol=${encodeURIComponent(symbol)}&weeks=52`);
      const body = await readApiJson(res);
      if (res.ok && body.ok && body.payload) {
        setStockDetail(body.payload as ErsStockDetailPayload);
      }
    } finally {
      setDetailLoading(false);
    }
  };

  const openBacktest = async () => {
    setShowBacktest(true);
    if (backtestReport) return;
    setBacktestLoading(true);
    try {
      const res = await fetch('/api/ers/backtest');
      const body = await readApiJson(res);
      if (res.ok && body.ok && body.report) {
        setBacktestReport(body.report as ErsBacktestReport);
      }
    } finally {
      setBacktestLoading(false);
    }
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setCfgError(null);
    const rsW = Number(cfgForm.rs_weight);
    const acW = Number(cfgForm.accel_weight);
    const laW = Number(cfgForm.latest_accel_weight);
    const paW = Number(cfgForm.prev_accel_weight);
    if (Math.abs(rsW + acW - 100) > 0.01) {
      setCfgError('RS Score weight and Acceleration Score weight must sum to 100%.');
      return;
    }
    if (Math.abs(laW + paW - 100) > 0.01) {
      setCfgError('Latest Acceleration weight and Previous Acceleration weight must sum to 100%.');
      return;
    }
    setSavingCfg(true);
    try {
      const res = await fetch('/api/ers/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          benchmark: cfgForm.benchmark,
          universe_id: cfgForm.universe_id,
          min_market_cap_cr: cfgForm.min_market_cap_cr ? Number(cfgForm.min_market_cap_cr) : null,
          max_market_cap_cr: cfgForm.max_market_cap_cr ? Number(cfgForm.max_market_cap_cr) : null,
          min_liquidity_cr: Number(cfgForm.min_liquidity_cr || 0),
          rs_weight: rsW / 100,
          accel_weight: acW / 100,
          latest_accel_weight: laW / 100,
          prev_accel_weight: paW / 100,
          ers_high_threshold: Number(cfgForm.ers_high_threshold || 80),
        }),
      });
      const body = await readApiJson(res);
      if (!res.ok || !body.ok || !body.payload) {
        throw new Error((body.error as string) || 'Failed to update configuration');
      }
      setSnapshot(body.payload as ErsSnapshotPayload);
      setShowSettings(false);
    } catch (err) {
      setCfgError(err instanceof Error ? err.message : 'Failed to update settings');
    } finally {
      setSavingCfg(false);
    }
  };

  const effectiveFilters = useMemo(
    () => ({ ...filters, search: deferredSearch }),
    [filters, deferredSearch],
  );

  const filteredStocks = useMemo(() => {
    if (!snapshot) return [];
    return filterErsStocks(snapshot.stocks, effectiveFilters);
  }, [snapshot, effectiveFilters]);

  const sortedStocks = useMemo(
    () => sortErsStocks(filteredStocks, sortKey, sortAsc),
    [filteredStocks, sortKey, sortAsc],
  );

  const pagedStocks = useMemo(
    () => sortedStocks.slice(page * pageSize, (page + 1) * pageSize),
    [sortedStocks, page],
  );

  const totalPages = Math.max(1, Math.ceil(sortedStocks.length / pageSize));

  const filterOptions = useMemo(() => {
    if (!snapshot) return { sectors: [], industries: [], subIndustries: [], stages: [] };
    const sectors = Array.from(new Set(snapshot.stocks.map((s) => s.sector))).sort();
    const industries = Array.from(new Set(snapshot.stocks.map((s) => s.industry))).sort();
    const subIndustries = Array.from(new Set(snapshot.stocks.map((s) => s.subIndustry))).sort();
    const stages = Array.from(new Set(snapshot.stocks.map((s) => s.stage))).sort();
    return { sectors, industries, subIndustries, stages };
  }, [snapshot]);

  const matrixStocks = useMemo(() => {
    if (matrixTopN === 'ALL') return sortedStocks;
    return sortedStocks.slice(0, matrixTopN);
  }, [sortedStocks, matrixTopN]);

  // Compute Matrix bounds symmetric or data-driven around 0
  const matrixGeometry = useMemo(() => {
    const w = 960;
    const h = 440;
    const pad = { l: 56, r: 24, t: 24, b: 36 };
    const iw = w - pad.l - pad.r;
    const ih = h - pad.t - pad.b;

    const xs = matrixStocks.map((s) => s.rawRs12w);
    const ys = matrixStocks.map((s) => s.weightedAccel);
    const maxAbsX = Math.max(15, ...xs.map((v) => Math.abs(v)), 25) / matrixZoom;
    const maxAbsY = Math.max(10, ...ys.map((v) => Math.abs(v)), 20) / matrixZoom;

    const minX = -maxAbsX + matrixPan.x;
    const maxX = maxAbsX + matrixPan.x;
    const minY = -maxAbsY + matrixPan.y;
    const maxY = maxAbsY + matrixPan.y;

    const toPxX = (v: number) => pad.l + ((v - minX) / (maxX - minX)) * iw;
    const toPxY = (v: number) => pad.t + ih - ((v - minY) / (maxY - minY)) * ih;

    return { w, h, pad, iw, ih, minX, maxX, minY, maxY, toPxX, toPxY };
  }, [matrixStocks, matrixZoom, matrixPan]);

  const handleSort = (k: ErsSortKey) => {
    if (sortKey === k) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(k);
      setSortAsc(k === 'symbol' || k === 'rank');
    }
    setPage(0);
  };

  const handleExportCsv = () => {
    const csv = buildErsCsv(sortedStocks);
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ers_leaders_${snapshot?.asOfDate ?? 'latest'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const toggleScreener = (sc: ErsQuickScreener) => {
    setFilters((prev) => ({
      ...DEFAULT_ERS_FILTERS,
      highErsThreshold: prev.highErsThreshold,
      screener: prev.screener === sc ? 'all' : sc,
    }));
    setPage(0);
  };

  if (loading && !snapshot) {
    return (
      <div className="ers-page">
        <div className="ers-panel ers-header">
          <div className="ers-title-wrap">
            <h1>Emerging Stock Leaders</h1>
            <p>Loading weekly ERS snapshot and historical trends…</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="ers-page">
      {/* A. Header */}
      <section className="ers-panel ers-header">
        <div className="ers-title-wrap">
          <h1>Emerging Stock Leaders</h1>
          <p>Discover stocks with accelerating relative strength.</p>
          {snapshot && (
            <div className="ers-meta-chips">
              <span className="ers-chip">
                Benchmark: <strong>{snapshot.benchmarkLabel}</strong>
              </span>
              <span className="ers-chip">
                Universe:{' '}
                <strong>
                  {snapshot.config.min_market_cap_cr != null || snapshot.config.max_market_cap_cr != null
                    ? `₹${snapshot.config.min_market_cap_cr ?? 0}–${snapshot.config.max_market_cap_cr ?? '∞'} Cr`
                    : 'All Eligible Equities'}
                </strong>
              </span>
              <span className="ers-chip">
                Timeframe: <strong>12W Rolling (Weekly)</strong>
              </span>
              <span className="ers-chip">
                Last Completed Week: <strong>{formatDisplayDate(snapshot.asOfDate)}</strong>
              </span>
              <span className="ers-chip">
                Weights:{' '}
                <strong>
                  {Math.round(snapshot.config.rs_weight * 100)}/{Math.round(snapshot.config.accel_weight * 100)}
                </strong>
              </span>
              <span className="ers-chip">
                Refresh Status:{' '}
                <strong style={{ color: snapshot.refreshStatus?.status === 'failed' ? 'var(--ers-red)' : 'var(--ers-green)' }}>
                  {snapshot.refreshStatus?.status === 'failed' ? 'Failed (Retained Last Valid)' : 'Healthy'}
                </strong>
              </span>
            </div>
          )}
        </div>

        <div className="ers-header-actions">
          <button type="button" className="ers-btn" onClick={openBacktest}>
            <BarChart3 size={14} /> Validation & Backtest
          </button>
          <button type="button" className="ers-btn" onClick={() => setShowSettings(true)}>
            <Settings size={14} /> Settings
          </button>
          <button type="button" className="ers-btn ers-btn-primary" onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw size={14} className={refreshing ? 'spin' : ''} />
            {refreshing ? 'Refreshing…' : 'Refresh Weekly ERS'}
          </button>
        </div>
      </section>

      {error && (
        <div className="ers-panel" style={{ padding: '10px 16px', color: 'var(--ers-red)', fontSize: 13 }}>
          {error}
        </div>
      )}

      {/* B. Summary Cards */}
      {snapshot && (
        <section className="ers-summary-grid" aria-label="ERS Summary Metrics">
          <button
            type="button"
            className={`ers-stat-card ${filters.screener === 'all' && filters.category === 'ALL' ? 'active' : ''}`}
            onClick={() => {
              setFilters({ ...DEFAULT_ERS_FILTERS, highErsThreshold: snapshot.config.ers_high_threshold });
              setPage(0);
            }}
          >
            <span className="ers-stat-label">Eligible Stocks</span>
            <span className="ers-stat-value">{snapshot.summary.totalEligible.toLocaleString('en-IN')}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-green ${filters.screener === 'emerging-leaders' ? 'active' : ''}`}
            onClick={() => toggleScreener('emerging-leaders')}
          >
            <span className="ers-stat-label">Emerging Leaders</span>
            <span className="ers-stat-value">{snapshot.summary.emergingLeaders}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-blue ${filters.screener === 'early-recovery' ? 'active' : ''}`}
            onClick={() => toggleScreener('early-recovery')}
          >
            <span className="ers-stat-label">Early Recovery</span>
            <span className="ers-stat-value">{snapshot.summary.earlyRecovery}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-green ${filters.minErs === String(snapshot.config.ers_high_threshold) ? 'active' : ''}`}
            onClick={() => {
              setFilters((p) => ({
                ...DEFAULT_ERS_FILTERS,
                highErsThreshold: p.highErsThreshold,
                minErs: p.minErs ? '' : String(snapshot.config.ers_high_threshold),
              }));
              setPage(0);
            }}
          >
            <span className="ers-stat-label">ERS Above {snapshot.config.ers_high_threshold}</span>
            <span className="ers-stat-value">{snapshot.summary.ersAbove80}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-amber ${filters.screener === 'pre-stage2' ? 'active' : ''}`}
            onClick={() => toggleScreener('pre-stage2')}
          >
            <span className="ers-stat-label">Pre-Stage 2</span>
            <span className="ers-stat-value">{snapshot.summary.preStage2}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-green ${filters.screener === 'early-stage2' ? 'active' : ''}`}
            onClick={() => toggleScreener('early-stage2')}
          >
            <span className="ers-stat-label">Early Stage 2</span>
            <span className="ers-stat-value">{snapshot.summary.earlyStage2}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-gray ${filters.screener === 'unclassified' ? 'active' : ''}`}
            onClick={() => toggleScreener('unclassified')}
          >
            <span className="ers-stat-label">Unclassified</span>
            <span className="ers-stat-value">{snapshot.summary.unclassified}</span>
          </button>
          <button
            type="button"
            className={`ers-stat-card tone-blue ${filters.screener === 'new-emerging' ? 'active' : ''}`}
            onClick={() => toggleScreener('new-emerging')}
          >
            <span className="ers-stat-label">New Leaders (1W)</span>
            <span className="ers-stat-value">{snapshot.summary.newlyEmergingThisWeek}</span>
          </button>
        </section>
      )}

      {/* Quick Screeners + Advanced Filters */}
      <section className="ers-panel">
        <div className="ers-screeners-bar">
          <span style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            Screeners:
          </span>
          {(
            [
              ['all', 'All Eligible'],
              ['emerging-leaders', 'Emerging Leaders'],
              ['early-recovery', 'Early Recovery'],
              ['pre-stage2', 'Pre-Stage 2 Opportunities'],
              ['early-stage2', 'Early Stage 2 Opportunities'],
              ['unclassified', 'Unclassified Opportunities'],
              ['fastest-improving', 'Fastest Improving (4W)'],
              ['new-emerging', 'New Emerging Leaders'],
            ] as Array<[ErsQuickScreener, string]>
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              className="ers-screener-pill"
              aria-pressed={filters.screener === id}
              onClick={() => {
                setFilters((p) => ({ ...p, screener: id }));
                setPage(0);
              }}
            >
              {label}
            </button>
          ))}
          <button
            type="button"
            className={`ers-btn ${showFilters ? 'ers-btn-active' : ''}`}
            style={{ marginLeft: 'auto' }}
            onClick={() => setShowFilters((s) => !s)}
          >
            <Filter size={13} /> {showFilters ? 'Hide Filters' : 'Advanced Filters'}
          </button>
        </div>

        {showFilters && (
          <div className="ers-filters-grid">
            <div className="ers-field">
              <label>Opportunity Category</label>
              <select
                value={filters.category}
                onChange={(e) => setFilters((p) => ({ ...p, category: e.target.value as ErsCategory | 'ALL' }))}
              >
                <option value="ALL">All Categories</option>
                <option value="Emerging Leader">Emerging Leader</option>
                <option value="Early Recovery">Early Recovery</option>
                <option value="Losing Momentum">Losing Momentum</option>
                <option value="Underperformer">Underperformer</option>
                <option value="Neutral">Neutral</option>
              </select>
            </div>
            <div className="ers-field">
              <label>Stage Classification</label>
              <select value={filters.stage} onChange={(e) => setFilters((p) => ({ ...p, stage: e.target.value }))}>
                <option value="ALL">All Stages</option>
                {filterOptions.stages.map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </div>
            <div className="ers-field">
              <label>Sector</label>
              <select value={filters.sector} onChange={(e) => setFilters((p) => ({ ...p, sector: e.target.value }))}>
                <option value="ALL">All Sectors</option>
                {filterOptions.sectors.map((sec) => (
                  <option key={sec} value={sec}>{sec}</option>
                ))}
              </select>
            </div>
            <div className="ers-field">
              <label>Industry</label>
              <select value={filters.industry} onChange={(e) => setFilters((p) => ({ ...p, industry: e.target.value }))}>
                <option value="ALL">All Industries</option>
                {filterOptions.industries.map((ind) => (
                  <option key={ind} value={ind}>{ind}</option>
                ))}
              </select>
            </div>
            <div className="ers-field">
              <label>Basic Industry</label>
              <select value={filters.subIndustry} onChange={(e) => setFilters((p) => ({ ...p, subIndustry: e.target.value }))}>
                <option value="ALL">All Basic Industries</option>
                {filterOptions.subIndustries.map((sub) => (
                  <option key={sub} value={sub}>{sub}</option>
                ))}
              </select>
            </div>
            <div className="ers-field">
              <label>Classification Availability</label>
              <select
                value={filters.classificationAvailability}
                onChange={(e) =>
                  setFilters((p) => ({
                    ...p,
                    classificationAvailability: e.target.value as ErsFilterState['classificationAvailability'],
                  }))
                }
              >
                <option value="all">All (Classified + Unclassified)</option>
                <option value="classified">Classified Only</option>
                <option value="unclassified">Unclassified Only</option>
              </select>
            </div>
            <div className="ers-field">
              <label>Min Market Cap (Cr)</label>
              <input type="number" value={filters.minMcapCr} onChange={(e) => setFilters((p) => ({ ...p, minMcapCr: e.target.value }))} placeholder="e.g. 500" />
            </div>
            <div className="ers-field">
              <label>Max Market Cap (Cr)</label>
              <input type="number" value={filters.maxMcapCr} onChange={(e) => setFilters((p) => ({ ...p, maxMcapCr: e.target.value }))} placeholder="e.g. 50000" />
            </div>
            <div className="ers-field">
              <label>ERS Score Range</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input type="number" value={filters.minErs} onChange={(e) => setFilters((p) => ({ ...p, minErs: e.target.value }))} placeholder="Min" style={{ width: '50%' }} />
                <input type="number" value={filters.maxErs} onChange={(e) => setFilters((p) => ({ ...p, maxErs: e.target.value }))} placeholder="Max" style={{ width: '50%' }} />
              </div>
            </div>
            <div className="ers-field">
              <label>RS Score Range</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input type="number" value={filters.minRsScore} onChange={(e) => setFilters((p) => ({ ...p, minRsScore: e.target.value }))} placeholder="Min" style={{ width: '50%' }} />
                <input type="number" value={filters.maxRsScore} onChange={(e) => setFilters((p) => ({ ...p, maxRsScore: e.target.value }))} placeholder="Max" style={{ width: '50%' }} />
              </div>
            </div>
            <div className="ers-field">
              <label>Accel Score Range</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input type="number" value={filters.minAccelScore} onChange={(e) => setFilters((p) => ({ ...p, minAccelScore: e.target.value }))} placeholder="Min" style={{ width: '50%' }} />
                <input type="number" value={filters.maxAccelScore} onChange={(e) => setFilters((p) => ({ ...p, maxAccelScore: e.target.value }))} placeholder="Max" style={{ width: '50%' }} />
              </div>
            </div>
            <div className="ers-field">
              <label>Min ERS Δ 1W / 4W</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input type="number" value={filters.minErsChg1w} onChange={(e) => setFilters((p) => ({ ...p, minErsChg1w: e.target.value }))} placeholder="1W ≥" style={{ width: '50%' }} />
                <input type="number" value={filters.minErsChg4w} onChange={(e) => setFilters((p) => ({ ...p, minErsChg4w: e.target.value }))} placeholder="4W ≥" style={{ width: '50%' }} />
              </div>
            </div>
            <div className="ers-field">
              <label>Min Liquidity (Cr/day)</label>
              <input type="number" value={filters.minLiquidityCr} onChange={(e) => setFilters((p) => ({ ...p, minLiquidityCr: e.target.value }))} placeholder="e.g. 5" />
            </div>
            <div className="ers-field">
              <label>Dist from 200-DMA (%)</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input type="number" value={filters.minDist200Dma} onChange={(e) => setFilters((p) => ({ ...p, minDist200Dma: e.target.value }))} placeholder="Min %" style={{ width: '50%' }} />
                <input type="number" value={filters.maxDist200Dma} onChange={(e) => setFilters((p) => ({ ...p, maxDist200Dma: e.target.value }))} placeholder="Max %" style={{ width: '50%' }} />
              </div>
            </div>
            <div className="ers-field" style={{ justifyContent: 'flex-end' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', color: 'var(--text-primary)' }}>
                <input
                  type="checkbox"
                  checked={filters.above200DmaOnly}
                  onChange={(e) => setFilters((p) => ({ ...p, above200DmaOnly: e.target.checked }))}
                />
                Above 200-DMA Only
              </label>
              <button
                type="button"
                className="ers-btn"
                onClick={() => setFilters({ ...DEFAULT_ERS_FILTERS, highErsThreshold: filters.highErsThreshold })}
              >
                Reset All Filters
              </button>
            </div>
          </div>
        )}
      </section>

      {/* C. Emerging Strength Matrix */}
      <section className="ers-panel">
        <div className="ers-matrix-header">
          <div>
            <h2 style={{ margin: 0, fontSize: 15, fontWeight: 700 }}>
              Emerging Strength Matrix <small style={{ fontWeight: 400, color: 'var(--text-muted)' }}>· Proprietary ERS Matrix (not an official RRG chart)</small>
            </h2>
            <small style={{ color: 'var(--text-muted)' }}>
              X-axis: Raw 12W Relative Strength (%) · Y-axis: Raw Weighted Acceleration (pp) · Click any dot for full stock analysis
            </small>
          </div>
          <div className="ers-matrix-controls">
            <input
              type="text"
              placeholder="Highlight symbol…"
              value={highlightSym}
              onChange={(e) => setHighlightSym(e.target.value.toUpperCase())}
              style={{ padding: '5px 8px', borderRadius: 6, border: '1px solid var(--border-subtle)', background: 'var(--bg-subtle)', color: 'var(--text-primary)', fontSize: 12, width: 130 }}
            />
            <select
              value={String(matrixTopN)}
              onChange={(e) => setMatrixTopN(e.target.value === 'ALL' ? 'ALL' : (Number(e.target.value) as 20 | 50 | 100))}
              style={{ padding: '5px 8px', borderRadius: 6, border: '1px solid var(--border-subtle)', background: 'var(--bg-subtle)', color: 'var(--text-primary)', fontSize: 12 }}
            >
              <option value="20">Top 20</option>
              <option value="50">Top 50</option>
              <option value="100">Top 100</option>
              <option value="ALL">All ({sortedStocks.length})</option>
            </select>
            <select
              value={String(matrixTrailWeeks)}
              onChange={(e) => setMatrixTrailWeeks(Number(e.target.value) as 0 | 4 | 8)}
              style={{ padding: '5px 8px', borderRadius: 6, border: '1px solid var(--border-subtle)', background: 'var(--bg-subtle)', color: 'var(--text-primary)', fontSize: 12 }}
            >
              <option value="0">Trails: Off</option>
              <option value="4">Trails: 4W</option>
              <option value="8">Trails: 8W</option>
            </select>
            <button type="button" className="ers-btn" onClick={() => setMatrixZoom((z) => Math.min(4, z * 1.35))} title="Zoom In">
              <ZoomIn size={13} />
            </button>
            <button type="button" className="ers-btn" onClick={() => setMatrixZoom((z) => Math.max(0.5, z / 1.35))} title="Zoom Out">
              <ZoomOut size={13} />
            </button>
            <button
              type="button"
              className="ers-btn"
              onClick={() => {
                setMatrixZoom(1);
                setMatrixPan({ x: 0, y: 0 });
              }}
              title="Reset View"
            >
              <RotateCcw size={13} />
            </button>
          </div>
        </div>

        <div className="ers-matrix-canvas-wrap">
          <svg
            viewBox={`0 0 ${matrixGeometry.w} ${matrixGeometry.h}`}
            className="ers-matrix-svg"
            onMouseLeave={() => setHoveredStock(null)}
          >
            {(() => {
              const { w, h, pad, iw, ih, toPxX, toPxY } = matrixGeometry;
              const zx = Math.max(pad.l, Math.min(w - pad.r, toPxX(0)));
              const zy = Math.max(pad.t, Math.min(h - pad.b, toPxY(0)));
              return (
                <>
                  {/* Quadrant Fills */}
                  <rect x={zx} y={pad.t} width={Math.max(0, w - pad.r - zx)} height={Math.max(0, zy - pad.t)} fill="rgba(22, 163, 74, 0.08)" />
                  <rect x={pad.l} y={pad.t} width={Math.max(0, zx - pad.l)} height={Math.max(0, zy - pad.t)} fill="rgba(37, 99, 235, 0.08)" />
                  <rect x={zx} y={zy} width={Math.max(0, w - pad.r - zx)} height={Math.max(0, h - pad.b - zy)} fill="rgba(217, 119, 6, 0.08)" />
                  <rect x={pad.l} y={zy} width={Math.max(0, zx - pad.l)} height={Math.max(0, h - pad.b - zy)} fill="rgba(220, 38, 38, 0.08)" />

                  {/* Zero Axes */}
                  <line x1={zx} x2={zx} y1={pad.t} y2={h - pad.b} stroke="currentColor" strokeOpacity={0.35} strokeDasharray="4 4" />
                  <line x1={pad.l} x2={w - pad.r} y1={zy} y2={zy} stroke="currentColor" strokeOpacity={0.35} strokeDasharray="4 4" />

                  {/* Quadrant Labels */}
                  <text x={w - pad.r - 10} y={pad.t + 18} textAnchor="end" fontSize="11.5" fontWeight="700" fill="#16a34a">
                    EMERGING LEADERS (+RS, +Accel)
                  </text>
                  <text x={pad.l + 10} y={pad.t + 18} textAnchor="start" fontSize="11.5" fontWeight="700" fill="#2563eb">
                    EARLY RECOVERY (-RS, +Accel)
                  </text>
                  <text x={w - pad.r - 10} y={h - pad.b - 10} textAnchor="end" fontSize="11.5" fontWeight="700" fill="#d97706">
                    LOSING MOMENTUM (+RS, -Accel)
                  </text>
                  <text x={pad.l + 10} y={h - pad.b - 10} textAnchor="start" fontSize="11.5" fontWeight="700" fill="#dc2626">
                    UNDERPERFORMERS (-RS, -Accel)
                  </text>

                  {/* Axis Titles */}
                  <text x={pad.l + iw / 2} y={h - 8} textAnchor="middle" fontSize="11" fill="currentColor" opacity={0.7}>
                    Raw 12-Week Relative Strength vs {snapshot?.benchmarkLabel ?? 'Nifty 500 TRI'} (%)
                  </text>
                  <text
                    x={16}
                    y={pad.t + ih / 2}
                    textAnchor="middle"
                    fontSize="11"
                    fill="currentColor"
                    opacity={0.7}
                    transform={`rotate(-90, 16, ${pad.t + ih / 2})`}
                  >
                    Weighted RS Acceleration (pp)
                  </text>

                  {/* Historical Trails for highlighted or selected stock */}
                  {matrixTrailWeeks > 0 &&
                    matrixStocks
                      .filter((s) => s.symbol === selectedSymbol || (highlightSym && s.symbol.includes(highlightSym)))
                      .map((s) => {
                        const pts = s.trail.slice(-matrixTrailWeeks);
                        if (pts.length < 2) return null;
                        const poly = pts.map((pt) => `${toPxX(pt.rawRs12w)},${toPxY(pt.weightedAccel)}`).join(' ');
                        return (
                          <g key={`trail-${s.symbol}`}>
                            <polyline fill="none" stroke={CATEGORY_COLOR[s.opportunityCategory]} strokeWidth={2} strokeOpacity={0.75} points={poly} />
                            {pts.slice(0, -1).map((pt, idx) => (
                              <circle
                                key={pt.date}
                                cx={toPxX(pt.rawRs12w)}
                                cy={toPxY(pt.weightedAccel)}
                                r={2.5 + idx * 0.3}
                                fill={CATEGORY_COLOR[s.opportunityCategory]}
                                opacity={0.45}
                              />
                            ))}
                          </g>
                        );
                      })}

                  {/* Scatter Dots */}
                  {matrixStocks.map((s) => {
                    const cx = toPxX(s.rawRs12w);
                    const cy = toPxY(s.weightedAccel);
                    if (cx < pad.l || cx > w - pad.r || cy < pad.t || cy > h - pad.b) return null;
                    const isHi = (highlightSym && s.symbol.includes(highlightSym)) || s.symbol === selectedSymbol;
                    const col = CATEGORY_COLOR[s.opportunityCategory];
                    return (
                      <g
                        key={s.symbol}
                        style={{ cursor: 'pointer' }}
                        onMouseEnter={(ev) => {
                          const rect = (ev.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                          setHoveredStock({ stock: s, x: ev.clientX - rect.left, y: ev.clientY - rect.top });
                        }}
                        onClick={() => void openStockDetail(s.symbol)}
                      >
                        <circle
                          cx={cx}
                          cy={cy}
                          r={isHi ? 7 : 4.5}
                          fill={col}
                          fillOpacity={isHi ? 0.95 : 0.78}
                          stroke={isHi ? '#ffffff' : 'rgba(0,0,0,0.25)'}
                          strokeWidth={isHi ? 2 : 1}
                        />
                        {(isHi || matrixTopN === 20) && (
                          <text x={cx + 7} y={cy + 3} fontSize="10" fontWeight={isHi ? '700' : '600'} fill="currentColor">
                            {s.symbol}
                          </text>
                        )}
                      </g>
                    );
                  })}
                </>
              );
            })()}
          </svg>

          {hoveredStock && (
            <div
              className="ers-tooltip"
              style={{
                left: Math.min(hoveredStock.x + 14, 640),
                top: Math.max(12, hoveredStock.y - 20),
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                <strong>{hoveredStock.stock.symbol}</strong>
                <span className={`ers-badge ${CATEGORY_CLASS[hoveredStock.stock.opportunityCategory]}`}>
                  {hoveredStock.stock.opportunityCategory}
                </span>
              </div>
              <div className="ers-muted" style={{ marginBottom: 6 }}>{hoveredStock.stock.name}</div>
              <div>ERS Score: <strong>{hoveredStock.stock.ersScore.toFixed(1)}</strong> (RS {hoveredStock.stock.rsScore.toFixed(0)} · Accel {hoveredStock.stock.accelScore.toFixed(0)})</div>
              <div>Raw 12W RS: <strong>{fmtSigned(hoveredStock.stock.rawRs12w, 2, '%')}</strong></div>
              <div>Weighted Accel: <strong>{fmtSigned(hoveredStock.stock.weightedAccel, 2, ' pp')}</strong></div>
              <div>Market Cap: <strong>{hoveredStock.stock.marketCapCr != null ? `₹${hoveredStock.stock.marketCapCr.toLocaleString('en-IN')} Cr` : '—'}</strong></div>
              <div>Stage: <strong>{hoveredStock.stock.stage}</strong></div>
              <div>Industry: <strong>{hoveredStock.stock.industry}</strong></div>
            </div>
          )}
        </div>
      </section>

      {/* D. Ranked Opportunities Table */}
      <section className="ers-panel">
        <div className="ers-table-toolbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
              <Search size={14} style={{ position: 'absolute', left: 9, opacity: 0.5 }} />
              <input
                type="text"
                value={filters.search}
                onChange={(e) => {
                  setFilters((p) => ({ ...p, search: e.target.value }));
                  setPage(0);
                }}
                placeholder="Search symbol, company, industry…"
                style={{
                  padding: '6px 10px 6px 28px',
                  borderRadius: 6,
                  border: '1px solid var(--border-subtle)',
                  background: 'var(--bg-subtle)',
                  color: 'var(--text-primary)',
                  fontSize: 12.5,
                  width: 240,
                }}
              />
            </div>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Showing <strong>{sortedStocks.length}</strong> of {snapshot?.stocks.length ?? 0} stocks
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, position: 'relative' }}>
            <button type="button" className="ers-btn" onClick={() => setShowColMenu((v) => !v)}>
              <SlidersHorizontal size={13} /> Columns
            </button>
            <button type="button" className="ers-btn" onClick={handleExportCsv}>
              <Download size={13} /> Export CSV
            </button>

            {showColMenu && (
              <div
                style={{
                  position: 'absolute',
                  right: 0,
                  top: '110%',
                  zIndex: 30,
                  background: 'var(--bg-card)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 8,
                  padding: 10,
                  minWidth: 190,
                  boxShadow: '0 8px 24px rgba(0,0,0,0.2)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                }}
              >
                {OPTIONAL_COLUMNS.map((c) => (
                  <label key={c.id} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={visibleCols.has(c.id)}
                      onChange={() => {
                        setVisibleCols((prev) => {
                          const next = new Set(prev);
                          if (next.has(c.id)) next.delete(c.id);
                          else next.add(c.id);
                          return next;
                        });
                      }}
                    />
                    {c.label}
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="ers-table-scroll">
          <table className="ers-table">
            <thead>
              <tr>
                <th onClick={() => handleSort('rank')}>Rank</th>
                <th onClick={() => handleSort('symbol')}>Symbol</th>
                <th>Company</th>
                {visibleCols.has('marketCapCr') && <th className="ers-num" onClick={() => handleSort('marketCapCr')}>MCap (Cr)</th>}
                {visibleCols.has('sector') && <th>Sector</th>}
                {visibleCols.has('industry') && <th>Industry</th>}
                {visibleCols.has('subIndustry') && <th>Basic Industry</th>}
                {visibleCols.has('rawRs12w') && <th className="ers-num" onClick={() => handleSort('rawRs12w')}>Raw 12W RS</th>}
                {visibleCols.has('rsScore') && <th className="ers-num" onClick={() => handleSort('rsScore')}>RS Score</th>}
                {visibleCols.has('weightedAccel') && <th className="ers-num" onClick={() => handleSort('weightedAccel')}>Raw Accel</th>}
                {visibleCols.has('accelScore') && <th className="ers-num" onClick={() => handleSort('accelScore')}>Accel Score</th>}
                <th className="ers-num" onClick={() => handleSort('ersScore')}>ERS Score</th>
                {visibleCols.has('ersChange1w') && <th className="ers-num" onClick={() => handleSort('ersChange1w')}>ERS Δ 1W</th>}
                {visibleCols.has('ersChange4w') && <th className="ers-num" onClick={() => handleSort('ersChange4w')}>ERS Δ 4W</th>}
                <th>Opportunity</th>
                {visibleCols.has('stage') && <th>Stage</th>}
                {visibleCols.has('dist200DmaPct') && <th className="ers-num" onClick={() => handleSort('dist200DmaPct')}>200-DMA %</th>}
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {pagedStocks.length === 0 ? (
                <tr>
                  <td colSpan={18} style={{ textAlign: 'center', padding: 24 }} className="ers-muted">
                    No stocks match the current filters.
                  </td>
                </tr>
              ) : (
                pagedStocks.map((s) => (
                  <tr
                    key={s.symbol}
                    className={selectedSymbol === s.symbol ? 'selected' : ''}
                    onClick={() => void openStockDetail(s.symbol)}
                  >
                    <td>#{s.rank}</td>
                    <td><strong>{s.symbol}</strong></td>
                    <td style={{ maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis' }}>{s.name}</td>
                    {visibleCols.has('marketCapCr') && (
                      <td className="ers-num">{s.marketCapCr != null ? s.marketCapCr.toLocaleString('en-IN', { maximumFractionDigits: 0 }) : '—'}</td>
                    )}
                    {visibleCols.has('sector') && <td>{s.sector}</td>}
                    {visibleCols.has('industry') && <td>{s.industry}</td>}
                    {visibleCols.has('subIndustry') && <td>{s.subIndustry}</td>}
                    {visibleCols.has('rawRs12w') && (
                      <td className={`ers-num ${s.rawRs12w >= 0 ? 'ers-pos' : 'ers-neg'}`}>{fmtSigned(s.rawRs12w, 2, '%')}</td>
                    )}
                    {visibleCols.has('rsScore') && <td className="ers-num">{s.rsScore.toFixed(1)}</td>}
                    {visibleCols.has('weightedAccel') && (
                      <td className={`ers-num ${s.weightedAccel >= 0 ? 'ers-pos' : 'ers-neg'}`}>{fmtSigned(s.weightedAccel, 2, ' pp')}</td>
                    )}
                    {visibleCols.has('accelScore') && <td className="ers-num">{s.accelScore.toFixed(1)}</td>}
                    <td className="ers-num"><strong>{s.ersScore.toFixed(1)}</strong></td>
                    {visibleCols.has('ersChange1w') && (
                      <td className={`ers-num ${(s.ersChange1w ?? 0) > 0 ? 'ers-pos' : (s.ersChange1w ?? 0) < 0 ? 'ers-neg' : 'ers-muted'}`}>
                        {fmtSigned(s.ersChange1w, 1)}
                      </td>
                    )}
                    {visibleCols.has('ersChange4w') && (
                      <td className={`ers-num ${(s.ersChange4w ?? 0) > 0 ? 'ers-pos' : (s.ersChange4w ?? 0) < 0 ? 'ers-neg' : 'ers-muted'}`}>
                        {fmtSigned(s.ersChange4w, 1)}
                      </td>
                    )}
                    <td>
                      <span className={`ers-badge ${CATEGORY_CLASS[s.opportunityCategory]}`}>
                        {s.opportunityCategory}
                      </span>
                    </td>
                    {visibleCols.has('stage') && <td>{s.stage}</td>}
                    {visibleCols.has('dist200DmaPct') && (
                      <td className={`ers-num ${(s.dist200DmaPct ?? 0) >= 0 ? 'ers-pos' : 'ers-neg'}`}>
                        {fmtSigned(s.dist200DmaPct, 1, '%')}
                      </td>
                    )}
                    <td>
                      <button
                        type="button"
                        className="ers-btn"
                        style={{ padding: '3px 8px', fontSize: 11 }}
                        onClick={(ev) => {
                          ev.stopPropagation();
                          void openStockDetail(s.symbol);
                        }}
                      >
                        Analyze
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 16px', borderTop: '1px solid var(--border-subtle)', fontSize: 12 }}>
          <span className="ers-muted">Page {page + 1} of {totalPages}</span>
          <div style={{ display: 'flex', gap: 6 }}>
            <button type="button" className="ers-btn" disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>
              Previous
            </button>
            <button type="button" className="ers-btn" disabled={page + 1 >= totalPages} onClick={() => setPage((p) => p + 1)}>
              Next
            </button>
          </div>
        </div>

        {snapshot && <div className="ers-disclosure">{snapshot.disclosure}</div>}
      </section>

      {/* E. Individual Stock Analysis Drawer */}
      {selectedSymbol && (
        <div className="ers-modal-backdrop" onClick={() => setSelectedSymbol(null)}>
          <aside className="ers-drawer" onClick={(e) => e.stopPropagation()} aria-label="Individual Stock ERS Analysis">
            <div className="ers-drawer-header">
              <div>
                <h2 style={{ margin: 0, fontSize: 18 }}>
                  {stockDetail?.symbol ?? selectedSymbol}{' '}
                  <small style={{ fontWeight: 500, color: 'var(--text-muted)' }}>· {stockDetail?.name ?? 'Loading…'}</small>
                </h2>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 6, fontSize: 12 }}>
                  <span>MCap: <strong>{stockDetail?.marketCapCr != null ? `₹${stockDetail.marketCapCr.toLocaleString('en-IN')} Cr` : '—'}</strong></span>
                  <span>· Stage: <strong>{stockDetail?.stage ?? '—'}</strong></span>
                  <span>· Sector: <strong>{stockDetail?.sector ?? 'Unclassified'}</strong></span>
                  <span>· Industry: <strong>{stockDetail?.industry ?? 'Unclassified'}</strong></span>
                  <span>· Basic Ind: <strong>{stockDetail?.subIndustry ?? 'Unclassified'}</strong></span>
                </div>
              </div>
              <button type="button" className="ers-btn" onClick={() => setSelectedSymbol(null)}>
                <X size={15} />
              </button>
            </div>

            {detailLoading || !stockDetail ? (
              <div className="ers-muted">Loading detailed ERS analytics…</div>
            ) : (
              <>
                <div className="ers-kpi-row">
                  <div className="ers-kpi-box">
                    <small>Current ERS Score</small>
                    <strong>{stockDetail.latest ? Number(stockDetail.latest.ers_score).toFixed(1) : '—'}</strong>
                    <small>
                      1W: {fmtSigned(stockDetail.ersChange1w, 1)} · 4W: {fmtSigned(stockDetail.ersChange4w, 1)} · 12W: {fmtSigned(stockDetail.ersChange12w, 1)}
                    </small>
                  </div>
                  <div className="ers-kpi-box">
                    <small>RS Score (12W)</small>
                    <strong>{stockDetail.latest ? Number(stockDetail.latest.rs_score).toFixed(1) : '—'}</strong>
                    <small>Raw RS: {stockDetail.latest ? fmtSigned(Number(stockDetail.latest.raw_rs_12w), 2, '%') : '—'}</small>
                  </div>
                  <div className="ers-kpi-box">
                    <small>Acceleration Score</small>
                    <strong>{stockDetail.latest ? Number(stockDetail.latest.accel_score).toFixed(1) : '—'}</strong>
                    <small>Weighted: {stockDetail.latest ? fmtSigned(Number(stockDetail.latest.weighted_accel), 2, ' pp') : '—'}</small>
                  </div>
                  <div className="ers-kpi-box">
                    <small>Category & Streak</small>
                    <div style={{ marginTop: 4 }}>
                      <span className={`ers-badge ${CATEGORY_CLASS[(stockDetail.latest?.opportunity_category as ErsCategory) ?? 'Neutral']}`}>
                        {String(stockDetail.latest?.opportunity_category ?? 'Neutral')}
                      </span>
                    </div>
                    <small>{stockDetail.consecutiveImprovementWeeks}w improving streak</small>
                  </div>
                </div>

                {/* 3 Separate 4-Week Relative Return Bars */}
                {stockDetail.latest && (
                  <div className="ers-chart-card">
                    <h4>Three Non-Overlapping 4-Week Relative Returns</h4>
                    <div className="ers-period-bars">
                      {[
                        { label: 'Period 1 (Weeks 1–4, Oldest)', val: Number(stockDetail.latest.rs_p1) },
                        { label: 'Period 2 (Weeks 5–8, Middle)', val: Number(stockDetail.latest.rs_p2) },
                        { label: 'Period 3 (Weeks 9–12, Latest)', val: Number(stockDetail.latest.rs_p3) },
                      ].map((p) => (
                        <div key={p.label} className="ers-period-bar">
                          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{p.label}</div>
                          <div className={p.val >= 0 ? 'ers-pos' : 'ers-neg'} style={{ fontSize: 17, fontWeight: 700, margin: '4px 0' }}>
                            {fmtSigned(p.val, 2, '%')}
                          </div>
                          <div style={{ height: 6, borderRadius: 3, background: 'var(--bg-subtle)', overflow: 'hidden' }}>
                            <div
                              style={{
                                width: `${Math.min(100, Math.abs(p.val) * 3)}%`,
                                height: '100%',
                                background: p.val >= 0 ? 'var(--ers-green)' : 'var(--ers-red)',
                              }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Historical ERS Score Line Chart */}
                <div className="ers-chart-card">
                  <h4>Historical ERS Score (Weekly)</h4>
                  <MiniLineChart
                    data={stockDetail.history}
                    series={[{ key: 'ersScore', label: 'ERS Score', color: '#2563eb' }]}
                    yDomain={[0, 100]}
                  />
                </div>

                {/* Historical RS & Acceleration Score Charts */}
                <div className="ers-chart-card">
                  <h4>Historical RS Score & Acceleration Score</h4>
                  <MiniLineChart
                    data={stockDetail.history}
                    series={[
                      { key: 'rsScore', label: 'RS Score (12W)', color: '#16a34a' },
                      { key: 'accelScore', label: 'Acceleration Score', color: '#d97706' },
                    ]}
                    yDomain={[0, 100]}
                  />
                </div>

                {/* Stock vs Benchmark Normalized Performance */}
                <div className="ers-chart-card">
                  <h4>Stock vs {snapshot?.benchmarkLabel ?? 'Nifty 500 TRI'} (Normalized Base = 100)</h4>
                  <MiniLineChart
                    data={stockDetail.normalizedPerformance}
                    series={[
                      { key: 'stockNorm', label: stockDetail.symbol, color: '#2563eb' },
                      { key: 'benchNorm', label: snapshot?.benchmarkLabel ?? 'Benchmark', color: '#64748b' },
                    ]}
                  />
                </div>

                {/* Category Transitions */}
                {stockDetail.transitions.length > 0 && (
                  <div className="ers-chart-card">
                    <h4>Recent Opportunity Category Transitions</h4>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12 }}>
                      {stockDetail.transitions.slice(-6).reverse().map((tr, i) => (
                        <div key={`${formatDisplayDate(tr.date)}-${i}`} style={{ display: 'flex', justifyContent: 'space-between' }}>
                          <span className="ers-muted">{formatDisplayDate(tr.date)}</span>
                          <span>{tr.from} → <strong>{tr.to}</strong></span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </aside>
        </div>
      )}

      {/* Settings Modal */}
      {showSettings && (
        <div className="ers-modal-backdrop" onClick={() => setShowSettings(false)}>
          <div className="ers-drawer" style={{ width: 'min(480px, 100vw)' }} onClick={(e) => e.stopPropagation()}>
            <div className="ers-drawer-header">
              <h2 style={{ margin: 0, fontSize: 17 }}>ERS Configuration Settings</h2>
              <button type="button" className="ers-btn" onClick={() => setShowSettings(false)}>
                <X size={15} />
              </button>
            </div>
            <form onSubmit={handleSaveConfig} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div className="ers-field">
                <label>Benchmark</label>
                <select value={cfgForm.benchmark} onChange={(e) => setCfgForm((p) => ({ ...p, benchmark: e.target.value }))}>
                  <option value="NIFTY_500_TRI">Nifty 500 TRI (Default)</option>
                  <option value="NIFTY_50_TRI">Nifty 50 TRI</option>
                  <option value="NIFTY_500">Nifty 500 (Price Index)</option>
                </select>
              </div>
              <div className="ers-field">
                <label>Research Universe</label>
                <select
                  value={cfgForm.universe_id}
                  onChange={(e) => {
                    const uid = e.target.value;
                    setCfgForm((p) => ({
                      ...p,
                      universe_id: uid,
                      min_market_cap_cr: uid === 'india_eq_all' ? '' : uid === 'india_eq_500_50000' ? '500' : p.min_market_cap_cr,
                      max_market_cap_cr: uid === 'india_eq_all' ? '' : uid === 'india_eq_500_50000' ? '50000' : p.max_market_cap_cr,
                    }));
                  }}
                >
                  <option value="india_eq_500_50000">Default Research Universe (₹500–50,000 Cr)</option>
                  <option value="india_eq_all">All Eligible Indian Equities (No MCap Filter)</option>
                  <option value="india_eq_custom">Custom Market Cap Range</option>
                </select>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div className="ers-field">
                  <label>Min Market Cap (Cr)</label>
                  <input type="number" value={cfgForm.min_market_cap_cr} onChange={(e) => setCfgForm((p) => ({ ...p, min_market_cap_cr: e.target.value, universe_id: 'india_eq_custom' }))} />
                </div>
                <div className="ers-field">
                  <label>Max Market Cap (Cr)</label>
                  <input type="number" value={cfgForm.max_market_cap_cr} onChange={(e) => setCfgForm((p) => ({ ...p, max_market_cap_cr: e.target.value, universe_id: 'india_eq_custom' }))} />
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div className="ers-field">
                  <label>RS Score Weight (%)</label>
                  <input type="number" value={cfgForm.rs_weight} onChange={(e) => setCfgForm((p) => ({ ...p, rs_weight: e.target.value }))} />
                </div>
                <div className="ers-field">
                  <label>Acceleration Score Weight (%)</label>
                  <input type="number" value={cfgForm.accel_weight} onChange={(e) => setCfgForm((p) => ({ ...p, accel_weight: e.target.value }))} />
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div className="ers-field">
                  <label>Latest Acceleration Weight (%)</label>
                  <input type="number" value={cfgForm.latest_accel_weight} onChange={(e) => setCfgForm((p) => ({ ...p, latest_accel_weight: e.target.value }))} />
                </div>
                <div className="ers-field">
                  <label>Previous Acceleration Weight (%)</label>
                  <input type="number" value={cfgForm.prev_accel_weight} onChange={(e) => setCfgForm((p) => ({ ...p, prev_accel_weight: e.target.value }))} />
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div className="ers-field">
                  <label>Min Liquidity (Cr/day)</label>
                  <input type="number" value={cfgForm.min_liquidity_cr} onChange={(e) => setCfgForm((p) => ({ ...p, min_liquidity_cr: e.target.value }))} />
                </div>
                <div className="ers-field">
                  <label>High ERS Threshold</label>
                  <input type="number" value={cfgForm.ers_high_threshold} onChange={(e) => setCfgForm((p) => ({ ...p, ers_high_threshold: e.target.value }))} />
                </div>
              </div>
              {cfgError && <div style={{ color: 'var(--ers-red)', fontSize: 12 }}>{cfgError}</div>}
              <p className="ers-muted" style={{ fontSize: 11.5, margin: 0 }}>
                Changing weightages creates a new versioned calculation and preserves all prior historical snapshots intact.
              </p>
              <button type="submit" className="ers-btn ers-btn-primary" disabled={savingCfg}>
                <Activity size={14} /> {savingCfg ? 'Recalculating…' : 'Save & Calculate Versioned Snapshot'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Backtest & Validation Modal */}
      {showBacktest && (
        <div className="ers-modal-backdrop" onClick={() => setShowBacktest(false)}>
          <div className="ers-drawer" style={{ width: 'min(920px, 100vw)' }} onClick={(e) => e.stopPropagation()}>
            <div className="ers-drawer-header">
              <div>
                <h2 style={{ margin: 0, fontSize: 18 }}>ERS Historical Validation & Weight Sensitivity</h2>
                <small className="ers-muted">Comparing Configurations A–F across 3M, 6M, 12M, and 24M forward returns, drawdowns & multibagger capture</small>
              </div>
              <button type="button" className="ers-btn" onClick={() => setShowBacktest(false)}>
                <X size={15} />
              </button>
            </div>
            {backtestLoading || !backtestReport ? (
              <div className="ers-muted">Loading backtest report…</div>
            ) : (
              <>
                <div className="ers-meta-chips">
                  <span className="ers-chip">History: <strong>{backtestReport.historyStart} → {backtestReport.historyEnd}</strong></span>
                  <span className="ers-chip">OOS Split: <strong>{formatDisplayDate(backtestReport.splitDate)}</strong></span>
                  <span className="ers-chip">Sampled Weeks: <strong>{backtestReport.evalWeeksCount}</strong></span>
                </div>
                <div className="ers-table-scroll">
                  <table className="ers-table">
                    <thead>
                      <tr>
                        <th>Config</th>
                        <th className="ers-num">3M Fwd</th>
                        <th className="ers-num">6M Fwd</th>
                        <th className="ers-num">12M Fwd</th>
                        <th className="ers-num">24M Fwd</th>
                        <th className="ers-num">OOS 12M</th>
                        <th className="ers-num">12M MDD</th>
                        <th className="ers-num">MB Capture</th>
                        <th className="ers-num">False Pos</th>
                        <th className="ers-num">Turnover</th>
                      </tr>
                    </thead>
                    <tbody>
                      {backtestReport.configurations.map((c) => (
                        <tr key={c.code} className={c.code === 'D' ? 'selected' : ''}>
                          <td><strong>{c.code}</strong> · {c.name}</td>
                          <td className="ers-num">{fmtSigned(c.overall.fwd_3m, 2, '%')}</td>
                          <td className="ers-num">{fmtSigned(c.overall.fwd_6m, 2, '%')}</td>
                          <td className="ers-num"><strong>{fmtSigned(c.overall.fwd_12m, 2, '%')}</strong></td>
                          <td className="ers-num">{fmtSigned(c.overall.fwd_24m, 2, '%')}</td>
                          <td className="ers-num">{fmtSigned(c.outOfSample.fwd_12m, 2, '%')}</td>
                          <td className="ers-num ers-neg">{fmtNum(c.overall.mdd_12m, 2, '%')}</td>
                          <td className="ers-num">{fmtNum(c.multibaggerCaptureRatePct, 1, '%')}</td>
                          <td className="ers-num">{fmtNum(c.falsePositiveRatePct, 1, '%')}</td>
                          <td className="ers-num">{fmtNum(c.weeklyTurnoverPct, 1, '%')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="ers-chart-card">
                  <h4>Methodology & Limitations</h4>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: 'var(--text-secondary)' }}>
                    {backtestReport.methodologyNotes.map((n, i) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
