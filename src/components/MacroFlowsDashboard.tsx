import React, { useMemo, useState } from 'react';
import { RefreshCw, X } from 'lucide-react';
import { formatOrdinal, getCrossAssetRatios, getTerminalIntelligence } from '../data/terminalData';
import type {
  CrossAssetRatio,
  MacroIndicator,
  MacroSeriesPoint,
  TerminalIntelligencePayload,
} from '../types/terminal';

type MacroSubTab = 'liquidity' | 'flows' | 'cycle' | 'ratios';

const Sparkline: React.FC<{ series: MacroSeriesPoint[]; color?: string }> = ({
  series,
  color = '#1677ff',
}) => {
  if (series.length < 2) return null;
  const w = 180;
  const h = 40;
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

const IndicatorCard: React.FC<{ item: MacroIndicator }> = ({ item }) => {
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
      <details className="card-details">
        <summary>Metadata &amp; caveats</summary>
        <p>
          <strong>Period:</strong> {item.reportingPeriod} · <strong>Published:</strong> {item.publicationDate}
          <br />
          {item.limitations}
        </p>
      </details>
    </div>
  );
};

const RatioChart: React.FC<{ ratio: CrossAssetRatio }> = ({ ratio }) => {
  const pts = ratio.series;
  if (pts.length < 2) return <div className="empty-state">Insufficient history.</div>;
  const width = 760;
  const height = 240;
  const pad = { top: 18, right: 20, bottom: 28, left: 54 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const vals: number[] = [];
  for (const p of pts) {
    vals.push(p.value);
    if (p.sma10 !== null) vals.push(p.sma10);
    if (p.sma40 !== null) vals.push(p.sma40);
  }
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(1e-6, maxV - minV);
  const lo = minV - span * 0.08;
  const hi = maxV + span * 0.08;
  const toX = (i: number) => pad.left + (i / (pts.length - 1)) * plotW;
  const toY = (v: number) => pad.top + ((hi - v) / (hi - lo)) * plotH;
  const pathOf = (fn: (p: (typeof pts)[number]) => number | null) => {
    let d = '';
    for (let i = 0; i < pts.length; i++) {
      const yv = fn(pts[i]);
      if (yv === null) continue;
      d += `${d ? ' L ' : 'M '}${toX(i).toFixed(1)} ${toY(yv).toFixed(1)}`;
    }
    return d;
  };
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => lo + t * (hi - lo));

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="ratio-svg" role="img" aria-label={ratio.title}>
      {yTicks.map((t, idx) => (
        <g key={idx}>
          <line x1={pad.left} x2={width - pad.right} y1={toY(t)} y2={toY(t)} stroke="#e2e8f0" strokeDasharray="3 3" />
          <text x={pad.left - 8} y={toY(t) + 4} textAnchor="end" fontSize="11" fill="#64748b">
            {t >= 100 ? t.toFixed(0) : t.toFixed(3)}
          </text>
        </g>
      ))}
      <path d={pathOf((p) => p.sma40)} fill="none" stroke="#94a3b8" strokeWidth={1.4} strokeDasharray="5 4" />
      <path d={pathOf((p) => p.sma10)} fill="none" stroke="#f59e0b" strokeWidth={1.6} />
      <path d={pathOf((p) => p.value)} fill="none" stroke="#1677ff" strokeWidth={2.2} />
      <text x={pad.left} y={height - 8} fontSize="11" fill="#64748b">{pts[0].date}</text>
      <text x={width / 2} y={height - 8} textAnchor="middle" fontSize="11" fill="#64748b">
        Blue: Ratio · Amber: 10W SMA · Gray: 40W SMA
      </text>
      <text x={width - pad.right} y={height - 8} textAnchor="end" fontSize="11" fill="#64748b">{pts[pts.length - 1].date}</text>
    </svg>
  );
};

function fmtPct(v: number | null): string {
  if (v === null || Number.isNaN(v)) return 'Unavailable';
  return `${v > 0 ? '+' : ''}${v.toFixed(2)}%`;
}

