import { formatDisplayDate } from '../data/displayDate';
import { StockAnalysisButton } from './StockAnalysisButton';
import { BusinessImprovements, useBusinessFundamentals } from './BusinessImprovements';
import { readApiJson } from '../data/apiResponse';
import React, { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, Sparkles, Upload, X } from 'lucide-react';
import { useAppDatasets } from '../data/liveData';
import { SaveStockButton } from './SaveStockButton';
import { useSavedStocks } from '../data/savedStocks';
import { StockMiniTrend } from './StockMiniTrend';
import { TrendlyneWidget } from './TrendlyneWidget';
import { stockSymbolsFromCsv } from '../data/stockListCsv';
import { stockLinks } from '../data/stockLinks';
import { matchesStockScreen, stockScreenDays, matchesVolumeFilter, type StockScreen, type VolumeFilter } from '../data/stageScreen';
import { marketCapOptions, matchesMarketCap, type MarketCapFilter } from '../data/marketCap';
import { RotationBadge, useStageRotation } from './StageRotation';
import topDownSnapshotUrl from '../data/topDown.json?url';
import { loadAsset } from '../data/loadAsset';
import type { Timeframe, Quadrant } from '../types/rrg';
import type { Stage2StocksPayload, WeinsteinStage } from '../types/terminal';
import type { OpportunityStock, TopDownPayload } from '../types/topDown';
import './Stage2View.css';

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

const SCREEN_MODES: Array<{ id: StockScreen; label: string; short: string; tone: 'emerald' | 'amber' | 'blue' | 'teal' | 'rose' }> = [
  { id: 'Pre-Stage 2', label: 'Pre-Stage 2 (30W)', short: 'Pre-Stage 2', tone: 'amber' },
  { id: 'Early Stage 2', label: 'Early Stage 2 (30W)', short: 'Early Stage 2', tone: 'emerald' },
  { id: 'Established Stage 2', label: 'Established Stage 2 (30W)', short: 'Established S2', tone: 'blue' },
  { id: 'Above 200-day SMA', label: 'Above 200-day SMA', short: 'Above 200-DMA', tone: 'teal' },
  { id: 'Below 200-day SMA (Exit watch)', label: 'Below 200-day SMA (Exit watch)', short: 'Exit Watch <200', tone: 'rose' },
];

