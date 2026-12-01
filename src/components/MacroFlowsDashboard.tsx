import React, { useMemo, useState } from 'react';
import { RefreshCw, Trash2, Upload, X } from 'lucide-react';
import {
  getTerminalIntelligence,
  loadSavedNsdlSectorFpi,
  NSDL_SECTOR_FPI_STORAGE_KEY,
  parseNsdlSectorFpiText,
} from '../data/terminalData';
import type {
  MacroIndicator,
  MacroSeriesPoint,
  SectorFpiFlowRow,
  TerminalIntelligencePayload,
} from '../types/terminal';

const CORE_FII_DRIVER_IDS = new Set([
  'US_NET_LIQUIDITY',
  'DGS10',
  'DFII10',
  'DX-Y.NYB',
  'INR=X',
  'BZ=F',
]);

const SECONDARY_CONTEXT_IDS = new Set([
  'M2SL',
  'IRSTCI01INM156N',
  'CRDQINAPABIS',
  'CPIAUCSL',
  'INDCPIALLMINMEI',
  'WB_INDIA_GDP',
  'WB_INDIA_CPI',
]);

const Sparkline: React.FC<{ series: MacroSeriesPoint[]; color?: string }> = ({
  series,
  color = '#1677ff',
}) => {
  if (series.length < 2) return null;
  const w = 180;
  const h = 36;
  const vals = series.map((s) => s.value);
  const lo = Math.min(...vals);
  const hi = Math.max(...vals);
  const span = Math.max(1e-6, hi - lo);
  const d = series
    .map((p, idx) => {
      const x = (idx / (series.length - 1)) * w;
      const y = h - 4 - ((p.value - lo) / span) * (h - 8);
      return `${idx === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="macro-spark" aria-hidden="true">
      <path d={d} fill="none" stroke={color} strokeWidth="1.8" />
    </svg>
  );
};

const DriverCard: React.FC<{ item: MacroIndicator }> = ({ item }) => {
  const fLower = item.freshness.toLowerCase();
  const arrow = item.delta > 0 ? '↗' : item.delta < 0 ? '↘' : '→';
  return (
    <div className="macro-card">
      <div className="macro-card-head">
        <span className="macro-group">{item.freq} · {item.delay}</span>
        <span
          className={`status-pill ${
            fLower.includes('delay') ? 'delayed' : fLower.includes('deriv') ? 'derived' : 'live'
          }`}
        >
          {item.freshness}
        </span>
      </div>
      <div className="macro-name">{item.name}</div>
      <div className="macro-value-row">
        <div>
          <span className="macro-val">
            {item.latestValue.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
          </span>
          <span className="macro-units"> {item.units}</span>
        </div>
        <span className={`macro-delta ${item.delta >= 0 ? 'pos-text' : 'neg-text'}`}>
          {arrow} {item.delta >= 0 ? '+' : ''}
          {item.delta.toFixed(2)}
        </span>
      </div>
      <Sparkline series={item.series} />
      <div className="macro-foot">
        <span>{item.source}</span>
        <span>Obs: {item.observationDate}</span>
      </div>
    </div>
  );
};

export const MacroFlowsDashboard: React.FC = () => {
  const [data, setData] = useState<TerminalIntelligencePayload>(() => getTerminalIntelligence());
  const [sectorFpi, setSectorFpi] = useState<SectorFpiFlowRow[]>(() => loadSavedNsdlSectorFpi());
  const [pasteInput, setPasteInput] = useState<string>('');
  const [periodInput, setPeriodInput] = useState<string>('16–30 Nov 2026');
  const [parseErr, setParseErr] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const coreDrivers = useMemo(() => {
    const order = ['US_NET_LIQUIDITY', 'DGS10', 'DFII10', 'DX-Y.NYB', 'INR=X', 'BZ=F'];
    return order
      .map((id) => data.indicators.find((i) => i.id === id))
      .filter((x): x is MacroIndicator => Boolean(x && CORE_FII_DRIVER_IDS.has(x.id)));
  }, [data.indicators]);

  const secondaryContext = useMemo(
    () => data.indicators.filter((i) => SECONDARY_CONTEXT_IDS.has(i.id)),
    [data.indicators],
  );

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setRefreshMsg(null);
    try {
      const res = await fetch('/api/terminal/refresh', { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || `HTTP ${res.status}`);
      }
      const body = (await res.json()) as { terminal?: TerminalIntelligencePayload };
      if (body.terminal) setData(body.terminal);
      setRefreshMsg({
        kind: 'ok',
        text: `Refreshed FII Macro Drivers & NSE Capital Flows through ${body.terminal?.asOfDate ?? data.asOfDate}.`,
      });
    } catch (e) {
      setRefreshMsg({
        kind: 'err',
        text: `Refresh failed (${e instanceof Error ? e.message : 'network error'}). Showing cached snapshot.`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleApplyNsdlText = (raw: string) => {
    setParseErr(null);
    const parsed = parseNsdlSectorFpiText(raw, periodInput.trim() || 'Latest NSDL Fortnight');
    if (parsed.length === 0) {
      setParseErr('No valid rows found. Use format: Financial Services, 4250 (comma or tab separated).');
      return;
    }
    setSectorFpi(parsed);
    try {
      window.localStorage.setItem(NSDL_SECTOR_FPI_STORAGE_KEY, JSON.stringify(parsed));
    } catch {
      // ignore
    }
    setPasteInput('');
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    handleApplyNsdlText(await file.text());
  };

  const clearSectorFpi = () => {
    setSectorFpi([]);
    try {
      window.localStorage.removeItem(NSDL_SECTOR_FPI_STORAGE_KEY);
    } catch {
      // ignore
    }
  };

  const flows = data.institutionalFlows;
  const maxAbsHorizon = Math.max(
    1,
    ...flows.cumulativeHorizons.flatMap((h) => [Math.abs(h.fiiNetCr ?? 0), Math.abs(h.diiNetCr ?? 0)]),
  );

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">FII Macro Drivers &amp; Institutional Capital Flows</h1>
            <p className="terminal-subtitle">
              Focused on what actually moves foreign &amp; domestic capital into Indian equities, gold, and silver — paired directly with India RRG.
            </p>
          </div>
          <button type="button" className="refresh-btn" onClick={handleRefresh} disabled={isRefreshing}>
            <RefreshCw size={14} className={isRefreshing ? 'spin' : undefined} />
            <span>{isRefreshing ? 'Refreshing…' : 'Refresh Live Feeds'}</span>
          </button>
        </div>

        {refreshMsg && (
          <div className={`refresh-banner ${refreshMsg.kind}`} role="status">
            <span>{refreshMsg.text}</span>
            <button type="button" className="refresh-banner-close" onClick={() => setRefreshMsg(null)}>
              <X size={13} />
            </button>
          </div>
        )}

        {/* Top Strip: Only the 6 Core FII Drivers */}
        <div className="macro-grid">
          {coreDrivers.map((m) => (
            <DriverCard key={m.id} item={m} />
          ))}
        </div>

        {/* Hero Section: FII vs DII Flows + Fortnightly NSDL Sector Importer + Bulk/Block */}
        <div className="flows-stack">
          <div className="crisis-grid">
            <div className="flows-panel">
              <h3>Cumulative NSE Institutional Cash Flows (INR Cr)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Summed strictly across collected NSE trading days (`daysCollected / targetDays`).
              </p>
              <div className="horizon-bars">
                {flows.cumulativeHorizons.map((h) => {
                  const fii = h.fiiNetCr ?? 0;
                  const dii = h.diiNetCr ?? 0;
                  return (
                    <div key={h.horizon} className="horizon-row">
                      <div className="horizon-lbl">
                        <strong>{h.horizon}</strong>
                        <span className="kpi-sub">
                          {h.daysCollected}/{h.expectedDays}d{h.isPartial ? ' (partial)' : ''}
                        </span>
                      </div>
                      <div className="horizon-pair">
                        <div className="bar-line">
                          <span className="bar-tag">FII/FPI</span>
                          <div className="bar-track">
                            <div
                              className={`bar-fill ${fii >= 0 ? 'pos-bar' : 'neg-bar'}`}
                              style={{ width: `${Math.max(4, (Math.abs(fii) / maxAbsHorizon) * 100)}%` }}
                            />
                          </div>
                          <strong className={fii >= 0 ? 'pos-text' : 'neg-text'}>
                            {fii >= 0 ? '+' : ''}₹{fii.toLocaleString('en-IN')} Cr
                          </strong>
                        </div>
                        <div className="bar-line">
                          <span className="bar-tag">DII</span>
                          <div className="bar-track">
                            <div
                              className={`bar-fill ${dii >= 0 ? 'pos-bar' : 'neg-bar'}`}
                              style={{ width: `${Math.max(4, (Math.abs(dii) / maxAbsHorizon) * 100)}%` }}
                            />
                          </div>
                          <strong className={dii >= 0 ? 'pos-text' : 'neg-text'}>
                            {dii >= 0 ? '+' : ''}₹{dii.toLocaleString('en-IN')} Cr
                          </strong>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="flows-panel">
              <h3>Daily NSE FII / FPI &amp; DII Activity (`fiidiiTradeReact`)</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Category</th>
                    <th className="num-col">Buy (Cr)</th>
                    <th className="num-col">Sell (Cr)</th>
                    <th className="num-col">Net Flow (Cr)</th>
                  </tr>
                </thead>
                <tbody>
                  {flows.fiiDiiDaily.map((row, i) => (
                    <tr key={i}>
                      <td>{row.date}</td>
                      <td><strong>{row.category}</strong></td>
                      <td className="num-col">{row.buyValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                      <td className="num-col">{row.sellValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                      <td className={`num-col ${row.netValueCr >= 0 ? 'pos-text' : 'neg-text'}`}>
                        <strong>{row.netValueCr >= 0 ? '+' : ''}{row.netValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Sector-wise FPI Fortnightly Importer + Bulk/Block Deals */}
          <div className="crisis-grid">
            <div className="flows-panel">
              <div className="portfolio-bar">
                <h3>Sector-Wise FPI Fortnightly Flows (NSDL Import)</h3>
                <div className="portfolio-actions">
                  <label className="refresh-btn" style={{ cursor: 'pointer' }}>
                    <Upload size={14} />
                    <span>Upload CSV</span>
                    <input type="file" accept=".csv,.tsv,.txt" onChange={handleCsvUpload} style={{ display: 'none' }} />
                  </label>
                  {sectorFpi.length > 0 && (
                    <button type="button" className="refresh-btn" onClick={clearSectorFpi}>
                      <Trash2 size={14} />
                      <span>Clear</span>
                    </button>
                  )}
                </div>
              </div>
              <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                NSDL (`fpi.nsdl.co.in`) blocks automated fetches. Paste fortnightly `Sector, Net_Cr` lines below to track sector FPI flows &amp; unlock all 6 accumulation filters in India RRG:
              </p>
              <div className="nsdl-form">
                <div className="nsdl-row">
                  <input
                    type="text"
                    placeholder="Fortnight period (e.g. 16–30 Nov 2026)"
                    value={periodInput}
                    onChange={(e) => setPeriodInput(e.target.value)}
                    className="sidebar-search-input"
                  />
                  <button
                    type="button"
                    className="animate-btn"
                    disabled={!pasteInput.trim()}
                    onClick={() => handleApplyNsdlText(pasteInput)}
                  >
                    Save Sector Flows
                  </button>
                </div>
                <textarea
                  rows={2}
                  className="ai-textarea"
                  placeholder="Paste lines e.g.:&#10;Financial Services, 4250&#10;Information Technology, -1890"
                  value={pasteInput}
                  onChange={(e) => setPasteInput(e.target.value)}
                />
              </div>
              {parseErr && <div className="refresh-banner err" style={{ marginTop: 8 }}>{parseErr}</div>}

              {sectorFpi.length > 0 ? (
                <table className="rrg-table" style={{ marginTop: 10 }}>
                  <thead>
                    <tr>
                      <th>NSDL Sector</th>
                      <th>Period</th>
                      <th>Linked RRG Indices</th>
                      <th className="num-col">Net FPI (INR Cr)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...sectorFpi]
                      .sort((a, b) => b.netInvestmentCr - a.netInvestmentCr)
                      .map((row, idx) => (
                        <tr key={`${row.sector}-${idx}`}>
                          <td><strong>{row.sector}</strong></td>
                          <td>{row.period}</td>
                          <td>{row.matchedRrgIds.length > 0 ? `${row.matchedRrgIds.length} mapped` : '—'}</td>
                          <td className={`num-col ${row.netInvestmentCr >= 0 ? 'pos-text' : 'neg-text'}`}>
                            <strong>
                              {row.netInvestmentCr >= 0 ? '+' : ''}
                              ₹{row.netInvestmentCr.toLocaleString('en-IN')} Cr
                            </strong>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              ) : (
                <div className="empty-state" style={{ marginTop: 10 }}>
                  No NSDL fortnightly sector data imported yet. Daily market-wide FII/DII &amp; India RRG sector rotation remain active.
                </div>
              )}
            </div>

            <div className="flows-panel">
              <h3>NSE Bulk &amp; Block Deals ({flows.stockDisclosures.asOfDate ?? 'Latest'})</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                Exchange-reported institutional &amp; large block transactions (`snapshot-capital-market-largedeal`).
              </p>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Symbol</th>
                    <th>Side</th>
                    <th>Client</th>
                    <th className="num-col">Qty</th>
                    <th className="num-col">WATP ₹</th>
                  </tr>
                </thead>
                <tbody>
                  {flows.stockDisclosures.bulkDeals.slice(0, 8).map((b, idx) => (
                    <tr key={idx}>
                      <td><strong>{b.symbol}</strong></td>
                      <td className={b.buySell === 'BUY' ? 'pos-text' : 'neg-text'}><strong>{b.buySell}</strong></td>
                      <td>{b.clientName.slice(0, 24)}</td>
                      <td className="num-col">{b.qty}</td>
                      <td className="num-col">{b.watp}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Secondary Macro Context & Stock Disclosures Collapsed by Default */}
          <details className="flows-panel">
            <summary style={{ cursor: 'pointer', fontWeight: 700, fontSize: 14 }}>
              Secondary Context: India Cycle Indicators, Starter Stock Disclosures &amp; Unavailable Feeds (Expand)
            </summary>
            <div style={{ marginTop: 14 }}>
              <div className="macro-grid">
                {secondaryContext.map((m) => (
                  <DriverCard key={m.id} item={m} />
                ))}
              </div>

              <div className="crisis-grid" style={{ marginTop: 14 }}>
                <div className="flows-panel" style={{ marginTop: 0 }}>
                  <h3>Starter `.NS` Promoter / Public Shareholding</h3>
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Stock</th>
                        <th>Quarter</th>
                        <th className="num-col">Promoter %</th>
                        <th className="num-col">QoQ Δ</th>
                        <th className="num-col">Public %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {flows.stockDisclosures.shareholdingSummary.map((s) => (
                        <tr key={s.symbol}>
                          <td><strong>{s.symbol}</strong></td>
                          <td>{s.latestQuarter}</td>
                          <td className="num-col">{s.promoterPct != null ? `${s.promoterPct.toFixed(2)}%` : '—'}</td>
                          <td className="num-col">{s.promoterChangeQoq != null ? `${s.promoterChangeQoq >= 0 ? '+' : ''}${s.promoterChangeQoq.toFixed(2)}%` : '—'}</td>
                          <td className="num-col">{s.publicPct != null ? `${s.publicPct.toFixed(2)}%` : '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flows-panel" style={{ marginTop: 0 }}>
                  <h3>Unavailable Free / External Feeds (Trendlyne &amp; Sharpely)</h3>
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Dataset</th>
                        <th>Status</th>
                        <th>Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...flows.unavailable, ...data.unavailableEconomicCycle].map((u, idx) => (
                        <tr key={idx}>
                          <td><strong>{u.name}</strong></td>
                          <td><span className="status-pill unavail">{u.status}</span></td>
                          <td>{u.note}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </details>
        </div>
      </div>
    </div>
  );
};
