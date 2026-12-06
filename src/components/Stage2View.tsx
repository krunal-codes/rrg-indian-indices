import React, { useDeferredValue, useMemo, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, Download, Search, Sparkles, Upload, X } from 'lucide-react';
import stage2Raw from '../data/stage2Stocks.json';
import type { Quadrant } from '../types/rrg';
import type { Stage2StockRow, Stage2StocksPayload, WeinsteinStage } from '../types/terminal';

const defaultPayload = stage2Raw as Stage2StocksPayload;

type RrgFilter = 'All' | Quadrant | 'Curl-Up';
type SortKey = 'daysInStage2' | 'smoothnessR2' | 'dist200Pct' | 'dd52Pct' | 'ret1mPct' | 'rsRatio' | 'rsMomentum' | 'convictionRadius';

const STAGE_TABS: Array<{ id: WeinsteinStage; label: string; desc: string }> = [
  { id: 'Stage 2', label: 'Stage 2 (Uptrend)', desc: 'Price > 150 & 200-DMA, 50 > 150-DMA, rising 200-DMA, within 25% of 52W high' },
  { id: 'Stage 1', label: 'Stage 1 (Basing)', desc: 'Consolidating / basing near 150 & 200-DMA' },
  { id: 'Stage 3', label: 'Stage 3 (Topping)', desc: 'Flattening 200-DMA or slipping below 50-DMA off highs' },
  { id: 'Stage 4', label: 'Stage 4 (Downtrend)', desc: 'Below falling 200-DMA' },
];

const QUAD_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

