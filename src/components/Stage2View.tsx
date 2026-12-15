import { StockAnalysisButton } from './StockAnalysisButton';
import { BusinessImprovements, useBusinessFundamentals } from './BusinessImprovements';
import { readApiJson } from '../data/apiResponse';
import React, { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, Download, ExternalLink, Sparkles, Upload, X } from 'lucide-react';
import { useAppDatasets } from '../data/liveData';
import { SaveStockButton } from './SaveStockButton';
import { useSavedStocks } from '../data/savedStocks';
import { StockMiniTrend } from './StockMiniTrend';
import { DvmScores, useDvmScores } from './DvmScores';
import { stockSymbolsFromCsv } from '../data/stockListCsv';
import { dvmStatus } from '../data/dvm';
import { stockLinks } from '../data/stockLinks';
import { matchesStockScreen, stockScreenDays, matchesVolumeFilter, type StockScreen, type VolumeFilter } from '../data/stageScreen';
import { marketCapOptions, matchesMarketCap, type MarketCapFilter } from '../data/marketCap';
import { RotationBadge, useStageRotation } from './StageRotation';
import topDownSnapshotUrl from '../data/topDown.json?url';
import { loadAsset } from '../data/loadAsset';
import type { Timeframe, Quadrant } from '../types/rrg';
import type { Stage2StockRow, Stage2StocksPayload, WeinsteinStage } from '../types/terminal';
import type { OpportunityStock, TopDownPayload } from '../types/topDown';


type RrgFilter = 'All' | Quadrant;
type SortKey = 'daysInStage2' | 'price' | 'marketCapCr';
const formatTd = (n: number | null | undefined, suffix = '') =>
  n == null ? '—' : `${n.toLocaleString('en-IN', { maximumFractionDigits: 2 })}${suffix}`;

const STAGE_TABS: Array<{ id: WeinsteinStage; label: string; desc: string }> = [
  { id: 'Stage 2', label: 'Stage 2 (Uptrend)', desc: 'Close > 150 & 200-day SMA, 50-day SMA > 150-day SMA, 200-day SMA above its value 20 trading days ago' },
  { id: 'Stage 1', label: 'Stage 1 (Basing)', desc: 'Consolidating / basing near 150 & 200-DMA' },
  { id: 'Stage 3', label: 'Stage 3 (Topping)', desc: 'Flattening 200-DMA or slipping below 50-DMA off highs' },
  { id: 'Stage 4', label: 'Stage 4 (Downtrend)', desc: 'Below falling 200-DMA' },
];

