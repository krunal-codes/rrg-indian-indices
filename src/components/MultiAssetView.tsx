import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Download, FileSpreadsheet, Filter, Info, RefreshCw, Search, Wand2, X } from 'lucide-react';
import {
  exportRrgTableCsv,
  exportSvgSnapshotPng,
  getMultiAssetBootstrap,
  MULTI_ASSET_CATEGORIES,
  MULTI_ASSET_DEFAULTS,
} from '../data/terminalData';
import type {
  Quadrant,
  RrgBootstrapPayload,
  RrgInstrument,
  Timeframe,
  ZoneFilter,
} from '../types/rrg';
import { getQuadrant, resolveSeriesWindow } from '../types/rrg';
import { IndiaFlag } from './IndiaFlag';
import { RrgChart } from './RrgChart';
import { RrgTable } from './RrgTable';
import type { MultiAssetBootstrap, MultiAssetMode } from '../types/terminal';

const ZONE_OPTIONS: ZoneFilter[] = ['All', 'Leading', 'Weakening', 'Lagging', 'Improving'];

const QUADRANT_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

export const MultiAssetView: React.FC = () => {
  const [payload, setPayload] = useState<MultiAssetBootstrap>(() => getMultiAssetBootstrap());
  const [mode, setMode] = useState<MultiAssetMode>('global');
  const [timeframeByMode, setTimeframeByMode] = useState<Record<MultiAssetMode, Timeframe>>({
    global: 'monthly',
    india: 'weekly',
  });
  const [benchmarkByMode, setBenchmarkByMode] = useState<Record<MultiAssetMode, string>>({
    global: 'ACWI',
    india: 'NIFTY_50',
  });
  const [selectedIdsByMode, setSelectedIdsByMode] = useState<Record<MultiAssetMode, string[]>>({
    global: MULTI_ASSET_DEFAULTS.global,
    india: MULTI_ASSET_DEFAULTS.india,
  });
  const [hiddenIdsByMode, setHiddenIdsByMode] = useState<Record<MultiAssetMode, string[]>>({
    global: [],
    india: [],
  });
  const [tailLength, setTailLength] = useState<number>(6);
  const [includePartial, setIncludePartial] = useState<boolean>(true);
  const [zoneFilter, setZoneFilter] = useState<ZoneFilter>('All');
  const [zoneMenuOpen, setZoneMenuOpen] = useState<boolean>(false);
  const [showInfo, setShowInfo] = useState<boolean>(false);
  const [windowEndIndex, setWindowEndIndex] = useState<number>(9999);
  const [isAnimating, setIsAnimating] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [activeCat, setActiveCat] = useState<string>('all');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const svgRef = useRef<SVGSVGElement | null>(null);

  const activeBootstrap: RrgBootstrapPayload = payload[mode];
  const timeframe = timeframeByMode[mode];
  const benchmarkId = benchmarkByMode[mode];
  const benchmarks = activeBootstrap.benchmarks;
  const activeBenchmark = benchmarks.find((b) => b.id === benchmarkId) ?? benchmarks[0];

  // Bind selected benchmark series & partial candle trimming
  const adaptedInstruments = useMemo<RrgInstrument[]>(() => {
    return activeBootstrap.instruments.map((inst) => {
      const benchSeries = inst.seriesByBenchmark?.[benchmarkId] ?? inst.series;
      const trimPartial = (pts: RrgInstrument['series']['weekly']) => {
        if (includePartial || pts.length === 0) return pts;
        return pts[pts.length - 1]?.isPartial ? pts.slice(0, -1) : pts;
      };
      return {
        ...inst,
        series: {
          weekly: trimPartial(benchSeries.weekly ?? []),
          monthly: trimPartial(benchSeries.monthly ?? []),
        },
      };
    });
  }, [activeBootstrap.instruments, benchmarkId, includePartial]);

  const instrumentMap = useMemo(() => {
    const m = new Map<string, RrgInstrument>();
    for (const inst of adaptedInstruments) m.set(inst.id, inst);
    return m;
  }, [adaptedInstruments]);

  const selectedIds = selectedIdsByMode[mode];
  const selectedSet = useMemo(() => new Set(selectedIds), [selectedIds]);
  const hiddenSet = useMemo(() => new Set(hiddenIdsByMode[mode]), [hiddenIdsByMode, mode]);

  const selectedInstruments = useMemo(
    () =>
      selectedIds
        .map((id) => instrumentMap.get(id))
        .filter((x): x is RrgInstrument => Boolean(x)),
    [selectedIds, instrumentMap],
  );

  const maxWindowIndex = useMemo(() => {
    let maxLen = 1;
    for (const inst of selectedInstruments) {
      const len = inst.series[timeframe]?.length ?? 0;
      if (len > maxLen) maxLen = len;
    }
    return Math.max(0, maxLen - 1);
  }, [selectedInstruments, timeframe]);

  useEffect(() => {
    setIsAnimating(false);
    setWindowEndIndex(maxWindowIndex);
  }, [mode, timeframe, benchmarkId, includePartial, maxWindowIndex]);

  useEffect(() => {
    if (!isAnimating) return;
    const minEnd = Math.min(Math.max(1, tailLength), maxWindowIndex);
    const timer = window.setInterval(() => {
      setWindowEndIndex((prev) => {
        if (prev >= maxWindowIndex) {
          setIsAnimating(false);
          return maxWindowIndex;
        }
        return Math.min(maxWindowIndex, prev + 1);
      });
    }, 180);
    if (windowEndIndex < minEnd) setWindowEndIndex(minEnd);
    return () => window.clearInterval(timer);
  }, [isAnimating, maxWindowIndex, tailLength, windowEndIndex]);

  const effectiveEnd = Math.min(windowEndIndex, maxWindowIndex);

  const referenceEndDate = useMemo(() => {
    let best = '';
    for (const inst of selectedInstruments) {
      const s = inst.series[timeframe] ?? [];
      const pt = s[Math.min(effectiveEnd, s.length - 1)];
      if (pt && pt.date > best) best = pt.date;
    }
    return best || activeBootstrap.asOfDate;
  }, [selectedInstruments, timeframe, effectiveEnd, activeBootstrap.asOfDate]);

  const zoneFilteredInstruments = useMemo(() => {
    if (zoneFilter === 'All') return selectedInstruments;
    return selectedInstruments.filter((inst) => {
      const { endPoint } = resolveSeriesWindow(
        inst.series[timeframe],
        effectiveEnd,
        tailLength,
        referenceEndDate,
      );
      if (!endPoint) return false;
      return getQuadrant(endPoint.rsRatio, endPoint.rsMomentum) === zoneFilter;
    });
  }, [selectedInstruments, zoneFilter, timeframe, effectiveEnd, tailLength, referenceEndDate]);

  const visibleIds = useMemo(() => {
    const s = new Set<string>();
    for (const inst of zoneFilteredInstruments) {
      if (!hiddenSet.has(inst.id)) s.add(inst.id);
    }
    return s;
  }, [zoneFilteredInstruments, hiddenSet]);

  const handleToggleOne = (id: string) => {
    setHiddenIdsByMode((prev) => {
      const cur = new Set(prev[mode]);
      if (cur.has(id)) cur.delete(id);
      else cur.add(id);
      return { ...prev, [mode]: Array.from(cur) };
    });
  };

  const handleToggleAll = (checked: boolean) => {
    setHiddenIdsByMode((prev) => ({
      ...prev,
      [mode]: checked ? [] : zoneFilteredInstruments.map((x) => x.id),
    }));
  };

  const handleSelectCategory = (catId: string) => {
    setActiveCat(catId);
    const cat = MULTI_ASSET_CATEGORIES[mode].find((c) => c.id === catId);
    if (!cat) return;
    if (cat.ids.length === 0) {
      setSelectedIdsByMode((prev) => ({ ...prev, [mode]: MULTI_ASSET_DEFAULTS[mode] }));
    } else {
      setSelectedIdsByMode((prev) => ({
        ...prev,
        [mode]: cat.ids.filter((id) => instrumentMap.has(id)),
      }));
    }
    setHiddenIdsByMode((prev) => ({ ...prev, [mode]: [] }));
  };

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setRefreshMsg(null);
    try {
      const res = await fetch('/api/multi-asset/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ includePartial }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || `HTTP ${res.status}`);
      }
      const body = (await res.json()) as { multiAsset?: MultiAssetBootstrap; error?: string };
      const data = body.multiAsset ?? (body as unknown as MultiAssetBootstrap);
      setPayload(data);
      setRefreshMsg({ kind: 'ok', text: `Updated Multi-Asset USD & INR feeds through ${data[mode].asOfDate}.` });
    } catch (e) {
      setRefreshMsg({
        kind: 'err',
        text: `Refresh failed (${e instanceof Error ? e.message : 'network error'}). Showing cached snapshot.`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  const filteredPool = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return adaptedInstruments.filter((inst) => {
      if (!q) return true;
      return (
        inst.name.toLowerCase().includes(q) ||
        inst.id.toLowerCase().includes(q) ||
        (inst.watchlist ?? '').toLowerCase().includes(q)
      );
    });
  }, [adaptedInstruments, searchQuery]);

  const unitLabel = timeframe === 'weekly' ? 'weeks' : 'months';
  const windowLeftPct = maxWindowIndex > 0 ? Math.max(0, ((effectiveEnd - tailLength) / maxWindowIndex) * 100) : 0;
  const windowWidthPct = maxWindowIndex > 0 ? Math.max(4, ((tailLength + 1) / (maxWindowIndex + 1)) * 100) : 100;

  return (
    <div className="rrg-layout">
      <main className="rrg-main-card">
        <div className="rrg-header-row">
          <div className="rrg-title-group">
            <h1 className="rrg-title">
              Multi-Asset Relative Rotation ({mode === 'global' ? 'USD' : 'INR'})
            </h1>
            <div className="info-wrap">
              <button
                type="button"
                className="info-btn"
                aria-label="About Multi-Asset & 60:40 benchmark methodology"
                onClick={() => setShowInfo((v) => !v)}
              >
                <Info size={16} />
              </button>
              {showInfo && (
                <div className="info-popover" role="tooltip">
                  Compares equities, precious/industrial metals, energy, sovereign & corporate
                  bonds, real estate/REITs, cash/T-bills, and alternatives on a unified currency basis.
                  Synthetic 60:40 benchmarks blend 60% equity + 40% sovereign/agg bond total-return
                  proxies rebalanced monthly (Global: ACWI/TLT; India: Nifty 50 / 10Y G-Sec proxy).
                </div>
              )}
            </div>
          </div>

          <div className="timeframe-group">
            <div className="currency-toggle" role="group" aria-label="Multi-asset universe mode">
              <button
                type="button"
                className={`currency-btn ${mode === 'global' ? 'active' : ''}`}
                onClick={() => setMode('global')}
              >
                Global Multi-Asset (USD)
              </button>
              <button
                type="button"
                className={`currency-btn ${mode === 'india' ? 'active' : ''}`}
                onClick={() => setMode('india')}
              >
                Indian Multi-Asset (INR)
              </button>
            </div>

            <button
              type="button"
              className="refresh-btn"
              onClick={handleRefresh}
              disabled={isRefreshing}
            >
              <RefreshCw size={14} className={isRefreshing ? 'spin' : undefined} />
              <span>{isRefreshing ? 'Refreshing…' : 'Refresh'}</span>
            </button>

            <div className="select-wrap">
              <select
                aria-label="Candle timeframe"
                className="sharp-select"
                value={timeframe}
                onChange={(e) =>
                  setTimeframeByMode((prev) => ({ ...prev, [mode]: e.target.value as Timeframe }))
                }
              >
                <option value="weekly">Weekly candle</option>
                <option value="monthly">Monthly candle</option>
              </select>
            </div>
          </div>
        </div>

        {refreshMsg && (
          <div className={`refresh-banner ${refreshMsg.kind}`} role="status">
            <span>{refreshMsg.text}</span>
            <button
              type="button"
              className="refresh-banner-close"
              onClick={() => setRefreshMsg(null)}
            >
              <X size={13} />
            </button>
          </div>
        )}

        <div className="controls-row-1">
          <div className="control-block benchmark-block">
            <label htmlFor="ma-benchmark" className="control-label">
              Benchmark:
            </label>
            <div className="select-wrap full-w">
              <select
                id="ma-benchmark"
                className="sharp-select full-w"
                value={benchmarkId}
                onChange={(e) =>
                  setBenchmarkByMode((prev) => ({ ...prev, [mode]: e.target.value }))
                }
              >
                {benchmarks.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="control-block tail-block">
            <label htmlFor="ma-tail" className="control-label">
              Tail length: <strong>{tailLength} {unitLabel}</strong>
            </label>
            <input
              id="ma-tail"
              type="range"
              min={0}
              max={30}
              disabled={isAnimating}
              value={tailLength}
              onChange={(e) => setTailLength(Number(e.target.value))}
              className="tail-range"
              style={{
                background: `linear-gradient(to right, #1677ff ${(tailLength / 30) * 100}%, #e5e7eb ${(tailLength / 30) * 100}%)`,
              }}
            />
          </div>

          <div className="partial-block">
            <span className="partial-label">Include partial candles</span>
            <button
              type="button"
              role="switch"
              aria-checked={includePartial}
              aria-label="Include partial candles"
              disabled={isAnimating}
              className={`toggle-switch ${includePartial ? 'on' : ''}`}
              onClick={() => setIncludePartial((v) => !v)}
            >
              <span className="toggle-thumb" />
            </button>
          </div>
        </div>

        <div className="controls-row-2">
          <div className="historic-block">
            <div className="historic-label">
              Showing <strong>{tailLength + 1} {unitLabel}</strong> ending <strong>{referenceEndDate}</strong>
              {zoneFilteredInstruments.some(
                (inst) =>
                  resolveSeriesWindow(
                    inst.series[timeframe],
                    effectiveEnd,
                    tailLength,
                    referenceEndDate,
                  ).endPoint?.isPartial,
              ) && (
                <span className="basis-pill">Partial thru {activeBootstrap.asOfDate}</span>
              )}
            </div>
            <div className="historic-slider-track">
              <div
                className="historic-window-fill"
                style={{
                  left: `${Math.min(windowLeftPct, 100 - windowWidthPct)}%`,
                  width: `${Math.min(windowWidthPct, 100)}%`,
                }}
              />
              <input
                type="range"
                aria-label="Historic data window"
                min={Math.min(Math.max(1, tailLength), maxWindowIndex)}
                max={maxWindowIndex}
                value={effectiveEnd}
                onChange={(e) => {
                  setIsAnimating(false);
                  setWindowEndIndex(Number(e.target.value));
                }}
                className="historic-range-input"
              />
            </div>
          </div>

          <div className="action-buttons">
            <button
              type="button"
              className="animate-btn"
              onClick={() => {
                if (isAnimating) setIsAnimating(false);
                else {
                  setWindowEndIndex(Math.min(Math.max(1, tailLength), maxWindowIndex));
                  setIsAnimating(true);
                }
              }}
            >
              <span>{isAnimating ? 'Cancel' : 'Animate'}</span>
              {isAnimating ? <X size={14} /> : <Wand2 size={14} />}
            </button>

            <button
              type="button"
              className="icon-action-btn"
              title="Download PNG Snapshot"
              onClick={() =>
                exportSvgSnapshotPng(svgRef.current, `multi-asset-${mode}-${timeframe}-${referenceEndDate}.png`)
              }
            >
              <Download size={16} />
            </button>

            <button
              type="button"
              className="icon-action-btn"
              title="Export RRG CSV"
              onClick={() =>
                exportRrgTableCsv(
                  `multi-asset-${mode}-${timeframe}-${referenceEndDate}.csv`,
                  zoneFilteredInstruments,
                  benchmarkId,
                  timeframe,
                  tailLength,
                  effectiveEnd,
                  mode === 'global' ? 'usd' : 'local',
                  mode === 'global',
                  referenceEndDate,
                )
              }
            >
              <FileSpreadsheet size={16} />
            </button>

            <div className="zone-wrap">
              <button
                type="button"
                className={`zone-btn ${zoneFilter !== 'All' ? 'filtered' : ''}`}
                onClick={() => setZoneMenuOpen((v) => !v)}
              >
                <Filter size={13} fill="currentColor" />
                <span>{zoneFilter === 'All' ? 'Zone' : zoneFilter}</span>
              </button>
              {zoneMenuOpen && (
                <div className="zone-menu" role="menu">
                  {ZONE_OPTIONS.map((z) => (
                    <button
                      key={z}
                      type="button"
                      role="menuitem"
                      className={`zone-option ${zoneFilter === z ? 'active' : ''}`}
                      onClick={() => {
                        setZoneFilter(z);
                        setZoneMenuOpen(false);
                      }}
                    >
                      {z}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        <RrgChart
          instruments={zoneFilteredInstruments}
          visibleIds={visibleIds}
          timeframe={timeframe}
          windowEndIndex={effectiveEnd}
          tailLength={tailLength}
          svgRef={svgRef}
        />

        <div className="rrg-legend">
          {zoneFilteredInstruments.map((inst) => {
            const visible = visibleIds.has(inst.id);
            return (
              <button
                key={inst.id}
                type="button"
                className={`legend-item ${visible ? '' : 'hidden'}`}
                onClick={() => handleToggleOne(inst.id)}
              >
                <span className="legend-swatch">
                  <span className="legend-line" style={{ backgroundColor: visible ? inst.color : '#cbd5e1' }} />
                  <span className="legend-dot" style={{ backgroundColor: visible ? inst.color : '#cbd5e1' }} />
                </span>
                <span className="legend-text">{inst.name}</span>
              </button>
            );
          })}
        </div>

        <RrgTable
          instruments={zoneFilteredInstruments}
          checkedIds={visibleIds}
          onToggleOne={handleToggleOne}
          onToggleAll={handleToggleAll}
          timeframe={timeframe}
          windowEndIndex={effectiveEnd}
          tailLength={tailLength}
          benchmark={activeBenchmark}
          universe={mode === 'global' ? 'world' : 'india'}
          currencyMode={mode === 'global' ? 'usd' : 'local'}
        />
      </main>

      <aside className="rrg-sidebar-card">
        <div className="sidebar-section-header">Multi-Asset Watchlists</div>
        <div className="watchlist-chips">
          {MULTI_ASSET_CATEGORIES[mode].map((cat) => (
            <button
              key={cat.id}
              type="button"
              className={`watchlist-chip ${activeCat === cat.id ? 'active-chip' : ''}`}
              onClick={() => handleSelectCategory(cat.id)}
            >
              {cat.label}
            </button>
          ))}
        </div>

        <div className="sidebar-search-wrap">
          <Search size={14} className="sidebar-search-icon" />
          <input
            type="text"
            className="sidebar-search-input"
            placeholder="Filter assets…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {searchQuery && (
            <button type="button" className="sidebar-search-clear" onClick={() => setSearchQuery('')}>
              <X size={13} />
            </button>
          )}
        </div>

        <div className="sidebar-list-header">
          <span>{mode === 'global' ? 'Global Multi-Asset (USD)' : 'Indian Multi-Asset (INR)'}</span>
          <span className="sidebar-count">{selectedIds.length} active</span>
        </div>

        <div className="sidebar-selected-list">
          {filteredPool.map((inst) => {
            const isSel = selectedSet.has(inst.id);
            const { endPoint } = resolveSeriesWindow(inst.series[timeframe], effectiveEnd, 0, referenceEndDate);
            const q: Quadrant = endPoint ? getQuadrant(endPoint.rsRatio, endPoint.rsMomentum) : 'Lagging';
            return (
              <div
                key={inst.id}
                className={`sidebar-selected-item ${isSel ? 'ma-selected' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => {
                  setSelectedIdsByMode((prev) => {
                    const cur = new Set(prev[mode]);
                    if (cur.has(inst.id)) cur.delete(inst.id);
                    else cur.add(inst.id);
                    return { ...prev, [mode]: Array.from(cur) };
                  });
                }}
              >
                <div className="sidebar-item-left">
                  <span className="ma-check-dot" style={{ backgroundColor: isSel ? inst.color : '#e2e8f0' }} />
                  {mode === 'india' ? (
                    <IndiaFlag size={16} />
                  ) : (
                    <span className="sidebar-flag-emoji">{inst.flag ?? '🌐'}</span>
                  )}
                  <div className="sidebar-item-text">
                    <span className="sidebar-item-name">{inst.name}</span>
                    <span className="sidebar-item-sub">
                      {inst.watchlist ?? inst.assetType} · {inst.returnBasis ?? 'PR'}
                      {inst.dataStatus === 'short_window' ? ' · <39p' : ''}
                    </span>
                  </div>
                </div>
                <span className={`quadrant-badge small-badge ${QUADRANT_BADGE_CLASS[q]}`}>{q}</span>
              </div>
            );
          })}
        </div>
      </aside>
    </div>
  );
};
