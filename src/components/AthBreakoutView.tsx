import React, { useDeferredValue, useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, Download, Search } from 'lucide-react';
import athRaw from '../data/athBreakouts.json';
import type { Quadrant } from '../types/rrg';
import type { AthBreakoutStockRow, AthBreakoutsPayload } from '../types/terminal';

const payload = athRaw as AthBreakoutsPayload;

type BucketTab = 'latest_breakout' | 'all_3m' | 'near_ath_coil';
type RrgAlignFilter = 'all' | 'monthly_bull' | 'weekly_bull';
type SortKey = 'consolidationMonths' | 'pctAbovePriorAth' | 'volumeRatio12m' | 'priorAth' | 'currentPrice';

const QUAD_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

/** 24M monthly close sparkline with a dashed horizontal line at priorAth */
const MonthlyAthSparkline: React.FC<{ pts: number[]; priorAth: number; isBreakout: boolean }> = ({
  pts,
  priorAth,
  isBreakout,
}) => {
  if (pts.length < 2) return null;
  const w = 128;
  const h = 34;
  const pad = 3;
  const minV = Math.min(...pts, priorAth) * 0.98;
  const maxV = Math.max(...pts, priorAth) * 1.02;
  const span = Math.max(0.01, maxV - minV);
  const toX = (i: number) => pad + (i / (pts.length - 1)) * (w - pad * 2);
  const toY = (v: number) => pad + ((maxV - v) / span) * (h - pad * 2);
  const linePts = pts.map((v, i) => `${toX(i).toFixed(1)},${toY(v).toFixed(1)}`).join(' ');
  const yAth = toY(priorAth);
  const lastX = toX(pts.length - 1);
  const lastY = toY(pts[pts.length - 1]);

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden="true" style={{ display: 'block' }}>
      <line
        x1={pad}
        x2={w - pad}
        y1={yAth}
        y2={yAth}
        stroke="#f59e0b"
        strokeWidth={1}
        strokeDasharray="3 2"
      />
      <polyline
        fill="none"
        stroke={isBreakout ? '#10b981' : '#3b82f6'}
        strokeWidth={1.6}
        strokeLinejoin="round"
        strokeLinecap="round"
        points={linePts}
      />
      <circle cx={lastX} cy={lastY} r={2.6} fill={isBreakout ? '#10b981' : '#3b82f6'} />
    </svg>
  );
};

