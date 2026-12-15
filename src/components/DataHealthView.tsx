import { useEffect, useMemo, useState } from 'react';
import { Activity, CheckCircle2, Cloud, Copy, Check, Database, GitCompare, AlertTriangle, Search } from 'lucide-react';
import { readApiJson } from '../data/apiResponse';
import type { AppDatasets } from '../data/liveData';
import { RefreshControls } from './RefreshControls';
import { useDvmScores } from './DvmScores';
import { useBusinessFundamentals } from './BusinessImprovements';
import type { TopDownPayload } from '../types/topDown';

type FreshnessReport = {
  targetSession: string;
  calendarNote: string;
  issues: number;
  rows: Array<{ label: string; date: string | null; status: string }>;
};

type CloudSync = {
  provider?: string;
  configured?: boolean;
  ok?: boolean;
  updatedAt?: string | null;
  error?: string;
};

const statusTone = (status: string) =>
  status === 'Current' ? 'dh-pill-ok' : status === 'Release lag' ? 'dh-pill-warn' : 'dh-pill-err';

export function DataHealthView({ onMarketUpdated }: { onMarketUpdated: (payloads: Partial<AppDatasets>) => void }) {
  const [report, setReport] = useState<FreshnessReport | null>(null);
  const [freshError, setFreshError] = useState('');
  const [page, setPage] = useState(0);
  const [statusFilter, setStatusFilter] = useState<'all' | 'gaps' | 'current'>('all');
  const [query, setQuery] = useState('');
  const [copied, setCopied] = useState(false);

  const [cloudSync, setCloudSync] = useState<CloudSync | null>(null);
  const [savedCount, setSavedCount] = useState<number | null>(null);
  const [topDown, setTopDown] = useState<TopDownPayload | null>(null);
  const [topDownError, setTopDownError] = useState('');
  const [hubSummary, setHubSummary] = useState<{ asOfDate?: string; stage2Stocks?: number; topDownStocks?: number; athBreakoutStocks?: number; yahooMarketCaps?: number; marketCapPolicy?: string } | null>(null);
  const [hubQuery, setHubQuery] = useState('IREDA');
  const [hubStock, setHubStock] = useState<Record<string, unknown> | null>(null);
  const [hubError, setHubError] = useState('');

  const dvm = useDvmScores();
  const fundamentals = useBusinessFundamentals([]);

  const loadAll = (signal?: AbortSignal) => {
    void fetch('/api/data-freshness', { signal })
      .then(readApiJson)
      .then((body) => {
        if (!body.ok) throw new Error(body.error || 'Freshness check failed');
        setReport(body as FreshnessReport);
        setFreshError('');
      })
      .catch((err) => {
        if (!signal?.aborted) setFreshError(err instanceof Error ? err.message : 'Freshness unavailable');
      });

    void fetch('/api/saved-stocks', { signal })
      .then(readApiJson)
      .then((body) => {
        if (body.ok && body.payload) {
          setSavedCount(body.payload.totalStocks ?? 0);
          setCloudSync(body.payload.cloudSync ?? null);
        }
      })
      .catch(() => {});

    void fetch('/api/india/top-down', { signal })
      .then(readApiJson)
      .then((body) => {
        if (!body.ok || !body.payload) throw new Error(body.error || 'Top-Down unavailable');
        setTopDown(body.payload as TopDownPayload);
        setTopDownError('');
      })
      .catch((err) => {
        if (!signal?.aborted) setTopDownError(err instanceof Error ? err.message : 'Top-Down unavailable');
      });

    void fetch('/api/india/stock-hub', { signal })
      .then(readApiJson)
      .then((body) => { if (body.ok && body.summary) setHubSummary(body.summary); })
      .catch(() => {});

    void fetch(`/api/india/stock-hub?symbol=${encodeURIComponent(hubQuery.trim() || 'IREDA')}`, { signal })
      .then(readApiJson)
      .then((body) => {
        if (body.ok && body.stock) { setHubStock(body.stock); setHubError(''); }
      })
      .catch(() => {});
  };

  const inspectHubStock = (sym: string) => {
    const clean = sym.trim().toUpperCase();
    if (!clean) return;
    void fetch(`/api/india/stock-hub?symbol=${encodeURIComponent(clean)}`)
      .then(readApiJson)
      .then((body) => {
        if (!body.ok || !body.stock) throw new Error(body.error || 'Stock not found');
        setHubStock(body.stock);
        setHubError('');
      })
      .catch((err) => {
        setHubStock(null);
        setHubError(err instanceof Error ? err.message : 'Lookup failed');
      });
  };

  useEffect(() => {
    const controller = new AbortController();
    loadAll(controller.signal);
    const onComplete = () => loadAll(controller.signal);
    window.addEventListener('rrg-refresh-complete', onComplete);
    return () => {
      controller.abort();
      window.removeEventListener('rrg-refresh-complete', onComplete);
    };
  }, []);

  const allRows = report?.rows ?? [];
  const gapCount = useMemo(() => allRows.filter((r) => r.status !== 'Current').length, [allRows]);
  const currentCount = allRows.length - gapCount;

  const filteredRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return allRows
      .filter((r) => (statusFilter === 'gaps' ? r.status !== 'Current' : statusFilter === 'current' ? r.status === 'Current' : true))
      .filter((r) => !q || r.label.toLowerCase().includes(q) || (r.date ?? '').toLowerCase().includes(q) || r.status.toLowerCase().includes(q));
  }, [allRows, statusFilter, query]);

  const pageSize = 15;
  const pageCount = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const pageRows = filteredRows.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  const handleCopyDiagnostics = () => {
    const summary = {
      checkedAt: new Date().toISOString(),
      targetSession: report?.targetSession ?? null,
      totalSources: allRows.length,
      dataGaps: report?.issues ?? gapCount,
      dvm: { cached: Object.keys(dvm.stocks).length, state: dvm.collector?.state ?? 'unknown', error: dvm.error || null },
      screener: { available: fundamentals.collector?.available ?? 0, total: fundamentals.collector?.coverageTotal ?? null, state: fundamentals.collector?.state ?? 'idle', error: fundamentals.error || null },
      cloudSync,
      savedStocks: savedCount,
      topDownParity: topDown?.dataFlow ? {
        status: topDown.dataFlow.status,
        confirmedChecks: topDown.dataFlow.confirmedChecks,
        mappedStocks: topDown.dataFlow.mappedStocks,
        totalStocks: topDown.dataFlow.totalStocks,
        unpriced: topDown.dataFlow.stocksWithoutPrices.length,
        levels: topDown.dataFlow.levels.map((l) => ({ level: l.level, catalog: l.catalog, weeklyReady: l.weeklyReady, monthlyReady: l.monthlyReady })),
      } : topDownError || 'loading',
      sampleGaps: allRows.filter((r) => r.status !== 'Current').slice(0, 20),
    };
    void navigator.clipboard?.writeText(JSON.stringify(summary, null, 2)).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    });
  };

  return (
    <div className="terminal-page data-health-page">
      <div className="terminal-card data-health-card">
        <div className="dh-hero">
          <div>
            <div className="dh-eyebrow">System &amp; Pipeline Diagnostics</div>
            <h1 className="terminal-title">Data Health &amp; Refresh Center</h1>
            <p className="terminal-subtitle">
              Single source of truth for market feed freshness, incremental caches, local Screener/DVM collectors, cloud watchlist sync, and India RRG / Top-Down parity.
            </p>
          </div>
          <button type="button" className="watchlist-chip dh-copy-btn" onClick={handleCopyDiagnostics}>
            {copied ? <Check size={14} /> : <Copy size={14} />}
            <span>{copied ? 'Copied JSON' : 'Copy diagnostics'}</span>
          </button>
        </div>

        {/* KPI Overview Strip */}
        <div className="dh-kpi-strip" aria-label="Health summary">
          <div className="dh-kpi-card">
            <div className="dh-kpi-top">
              <span className="dh-kpi-label">Feed Freshness</span>
              {report?.issues ? <AlertTriangle size={15} className="neg-text" /> : <CheckCircle2 size={15} className="pos-text" />}
            </div>
            <div className="dh-kpi-value">{report ? (report.issues ? `${report.issues} gaps` : 'All current') : 'Checking…'}</div>
            <div className="dh-kpi-sub">Target session {report?.targetSession ?? '—'} · {currentCount}/{allRows.length} current</div>
          </div>

          <div className="dh-kpi-card">
            <div className="dh-kpi-top">
              <span className="dh-kpi-label">India RRG ↔ Top-Down</span>
              <GitCompare size={15} className="pos-text" />
            </div>
            <div className="dh-kpi-value">{topDown?.dataFlow ? `${topDown.dataFlow.confirmedChecks} checks` : 'Checking…'}</div>
            <div className="dh-kpi-sub">
              {topDown?.dataFlow
                ? `${topDown.dataFlow.status} · ${topDown.dataFlow.mappedStocks}/${topDown.dataFlow.totalStocks} mapped`
                : topDownError || 'Loading parity…'}
            </div>
          </div>

          <div className="dh-kpi-card">
            <div className="dh-kpi-top">
              <span className="dh-kpi-label">Local Fundamentals</span>
              <Database size={15} />
            </div>
            <div className="dh-kpi-value">{fundamentals.collector?.available ?? 0} / {fundamentals.collector?.coverageTotal ?? '—'}</div>
            <div className="dh-kpi-sub">DVM cached: {Object.keys(dvm.stocks).length} · {dvm.collector?.state ?? 'idle'}</div>
          </div>

          <div className="dh-kpi-card">
            <div className="dh-kpi-top">
              <span className="dh-kpi-label">Cloud Watchlist Sync</span>
              <Cloud size={15} className={cloudSync?.ok ? 'pos-text' : ''} />
            </div>
            <div className="dh-kpi-value">{cloudSync?.ok ? 'Synced' : cloudSync?.configured ? 'Attention' : 'Local only'}</div>
            <div className="dh-kpi-sub">{savedCount ?? 0} saved stocks · {cloudSync?.provider || 'github-gist'}</div>
          </div>
        </div>

        {/* Refresh Controls */}
        <section className="dh-section" aria-label="Refresh controls">
          <div className="dh-section-head">
            <div>
              <h2><Activity size={16} /> Refresh Controls</h2>
              <p className="terminal-subtitle">
                <strong>Refresh Market Data</strong> runs incremental price/technical feeds (same pipeline as daily 6:30 PM IST GitHub Actions).{' '}
                <strong>Refresh Fundamentals &amp; Scores</strong> runs local-only paced Screener.in and Trendlyne DVM collectors.
              </p>
            </div>
          </div>
          <div className="dh-refresh-box">
            <RefreshControls onMarketUpdated={onMarketUpdated} />
          </div>
        </section>

        {/* Detailed Collector & Pipeline Cards */}
        <section className="dh-detail-grid" aria-label="Collectors and pipeline status">
          <div className="dh-detail-card">
            <div className="dh-card-header">
              <h3>Trendlyne DVM Collector</h3>
              <span className={`dh-pill ${dvm.error ? 'dh-pill-err' : dvm.collector?.state === 'needs_login' || dvm.collector?.state === 'blocked' ? 'dh-pill-warn' : 'dh-pill-ok'}`}>
                {dvm.collector?.state === 'needs_login' ? 'Sign-in pending' : dvm.collector?.state || 'Idle'}
              </span>
            </div>
            <div className="dh-kv-list">
              <div><span>Scope</span><strong>Local browser session only</strong></div>
              <div><span>Cached stocks</span><strong>{Object.keys(dvm.stocks).length}</strong></div>
              {dvm.collector?.total ? <div><span>Progress</span><strong>{dvm.collector.completed ?? 0} / {dvm.collector.total}</strong></div> : null}
            </div>
            {dvm.collector?.message && <p className="terminal-subtitle">{dvm.collector.message}</p>}
            {dvm.error && <p className="neg-text" style={{ fontSize: 12 }}>DVM cache unavailable — retained scores may be stale.</p>}
            {['blocked', 'needs_login', 'needs_attention', 'failed', 'interrupted', 'idle'].includes(dvm.collector?.state ?? '') && (
              <div style={{ marginTop: 4 }}>
                <button
                  type="button"
                  className="watchlist-chip"
                  disabled={dvm.starting || dvm.collector?.state === 'needs_login'}
                  onClick={() => void dvm.startCollector('login')}
                >
                  Open Collector Login
                </button>
              </div>
            )}
          </div>

          <div className="dh-detail-card">
            <div className="dh-card-header">
              <h3>Screener.in Fundamentals</h3>
              <span className={`dh-pill ${fundamentals.collector?.state === 'blocked' || fundamentals.error ? 'dh-pill-warn' : 'dh-pill-ok'}`}>
                {fundamentals.collector?.state === 'running'
                  ? `Updating ${fundamentals.collector.completed ?? 0}/${fundamentals.collector.total ?? 0}`
                  : fundamentals.collector?.state === 'blocked'
                    ? 'Paused by provider'
                    : fundamentals.collector?.state || 'Idle'}
              </span>
            </div>
            <div className="dh-kv-list">
              <div><span>Policy</span><strong>Consolidated only · 1 worker · 6s pacing</strong></div>
              <div><span>Stage 2 coverage</span><strong>{fundamentals.collector?.available ?? 0} / {fundamentals.collector?.coverageTotal ?? '—'}</strong></div>
              {fundamentals.collector?.state === 'blocked' && fundamentals.collector.nextAllowedAt && (
                <div>
                  <span>Cooldown until</span>
                  <strong className="neg-text">
                    {new Date(fundamentals.collector.nextAllowedAt).toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit' })} IST
                  </strong>
                </div>
              )}
            </div>
            {(fundamentals.error || fundamentals.collector?.message) && (
              <p className="terminal-subtitle">{fundamentals.error || fundamentals.collector?.message}</p>
            )}
          </div>

          <div className="dh-detail-card">
            <div className="dh-card-header">
              <h3>Saved Stocks Cloud Sync</h3>
              <span className={`dh-pill ${cloudSync?.ok ? 'dh-pill-ok' : cloudSync?.configured ? 'dh-pill-err' : 'dh-pill-warn'}`}>
                {cloudSync == null ? 'Checking…' : !cloudSync.configured ? 'Local only' : cloudSync.ok ? 'Synced' : 'Sync error'}
              </span>
            </div>
            <div className="dh-kv-list">
              <div><span>Provider</span><strong>{cloudSync?.provider || 'github-gist'} (private)</strong></div>
              <div><span>Saved stocks</span><strong>{savedCount ?? '—'}</strong></div>
              <div><span>Last cloud update</span><strong>{cloudSync?.updatedAt || 'No remote changes yet'}</strong></div>
            </div>
            {cloudSync?.error && <p className="neg-text" style={{ fontSize: 12 }}>{cloudSync.error}</p>}
          </div>

          <div className="dh-detail-card">
            <div className="dh-card-header">
              <h3>India RRG / Top-Down Parity</h3>
              <span className={`dh-pill ${topDown?.dataFlow?.status === 'matched' ? 'dh-pill-ok' : 'dh-pill-warn'}`}>
                {topDown?.dataFlow?.status ?? (topDownError ? 'Unavailable' : 'Checking…')}
              </span>
            </div>
            {topDown?.dataFlow ? (
              <div className="dh-kv-list">
                <div><span>Confirmed checks</span><strong>{topDown.dataFlow.confirmedChecks}</strong></div>
                <div><span>Top-Down universe</span><strong>{topDown.dataFlow.mappedStocks}/{topDown.dataFlow.totalStocks} mapped · {topDown.dataFlow.stocksWithoutPrices.length} unpriced</strong></div>
                <div><span>Monthly ready</span><strong>{topDown.dataFlow.levels.map((l) => `${l.level} ${l.monthlyReady}/${l.catalog}`).join(' · ')}</strong></div>
              </div>
            ) : (
              <p className="terminal-subtitle">{topDownError || 'Loading Top-Down parity…'}</p>
            )}
          </div>
        </section>

        {/* Stock Data Hub */}
        <section className="dh-section" aria-label="Stock Data Hub">
          <div className="dh-freshness-toolbar">
            <div>
              <h2><Database size={16} /> Stock Data Hub (Unified Cross-Screen Store)</h2>
              <p className="terminal-subtitle">
                {hubSummary
                  ? `Stage 2: ${hubSummary.stage2Stocks} · Top-Down: ${hubSummary.topDownStocks} · ATH Breakout: ${hubSummary.athBreakoutStocks} · Yahoo Market Caps cached: ${hubSummary.yahooMarketCaps} (${hubSummary.marketCapPolicy})`
                  : 'Loading unified stock hub summary…'}
              </p>
            </div>
            <form
              className="dh-filter-controls"
              onSubmit={(e) => { e.preventDefault(); inspectHubStock(hubQuery); }}
            >
              <div className="dh-search-wrap">
                <Search size={13} aria-hidden="true" />
                <input
                  type="search"
                  aria-label="Inspect stock in Data Hub"
                  placeholder="Symbol (e.g. IREDA, BANKBARODA)…"
                  value={hubQuery}
                  onChange={(e) => setHubQuery(e.target.value)}
                />
              </div>
              <button type="submit" className="watchlist-chip">Inspect</button>
            </form>
          </div>
          {hubError && <p className="neg-text" role="alert">{hubError}</p>}
          {hubStock && (
            <div className="dh-detail-card">
              <div className="dh-card-header">
                <h3>{String(hubStock.symbol)} · {String(hubStock.name)}</h3>
                <span className="dh-pill dh-pill-ok">{hubStock.saved ? 'Saved ★' : 'In Hub'}</span>
              </div>
              <div className="dh-kv-list">
                <div><span>Sector / Sub-industry</span><strong>{String(hubStock.sector)} · {String(hubStock.subIndustry)}</strong></div>
                <div><span>Latest Price</span><strong>{hubStock.price != null ? `₹${Number(hubStock.price).toLocaleString('en-IN')}` : '—'} ({String(hubStock.priceAsOf ?? '—')})</strong></div>
                <div><span>Market Cap</span><strong>{hubStock.marketCapCr != null ? `₹${Number(hubStock.marketCapCr).toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr (${String(hubStock.marketCapSource ?? '')} · ${String(hubStock.marketCapAsOf ?? '')})` : 'Unavailable'}</strong></div>
                <div><span>Unified Stage (30W) / 200-DMA</span><strong>{hubStock.stage2 ? `${String((hubStock.stage2 as Record<string, unknown>).stage)} · ${(hubStock.stage2 as Record<string, unknown>).above200Sma === true ? `Above 200 DMA (${(hubStock.stage2 as Record<string, unknown>).daysAbove200Sma ?? '—'}d)` : (hubStock.stage2 as Record<string, unknown>).above200Sma === false ? 'Below 200 DMA (Exit watch)' : '200 DMA unavailable'}` : 'Unavailable'}</strong></div>
                <div><span>Top-Down (30W)</span><strong>{hubStock.topDown ? `${String((hubStock.topDown as Record<string, unknown>).stage)} · MRS ${(hubStock.topDown as Record<string, unknown>).mrs ?? '—'} · RelVol ${(hubStock.topDown as Record<string, unknown>).relativeVolume ?? '—'}× · 30W Slope ${(hubStock.topDown as Record<string, unknown>).slope ?? '—'}%` : 'Unavailable'}</strong></div>
                <div><span>ATH Breakout</span><strong>{hubStock.athBreakout ? `${String((hubStock.athBreakout as Record<string, unknown>).bucket)} · Prior ATH ₹${String((hubStock.athBreakout as Record<string, unknown>).priorAth)}` : 'Not in ATH buckets'}</strong></div>
              </div>
            </div>
          )}
        </section>

        {/* Source Freshness & Data Gaps */}
        <section className="dh-section" aria-label="Source freshness">
          <div className="dh-freshness-toolbar">
            <div>
              <h2>Source Freshness &amp; Data Gaps</h2>
              <p className="terminal-subtitle">
                {report?.calendarNote || 'Checking source observation calendar…'}
              </p>
            </div>
            <div className="dh-filter-controls">
              <div className="dh-search-wrap">
                <Search size={13} aria-hidden="true" />
                <input
                  type="search"
                  aria-label="Search sources"
                  placeholder="Filter source or status…"
                  value={query}
                  onChange={(e) => { setQuery(e.target.value); setPage(0); }}
                />
              </div>
              <div className="mode-pills" role="group" aria-label="Filter freshness status">
                <button type="button" className={`mode-pill ${statusFilter === 'all' ? 'active' : ''}`} onClick={() => { setStatusFilter('all'); setPage(0); }}>
                  All ({allRows.length})
                </button>
                <button type="button" className={`mode-pill ${statusFilter === 'gaps' ? 'active' : ''}`} onClick={() => { setStatusFilter('gaps'); setPage(0); }}>
                  Gaps / Lag ({gapCount})
                </button>
                <button type="button" className={`mode-pill ${statusFilter === 'current' ? 'active' : ''}`} onClick={() => { setStatusFilter('current'); setPage(0); }}>
                  Current ({currentCount})
                </button>
              </div>
            </div>
          </div>

          {freshError && <p className="neg-text" role="alert">{freshError}</p>}
          {report && (
            <>
              <div className="data-freshness-scroll">
                <table className="rrg-table dh-table">
                  <thead>
                    <tr>
                      <th>Dataset / Source</th>
                      <th>Observed Through</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pageRows.map((r, i) => (
                      <tr key={`${r.label}-${i}`}>
                        <td>{r.label}</td>
                        <td>{r.date ?? 'Unavailable'}</td>
                        <td><span className={`dh-pill ${statusTone(r.status)}`}>{r.status}</span></td>
                      </tr>
                    ))}
                    {pageRows.length === 0 && (
                      <tr>
                        <td colSpan={3}>No matching sources.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              <nav className="ath-pagination" aria-label="Freshness source pages">
                <span>
                  {filteredRows.length ? currentPage * pageSize + 1 : 0}–{Math.min((currentPage + 1) * pageSize, filteredRows.length)} of {filteredRows.length} sources
                </span>
                <div>
                  <button type="button" className="watchlist-chip" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>
                    Previous
                  </button>
                  <span>Page {currentPage + 1} of {pageCount}</span>
                  <button type="button" className="watchlist-chip" disabled={currentPage + 1 >= pageCount} onClick={() => setPage(currentPage + 1)}>
                    Next
                  </button>
                </div>
              </nav>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