export const MacroFlowsDashboard: React.FC = () => {
  const [data, setData] = useState<TerminalIntelligencePayload>(() => getTerminalIntelligence());
  const [ratios, setRatios] = useState(() => getCrossAssetRatios().ratios);
  const [subTab, setSubTab] = useState<MacroSubTab>('liquidity');
  const [selectedRatioId, setSelectedRatioId] = useState<string>(ratios[0]?.id ?? '');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const liquidityItems = useMemo(
    () => data.indicators.filter((i) => i.section === 'liquidity'),
    [data.indicators],
  );
  const cycleItems = useMemo(
    () => data.indicators.filter((i) => i.section === 'cycle' || i.id === 'CRDQINAPABIS'),
    [data.indicators],
  );
  const selectedRatio = ratios.find((r) => r.id === selectedRatioId) ?? ratios[0];

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setRefreshMsg(null);
    try {
      const res = await fetch('/api/terminal/refresh', { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || `HTTP ${res.status}`);
      }
      const body = (await res.json()) as {
        terminal?: TerminalIntelligencePayload;
        ratios?: { ratios: CrossAssetRatio[] };
      };
      if (body.terminal) setData(body.terminal);
      if (body.ratios?.ratios) setRatios(body.ratios.ratios);
      setRefreshMsg({
        kind: 'ok',
        text: `Refreshed FRED, ECB M2, World Bank, NSE FII/DII & Ratios through ${body.terminal?.asOfDate ?? data.asOfDate}.`,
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
            <h1 className="rrg-title">Macro Liquidity, Institutional Capital Tracker &amp; Cycle</h1>
            <p className="terminal-subtitle">
              Global liquidity → Capital flows → Economic cycle → Cross-asset intelligence. Free public feeds only; gated series explicitly disclosed.
            </p>
          </div>
          <div className="timeframe-group">
            <div className="currency-toggle" role="group" aria-label="Macro & Flows subsections">
              <button type="button" className={`currency-btn ${subTab === 'liquidity' ? 'active' : ''}`} onClick={() => setSubTab('liquidity')}>
                A. Liquidity ({liquidityItems.length})
              </button>
              <button type="button" className={`currency-btn ${subTab === 'flows' ? 'active' : ''}`} onClick={() => setSubTab('flows')}>
                B. Capital Tracker
              </button>
              <button type="button" className={`currency-btn ${subTab === 'cycle' ? 'active' : ''}`} onClick={() => setSubTab('cycle')}>
                C. Economic Cycle
              </button>
              <button type="button" className={`currency-btn ${subTab === 'ratios' ? 'active' : ''}`} onClick={() => setSubTab('ratios')}>
                D. Cross-Asset ({ratios.length})
              </button>
            </div>
            <button type="button" className="refresh-btn" onClick={handleRefresh} disabled={isRefreshing}>
              <RefreshCw size={14} className={isRefreshing ? 'spin' : undefined} />
              <span>{isRefreshing ? 'Refreshing…' : 'Refresh Live Feeds'}</span>
            </button>
          </div>
        </div>

        {refreshMsg && (
          <div className={`refresh-banner ${refreshMsg.kind}`} role="status">
            <span>{refreshMsg.text}</span>
            <button type="button" className="refresh-banner-close" onClick={() => setRefreshMsg(null)}>
              <X size={13} />
            </button>
          </div>
        )}

        {subTab === 'liquidity' && (
          <>
            <div className="note-banner">{data.liquidityNote}</div>
            <div className="macro-grid">
              {liquidityItems.map((m) => (
                <IndicatorCard key={m.id} item={m} />
              ))}
            </div>
          </>
        )}

        {subTab === 'flows' && (
          <div className="flows-stack">
            {/* Cumulative Horizon Bar Comparison */}
            <div className="flows-panel">
              <h3>Indian Institutional Net Flows — Cumulative Horizons (INR Cr)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Aggregated strictly across NSE trading days captured in local history (partial horizons clearly tagged until 5/21/63/126/252 days accumulate).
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

            {/* Daily FII / DII Cash Flows */}
            <div className="flows-panel">
              <h3>Daily NSE Institutional Cash Market Activity (Source: nseindia.com/api/fiidiiTradeReact)</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Category</th>
                    <th className="num-col">Buy (INR Cr)</th>
                    <th className="num-col">Sell (INR Cr)</th>
                    <th className="num-col">Net Flow (INR Cr)</th>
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

            {/* Individual Stock Exchange Disclosures (Starter Watchlist — Zero Scraping of Sharpely/Trendlyne) */}
            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>Starter `.NS` Shareholding &amp; Insider PIT Disclosures</h3>
                <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                  Official NSE exchange disclosures (`top-corp-info` &amp; `corporates-pit`). MF scheme counts, Delivery % (`403`), and Earnings Revisions remain in Trendlyne/Sharpely.
                </p>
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
                        <td className={`num-col ${s.promoterChangeQoq != null && s.promoterChangeQoq > 0 ? 'pos-text' : s.promoterChangeQoq != null && s.promoterChangeQoq < 0 ? 'neg-text' : ''}`}>
                          {s.promoterChangeQoq != null ? `${s.promoterChangeQoq >= 0 ? '+' : ''}${s.promoterChangeQoq.toFixed(2)}%` : '—'}
                        </td>
                        <td className="num-col">{s.publicPct != null ? `${s.publicPct.toFixed(2)}%` : '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {flows.stockDisclosures.insiderPit.length > 0 && (
                  <>
                    <h4 style={{ margin: '12px 0 6px', fontSize: 13 }}>Recent Promoter / Insider PIT Filings</h4>
                    <table className="rrg-table">
                      <thead>
                        <tr>
                          <th>Stock</th>
                          <th>Acquirer / Insider</th>
                          <th>Type</th>
                          <th className="num-col">Shares</th>
                          <th>Date</th>
                        </tr>
                      </thead>
                      <tbody>
                        {flows.stockDisclosures.insiderPit.slice(0, 6).map((p, idx) => (
                          <tr key={idx}>
                            <td><strong>{p.symbol}</strong></td>
                            <td>{p.acqName.slice(0, 26)}</td>
                            <td>{p.mode || 'Disclosure'}</td>
                            <td className="num-col">{p.qty}</td>
                            <td>{p.date}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </>
                )}
              </div>

              <div className="flows-panel">
                <h3>NSE Daily Bulk &amp; Block Deals ({flows.stockDisclosures.asOfDate ?? 'Latest'}) &amp; Rel-Volume</h3>
                <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                  Exchange-reported large deals (`snapshot-capital-market-largedeal`). Relative volume below is strictly trading intensity context — NOT proof of institutional buying.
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
                    {flows.stockDisclosures.bulkDeals.slice(0, 7).map((b, idx) => (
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

                <h4 style={{ margin: '12px 0 6px', fontSize: 13 }}>Starter Watchlist 20D/60D Relative Volume (Context Only ≠ Net Flows)</h4>
                <div className="rvol-chips">
                  {flows.stockDisclosures.relativeVolume.map((rv) => (
                    <span key={rv.symbol} className="basis-pill">
                      {rv.symbol}: <strong>{rv.relVol20v60.toFixed(2)}x</strong> ({rv.asOfDate})
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="unavailable-box">
              <h3>Explicitly Unavailable / Gated Institutional Flow Feeds (Not Inferred From Price or AUM)</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Flow Dataset</th>
                    <th>Status</th>
                    <th>Integrity Reason / Action</th>
                  </tr>
                </thead>
                <tbody>
                  {flows.unavailable.map((u, idx) => (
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
        )}

        {subTab === 'cycle' && (
          <div className="flows-stack">
            <div className="note-banner">
              <strong>Cycle Reading:</strong> Global growth stays moderate (US Industrial Production positive YoY), India macro remains resilient in WDI benchmarks while private non-financial credit expands strongly; watch Brent Crude &amp; USD/INR closely for imported inflation pressure.
            </div>
            <div className="macro-grid">
              {cycleItems.map((m) => (
                <IndicatorCard key={m.id} item={m} />
              ))}
            </div>
            <div className="unavailable-box">
              <h3>Unavailable / Proprietary Economic Cycle Indicators</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Indicator</th>
                    <th>Status</th>
                    <th>Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {data.unavailableEconomicCycle.map((u, idx) => (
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
        )}

        {subTab === 'ratios' && (
          <div>
            {selectedRatio && (
              <div className="ratio-spotlight">
                <div className="ratio-spotlight-head">
                  <div>
                    <div className="ratio-spotlight-title">
                      {selectedRatio.title} <span className="basis-pill">{selectedRatio.currency}</span>
                      <span className={`trend-pill ${selectedRatio.trend === 'Uptrend' ? 'up' : selectedRatio.trend === 'Downtrend' ? 'down' : 'neutral'}`}>
                        {selectedRatio.trend}
                      </span>
                    </div>
                    <p className="ratio-purpose"><strong>Purpose:</strong> {selectedRatio.purpose}</p>
                    <p className="ratio-purpose"><strong>Context:</strong> {selectedRatio.interpretation} (Descriptive context only — not an automatic signal.)</p>
                  </div>
                  <div className="ratio-stats-box">
                    <div><span className="stat-k">Latest</span><strong className="stat-v">{selectedRatio.currentValue >= 100 ? selectedRatio.currentValue.toFixed(2) : selectedRatio.currentValue.toFixed(4)}</strong></div>
                    <div><span className="stat-k">10W / 40W SMA</span><strong className="stat-v">{selectedRatio.sma10.toFixed(2)} / {selectedRatio.sma40.toFixed(2)}</strong></div>
                    <div><span className="stat-k">Historical Percentile</span><strong className="stat-v">{formatOrdinal(selectedRatio.percentile)}</strong></div>
                    <div><span className="stat-k">Source · Date</span><strong className="stat-v">{selectedRatio.source} · {selectedRatio.lastUpdated}</strong></div>
                  </div>
                </div>
                <RatioChart ratio={selectedRatio} />
              </div>
            )}

            <div className="ratio-grid">
              {ratios.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  className={`ratio-card ${selectedRatio?.id === r.id ? 'selected' : ''}`}
                  onClick={() => setSelectedRatioId(r.id)}
                >
                  <div className="ratio-card-top">
                    <span className="ratio-card-title">{r.title}</span>
                    <span className="basis-pill">{r.currency}</span>
                  </div>
                  <div className="ratio-card-val-row">
                    <span className="ratio-card-val">{r.currentValue >= 100 ? r.currentValue.toFixed(2) : r.currentValue.toFixed(4)}</span>
                    <span className={`trend-pill ${r.trend === 'Uptrend' ? 'up' : r.trend === 'Downtrend' ? 'down' : 'neutral'}`}>{r.trend}</span>
                  </div>
                  <div className="ratio-card-returns">
                    <span>1M: <b className={r.change1M != null && r.change1M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change1M)}</b></span>
                    <span>3M: <b className={r.change3M != null && r.change3M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change3M)}</b></span>
                    <span>6M: <b className={r.change6M != null && r.change6M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change6M)}</b></span>
                    <span>12M: <b className={r.change12M != null && r.change12M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change12M)}</b></span>
                  </div>
                  <div className="percentile-bar-wrap">
                    <div className="percentile-bar-label">
                      <span>Percentile Rank</span>
                      <span>{formatOrdinal(r.percentile)}</span>
                    </div>
                    <div className="percentile-track">
                      <div className="percentile-fill" style={{ width: `${Math.min(100, Math.max(2, r.percentile))}%` }} />
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