export const AthBreakoutView: React.FC = () => {
  const [bucketTab, setBucketTab] = useState<BucketTab>('latest_breakout');
  const [minMonths, setMinMonths] = useState<number>(6);
  const [minVolRatio, setMinVolRatio] = useState<number>(1.2);
  const [rrgAlign, setRrgAlign] = useState<RrgAlignFilter>('all');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [sortKey, setSortKey] = useState<SortKey>('consolidationMonths');
  const [sortAsc, setSortAsc] = useState<boolean>(false);

  const sectors = useMemo(() => {
    const set = new Set<string>();
    for (const s of payload.stocks) {
      if (s.sector) set.add(s.sector);
    }
    return Array.from(set).sort();
  }, []);

  const filtered = useMemo(() => {
    const q = deferredSearch.trim().toLowerCase();
    return payload.stocks
      .filter((s) => {
        if (bucketTab === 'latest_breakout') return s.bucket === 'latest_breakout';
        if (bucketTab === 'all_3m') return s.bucket === 'latest_breakout' || s.bucket === 'recent_breakout';
        return s.bucket === 'near_ath_coil';
      })
      .filter((s) => s.consolidationMonths >= minMonths)
      .filter((s) => (s.volumeRatio12m ?? 1) >= minVolRatio)
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => {
        if (rrgAlign === 'monthly_bull') {
          return s.monthlyRrgQuadrant === 'Leading' || s.monthlyRrgQuadrant === 'Improving';
        }
        if (rrgAlign === 'weekly_bull') {
          return s.weeklyRrgQuadrant === 'Leading' || s.weeklyRrgQuadrant === 'Improving';
        }
        return true;
      })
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
  }, [bucketTab, minMonths, minVolRatio, sectorFilter, rrgAlign, deferredSearch, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortAsc((v) => !v);
    else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const renderSortIcon = (key: SortKey) => {
    if (sortKey !== key) return <ArrowUpDown size={12} />;
    return sortAsc ? <ArrowUp size={12} /> : <ArrowDown size={12} />;
  };

  const handleExportCsv = () => {
    const header = 'Symbol,Name,Sector,SubIndustry,Bucket,BreakoutMonth,PriorATH,PriorATHMonth,ConsolidationMonths,CurrentPrice,PctVsPriorATH,MonthlyRRG,WeeklyRRG\n';
    const body = filtered
      .map(
        (s: AthBreakoutStockRow) =>
          `${s.symbol},"${s.name.replace(/"/g, '""')}","${s.sector}","${s.subIndustry}",${s.bucket},${s.breakoutMonth ?? ''},${s.priorAth},${s.priorAthMonth},${s.consolidationMonths},${s.currentPrice},${s.pctAbovePriorAth},${s.monthlyRrgQuadrant},${s.weeklyRrgQuadrant}`,
      )
      .join('\n');
    const blob = new Blob([header + body], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `nifty500-monthly-ath-breakouts-${bucketTab}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const total3m = (payload.counts.latest_breakout ?? 0) + (payload.counts.recent_breakout ?? 0);

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Monthly All-Time High (ATH) Breakout Screener</h1>
            <p className="terminal-subtitle">
              Siddharth Bhanushali-style monthly breakout scan across Nifty Total Market &amp; liquid NSE equities ({payload.historyStartMonth} → {payload.latestCompletedMonth}): flags stocks breaking a multi-month/multi-year ATH close after ≥6 months of consolidation.
            </p>
          </div>
          <button type="button" className="watchlist-chip" onClick={handleExportCsv}>
            <Download size={13} />
            <span>Export CSV ({filtered.length})</span>
          </button>
        </div>

        {/* Bucket Tabs */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'latest_breakout' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('latest_breakout')}
          >
            <span>Fresh Monthly Breakouts ({payload.latestCompletedMonth})</span>
            <strong>{payload.counts.latest_breakout ?? 0}</strong>
          </button>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'all_3m' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('all_3m')}
          >
            <span>Last 3M Breakouts</span>
            <strong>{total3m}</strong>
          </button>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'near_ath_coil' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('near_ath_coil')}
          >
            <span>Near-ATH Coils (≤6% Below)</span>
            <strong>{payload.counts.near_ath_coil ?? 0}</strong>
          </button>
        </div>

        {/* Filter Bar */}
        <div className="flows-panel" style={{ marginBottom: 14, padding: '12px 14px' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6 }}>
              <span className="terminal-subtitle" style={{ marginRight: 4 }}>Min Consolidation:</span>
              {[6, 12, 24, 36].map((m) => (
                <button
                  key={m}
                  type="button"
                  className={`currency-btn ${minMonths === m ? 'active' : ''}`}
                  style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid var(--border-subtle)' }}
                  onClick={() => setMinMonths(m)}
                >
                  ≥ {m}M{m >= 12 ? ` (${m / 12}Y+)` : ''}
                </button>
              ))}

              <span className="terminal-subtitle" style={{ marginLeft: 8, marginRight: 4 }}>Monthly Vol:</span>
              {[
                { val: 0, label: 'All' },
                { val: 1.0, label: '≥1.0x' },
                { val: 1.2, label: '≥1.2x' },
                { val: 1.5, label: '≥1.5x' },
                { val: 2.0, label: '≥2.0x' },
              ].map((opt) => (
                <button
                  key={opt.label}
                  type="button"
                  className={`currency-btn ${minVolRatio === opt.val ? 'active' : ''}`}
                  style={{ padding: '4px 9px', borderRadius: 6, border: '1px solid var(--border-subtle)' }}
                  onClick={() => setMinVolRatio(opt.val)}
                >
                  {opt.label}
                </button>
              ))}

              <span className="terminal-subtitle" style={{ marginLeft: 8, marginRight: 4 }}>RRG:</span>
              {[
                { id: 'all', label: 'All' },
                { id: 'monthly_bull', label: 'Monthly Lead/Imp' },
                { id: 'weekly_bull', label: 'Weekly Lead/Imp' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className={`currency-btn ${rrgAlign === opt.id ? 'active' : ''}`}
                  style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid var(--border-subtle)' }}
                  onClick={() => setRrgAlign(opt.id as RrgAlignFilter)}
                >
                  {opt.label}
                </button>
              ))}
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
                  aria-label="Search ATH breakout stocks"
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

        {/* Table */}
        <div className="table-scroll">
          <table className="rrg-table rotation-table">
            <thead>
              <tr>
                <th style={{ textAlign: 'left' }}>Stock</th>
                <th style={{ textAlign: 'left' }}>Sector / Sub-Industry</th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('consolidationMonths')}>
                    <span>Base Length</span>
                    <span className="sort-icon">{renderSortIcon('consolidationMonths')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('priorAth')}>
                    <span>Prior ATH (Date)</span>
                    <span className="sort-icon">{renderSortIcon('priorAth')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('currentPrice')}>
                    <span>Current Price</span>
                    <span className="sort-icon">{renderSortIcon('currentPrice')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('pctAbovePriorAth')}>
                    <span>vs Prior ATH</span>
                    <span className="sort-icon">{renderSortIcon('pctAbovePriorAth')}</span>
                  </button>
                </th>
                <th>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('volumeRatio12m')}>
                    <span>Vol vs 12M</span>
                    <span className="sort-icon">{renderSortIcon('volumeRatio12m')}</span>
                  </button>
                </th>
                <th style={{ textAlign: 'left' }}>Monthly / Weekly RRG</th>
                <th style={{ textAlign: 'left' }}>24M vs ATH Line</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={9} style={{ textAlign: 'center', padding: 24, color: 'var(--text-muted)' }}>
                    No stocks match the current consolidation, volume &amp; RRG filters.
                  </td>
                </tr>
              ) : (
                filtered.map((s) => (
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
                      <span className={`quadrant-badge ${s.consolidationMonths >= 24 ? 'badge-leading' : 'badge-improving'}`}>
                        {s.consolidationMonths}M ({(s.consolidationMonths / 12).toFixed(1)}Y)
                      </span>
                      {s.breakoutMonth && (
                        <div className="terminal-subtitle" style={{ fontSize: 10.5, marginTop: 2 }}>
                          BO: {s.breakoutMonth}
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>₹{s.priorAth.toLocaleString('en-IN')}</div>
                      <div className="terminal-subtitle" style={{ fontSize: 11 }}>{s.priorAthMonth}</div>
                    </td>
                    <td style={{ fontWeight: 700 }}>₹{s.currentPrice.toLocaleString('en-IN')}</td>
                    <td className={s.pctAbovePriorAth >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                      {s.pctAbovePriorAth >= 0 ? '+' : ''}{s.pctAbovePriorAth.toFixed(2)}%
                    </td>
                    <td>
                      <span className={`quadrant-badge ${(s.volumeRatio12m ?? 1) >= 1.5 ? 'badge-leading' : (s.volumeRatio12m ?? 1) >= 1.2 ? 'badge-improving' : 'badge-weakening'}`}>
                        {(s.volumeRatio12m ?? 1).toFixed(2)}x
                      </span>
                    </td>
                    <td style={{ textAlign: 'left' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexWrap: 'wrap' }}>
                        <span className={`quadrant-badge ${QUAD_BADGE_CLASS[s.monthlyRrgQuadrant]}`} title="Monthly RRG">
                          M: {s.monthlyRrgQuadrant}
                        </span>
                        <span className={`quadrant-badge ${QUAD_BADGE_CLASS[s.weeklyRrgQuadrant]}`} title="Weekly RRG">
                          W: {s.weeklyRrgQuadrant}
                        </span>
                        {s.isWeeklyCurlUp && (
                          <span className="quadrant-badge badge-improving" style={{ fontSize: 10 }}>
                            Curl-Up
                          </span>
                        )}
                      </div>
                    </td>
                    <td style={{ textAlign: 'left' }}>
                      <MonthlyAthSparkline
                        pts={s.sparklineMonthly}
                        priorAth={s.priorAth}
                        isBreakout={s.bucket !== 'near_ath_coil'}
                      />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
