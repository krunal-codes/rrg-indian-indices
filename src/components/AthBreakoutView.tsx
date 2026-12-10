import React, { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, Download, ExternalLink, Search } from 'lucide-react';
import { useAppDatasets } from '../data/liveData';
import { SaveStockButton } from './SaveStockButton';
import { useSavedStocks } from '../data/savedStocks';
import { stockLinks } from '../data/stockLinks';
import type { Quadrant } from '../types/rrg';
import type { AthBreakoutStockRow } from '../types/terminal';


type BucketTab = 'latest_breakout' | 'all_3m' | 'near_ath_coil';
type RrgAlignFilter = 'all' | 'monthly_bull' | 'weekly_bull';
type SortKey = 'consolidationMonths' | 'pctAbovePriorAth' | 'volumeRatio12m' | 'priorAth' | 'currentPrice';

const QUAD_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

const baseYears = (months: number) => `${Number((months / 12).toFixed(1))} years`;
const monthLabel = (month: string) => new Date(`${month}-01T00:00:00Z`).toLocaleDateString('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' });

const MonthlyAthSparkline: React.FC<{ stock: AthBreakoutStockRow }> = ({ stock }) => {
  const points = stock.athTrend?.points ?? [];
  if (points.length < 2) return <span className="terminal-subtitle">Chart history unavailable</span>;
  const w = 360, h = 98, left = 6, right = 350, top = 27, bottom = 73;
  const last = points.at(-1)!;
  const firstTime = Date.parse(points[0].date), spanTime = Math.max(1, Date.parse(last.date) - firstTime);
  const x = (date: string) => left + (Date.parse(date) - firstTime) / spanTime * (right - left);
  const values = [...points.map(p => p.close), stock.priorAth];
  const low = Math.min(...values), span = Math.max(.01, Math.max(...values) - low);
  const y = (value: number) => bottom - (value - low) / span * (bottom - top);
  const peak = points.find(point => point.date.startsWith(stock.priorAthMonth));
  const baseEnd = stock.breakoutMonth ? points.find(point => point.date.startsWith(stock.breakoutMonth!)) : last;
  const pct = `${stock.pctAbovePriorAth >= 0 ? '+' : ''}${stock.pctAbovePriorAth.toFixed(1)}%`;
  const money = (value: number) => `₹${value.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
  return <svg className="ath-visual-chart" viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${stock.symbol}: prior ATH, current price and ${baseYears(stock.consolidationMonths)} base`}>
    <title>{`${stock.symbol} · Prior monthly ATH ${money(stock.priorAth)} (${monthLabel(stock.priorAthMonth)}) · Current ${money(stock.currentPrice)} (${pct}) · Base ${baseYears(stock.consolidationMonths)} · ${points[0].date} to ${last.date}`}</title>
    <text x={left} y="12" fontSize="10" fill="var(--text-secondary)">ATH {money(stock.priorAth)} · {monthLabel(stock.priorAthMonth)}</text>
    <text x={right} y="12" textAnchor="end" fontSize="10" fill="var(--text-primary)">Now {money(stock.currentPrice)} · {pct}</text>
    <line x1={left} x2={right} y1={y(stock.priorAth)} y2={y(stock.priorAth)} stroke="var(--mini-reference)" strokeWidth="2" vectorEffect="non-scaling-stroke" />
    <polyline points={points.map(point => `${x(point.date)},${y(point.close)}`).join(' ')} fill="none" stroke="var(--mini-price)" strokeWidth="2.5" vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
    {peak && <circle cx={x(peak.date)} cy={y(stock.priorAth)} r="2.7" fill="var(--mini-reference)" />}
    <circle cx={x(last.date)} cy={y(last.close)} r="3" fill="var(--mini-price)" />
    {peak && baseEnd && <>
      <path d={`M${x(peak.date)},82 v4 H${x(baseEnd.date)} v-4`} stroke="var(--chart-axis)" fill="none" />
      <text x={(x(peak.date) + x(baseEnd.date)) / 2} y="97" textAnchor="middle" fontSize="10" fill="var(--text-secondary)">{baseYears(stock.consolidationMonths)} base</text>
    </>}
    {!peak && <text x={left} y="96" fontSize="10" fill="var(--text-secondary)">{baseYears(stock.consolidationMonths)} base · earlier peak outside chart history</text>}
  </svg>;
};