export const Stage2View: React.FC<{savedOnly?:boolean; onOpenResults?:()=>void; onOpenSaved?:()=>void}> = ({savedOnly=false, onOpenResults, onOpenSaved}) => {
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
  const payload = savedOnly ? saved.payload : customPayload ?? defaultPayload;
  const uniqueStocks = useMemo(() => {
    const seen = new Set<string>();
    return payload.stocks.filter((s) => {
      const key = s.symbol.trim().toUpperCase();
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }, [payload.stocks]);

  const [stageTab, setStageTab] = useState<StockScreen>('Early Stage 2');
  const aboveSmaMode = stageTab === 'Above 200-day SMA' || stageTab === 'Below 200-day SMA (Exit watch)';
  const daysLabel = savedOnly ? 'Unified Stage / 200-DMA' : aboveSmaMode ? 'Days above 200 SMA' : 'Stage (30W) / 200-DMA';
  const [sectorTimeframe, setSectorTimeframe] = useState<Timeframe>('monthly');
  const [stockTimeframe, setStockTimeframe] = useState<Timeframe>('weekly');
  const dedupedPayload = useMemo(() => ({ ...payload, stocks: uniqueStocks }), [payload, uniqueStocks]);
  const symbolKey = useMemo(() => JSON.stringify(uniqueStocks.map((s) => s.symbol).sort()), [uniqueStocks]);
  const rotation = useStageRotation(symbolKey, payload.asOfDate, dedupedPayload);
  const [sectorRrgFilter, setSectorRrgFilter] = useState<RrgFilter>('All');
  const [rrgFilter, setRrgFilter] = useState<RrgFilter>('All');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [industryFilter, setIndustryFilter] = useState<string>('ALL');
  const [marketCapFilter, setMarketCapFilter] = useState<MarketCapFilter>('all');
  const [volumeFilter, setVolumeFilter] = useState<VolumeFilter>('all');
  const resourcesRef = useRef<HTMLDialogElement>(null);
  const [page, setPage] = useState(0);
  const pageSize = 25;
  const [search, setSearch] = useState<string>('');
  const deferredSearch = useDeferredValue(search);
  const [sortKey, setSortKey] = useState<SortKey>('daysInStage2');
  const [sortAsc, setSortAsc] = useState<boolean>(true);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [checkedSymbols, setCheckedSymbols] = useState<string[]>([]);
  const [saveMessage, setSaveMessage] = useState('');
  const inspectorRef = useRef<HTMLElement>(null);
  const resultsRef = useRef<HTMLElement>(null);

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
      setReaderMessage('Sign in to Trendlyne in the reader browser. Close that browser window when finished, then click Check.');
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
    for (const s of uniqueStocks) {
      if (s.sector) set.add(s.sector);
    }
    return Array.from(set).sort();
  }, [uniqueStocks]);

  const industries = useMemo(() => {
    const set = new Set<string>();
    for (const s of uniqueStocks) {
      if (sectorFilter !== 'ALL' && s.sector !== sectorFilter) continue;
      const ind = s.industry || topDownBySymbol.get(s.symbol)?.classification?.nseIndustry;
      if (ind) set.add(ind);
    }
    return Array.from(set).sort();
  }, [uniqueStocks, sectorFilter, topDownBySymbol]);

  const modeCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const mode of SCREEN_MODES) counts[mode.id] = 0;
    for (const s of uniqueStocks) {
      const tdStage = topDownBySymbol.get(s.symbol)?.stage;
      for (const mode of SCREEN_MODES) {
        if (matchesStockScreen(s, mode.id, payload.asOfDate, tdStage)) counts[mode.id] += 1;
      }
    }
    return counts;
  }, [uniqueStocks, payload.asOfDate, topDownBySymbol]);

  const filtered = useMemo(() => {
    const q = deferredSearch.trim().toLowerCase();
    return uniqueStocks
      .filter((s) => savedOnly || matchesStockScreen(s, stageTab, payload.asOfDate, topDownBySymbol.get(s.symbol)?.stage))
      .filter((s) => matchesVolumeFilter(s, volumeFilter))
      .filter((s) => matchesMarketCap(s.marketCapCr, marketCapFilter))
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => {
        if (industryFilter === 'ALL') return true;
        const ind = s.industry || topDownBySymbol.get(s.symbol)?.classification?.nseIndustry;
        return ind === industryFilter;
      })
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
          (s.industry || '').toLowerCase().includes(q) ||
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
  }, [uniqueStocks, savedOnly, stageTab, sectorFilter, industryFilter, marketCapFilter, volumeFilter, sectorRrgFilter, rrgFilter, deferredSearch, sortKey, sortAsc, rotation.data, sectorTimeframe, stockTimeframe, topDownBySymbol, payload.asOfDate]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visibleRows = filtered.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  const selectedStock = useMemo(
    () => visibleRows.find((s) => s.symbol === selectedSymbol) ?? visibleRows[0] ?? null,
    [visibleRows, selectedSymbol],
  );

  const fundamentals = useBusinessFundamentals(selectedStock ? [selectedStock.symbol] : []);
  useEffect(() => setPage(0), [stageTab, sectorFilter, industryFilter, marketCapFilter, volumeFilter, sectorRrgFilter, rrgFilter, deferredSearch, sortKey, sortAsc, payload, stockTimeframe]);
  useEffect(() => { setSectorFilter('ALL'); setIndustryFilter('ALL'); setSectorRrgFilter('All'); setRrgFilter('All'); setMarketCapFilter('all'); setVolumeFilter('all'); setSearch(''); setPage(0); }, [savedOnly]);

  useEffect(() => {
    setCheckedSymbols([]);
    setSaveMessage('');
  }, [savedOnly, customPayload]);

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

  const savedSymbols = new Set(saved.payload.stocks.map(stock => stock.symbol));
  const selectedToSave = checkedSymbols.filter(symbol => !savedSymbols.has(symbol));
  const pageToSave = visibleRows.map(stock => stock.symbol).filter(symbol => !savedSymbols.has(symbol));
  const checkedOnPage = pageToSave.filter(symbol => checkedSymbols.includes(symbol)).length;
  const allPageChecked = pageToSave.length > 0 && checkedOnPage === pageToSave.length;

  const updateSelection = (symbols: string[], checked: boolean) => {
    setSaveMessage('');
    setCheckedSymbols(previous => checked
      ? [...new Set([...previous, ...symbols])]
      : previous.filter(symbol => !symbols.includes(symbol)));
  };

  const saveSelection = async () => {
    if (await saved.saveMany(selectedToSave)) {
      setCheckedSymbols([]);
      setSaveMessage(`Saved ${selectedToSave.length} ${selectedToSave.length === 1 ? 'stock' : 'stocks'}.`);
    }
  };

  const inspectStock = (symbol: string) => {
    setSelectedSymbol(symbol);
    if (window.matchMedia('(max-width: 1100px)').matches) {
      inspectorRef.current?.focus({ preventScroll: true });
      inspectorRef.current?.scrollIntoView({ block: 'start' });
    }
  };

  const resetFilters = () => {
    setSectorFilter('ALL');
    setIndustryFilter('ALL');
    setSectorRrgFilter('All');
    setRrgFilter('All');
    setMarketCapFilter('all');
    setVolumeFilter('all');
    setSearch('');
  };

  const selectedTd: OpportunityStock | undefined = selectedStock ? topDownBySymbol.get(selectedStock.symbol) : undefined;

  return (
    <main className="terminal-page s2-page">
      {/* Command Header */}
      <header className="s2-terminal-header s2-panel">
        <div className="s2-header-left">
          <div className="s2-title-row">
            <h1 className="rrg-title">{savedOnly ? 'Saved stocks' : 'Stage 2 Stock Screener'}</h1>
            <span className="s2-meta-pill">
              {savedOnly
                ? `Saved locally · ${payload.totalStocks} ${payload.totalStocks === 1 ? 'stock' : 'stocks'}`
                : `Data through ${formatDisplayDate(payload.asOfDate)} · ${payload.totalStocks.toLocaleString('en-IN')} stocks`}
            </span>
            {customPayload?.listSource && (
              <span className="s2-meta-pill s2-custom-pill">{customPayload.listSource}</span>
            )}
          </div>
          {(customError || readerMessage || saved.error) && (
            <div className="s2-header-alerts">
              {saved.error && <span className="neg-text" role="alert">{saved.error}</span>}
              {customError && <span className="neg-text" role="alert">{customError}</span>}
              {readerMessage && <span className="terminal-subtitle" role="status">{readerMessage}</span>}
            </div>
          )}
        </div>

        <div className="s2-header-right">
          {!savedOnly && (
            <div className="s2-import-bar">
              <Sparkles size={14} className="s2-spark-icon" />
              <input
                type="text"
                value={customInput}
                onChange={(e) => setCustomInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') handleCheckCustomSubmit(); }}
                placeholder="Paste Screener / Trendlyne link or NSE symbols"
                aria-label="Paste screen link or NSE symbols"
              />
              <button
                type="button"
                className="watchlist-chip"
                onClick={handleCheckCustomSubmit}
                disabled={isCheckingCustom || !customInput.trim()}
              >
                {isCheckingCustom ? 'Checking…' : 'Check'}
              </button>
              {/trendlyne\.com/i.test(customInput) && (
                <button type="button" className="watchlist-chip" disabled={isCheckingCustom || isOpeningReader} onClick={() => void openTrendlyneLogin()}>
                  {isOpeningReader ? 'Opening…' : 'Trendlyne login'}
                </button>
              )}
              <input ref={fileInputRef} type="file" accept=".csv" style={{ display: 'none' }} onChange={handleCsvUpload} />
              <button type="button" className="watchlist-chip" onClick={() => fileInputRef.current?.click()} disabled={isCheckingCustom} title="Upload a stock-list CSV containing NSE symbols">
                <Upload size={13} />
                <span>Import CSV</span>
              </button>
              {customPayload && (
                <button type="button" className="watchlist-chip" onClick={() => { setCustomPayload(null); setCustomError(null); }}>
                  <X size={13} />
                  <span>All ({defaultPayload.totalStocks})</span>
                </button>
              )}
            </div>
          )}
          <div className="s2-header-actions">
            <button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.showModal()}>Lists &amp; resources</button>
          </div>
        </div>
      </header>

      <div className="s2-controls">
        {!savedOnly && (
          <section className="s2-panel" aria-label="Stage and 200-DMA modes">
            <div className="s2-modes">
              {SCREEN_MODES.map((mode) => {
                const active = stageTab === mode.id;
                return (
                  <button
                    key={mode.id}
                    type="button"
                    className={`s2-mode-btn ${active ? 'selected' : ''}`}
                    aria-pressed={active}
                    onClick={() => { setStageTab(mode.id); setSortKey('daysInStage2'); setSortAsc(true); }}
                  >
                    <span className="s2-mode-label">{mode.short}</span>
                    <span className={`s2-mode-count s2-tone-${mode.tone}`}>{modeCounts[mode.id] ?? 0}</span>
                  </button>
                );
              })}
            </div>
          </section>
        )}

        <section className="s2-panel" aria-label="Stock filters">
          <div className="s2-main-filters">
            <label className="s2-field">
              <span>Search</span>
              <input type="search" aria-label="Search stocks" placeholder="Ticker, company, sector…" value={search} onChange={e => setSearch(e.target.value)} />
            </label>

            <label className="s2-field">
              <span>Sector</span>
              <select aria-label="Filter by sector" value={sectorFilter} onChange={e => { setSectorFilter(e.target.value); setIndustryFilter('ALL'); }}>
                <option value="ALL">All sectors ({sectors.length})</option>
                {sectors.map(sector => <option key={sector} value={sector}>{sector}</option>)}
              </select>
            </label>

            <button type="button" className="s2-text-btn s2-reset-btn" onClick={resetFilters}>Reset filters</button>
          </div>
          <details className="s2-more-filters">
            <summary>More filters</summary>
            <div className="s2-rail-filters">
              <label className="s2-field">
                <span>Industry</span>
                <select aria-label="Filter by industry" value={industryFilter} onChange={e => setIndustryFilter(e.target.value)}>
                  <option value="ALL">All industries ({industries.length})</option>
                  {industries.map(ind => <option key={ind} value={ind}>{ind}</option>)}
                </select>
              </label>

              <div className="s2-field-grid">
                <label className="s2-field">
                  <span>Sector RRG</span>
                  <select aria-label="Sector rotation" value={sectorRrgFilter} onChange={e => setSectorRrgFilter(e.target.value as RrgFilter)}>
                    {['All', 'Leading', 'Improving', 'Weakening', 'Lagging'].map(value => <option key={value} value={value}>{value}</option>)}
                  </select>
                </label>
                <label className="s2-field">
                  <span>Stock RRG</span>
                  <select aria-label="Stock rotation" value={rrgFilter} onChange={e => setRrgFilter(e.target.value as RrgFilter)}>
                    {['All', 'Leading', 'Improving', 'Weakening', 'Lagging'].map(value => <option key={value} value={value}>{value}</option>)}
                  </select>
                </label>
              </div>

              <label className="s2-field">
                <span>Market Cap</span>
                <select aria-label="Market cap" value={marketCapFilter} onChange={e => setMarketCapFilter(e.target.value as MarketCapFilter)}>
                  {marketCapOptions.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
                </select>
              </label>

              <label className="s2-field">
                <span>Volume</span>
                <select aria-label="Volume filter" value={volumeFilter} onChange={e => setVolumeFilter(e.target.value as VolumeFilter)}>
                  <option value="all">All</option>
                  <option value="recent">Spike in last 5 sessions</option>
                </select>
              </label>

              <div className="s2-field-grid">
                <label className="s2-field">
                  <span>Sector TF</span>
                  <select aria-label="Sector rotation timeframe" value={sectorTimeframe} onChange={e => setSectorTimeframe(e.target.value as Timeframe)}>
                    <option value="weekly">Weekly</option>
                    <option value="monthly">Monthly</option>
                  </select>
                </label>
                <label className="s2-field">
                  <span>Stock TF</span>
                  <select aria-label="Stock rotation timeframe" value={stockTimeframe} onChange={e => setStockTimeframe(e.target.value as Timeframe)}>
                    <option value="weekly">Weekly</option>
                    <option value="monthly">Monthly</option>
                  </select>
                </label>
              </div>
            </div>
          </details>
          {rotation.error && (
            <div className="s2-rail-warnings">
              <span role="status">Rotation unavailable</span>
            </div>
          )}

          <details className="s2-coverage-details">
            <summary>Data coverage &amp; collectors</summary>
            <div className="s2-coverage-body">
              <div className="business-collection-status" role="status" title={fundamentals.error || fundamentals.collector?.message}>
                Fundamentals · {fundamentals.collector?.available ?? 0}/{fundamentals.collector?.coverageTotal ?? '—'} · {fundamentals.error || (fundamentals.collector?.state === 'running' ? `updating ${fundamentals.collector.completed ?? 0}/${fundamentals.collector.total ?? 0}` : fundamentals.collector?.state === 'blocked' ? 'paused by provider' : 'source dates per stock')}
              </div>
            </div>
          </details>
        </section>
      </div>

      <div className="s2-terminal-grid">
        <section ref={resultsRef} tabIndex={-1} className="s2-center s2-panel" aria-label={savedOnly ? 'Saved stocks' : 'Stage 2 results'}>
          <div className="s2-pane-header">
            <div className="s2-pane-title">
              <h2>{savedOnly ? 'Saved stocks' : 'Stage 2 results'}</h2>
              <span className="s2-count-pill">{filtered.length} {filtered.length === 1 ? 'match' : 'matches'}</span>
            </div>
            <div className="s2-pagination-compact" aria-label="Stock results pages">
              <span role="status">{filtered.length ? `${currentPage * pageSize + 1}–${Math.min((currentPage + 1) * pageSize, filtered.length)} of ${filtered.length}` : '0 stocks'}</span>
              <button type="button" className="watchlist-chip" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Prev</button>
              <button type="button" className="watchlist-chip" disabled={currentPage + 1 >= pageCount} onClick={() => setPage(currentPage + 1)}>Next</button>
            </div>
          </div>

          {!savedOnly && (
            <div className="s2-save-bar">
              <button type="button" className="watchlist-chip s2-save-selected" disabled={!selectedToSave.length || saved.loading || saved.pending} onClick={() => void saveSelection()}>
                {saved.pending && selectedToSave.length ? 'Saving…' : `Save selected${selectedToSave.length ? ` (${selectedToSave.length})` : ''}`}
              </button>
              {!!selectedToSave.length && (
                <button type="button" className="s2-text-btn" disabled={saved.pending} onClick={() => setCheckedSymbols([])}>Clear selection</button>
              )}
              <span className="s2-muted" role="status">{saveMessage}</span>
              {onOpenSaved && <button type="button" className="s2-text-btn s2-open-saved" onClick={onOpenSaved}>View saved stocks</button>}
            </div>
          )}

          <div className="s2-scroll">
            <table className="s2-table">
              <thead>
                <tr>
                  <th scope="col" className="s2-frozen">
                    <div className="s2-stock-name">
                      {!savedOnly && (
                        <input type="checkbox" aria-label="Select unsaved stocks on this page"
                          checked={allPageChecked} disabled={!pageToSave.length || saved.loading || saved.pending}
                          ref={input => { if (input) input.indeterminate = checkedOnPage > 0 && !allPageChecked; }}
                          onChange={event => updateSelection(pageToSave, event.target.checked)} />
                      )}
                      Stock
                    </div>
                  </th>
                  <th>
                    {savedOnly ? daysLabel : (
                      <button type="button" className="s2-sort-btn" onClick={() => toggleSort('daysInStage2')}>
                        <span>{daysLabel}</span> {renderSortIcon('daysInStage2')}
                      </button>
                    )}
                  </th>
                  <th>
                    <button type="button" className="s2-sort-btn" onClick={() => toggleSort('price')}>
                      <span>Price</span> {renderSortIcon('price')}
                    </button>
                  </th>
                  <th>MRS (52W)</th>
                  <th className="s2-sector">Sector</th>
                  <th>
                    <button type="button" className="s2-sort-btn" onClick={() => toggleSort('marketCapCr')}>
                      <span>M.Cap (₹ Cr)</span> {renderSortIcon('marketCapCr')}
                    </button>
                  </th>
                  <th>Rotation (Sector / Stock)</th>
                </tr>
              </thead>
              <tbody>
                {visibleRows.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="s2-empty-cell">
                      {savedOnly && saved.payload.totalStocks === 0
                        ? saved.loading
                          ? 'Loading saved stocks…'
                          : 'No saved stocks yet. Select stocks in Stage 2 and choose Save selected, or use the star to save one.'
                        : 'No stocks match these filters.'}
                    </td>
                  </tr>
                ) : visibleRows.map((stock) => {
                  const td = topDownBySymbol.get(stock.symbol);
                  const uStage = td?.stage ?? 'Unavailable';
                  const isSelected = selectedStock?.symbol === stock.symbol;
                  const stageClass = uStage === 'Pre-Stage 2' ? 'pre' : uStage === 'Early Stage 2' ? 'early' : 'neutral';
                  return (
                    <tr
                      key={stock.symbol}
                      className={isSelected ? 's2-row-active' : ''}
                      onClick={() => inspectStock(stock.symbol)}
                    >
                      <th scope="row" className="s2-frozen">
                        <div className="s2-stock-name">
                          {!savedOnly && (
                            <input type="checkbox" aria-label={savedSymbols.has(stock.symbol) ? `${stock.symbol} is already saved` : `Select ${stock.symbol}`}
                              checked={!savedSymbols.has(stock.symbol) && checkedSymbols.includes(stock.symbol)}
                              disabled={savedSymbols.has(stock.symbol) || saved.loading || saved.pending}
                              onClick={event => event.stopPropagation()}
                              onChange={event => updateSelection([stock.symbol], event.target.checked)} />
                          )}
                          <SaveStockButton symbol={stock.symbol} />
                          <button type="button" className="s2-text-btn s2-ticker-btn" onClick={(e) => { e.stopPropagation(); inspectStock(stock.symbol); }}>
                            {stock.symbol}
                          </button>
                        </div>
                        <small className="s2-company-sub">{stock.name}</small>
                      </th>
                      <td title={stock.above200SmaSince ? `${stock.above200SmaStartKnown ? 'Above 200 DMA since' : 'At least since'} ${stock.above200SmaSince}` : undefined}>
                        <span className={`s2-stage-pill ${stageClass}`}>{uStage}</span>
                        <small>
                          {stock.above200Sma == null
                            ? '200 DMA unavailable'
                            : stock.above200Sma
                              ? `${stock.above200SmaStartKnown === false ? '≥' : ''}${stock.daysAbove200Sma ?? '—'}d > 200DMA`
                              : 'Below 200DMA · Exit'}
                        </small>
                      </td>
                      <td>
                        <strong>₹{stock.price.toLocaleString('en-IN')}</strong>
                        {stock.above200SmaAsOf && stock.above200SmaAsOf < payload.asOfDate && (
                          <small className="neg-text">{formatDisplayDate(stock.above200SmaAsOf)}</small>
                        )}
                      </td>
                      <td>
                        {td ? (
                          <div className={td.mrsChange != null && td.mrsChange > 0 ? 'pos-text' : td.mrsChange != null && td.mrsChange < 0 ? 'neg-text' : ''}>
                            <span>{formatTd(td.mrs)} {td.mrsChange == null ? '' : td.mrsChange > 0 ? '↑' : td.mrsChange < 0 ? '↓' : '→'}</span>
                            <small>Δ4W {formatTd(td.mrsChange)}</small>
                          </div>
                        ) : <span className="s2-muted">—</span>}
                      </td>
                      <td className="s2-sector">
                        <div>{stock.sector}</div>
                        <small>{[stock.industry || td?.classification?.nseIndustry, stock.subIndustry].filter(Boolean).join(' · ')}</small>
                      </td>
                      <td title={stock.marketCapAsOf ? `${stock.marketCapSource} · as of ${stock.marketCapAsOf}` : 'No verified market cap available'}>
                        {stock.marketCapCr != null ? (
                          <>
                            <span>{stock.marketCapCr.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</span>
                            {stock.marketCapAsOf && Date.now() - Date.parse(stock.marketCapAsOf) > 7 * 86400000 && <small>Delayed</small>}
                          </>
                        ) : <span className="s2-muted">Unavailable</span>}
                      </td>
                      <td>
                        <div className="s2-rot-stack">
                          <span><small className="s2-rot-lbl">S:</small><RotationBadge item={sectorRotationOf(stock.symbol)} timeframe={sectorTimeframe} /></span>
                          <span><small className="s2-rot-lbl">I:</small><RotationBadge item={rotation.data?.stocks[stock.symbol]} timeframe={stockTimeframe} /></span>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <aside ref={inspectorRef} tabIndex={-1} className="s2-inspector s2-panel" aria-label="Stock details">
          {selectedStock ? (
            <div className="s2-inspector-body">
              <button type="button" className="s2-text-btn s2-back-results" onClick={() => {
                resultsRef.current?.focus({ preventScroll: true });
                resultsRef.current?.scrollIntoView({ block: 'start' });
              }}>↑ Back to results</button>
              <header className="s2-inspector-header">
                <div>
                  <div className="s2-inspector-title-row">
                    <SaveStockButton symbol={selectedStock.symbol} />
                    <h2>
                      <a className="stage-stock-link" href={stockLinks(selectedStock.symbol).screener} target="_blank" rel="noopener noreferrer">
                        {selectedStock.symbol}
                      </a>
                    </h2>
                    <span className={`s2-stage-pill ${selectedTd?.stage === 'Pre-Stage 2' ? 'pre' : selectedTd?.stage === 'Early Stage 2' ? 'early' : 'neutral'}`}>
                      {selectedTd?.stage ?? selectedStock.stage}
                    </span>
                  </div>
                  <p className="s2-inspector-company">{selectedStock.name}</p>
                  <small>{[selectedStock.sector, selectedStock.industry || selectedTd?.classification?.nseIndustry, selectedStock.subIndustry].filter(Boolean).join(' → ')}</small>
                </div>
                <div className="s2-inspector-price-block">
                  <strong>₹{selectedStock.price.toLocaleString('en-IN')}</strong>
                  <small>{formatDisplayDate(selectedStock.savedDataAsOf || selectedStock.above200SmaAsOf || payload.asOfDate)}</small>
                </div>
              </header>

              <section className="s2-inspector-section">
                <h3>Top-Down 30W Metrics</h3>
                {selectedTd ? (
                  <div className="s2-kv-grid">
                    <div>
                      <small>Stage (30W)</small>
                      <strong>{selectedTd.stage}</strong>
                      <small>{selectedTd.breakoutDate ? `${selectedTd.breakoutAge ?? 0}w · ${selectedTd.breakoutDate}` : selectedTd.stage === 'Pre-Stage 2' ? `Res ₹${formatTd(selectedTd.resistance)}` : selectedTd.asOf ?? '—'}</small>
                    </div>
                    <div>
                      <small>Mansfield RS (52W)</small>
                      <strong className={selectedTd.mrsChange != null && selectedTd.mrsChange > 0 ? 'pos-text' : selectedTd.mrsChange != null && selectedTd.mrsChange < 0 ? 'neg-text' : ''}>
                        {formatTd(selectedTd.mrs)} {selectedTd.mrsChange == null ? '' : selectedTd.mrsChange > 0 ? '↑' : selectedTd.mrsChange < 0 ? '↓' : '→'}
                      </strong>
                      <small>Δ4W {formatTd(selectedTd.mrsChange)} · {selectedTd.mrsState ?? '—'}</small>
                    </div>
                    <div>
                      <small>Relative Volume</small>
                      <strong>{formatTd(selectedTd.relativeVolume, '×')}{(selectedTd.relativeVolume ?? 0) >= 2 ? ' ★' : ''}</strong>
                      <small>Breakout {formatTd(selectedTd.breakoutVolume, '×')} · {selectedTd.volumeDirection ?? '—'}</small>
                    </div>
                    <div>
                      <small>30W SMA Slope</small>
                      <strong className={selectedTd.slope != null && selectedTd.slope > 0 ? 'pos-text' : selectedTd.slope != null && selectedTd.slope < 0 ? 'neg-text' : ''}>
                        {formatTd(selectedTd.slope, '%')} · {selectedTd.slopeLabel ?? '—'}
                      </strong>
                      <small>SMA ₹{formatTd(selectedTd.sma30)}</small>
                    </div>
                  </div>
                ) : (
                  <p className="s2-muted">Top-Down 30W metrics unavailable for this ticker.</p>
                )}
              </section>

              <div className="s2-inspector-chart-card">
                <div className="s2-chart-header">
                  <span>5Y Price · 200-DMA · 1Y Vol Spikes</span>
                  <div className="s2-chart-links">
                    <a href={stockLinks(selectedStock.symbol).tradingView} target="_blank" rel="noopener noreferrer">TradingView ↗</a>
                    <a href={stockLinks(selectedStock.symbol).screener} target="_blank" rel="noopener noreferrer">Screener ↗</a>
                  </div>
                </div>
                <a
                  className="stage-chart-link"
                  href={stockLinks(selectedStock.symbol).tradingView}
                  target="_blank"
                  rel="noopener noreferrer"
                  title={`Open ${selectedStock.name} chart on TradingView`}
                >
                  <StockMiniTrend trend={selectedStock.trend1y} symbol={selectedStock.symbol} volumeSignal={selectedStock.volumeSignal} expanded />
                </a>
                <div className="s2-vol-legend" aria-label="Volume surge legend">
                  <span className="s2-vol-tier"><i style={{ background: 'var(--sem-weakening, #fbbf24)' }} />Up ≥4×</span>
                  <span className="s2-vol-tier"><i style={{ background: 'var(--sem-leading, #22c55e)' }} />Up 3–4×</span>
                  <span className="s2-vol-tier"><i style={{ background: '#2dd4bf' }} />Up 2–3×</span>
                  <span className="s2-vol-tier"><i style={{ background: 'var(--sem-lagging, #f87171)' }} />Down ≥2×</span>
                </div>
              </div>

              <section className="s2-inspector-section">
                <h3>Trendlyne QVT Widget &amp; Screener.in Fundamentals</h3>
                <TrendlyneWidget symbol={selectedStock.symbol} />
                <BusinessImprovements symbol={selectedStock.symbol} snapshot={fundamentals.stocks[selectedStock.symbol]} serviceError={fundamentals.error} />
              </section>

              <section className="s2-inspector-section">
                <StockAnalysisButton
                  context={{
                    stock: selectedStock,
                    asOf: payload.asOfDate,
                    rotation: rotation.data,
                    rotationError: rotation.error,
                    sectorTimeframe,
                    stockTimeframe,
                    fundamentals: fundamentals.stocks[selectedStock.symbol],
                    fundamentalsError: fundamentals.error,
                  }}
                />
              </section>
            </div>
          ) : (
            <div className="s2-empty-cell">
              Select a stock to see its metrics and chart.
            </div>
          )}
        </aside>
      </div>

      {/* Lists & Resources Modal */}
      <dialog className="overview-resources" ref={resourcesRef} aria-labelledby="stage-resources-title">
        <div className="overview-resources-heading">
          <h2 id="stage-resources-title">Lists &amp; resources</h2>
          <button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.close()}>Close</button>
        </div>
        <p className="terminal-subtitle">Price: violet · 200-day SMA: teal. Charts cover up to five calendar years where available, using observed daily-close history. The SMA uses 200 daily observations, with no estimated values.</p>
        <p className="terminal-subtitle">Above 200-day SMA uses only the latest adjusted daily close &gt; its 200-day simple moving average. Connected rotation is RRG-style (10/30 SMA RS-Ratio and 9 SMA RS-Momentum): official sector indices versus Nifty 500, and stocks versus their mapped sector index.</p>
        <p className="terminal-subtitle">Market cap uses verified consolidated Screener.in snapshots in ₹ crore. D/V/M is rendered via the embedded Trendlyne QVT widget.</p>
        {STAGE_TABS.map(tab => (
          <p className="terminal-subtitle" key={tab.id}><strong>{tab.label}:</strong> {tab.desc}</p>
        ))}
      </dialog>
    </main>
  );
};
