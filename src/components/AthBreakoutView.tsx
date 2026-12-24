import { formatDisplayDate } from '../data/displayDate';
import React, { useDeferredValue, useEffect, useMemo, useState } from 'react';
import { Download, ExternalLink, Search } from 'lucide-react';
import { useAppDatasets } from '../data/liveData';
import { SaveStockButton } from './SaveStockButton';
import { useSavedStocks } from '../data/savedStocks';
import { stockLinks } from '../data/stockLinks';
import type { Quadrant } from '../types/rrg';
import type { AthBreakoutStockRow } from '../types/terminal';
import { AthHistoryChart } from './AthHistoryChart';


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

export const AthBreakoutView: React.FC = () => {
  const savedStocks = useSavedStocks();
  const { athBreakouts: payload } = useAppDatasets();
  const [bucketTab, setBucketTab] = useState<BucketTab>('latest_breakout');
  const [minMonths, setMinMonths] = useState<number>(6);
  const [minVolRatio, setMinVolRatio] = useState<number>(0);
  const [rrgAlign, setRrgAlign] = useState<RrgAlignFilter>('all');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [sortKey] = useState<SortKey>('consolidationMonths');
  const [sortAsc] = useState<boolean>(false);
  const [page, setPage] = useState(0);
  const pageSize = 1;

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
            <h1 className="rrg-title">ATH breakouts</h1>
            <p className="terminal-subtitle">
              Data through {formatDisplayDate(payload.asOfDate)} · Weekly chart (10Y constant window · 40W SMA) · History since {payload.historyStartMonth.slice(0, 4)}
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

        <div className="ath-detail-area">
          {savedStocks.error && <p className="neg-text" role="alert">{savedStocks.error}</p>}
          {visibleRows.map(stock => <article className="ath-stock-detail" key={stock.symbol} aria-label={`${stock.symbol} 10-year history`}>
            <header className="ath-stock-summary">
              <div><div className="stage-stock-save"><SaveStockButton symbol={stock.symbol}/><h2>{stock.symbol}</h2></div>
                <p className="terminal-subtitle">{stock.name} · {stock.sector} · {stock.subIndustry}</p></div>
              <div className="ath-rotation-badges">
                <span className={`quadrant-badge ${QUAD_BADGE_CLASS[stock.monthlyRrgQuadrant]}`}>M: {stock.monthlyRrgQuadrant}</span>
                <span className={`quadrant-badge ${QUAD_BADGE_CLASS[stock.weeklyRrgQuadrant]}`}>W: {stock.weeklyRrgQuadrant}</span>
              </div>
              <div className="ath-stock-links"><a href={stockLinks(stock.symbol).tradingView} target="_blank" rel="noopener noreferrer">TradingView <ExternalLink size={12}/></a>
                <a href={stockLinks(stock.symbol).screener} target="_blank" rel="noopener noreferrer">Screener <ExternalLink size={12}/></a></div>
            </header>
            <div className="ath-history-caption">
              <span><i className="ath-price-key"/>Monthly close · 10Y</span>
              <span><i className="ath-reference-key"/>Prior ATH ₹{stock.priorAth.toLocaleString('en-IN')} · {monthLabel(stock.priorAthMonth)}</span>
              <strong>Now ₹{stock.currentPrice.toLocaleString('en-IN')} · {stock.pctAbovePriorAth>=0?'+':''}{stock.pctAbovePriorAth.toFixed(1)}%</strong>
              {stock.marketCapCr != null && <span title={stock.marketCapAsOf ? `${stock.marketCapSource ?? 'Market cap'} · ${formatDisplayDate(stock.marketCapAsOf)}` : undefined}>MCap ₹{stock.marketCapCr.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr</span>}
            </div>
            {stock.athTrend?.points.at(-1)?.date && stock.athTrend.points.at(-1)!.date < payload.asOfDate && <span className="neg-text" style={{fontSize:11}}>Older quote · {formatDisplayDate(stock.athTrend.points.at(-1)!.date)}</span>}
            <AthHistoryChart stock={stock}/>
            <p className="ath-history-coverage">{stock.athTrend?.points.length ? `Available: ${formatDisplayDate(stock.athTrend.points[0].date)} – ${formatDisplayDate(stock.athTrend.points.at(-1)!.date)}` : 'History unavailable'} · Source: Yahoo Finance · Monthly closes, latest observed session included</p>
          </article>)}
          {!filtered.length && <p className="terminal-subtitle">No stocks match these filters.</p>}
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