export const AthBreakoutView: React.FC = () => {
  const savedStocks = useSavedStocks();
  const { athBreakouts: payload } = useAppDatasets();
  const [bucketTab, setBucketTab] = useState<BucketTab>('latest_breakout');
  const [minMonths, setMinMonths] = useState<number>(6);
  const [minVolRatio, setMinVolRatio] = useState<number>(1.2);
  const [rrgAlign, setRrgAlign] = useState<RrgAlignFilter>('all');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [sortKey, setSortKey] = useState<SortKey>('consolidationMonths');
  const [sortAsc, setSortAsc] = useState<boolean>(false);
  const tableRef = useRef<HTMLDivElement>(null);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(5);

  const sectors = useMemo(() => {
    const set = new Set<string>();
    for (const s of payload.stocks) {
      if (s.sector) set.add(s.sector);
    }
    return Array.from(set).sort();
  }, [payload]);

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
  }, [payload, bucketTab, minMonths, minVolRatio, sectorFilter, rrgAlign, deferredSearch, sortKey, sortAsc]);

  useEffect(() => { setPage(0); }, [payload, bucketTab, minMonths, minVolRatio, sectorFilter, rrgAlign, deferredSearch, sortKey, sortAsc]);
  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visibleRows = filtered.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  useEffect(() => {
    const table = tableRef.current;
    if (!table) return;
    const update = () => {
      const head = table.querySelector('thead')?.getBoundingClientRect().height ?? 48;
      const rowHeight = Math.max(106, ...Array.from(table.querySelectorAll('tbody tr')).map(row => row.getBoundingClientRect().height));
      setPageSize(Math.max(1, Math.floor((table.clientHeight - head - 2) / rowHeight)));
    };
    const observer = new ResizeObserver(update);
    observer.observe(table);
    table.querySelectorAll('thead, tbody').forEach(node => observer.observe(node));
    update();
    return () => observer.disconnect();
  }, [filtered, currentPage, pageSize]);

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
    <div className="terminal-page ath-page">
      <div className="terminal-card ath-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Monthly ATH breakouts</h1>
            <p className="terminal-subtitle">
              Data through {payload.asOfDate} · Monthly close breakouts · History since {payload.historyStartMonth.slice(0, 4)}
            </p>
          </div>
          <button type="button" className="watchlist-chip" onClick={handleExportCsv}>
            <Download size={13} />
            <span>Export CSV ({filtered.length})</span>
          </button>
        </div>

        {/* Bucket Tabs */}
        <div className="ath-bucket-tabs" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 }}>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'latest_breakout' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('latest_breakout')}
          >
            <span>Latest breakouts · {monthLabel(payload.latestCompletedMonth)}</span>
            <strong>{payload.counts.latest_breakout ?? 0}</strong>
          </button>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'all_3m' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('all_3m')}
          >
            <span>Last 3 months</span>
            <strong>{total3m}</strong>
          </button>
          <button
            type="button"
            className={`watchlist-chip ${bucketTab === 'near_ath_coil' ? 'active-chip' : ''}`}
            onClick={() => setBucketTab('near_ath_coil')}
          >
            <span>Near ATH (within 6%)</span>
            <strong>{payload.counts.near_ath_coil ?? 0}</strong>
          </button>
        </div>

        {/* Filter Bar */}
        <div className="flows-panel ath-filters">
          <label>Min base
            <select aria-label="Minimum consolidation" value={minMonths} onChange={e => setMinMonths(Number(e.target.value))}>
              {[6, 12, 24, 36].map(m => <option key={m} value={m}>≥ {baseYears(m)}</option>)}
            </select>
          </label>
          <label>Monthly volume
            <select aria-label="Minimum monthly volume" value={minVolRatio} onChange={e => setMinVolRatio(Number(e.target.value))}>
              {[0, 1, 1.2, 1.5, 2].map(v => <option key={v} value={v}>{v === 0 ? 'All' : `≥ ${v.toFixed(1)}×`}</option>)}
            </select>
          </label>
          <label>RRG alignment
            <select aria-label="RRG alignment" value={rrgAlign} onChange={e => setRrgAlign(e.target.value as RrgAlignFilter)}>
              <option value="all">All</option><option value="monthly_bull">Monthly Leading / Improving</option><option value="weekly_bull">Weekly Leading / Improving</option>
            </select>
          </label>
          <label>Sector
            <select aria-label="Filter by sector" value={sectorFilter} onChange={e => setSectorFilter(e.target.value)}>
              <option value="ALL">All sectors ({sectors.length})</option>
              {sectors.map(sec => <option key={sec} value={sec}>{sec}</option>)}
            </select>
          </label>
          <label>Search
            <span className="ath-search"><Search size={13} /><input type="search" aria-label="Search ATH breakout stocks" placeholder="Symbol, sector…" value={search} onChange={e => setSearch(e.target.value)} /></span>
          </label>
        </div>

        {/* Table */}
        <div ref={tableRef} className="ath-table-area">
          {savedStocks.error && <p className="neg-text" role="alert">{savedStocks.error}</p>}
          <table className="rrg-table rotation-table ath-table ath-visual-table">
            <colgroup>{[20, 18, 18, 44].map((width, i) => <col key={i} style={{ width: `${width}%` }} />)}</colgroup>
            <thead><tr>
              <th>Stock</th><th>Sector / Sub-industry</th><th>Monthly / Weekly RRG</th>
              <th><button type="button" className="sort-btn" onClick={() => toggleSort('consolidationMonths')}>Prior ATH → now {renderSortIcon('consolidationMonths')}</button></th>
            </tr></thead>
            <tbody>{filtered.length === 0 ? <tr><td colSpan={4}>No stocks match these filters.</td></tr> : visibleRows.map(stock => <tr key={stock.symbol}>
              <td data-label="Stock"><div className="stage-stock-save"><SaveStockButton symbol={stock.symbol}/><strong>{stock.symbol}</strong></div><div className="terminal-subtitle">{stock.name}</div></td>
              <td data-label="Sector"><div>{stock.sector}</div><div className="terminal-subtitle">{stock.subIndustry}</div></td>
              <td data-label="Monthly / Weekly RRG"><div className="ath-rotation-badges">
                <span className={`quadrant-badge ${QUAD_BADGE_CLASS[stock.monthlyRrgQuadrant]}`}>M: {stock.monthlyRrgQuadrant}</span>
                <span className={`quadrant-badge ${QUAD_BADGE_CLASS[stock.weeklyRrgQuadrant]}`}>W: {stock.weeklyRrgQuadrant}</span>
              </div></td>
              <td data-label="Prior ATH → now"><div className="stage-chart-cell"><a className="ath-chart-link" href={stockLinks(stock.symbol).tradingView} target="_blank" rel="noopener noreferrer" title={`Open ${stock.name} chart on TradingView`} aria-label={`Open ${stock.name} chart on TradingView`}><MonthlyAthSparkline stock={stock} /></a><a className="stage-screener-link" href={stockLinks(stock.symbol).screener} target="_blank" rel="noopener noreferrer" title={`View ${stock.name} on Screener.in`} aria-label={`View ${stock.name} on Screener`}><ExternalLink size={13} aria-hidden="true" /></a></div></td>
            </tr>)}</tbody>
          </table>
        </div>
        <nav className="ath-pagination" aria-label="ATH results pages">
          <span role="status">{filtered.length ? `${currentPage * pageSize + 1}–${Math.min((currentPage + 1) * pageSize, filtered.length)} of ${filtered.length} stocks` : '0 stocks'}</span>
          <div>
            <button type="button" className="watchlist-chip" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Previous</button>
            <span>Page {currentPage + 1} of {pageCount}</span>
            <button type="button" className="watchlist-chip" disabled={currentPage + 1 >= pageCount} onClick={() => setPage(currentPage + 1)}>Next</button>
          </div>
        </nav>
      </div>
    </div>
  );
};