export const Stage2View: React.FC = () => {
  const [customPayload, setCustomPayload] = useState<Stage2StocksPayload | null>(null);
  const [customInput, setCustomInput] = useState<string>('');
  const [isCheckingCustom, setIsCheckingCustom] = useState<boolean>(false);
  const [customError, setCustomError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const payload = customPayload ?? defaultPayload;

  const [stageTab, setStageTab] = useState<WeinsteinStage>('Stage 2');
  const [rrgFilter, setRrgFilter] = useState<RrgFilter>('All');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [cleanOnly, setCleanOnly] = useState<boolean>(true);
  const [freshOnly, setFreshOnly] = useState<boolean>(false);
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [displayLimit, setDisplayLimit] = useState<number>(100);
  const [sortKey, setSortKey] = useState<SortKey>('daysInStage2');
  const [sortAsc, setSortAsc] = useState<boolean>(true);

  const runCustomCheck = async (syms: string[], screenerUrl?: string) => {
    setIsCheckingCustom(true);
    setCustomError(null);
    try {
      const res = await fetch('/api/india/check-custom-stocks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ symbols: syms, screenerUrl }),
      });
      const body = await res.json();
      if (!res.ok || !body.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      setCustomPayload(body.payload as Stage2StocksPayload);
      setSectorFilter('ALL');
      setCleanOnly(false);
    } catch (err) {
      setCustomError(err instanceof Error ? err.message : 'Failed to check custom stocks');
    } finally {
      setIsCheckingCustom(false);
    }
  };

  const handleCheckCustomSubmit = () => {
    const trimmed = customInput.trim();
    if (!trimmed) return;
    if (trimmed.startsWith('https://www.screener.in/')) {
      void runCustomCheck([], trimmed);
    } else {
      const syms = trimmed
        .split(/[\s,;]+/)
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
      void runCustomCheck(syms);
    }
  };

  const handleCsvUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result || '');
      const lines = text.split(/\r?\n/).filter((l) => l.trim());
      if (lines.length < 2) return;
      const headers = lines[0].split(',').map((h) => h.replace(/"/g, '').trim().toLowerCase());
      const symColIdx = headers.findIndex((h) => h.includes('nse') || h === 'symbol' || h.includes('ticker'));
      const syms: string[] = [];
      for (const line of lines.slice(1)) {
        const cols = line.split(',').map((c) => c.replace(/"/g, '').trim());
        const candidate = symColIdx >= 0 ? cols[symColIdx] : cols[0];
        if (candidate && /^[A-Z0-9&_-]{2,20}$/i.test(candidate)) {
          syms.push(candidate.toUpperCase());
        }
      }
      if (syms.length > 0) {
        setCustomInput(syms.join(', '));
        void runCustomCheck(syms);
      } else {
        setCustomError('Could not find NSE symbols in that CSV (try pasting symbols directly).');
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const sectors = useMemo(() => {
    const set = new Set<string>();
    for (const s of payload.stocks) {
      if (s.sector) set.add(s.sector);
    }
    return Array.from(set).sort();
  }, [payload.stocks]);

  const filtered = useMemo(() => {
    const q = deferredSearch.trim().toLowerCase();
    return payload.stocks
      .filter((s) => s.stage === stageTab)
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => {
        if (rrgFilter === 'All') return true;
        if (rrgFilter === 'Curl-Up') return s.isCurlUp;
        return s.rrgQuadrant === rrgFilter;
      })
      .filter((s) => (cleanOnly && stageTab === 'Stage 2' ? Boolean(s.isCleanStage2) : true))
      .filter((s) => (freshOnly && stageTab === 'Stage 2' ? s.daysInStage2 <= 30 : true))
      .filter(
        (s) =>
          !q ||
          s.symbol.toLowerCase().includes(q) ||
          s.name.toLowerCase().includes(q) ||
          s.sector.toLowerCase().includes(q) ||
          s.subIndustry.toLowerCase().includes(q),
      )
      .sort((a, b) => {
        const av = a[sortKey] ?? 0;
        const bv = b[sortKey] ?? 0;
        return sortAsc ? av - bv : bv - av;
      });
  }, [payload.stocks, stageTab, sectorFilter, rrgFilter, cleanOnly, freshOnly, deferredSearch, sortKey, sortAsc]);

  const visibleRows = useMemo(() => filtered.slice(0, displayLimit), [filtered, displayLimit]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc((v) => !v);
    } else {
      setSortKey(key);
      setSortAsc(key === 'daysInStage2');
    }
  };

  const renderSortIcon = (key: SortKey) => {
    if (sortKey !== key) return <ArrowUpDown size={12} />;
    return sortAsc ? <ArrowUp size={12} /> : <ArrowDown size={12} />;
  };

  const handleExportCsv = () => {
    const header = 'Symbol,Name,Sector,SubIndustry,Stage,DaysInStage2,Price,1D%,1M%,Dist200%,DD52%,WeeklyRRG,CurlUp,RS-Ratio,RS-Mom,ConvictionR\n';
    const body = filtered
      .map(
        (s: Stage2StockRow) =>
          `${s.symbol},"${s.name.replace(/"/g, '""')}","${s.sector}","${s.subIndustry}",${s.stage},${s.daysInStage2},${s.price},${s.change1dPct},${s.ret1mPct},${s.dist200Pct},${s.dd52Pct},${s.rrgQuadrant},${s.isCurlUp},${s.rsRatio},${s.rsMomentum},${s.convictionRadius}`,
      )
      .join('\n');
    const blob = new Blob([header + body], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `nifty500-${stageTab.toLowerCase().replace(/\s+/g, '')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const activeStageMeta = STAGE_TABS.find((t) => t.id === stageTab)!;

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">NSE Stage 2 Screener (Weinstein Stage + Weekly RRG)</h1>
            <p className="terminal-subtitle">
              Separates absolute trend structure (Stage 1–4) from RRG rotation across Nifty Total Market &amp; liquid NSE equities. Data through <strong>{payload.asOfDate}</strong> ({payload.totalStocks} stocks).
            </p>
          </div>
          <button type="button" className="watchlist-chip" onClick={handleExportCsv}>
            <Download size={13} />
            <span>Export CSV ({filtered.length})</span>
          </button>
        </div>

        {/* Screener.in Fundamental -> Stage 2 Checker */}
        <div className="flows-panel" style={{ marginBottom: 14, padding: '12px 14px' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flex: '1 1 380px' }}>
              <Sparkles size={15} style={{ color: 'var(--accent-blue)', flexShrink: 0 }} />
              <input
                type="text"
                value={customInput}
                onChange={(e) => setCustomInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleCheckCustomSubmit();
                }}
                placeholder="Paste Screener.in symbols (e.g. APARINDS, KEI, PRESTIGE) or public screener.in/screens/... URL"
                aria-label="Paste Screener.in symbols or URL"
                style={{
                  flex: 1,
                  padding: '7px 11px',
                  borderRadius: 8,
                  border: '1px solid var(--border-subtle)',
                  background: 'var(--bg-card)',
                  color: 'var(--text-primary)',
                  fontSize: 12.5,
                }}
              />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <button
                type="button"
                className="refresh-btn"
                onClick={handleCheckCustomSubmit}
                disabled={isCheckingCustom || !customInput.trim()}
              >
                <span>{isCheckingCustom ? 'Checking…' : 'Check Stage 2 & RRG'}</span>
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv"
                style={{ display: 'none' }}
                onChange={handleCsvUpload}
              />
              <button
                type="button"
                className="watchlist-chip"
                onClick={() => fileInputRef.current?.click()}
                disabled={isCheckingCustom}
                title="Upload exported Screener.in CSV"
              >
                <Upload size={13} />
                <span>Import CSV</span>
              </button>
              {customPayload && (
                <button
                  type="button"
                  className="watchlist-chip"
                  onClick={() => {
                    setCustomPayload(null);
                    setCustomError(null);
                    setCleanOnly(true);
                  }}
                >
                  <X size={13} />
                  <span>Back to All ({defaultPayload.totalStocks})</span>
                </button>
              )}
            </div>
          </div>
          {customError && (
            <div className="neg-text" style={{ fontSize: 12, marginTop: 6 }}>
              {customError}
            </div>
          )}
          {customPayload && (
            <div className="terminal-subtitle" style={{ marginTop: 6 }}>
              Showing live check for <strong>{customPayload.totalStocks}</strong> Screener.in / custom symbols (as of {customPayload.asOfDate}). Switch between Stage 1–4 tabs above to inspect every stock.
            </div>
          )}
        </div>

        {/* Stage 1-4 Tabs */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
          {STAGE_TABS.map((tab) => {
            const count = payload.stageCounts[tab.id] ?? 0;
            const active = stageTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                className={`watchlist-chip ${active ? 'active-chip' : ''}`}
                onClick={() => setStageTab(tab.id)}
              >
                <span>{tab.label}</span>
                <strong>{count}</strong>
              </button>
            );
          })}
        </div>

        <p className="terminal-subtitle" style={{ marginBottom: 12 }}>
          {activeStageMeta.desc}
        </p>

        {/* Filter Bar */}
        <div className="flows-panel" style={{ marginBottom: 14, padding: '12px 14px' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6 }}>
              <span className="terminal-subtitle" style={{ marginRight: 4 }}>Weekly RRG:</span>
              {(['All', 'Leading', 'Improving', 'Curl-Up', 'Weakening', 'Lagging'] as RrgFilter[]).map((rf) => (
                <button
                  key={rf}
                  type="button"
                  className={`currency-btn ${rrgFilter === rf ? 'active' : ''}`}
                  style={{
                    padding: '4px 10px',
                    borderRadius: 6,
                    border: '1px solid var(--border-subtle)',
                  }}
                  onClick={() => setRrgFilter(rf)}
                >
                  {rf === 'Curl-Up' ? 'Curl-Up (Lagg→Impr)' : rf}
                </button>
              ))}
              {stageTab === 'Stage 2' && (
                <>
                  <button
                    type="button"
                    className={`watchlist-chip ${cleanOnly ? 'active-chip' : ''}`}
                    onClick={() => setCleanOnly((v) => !v)}
                    title="Smooth 200-DMA-respected trends only: <=2 crosses across 200-DMA in 6M, >=5% above 200-DMA, rising 60D 200-DMA slope, R^2 >= 0.45"
                  >
                    200-DMA Respected ({payload.stocks.filter((x) => x.isCleanStage2).length})
                  </button>
                  <button
                    type="button"
                    className={`watchlist-chip ${freshOnly ? 'active-chip' : ''}`}
                    onClick={() => setFreshOnly((v) => !v)}
                    title="Show only stocks that entered Stage 2 within the last 30 trading days"
                  >
                    Fresh S2 (≤30d)
                  </button>
                </>
              )}
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
              <select
                aria-label="Filter by sector"
                value={sectorFilter}
                onChange={(e) => setSectorFilter(e.target.value)}
                style={{
                  padding: '6px 10px',
                  borderRadius: 8,
                  border: '1px solid var(--border-subtle)',
                  background: 'var(--bg-card)',
                  color: 'var(--text-primary)',
                  fontSize: 12.5,
                }}
              >
                <option value="ALL">All Sectors ({sectors.length})</option>
                {sectors.map((sec) => (
                  <option key={sec} value={sec}>
                    {sec}
                  </option>
                ))}
              </select>

              <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
                <Search size={13} style={{ position: 'absolute', left: 9, color: 'var(--text-muted)' }} />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search symbol, sector..."
                  aria-label="Search Nifty 500 stocks"
                  style={{
                    padding: '6px 10px 6px 28px',
                    borderRadius: 8,
                    border: '1px solid var(--border-subtle)',
                    background: 'var(--bg-card)',
                    color: 'var(--text-primary)',
                    fontSize: 12.5,
                    width: 210,
                  }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Stocks Table */}
        <div className="table-scroll">
          <table className="rrg-table rotation-table">
            <thead>
              <tr>
                <th style={{ textAlign: 'left' }}>Stock</th>
                <th style={{ textAlign: 'left' }}>Sector / Sub-Industry</th>
                <th>Price (1D %)</th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('ret1mPct')}>
                    <span>1M %</span>
                    <span className="sort-icon">{renderSortIcon('ret1mPct')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('daysInStage2')}>
                    <span>Days S2</span>
                    <span className="sort-icon">{renderSortIcon('daysInStage2')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('smoothnessR2')}>
                    <span>Smooth R² / x200</span>
                    <span className="sort-icon">{renderSortIcon('smoothnessR2')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('dist200Pct')}>
                    <span>vs 200D</span>
                    <span className="sort-icon">{renderSortIcon('dist200Pct')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('dd52Pct')}>
                    <span>52W High</span>
                    <span className="sort-icon">{renderSortIcon('dd52Pct')}</span>
                  </button>
                </th>
                <th style={{ textAlign: 'left' }}>Weekly RRG</th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('rsRatio')}>
                    <span>RS-Ratio / Mom</span>
                    <span className="sort-icon">{renderSortIcon('rsRatio')}</span>
                  </button>
                </th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: 'center', padding: 24, color: 'var(--text-muted)' }}>
                    No stocks match the current Stage + RRG filters.
                  </td>
                </tr>
              ) : (
                visibleRows.map((s) => (
                  <tr key={s.symbol}>
                    <td style={{ textAlign: 'left' }}>
                      <div style={{ fontWeight: 700 }}>{s.symbol}</div>
                      <div className="terminal-subtitle" style={{ fontSize: 11.5 }}>{s.name}</div>
                    </td>
                    <td style={{ textAlign: 'left' }}>
                      <div style={{ fontSize: 12.5, fontWeight: 600 }}>{s.sector}</div>
                      <div className="terminal-subtitle" style={{ fontSize: 11 }}>{s.subIndustry}</div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>₹{s.price.toLocaleString('en-IN')}</div>
                      <div className={s.change1dPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontSize: 11 }}>
                        {s.change1dPct >= 0 ? '+' : ''}{s.change1dPct.toFixed(2)}%
                      </div>
                    </td>
                    <td className={s.ret1mPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 600 }}>
                      {s.ret1mPct >= 0 ? '+' : ''}{s.ret1mPct.toFixed(1)}%
                    </td>
                    <td>
                      {s.stage === 'Stage 2' ? (
                        <span className={`quadrant-badge ${s.daysInStage2 <= 30 ? 'badge-leading' : 'badge-improving'}`}>
                          {s.daysInStage2}d
                        </span>
                      ) : (
                        <span className="muted-dash">—</span>
                      )}
                    </td>
                    <td>
                      <span className={`quadrant-badge ${(s.smoothnessR2 ?? 0) >= 0.65 ? 'badge-leading' : (s.smoothnessR2 ?? 0) >= 0.45 ? 'badge-improving' : 'badge-weakening'}`}>
                        {(s.smoothnessR2 ?? 0).toFixed(2)}
                      </span>
                      <span className="muted-dash" style={{ marginLeft: 5, fontSize: 11 }} title="200-DMA crosses in last 120 trading days">
                        {s.crosses200_120d ?? 0}x
                      </span>
                      {s.cleanStage2Type === 'Base Breakout' && (
                        <span className="quadrant-badge badge-improving" style={{ marginLeft: 5, fontSize: 10 }}>
                          Base BO
                        </span>
                      )}
                    </td>
                    <td className={s.dist200Pct >= 0 ? 'pos-text' : 'neg-text'}>
                      {s.dist200Pct >= 0 ? '+' : ''}{s.dist200Pct.toFixed(1)}%
                    </td>
                    <td>{s.dd52Pct.toFixed(1)}%</td>
                    <td style={{ textAlign: 'left' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 5, flexWrap: 'wrap' }}>
                        <span className={`quadrant-badge ${QUAD_BADGE_CLASS[s.rrgQuadrant]}`}>
                          {s.rrgQuadrant}
                        </span>
                        {s.isCurlUp && (
                          <span className="quadrant-badge badge-improving" style={{ fontSize: 10 }}>
                            Curl-Up
                          </span>
                        )}
                      </div>
                    </td>
                    <td>
                      <span>{s.rsRatio.toFixed(1)} / {s.rsMomentum.toFixed(1)}</span>
                      <span className="muted-dash" style={{ marginLeft: 5, fontSize: 11 }}>
                        r={s.convictionRadius.toFixed(1)}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {filtered.length > visibleRows.length && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 10, fontSize: 12.5, color: 'var(--text-muted)' }}>
            <span>
              Showing <strong>{visibleRows.length}</strong> of <strong>{filtered.length}</strong> matching stocks (CSV export includes all {filtered.length}).
            </span>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="button" className="watchlist-chip" onClick={() => setDisplayLimit((n) => n + 150)}>
                Show +150 more
              </button>
              <button type="button" className="watchlist-chip" onClick={() => setDisplayLimit(filtered.length)}>
                Show All ({filtered.length})
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