export const Stage2View: React.FC<{savedOnly?:boolean; onOpenResults?:()=>void}> = ({savedOnly=false, onOpenResults}) => {
  const { stage2: defaultPayload, india: indiaDataset } = useAppDatasets();
  const [topDownData, setTopDownData] = useState<TopDownPayload | null>(null);
  useEffect(() => {
    let active = true;
    void loadAsset<TopDownPayload>(topDownSnapshotUrl)
      .then((snap) => { if (active) setTopDownData((prev) => prev ?? snap); })
      .catch(() => {});
    void fetch('/api/india/top-down')
      .then(async (res) => {
        const body = await readApiJson(res);
        if (active && res.ok && body.ok && body.payload) setTopDownData(body.payload as TopDownPayload);
      })
      .catch(() => {});
    return () => { active = false; };
  }, [indiaDataset, defaultPayload]);
  const topDownBySymbol = useMemo(
    () => new Map((topDownData?.stocks ?? []).map((s) => [s.symbol, s])),
    [topDownData],
  );
  const [customPayload, setCustomPayload] = useState<Stage2StocksPayload | null>(null);
  const [customInput, setCustomInput] = useState<string>('');
  const [isCheckingCustom, setIsCheckingCustom] = useState<boolean>(false);
  const [readerMessage, setReaderMessage] = useState<string | null>(null);
  const [isOpeningReader, setIsOpeningReader] = useState(false);
  const [customError, setCustomError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const saved = useSavedStocks();
  const dvm = useDvmScores();
  const payload = savedOnly ? saved.payload : customPayload ?? defaultPayload;

  const [stageTab, setStageTab] = useState<StockScreen>('Pre & Early Stage 2');
  const aboveSmaMode = stageTab === 'Above 200-day SMA' || stageTab === 'Below 200-day SMA (Exit watch)';
  const daysLabel = savedOnly ? 'Unified Stage / 200-DMA' : aboveSmaMode ? 'Days above 200 SMA' : 'Stage (30W) / 200-DMA';
  const [sectorTimeframe, setSectorTimeframe] = useState<Timeframe>('monthly');
  const [stockTimeframe, setStockTimeframe] = useState<Timeframe>('weekly');
  const rotation = useStageRotation(JSON.stringify(payload.stocks.map(s => s.symbol).sort()), payload.asOfDate, payload);
  const [sectorRrgFilter, setSectorRrgFilter] = useState<RrgFilter>('All');
  const [rrgFilter, setRrgFilter] = useState<RrgFilter>('All');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [marketCapFilter, setMarketCapFilter] = useState<MarketCapFilter>('all');
  const [volumeFilter, setVolumeFilter] = useState<VolumeFilter>('all');
  const resourcesRef = useRef<HTMLDialogElement>(null);
  const [page, setPage] = useState(0);
  const pageSize = 1;
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [sortKey, setSortKey] = useState<SortKey>('daysInStage2');
  const [sortAsc, setSortAsc] = useState<boolean>(true);

  const runCustomCheck = async (syms: string[], screenUrl?: string) => {
    setIsCheckingCustom(true);
    setCustomError(null);
    try {
      const res = await fetch('/api/india/check-custom-stocks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ symbols: syms, screenUrl }),
      });
      const body = await readApiJson(res);
      if (!res.ok || !body.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      setCustomPayload(body.payload as Stage2StocksPayload);
      window.dispatchEvent(new Event('focus'));
      onOpenResults?.();
      setSectorFilter('ALL');
      setSectorRrgFilter('All');
      setRrgFilter('All'); setMarketCapFilter('all'); setVolumeFilter('all'); setSearch('');
      resourcesRef.current?.close();
    } catch (err) {
      setCustomError(err instanceof Error ? err.message : 'Failed to check custom stocks');
    } finally {
      setIsCheckingCustom(false);
    }
  };

  const openTrendlyneLogin = async () => {
    setIsOpeningReader(true); setCustomError(null); setReaderMessage(null);
    try {
      const response = await fetch('/api/india/trendlyne-login', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({screenUrl:customInput.trim()})});
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Could not open Trendlyne sign-in');
      setReaderMessage('Sign in to Trendlyne in the reader browser. Close that browser window when finished, then click Check stocks & RRG.');
    } catch(error) {setCustomError(error instanceof Error ? error.message : 'Could not open sign-in');}
    finally {setIsOpeningReader(false);}
  };

  const handleCheckCustomSubmit = () => {
    const trimmed = customInput.trim();
    if (!trimmed) return;
    if (/^https?:\/\//i.test(trimmed)) {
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
      try {
        const syms=stockSymbolsFromCsv(String(reader.result||''),defaultPayload.stocks);
        setCustomInput(syms.join(', '));
        void runCustomCheck(syms);
      } catch(error) {setCustomError(error instanceof Error?error.message:'Could not read the stock CSV');}
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const sectorRotationOf = (symbol: string) =>
    rotation.data?.sectors.find((sector) => sector.id === rotation.data?.stocks[symbol]?.sector);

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
      .filter((s) => savedOnly || matchesStockScreen(s, stageTab, payload.asOfDate, topDownBySymbol.get(s.symbol)?.stage))
      .filter((s) => matchesVolumeFilter(s, volumeFilter))
      .filter((s) => matchesMarketCap(s.marketCapCr, marketCapFilter))
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => {
        if (sectorRrgFilter === 'All') return true;
        return sectorRotationOf(s.symbol)?.series[sectorTimeframe]?.quadrant === sectorRrgFilter;
      })
      .filter((s) => {
        if (rrgFilter === 'All') return true;
        return rotation.data?.stocks[s.symbol]?.series[stockTimeframe]?.quadrant === rrgFilter;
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
        if (sortKey === 'marketCapCr') {
          if (a.marketCapCr == null && b.marketCapCr == null) return 0;
          if (a.marketCapCr == null) return 1;
          if (b.marketCapCr == null) return -1;
        }
        const av = (sortKey === 'daysInStage2' ? stockScreenDays(a, stageTab) : a[sortKey]) ?? 0;
        const bv = (sortKey === 'daysInStage2' ? stockScreenDays(b, stageTab) : b[sortKey]) ?? 0;
        return sortAsc ? av - bv : bv - av;
      });
  }, [payload.stocks, savedOnly, stageTab, sectorFilter, marketCapFilter, volumeFilter, sectorRrgFilter, rrgFilter, deferredSearch, sortKey, sortAsc, rotation.data, sectorTimeframe, stockTimeframe]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visibleRows = filtered.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  const fundamentals=useBusinessFundamentals(visibleRows.map(stock=>stock.symbol));
  useEffect(() => setPage(0), [stageTab, sectorFilter, marketCapFilter, volumeFilter, rrgFilter, deferredSearch, sortKey, sortAsc, payload, stockTimeframe]);

  useEffect(()=>{setSectorFilter('ALL');setRrgFilter('All');setMarketCapFilter('all');setVolumeFilter('all');setSearch('');setPage(0);},[savedOnly]);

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
    const header = `Symbol,Name,Sector,SubIndustry,Stage,Stage2EntryDate,Stage2EntryFrom,Stage2EntryKnown,${aboveSmaMode ? 'DaysAbove200SMA,Above200SMASince,Above200SMAStartKnown,Above200SMAAsOf' : 'DaysInStage2'},Price,MarketCapINRCr,MarketCapAsOf,SectorTimeframe,SectorBenchmark,SectorRRG,StockTimeframe,StockBenchmark,StockRRG,TopDownStage,MansfieldRS52W,MansfieldRSChange4W,RelativeVolume,30WSMASlopePct,VolumeAsOf,VolumeWindowComplete,RecentSpikeDate,RecentSpikeRatio,RecentSpikeDirection,RecentSpikePriceChangePct,SavedAt,DataAsOf,Durability,Valuation,Momentum,DVMStatus,DVMRetrievedAt,DVMSourceURL\n`;
    const body = filtered
      .map(
        (s: Stage2StockRow) => {
          const td = topDownBySymbol.get(s.symbol);
          return `${s.symbol},"${s.name.replace(/"/g, '""')}","${s.sector}","${s.subIndustry}",${s.stage},${s.stage2EntryDate ?? ''},${s.stage2EntryFrom ?? ''},${s.stage2EntryKnown ?? ''},${aboveSmaMode ? `${s.daysAbove200Sma ?? ''},${s.above200SmaSince ?? ''},${s.above200SmaStartKnown ?? ''},${s.above200SmaAsOf ?? ''}` : s.daysInStage2},${s.price},${s.marketCapCr ?? ''},${s.marketCapAsOf ?? ''},${sectorTimeframe},NIFTY_500,${sectorRotationOf(s.symbol)?.series[sectorTimeframe]?.quadrant ?? ''},${stockTimeframe},${rotation.data?.stocks[s.symbol]?.benchmark ?? ''},${rotation.data?.stocks[s.symbol]?.series[stockTimeframe]?.quadrant ?? ''},${td?.stage ?? ''},${td?.mrs ?? ''},${td?.mrsChange ?? ''},${td?.relativeVolume ?? ''},${td?.slope ?? ''},${s.volumeSignal?.asOfDate ?? ''},${s.volumeSignal?.windowComplete ?? ''},${s.volumeSignal?.recentSpike?.date ?? ''},${s.volumeSignal?.recentSpike?.ratio ?? ''},${s.volumeSignal?.recentSpike?.direction ?? ''},${s.volumeSignal?.recentSpike?.priceChangePct ?? ''},${s.savedAt ?? ''},${s.savedDataAsOf ?? s.above200SmaAsOf ?? payload.asOfDate}`;
        },
      )
      .map((line, i) => {
        const row = dvm.stocks[filtered[i].symbol];
        return `${line},${row?.durability ?? ''},${row?.valuation ?? ''},${row?.momentum ?? ''},${dvm.error && row ? 'Stale' : dvmStatus(row)},${row?.fetchedAt ?? ''},${row?.sourceUrl ?? ''}`;
      }).join('\n');
    const blob = new Blob([header + body], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${savedOnly ? 'saved-stocks' : 'nifty500'}-${stageTab.toLowerCase().replace(/\s+/g, '')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };


  return (
    <div className="terminal-page stage-page">
      <div className="terminal-card stage-card stage-single-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">{savedOnly ? 'Saved stocks' : 'Stock screener'}</h1>
            <p className="terminal-subtitle">
              {savedOnly ? <>Saved locally · {payload.totalStocks} {payload.totalStocks === 1 ? 'stock' : 'stocks'} · Data dates shown per stock</> : <>Data through <strong>{payload.asOfDate}</strong> · {payload.totalStocks} stocks{customPayload?.listSource && <> · {customPayload.listSource}</>}{customPayload?.missingSymbols?.length ? <span title={customPayload.missingSymbols.join(', ')}> · {customPayload.missingSymbols.length} unavailable</span> : null}</>}
            </p>
          </div>
          <div className="stage-header-actions">
          <button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.showModal()}>Lists &amp; resources</button>
          <button type="button" className="watchlist-chip" onClick={handleExportCsv}>
            <Download size={13} />
            <span>Export CSV ({filtered.length})</span>
          </button>
          </div>
        </div>

        {saved.error && <span className="neg-text" role="alert">{saved.error}</span>}


        <dialog className="overview-resources" ref={resourcesRef} aria-labelledby="stage-resources-title">
          <div className="overview-resources-heading"><h2 id="stage-resources-title">Lists &amp; resources</h2><button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.close()}>Close</button></div>
          <p className="terminal-subtitle">Price: violet · 200-day SMA: teal. Charts cover up to five calendar years where available, using observed daily-close history. The SMA uses 200 daily observations, with no estimated values. Chart and quoted price use the same price basis; unavailable history is labeled.</p>
          <p className="terminal-subtitle">Above 200-day SMA uses only the latest adjusted daily close &gt; its 200-day simple moving average; no slope, other averages or Stage 2 requirement. Days count consecutive trading observations above it, resetting at or below the SMA. ≥ means the run began before the available SMA history, so the actual crossing date is unknown. Hover days for dates. Pasted screen links supply current list membership, not historical membership. Trendlyne links open a separate normal reader browser; all pages and the visible total are checked. Login/access failures stop import without loading a partial list. Unsaved filters not encoded in the link cannot be transferred. Stage classification uses adjusted closes. Connected rotation is RRG-style (10/30 SMA RS-Ratio and 9 SMA RS-Momentum): official sector indices versus Nifty 500, and stocks versus their mapped sector index. Sector and stock rotation have independent Weekly/Monthly selectors. The sector filter selects table rows; the Stock rotation filter uses the selected stock timeframe. Generic/unmapped industries and missing histories stay unavailable. * denotes short-history calculations; ◦ denotes a partial period. Hover labels for benchmark and source date. No synthetic sector baskets or Nifty 50 fallback are used.</p>
          <p className="terminal-subtitle">Five years of price and daily 200-SMA are shown where available; volume-spike bars cover only the most recent year on the same timeline. A spike is completed daily volume ≥2× the simple average of the preceding 20 trading sessions, excluding the current day. Calculations use the stock provider’s observed daily-bar calendar; special sessions omitted by that provider are not reconstructed. Bar heights show shares traded, scaled within each stock. Brighter bars with a small tip mark spikes in the latest five sessions. Hover a spike for its ratio, date and close-to-close price direction. The optional Volume filter keeps stocks with a spike in the last five sessions. Missing volume stays unavailable; only completed sessions are used (current-day data waits until 16:00 IST). This differs from the Pine smoothed baseline and does not identify institutional buyers.</p>
          <p className="terminal-subtitle">Market cap uses verified consolidated Screener.in snapshots in ₹ crore, independent of the price-history cutoff. No other-provider fallback; absent values stay unavailable. Hover a market-cap value for its source date. Filter ranges are numeric sizes, not official large/mid/small-cap classifications. Unavailable values are excluded from size ranges.</p>
          <button type="button" className="watchlist-chip" disabled={dvm.starting || ['starting','running','needs_login'].includes(dvm.collector?.state ?? '')} onClick={()=>void dvm.startCollector('collect')}>Fetch DVM</button>
          <p className="terminal-subtitle">D/V/M shows observed Trendlyne Durability, Valuation and Momentum scores, each out of 100. Colors follow Trendlyne: Durability &lt;35 low / &gt;55 high; Valuation &lt;30 low / &gt;50 high; Momentum &lt;30 low / &gt;59 high. Other values are medium. Missing values are neutral gray. <a href="https://trendlyne.com/score-details/" target="_blank" rel="noopener noreferrer">Score definitions</a>. Click the scores to open the verified source page. Dates are retrieval dates in IST, independent of the stock-price date; provider score update dates are unavailable. Values are labeled Stale after 36 hours or a failed refresh. Fetch DVM fills missing scores and refreshes retrievals older than 24 hours, prioritizing Saved Stocks and Stage 2, then the remaining stock universe. Lookups and page visits share a ceiling of 20 browser actions/minute. Scores are saved as each stock finishes; the dashboard checks local progress every five seconds. Collector login opens a separate browser for your sign-in; close it before fetching. Access blocks stop the job with no automatic retry. Missing scores stay unavailable. Importing a Trendlyne screen also reads the DVM columns visible in its results. Refresh Fundamentals &amp; Scores runs these paced source collectors. Refresh Everything runs market data first, then fundamentals and DVM.</p>
          <p className="terminal-subtitle">Star a stock in Stage 2, India RRG or ATH Breakout to keep it in the main Saved Stocks feature. The shortlist is stored in this app’s local data folder, independently of the browser and imported list. Saved membership persists when a stock leaves Stage 2 or falls below its SMA. Refresh All updates saved data; older data is retained with its observation date when refresh is unavailable. Click the filled star to remove a stock.</p>
          {STAGE_TABS.map(tab => <p className="terminal-subtitle" key={tab.id}><strong>{tab.label}:</strong> {tab.desc}</p>)}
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
                placeholder="Paste Screener.in / Trendlyne screen link, or NSE symbols"
                aria-label="Paste screen link or NSE symbols"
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
                <span>{isCheckingCustom ? 'Reading list & checking stocks…' : 'Check stocks & RRG'}</span>
              </button>
              {/trendlyne\.com/i.test(customInput) && <button type="button" className="watchlist-chip" disabled={isCheckingCustom || isOpeningReader} onClick={()=>void openTrendlyneLogin()}>{isOpeningReader?'Opening…':'Trendlyne sign in'}</button>}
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
                title="Upload a stock-list CSV containing NSE symbols"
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

                  }}
                >
                  <X size={13} />
                  <span>Back to All ({defaultPayload.totalStocks})</span>
                </button>
              )}
            </div>
          </div>
          {readerMessage && <p className="terminal-subtitle" role="status">{readerMessage}</p>}
          {customError && (
            <div className="neg-text" style={{ fontSize: 12, marginTop: 6 }}>
              {customError}
            </div>
          )}
          {customPayload && (
            <div className="terminal-subtitle" style={{ marginTop: 6 }}>
              Source: {customPayload.listSource ?? 'Custom symbols'}{customPayload.listImportedCount != null ? ` · ${customPayload.listImportedCount} imported` : ''}{customPayload.listDvmCount != null ? ` · DVM: ${customPayload.listDvmCount}/${customPayload.listImportedCount}` : ''}
            </div>
          )}
        </div>

        </dialog>
        <div className="stage-controls">
        <div className="stage-filters" aria-label="Stock filters">
          <label title="Unified Weekly 30W SMA stage engine (Pre-Stage 2 & Early Stage 2) with Daily 200-DMA confirmation/exit monitoring.">Screen<select disabled={savedOnly} aria-label="Stock screen" value={stageTab} onChange={e => { setStageTab(e.target.value as StockScreen); setSortKey('daysInStage2'); setSortAsc(true); }}>{savedOnly ? <option value={stageTab}>All saved stocks</option> : <><optgroup label="Weekly 30W Stage Engine"><option value="Pre & Early Stage 2">Pre &amp; Early Stage 2 (30W)</option><option value="Pre-Stage 2">Pre-Stage 2 (30W)</option><option value="Early Stage 2">Early Stage 2 (30W)</option><option value="Established Stage 2">Established Stage 2 (30W)</option></optgroup><optgroup label="Daily 200-DMA Confirmation / Exit"><option value="Above 200-day SMA">Above 200-day SMA</option><option value="Below 200-day SMA (Exit watch)">Below 200-day SMA (Exit watch)</option></optgroup></>}</select></label>
          <label>Sector<select aria-label="Filter by sector" value={sectorFilter} onChange={e => setSectorFilter(e.target.value)}><option value="ALL">All sectors</option>{sectors.map(sector => <option key={sector} value={sector}>{sector}</option>)}</select></label>
          <label>Sector rotation<select aria-label="Sector rotation" value={sectorRrgFilter} onChange={e => setSectorRrgFilter(e.target.value as RrgFilter)}>{['All','Leading','Improving','Weakening','Lagging'].map(value => <option key={value} value={value}>{value}</option>)}</select></label>
          <label>Stock rotation<select aria-label="Stock rotation" value={rrgFilter} onChange={e => setRrgFilter(e.target.value as RrgFilter)}>{['All','Leading','Improving','Weakening','Lagging'].map(value => <option key={value} value={value}>{value}</option>)}</select></label>
          <label>Market cap<select aria-label="Market cap" value={marketCapFilter} onChange={e => setMarketCapFilter(e.target.value as MarketCapFilter)}>{marketCapOptions.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
          <label>Volume<select aria-label="Volume filter" value={volumeFilter} onChange={e => setVolumeFilter(e.target.value as VolumeFilter)}><option value="all">All</option><option value="recent">Spike in last 5 sessions</option></select></label>
          <label>Search<input type="search" aria-label="Search stocks" placeholder="Stock or sector…" value={search} onChange={e => setSearch(e.target.value)} /></label>
        </div>
        <div className="stage-rotation-controls" aria-label="Rotation timeframes">
          <label>Sector timeframe<select aria-label="Sector rotation timeframe" value={sectorTimeframe} onChange={e=>setSectorTimeframe(e.target.value as Timeframe)}><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select></label>
          <label>Stock timeframe<select aria-label="Stock rotation timeframe" value={stockTimeframe} onChange={e=>setStockTimeframe(e.target.value as Timeframe)}><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select></label>
          {rotation.error && <span role="status">Rotation unavailable — check local data service</span>}
          {dvm.error && <span role="status">DVM cache unavailable — retained scores are stale</span>}
        </div>
        </div>
        <details className="stage-source-status"><summary>Data coverage &amp; source updates</summary>
        <div className="dvm-collector-status" role="status"><span title={dvm.collector?.message}>DVM · {Object.keys(dvm.stocks).length} cached · {dvm.collector?.state==='needs_login'?'sign-in pending':dvm.collector?.state || 'checking'}{dvm.collector?.total ? ` · ${dvm.collector.completed ?? 0}/${dvm.collector.total}${dvm.collector.currentSymbol ? ` · ${dvm.collector.currentSymbol}` : ''}` : ''}</span>{['blocked','needs_login','needs_attention','failed','interrupted','idle'].includes(dvm.collector?.state ?? '') && <button type="button" className="watchlist-chip" disabled={dvm.starting || dvm.collector?.state==='needs_login'} onClick={()=>void dvm.startCollector('login')}>Collector login</button>}</div>
          <div className="business-collection-status" role="status" title={fundamentals.error || fundamentals.collector?.message}>Fundamentals · {fundamentals.collector?.available ?? 0}/{fundamentals.collector?.coverageTotal ?? '—'} · {fundamentals.error || (fundamentals.collector?.state==='running' ? `updating ${fundamentals.collector.completed ?? 0}/${fundamentals.collector.total ?? 0}` : fundamentals.collector?.state==='blocked' ? 'paused by provider' : 'source dates per stock')}{fundamentals.collector?.state==='blocked'&&fundamentals.collector.nextAllowedAt&&` · resume after ${new Date(fundamentals.collector.nextAllowedAt).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit'})} IST`}</div>
        </details>
        <div className="stage-table-area">
        <table className="rrg-table stage-table">
            <colgroup>{[13,12,9,9,9,8,40].map((width,i) => <col key={i} style={{width:`${width}%`}} />)}</colgroup>
            <thead><tr>
              <th>Stock</th><th>Sector / Sub-industry</th>
              <th><button type="button" className="sort-btn" onClick={() => toggleSort('marketCapCr')}><span>Market cap (₹ Cr)</span> {renderSortIcon('marketCapCr')}</button></th>
              <th>{savedOnly ? daysLabel : <button type="button" className="sort-btn" onClick={() => toggleSort('daysInStage2')}><span>{daysLabel}</span> {renderSortIcon('daysInStage2')}</button>}</th>
              <th>Rotation <span className="terminal-subtitle">Sector / Stock</span></th>
              <th><button type="button" className="sort-btn" onClick={() => toggleSort('price')}><span>Price</span> {renderSortIcon('price')}</button></th>
              <th>5Y trend · D/V/M · Fundamentals <span className="stage-chart-key"><span>Price</span><span>200 SMA</span></span></th>
            </tr></thead>
            <tbody>{filtered.length === 0 ? <tr><td colSpan={7}>{savedOnly && saved.payload.totalStocks === 0 ? saved.loading ? 'Loading saved stocks…' : 'No saved stocks yet. Star a stock in Stage 2, India RRG or ATH Breakout to keep it here.' : 'No stocks match these filters.'}</td></tr> : visibleRows.map(stock => <tr key={stock.symbol}>
              <td data-label="Stock"><div className="stage-stock-save"><SaveStockButton symbol={stock.symbol} /><strong><a className="stage-stock-link" href={stockLinks(stock.symbol).screener} target="_blank" rel="noopener noreferrer" title={`Open ${stock.name} on Screener`} aria-label={`Open ${stock.name} chart on Screener`}>{stock.symbol}</a></strong></div><div className="terminal-subtitle">{stock.name}</div>{savedOnly && <div className="terminal-subtitle">Data: {stock.savedDataAsOf || 'Unavailable'}</div>}{savedOnly && <StockAnalysisButton context={{stock,asOf:payload.asOfDate,rotation:rotation.data,rotationError:rotation.error,sectorTimeframe,stockTimeframe,fundamentals:fundamentals.stocks[stock.symbol],fundamentalsError:fundamentals.error,dvm:dvm.stocks[stock.symbol],dvmState:dvm.error?'Stale — local cache unavailable':dvmStatus(dvm.stocks[stock.symbol])}}/>}</td>
              <td data-label="Sector"><div>{stock.sector}</div><div className="terminal-subtitle">{stock.subIndustry}</div></td>
              <td data-label="Market cap (₹ Cr)" title={stock.marketCapAsOf ? `${stock.marketCapSource} · as of ${stock.marketCapAsOf}` : 'No verified market cap available'}>{stock.marketCapCr != null ? <>{stock.marketCapCr.toLocaleString('en-IN', { maximumFractionDigits: 0 })}{stock.marketCapAsOf && Date.now() - Date.parse(stock.marketCapAsOf) > 7 * 86400000 && <div className="terminal-subtitle">Delayed</div>}</> : <span className="terminal-subtitle">Unavailable</span>}</td>
              <td data-label={daysLabel} title={stock.above200SmaSince ? `${stock.above200SmaStartKnown ? 'Above 200 DMA since' : 'At least since'} ${stock.above200SmaSince} · as of ${stock.above200SmaAsOf}` : undefined}>{(() => { const td = topDownBySymbol.get(stock.symbol); const uStage = td?.stage ?? 'Unavailable'; return <><span>{uStage}</span><div className="terminal-subtitle">{stock.above200Sma == null ? '200 DMA unavailable' : stock.above200Sma ? `Above 200 DMA · ${stock.above200SmaStartKnown === false ? '≥' : ''}${stock.daysAbove200Sma ?? '—'}d` : 'Below 200 DMA · Exit watch'}</div></>; })()}</td>
              <td data-label="Sector / Stock rotation"><div className="stage-rotation-badges"><span>Sector <RotationBadge item={sectorRotationOf(stock.symbol)} timeframe={sectorTimeframe} /></span><span>Stock <RotationBadge item={rotation.data?.stocks[stock.symbol]} timeframe={stockTimeframe} /></span></div></td>
              <td data-label="Price">₹{stock.price.toLocaleString('en-IN')}{stock.above200SmaAsOf && stock.above200SmaAsOf < payload.asOfDate && <div className="neg-text" style={{fontSize:10}}>Older quote · {stock.above200SmaAsOf}</div>}</td>
              <td data-label="5Y price / 200-day SMA · volume spikes 1Y">{(() => { const td: OpportunityStock | undefined = topDownBySymbol.get(stock.symbol); return <div className="stage-topdown-strip" aria-label="Top-Down 30W metrics"><div><small>Top-Down (30W)</small>{td ? <><span className={`stage-td-badge ${td.stage === 'Pre-Stage 2' ? 'pre' : td.stage === 'Early Stage 2' ? 'early' : 'neutral'}`}>{td.stage}</span><div className="terminal-subtitle">{td.breakoutDate ? `${td.breakoutAge ?? 0}w · ${td.breakoutDate}` : td.stage === 'Pre-Stage 2' ? `Awaiting breakout · Res ₹${formatTd(td.resistance)}` : td.asOf ?? '—'}</div></> : <span className="terminal-subtitle">Unavailable</span>}</div><div><small>Mansfield RS (52W)</small>{td ? <><span className={td.mrsChange != null && td.mrsChange > 0 ? 'pos-text' : td.mrsChange != null && td.mrsChange < 0 ? 'neg-text' : ''}>{formatTd(td.mrs)} {td.mrsChange == null ? '' : td.mrsChange > 0 ? '↑' : td.mrsChange < 0 ? '↓' : '→'}</span><div className="terminal-subtitle">Δ4W {formatTd(td.mrsChange)} · {td.mrsState ?? 'Unavailable'}</div></> : <span className="terminal-subtitle">Unavailable</span>}</div><div><small>Relative volume</small>{td ? <><span>{formatTd(td.relativeVolume, '×')}{(td.relativeVolume ?? 0) >= 2 ? ' ★' : ''}</span><div className="terminal-subtitle">Breakout {formatTd(td.breakoutVolume, '×')} · {td.volumeDirection ?? '—'}</div></> : <span className="terminal-subtitle">Unavailable</span>}</div><div><small>30W SMA slope</small>{td ? <><span className={td.slope != null && td.slope > 0 ? 'pos-text' : td.slope != null && td.slope < 0 ? 'neg-text' : ''}>{formatTd(td.slope, '%')} · {td.slopeLabel ?? 'Unavailable'}</span><div className="terminal-subtitle">SMA ₹{formatTd(td.sma30)}</div></> : <span className="terminal-subtitle">Unavailable</span>}</div></div>; })()}<div className={'stage-chart-with-dvm stage-business-sample'}><div className="stage-chart-cell"><a className="stage-chart-link" href={stockLinks(stock.symbol).tradingView} target="_blank" rel="noopener noreferrer" title={`Open ${stock.name} chart on TradingView`} aria-label={`Open ${stock.name} chart on TradingView`}><StockMiniTrend trend={stock.trend1y} symbol={stock.symbol} volumeSignal={stock.volumeSignal} expanded /></a><a className="stage-screener-link" href={stockLinks(stock.symbol).screener} target="_blank" rel="noopener noreferrer" title={`View ${stock.name} on Screener.in`} aria-label={`View ${stock.name} on Screener`}><ExternalLink size={13} aria-hidden="true" /></a></div><DvmScores symbol={stock.symbol} row={dvm.stocks[stock.symbol]} loading={dvm.loading} serviceError={dvm.error} /><BusinessImprovements symbol={stock.symbol} snapshot={fundamentals.stocks[stock.symbol]} serviceError={fundamentals.error}/></div></td>
            </tr>)}</tbody>
          </table>
        </div>
        <nav className="ath-pagination" aria-label="Stock results pages">
          <span role="status">{filtered.length ? `${currentPage * pageSize + 1}–${Math.min((currentPage + 1) * pageSize, filtered.length)} of ${filtered.length} stocks` : '0 stocks'}</span>
          <div><button type="button" className="watchlist-chip" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Previous</button><span>Page {currentPage + 1} of {pageCount}</span><button type="button" className="watchlist-chip" disabled={currentPage + 1 >= pageCount} onClick={() => setPage(currentPage + 1)}>Next</button></div>
        </nav>
      </div>
    </div>
  );
};
