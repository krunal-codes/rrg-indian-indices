import React, { useMemo, useState } from 'react';
import { RefreshCw, X } from 'lucide-react';
import { getTerminalIntelligence } from '../data/terminalData';
import type {
  MacroIndicator,
  MacroSeriesPoint,
  NsdlSectorFpiRow,
  TerminalIntelligencePayload,
} from '../types/terminal';

const CORE_FII_DRIVER_IDS = [
  'US_NET_LIQUIDITY',
  'DGS10',
  'DFII10',
  'DX-Y.NYB',
  'INR=X',
  'BZ=F',
];

const SECONDARY_CONTEXT_IDS = new Set([
  'M2SL',
  'IRSTCI01INM156N',
  'CRDQINAPABIS',
  'CPIAUCSL',
  'INDCPIALLMINMEI',
  'WB_INDIA_GDP',
  'WB_INDIA_CPI',
]);

function fmtInrCr(v: number): string {
  const absStr = Math.abs(Math.round(v)).toLocaleString('en-IN');
  return v > 0 ? `+₹${absStr}` : v < 0 ? `-₹${absStr}` : '₹0';
}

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

const SectorFortnightChart: React.FC<{ row: NsdlSectorFpiRow }> = ({ row }) => {
  const pts = row.series;
  if (pts.length === 0) return null;
  const w = 740;
  const h = 210;
  const pad = { top: 18, right: 16, bottom: 44, left: 60 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxAbs = Math.max(100, ...pts.map((p) => Math.abs(p.netCr)));
  const zeroY = pad.top + ph / 2;
  const barSlot = pw / pts.length;
  const barW = Math.max(6, barSlot * 0.66);

  const toY = (v: number) => zeroY - (v / maxAbs) * (ph / 2);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="ratio-svg" role="img" aria-label={`${row.sector} 1Y fortnightly FPI flows`}>
      <line x1={pad.left} x2={w - pad.right} y1={pad.top} y2={pad.top} stroke="#f1f5f9" />
      <line x1={pad.left} x2={w - pad.right} y1={zeroY} y2={zeroY} stroke="#64748b" strokeWidth={1.2} />
      <line x1={pad.left} x2={w - pad.right} y1={pad.top + ph} y2={pad.top + ph} stroke="#f1f5f9" />
      <text x={pad.left - 8} y={pad.top + 4} textAnchor="end" fontSize="10.5" fill="#059669">
        +{maxAbs.toLocaleString('en-IN')} Cr
      </text>
      <text x={pad.left - 8} y={zeroY + 4} textAnchor="end" fontSize="10.5" fill="#64748b">
        0
      </text>
      <text x={pad.left - 8} y={pad.top + ph + 4} textAnchor="end" fontSize="10.5" fill="#dc2626">
        -{maxAbs.toLocaleString('en-IN')} Cr
      </text>
      {pts.map((p, idx) => {
        const cx = pad.left + idx * barSlot + barSlot / 2;
        const yVal = toY(p.netCr);
        const y = Math.min(zeroY, yVal);
        const bh = Math.max(1.5, Math.abs(yVal - zeroY));
        return (
          <g key={p.date}>
            <rect
              x={cx - barW / 2}
              y={y}
              width={barW}
              height={bh}
              rx={2}
              fill={p.netCr >= 0 ? '#10b981' : '#ef4444'}
            >
              <title>{`${p.label}: ${fmtInrCr(p.netCr)} Cr`}</title>
            </rect>
            {idx % 3 === 0 && (
              <text
                x={cx}
                y={h - 10}
                textAnchor="middle"
                fontSize="9.5"
                fill="#64748b"
              >
                {p.date.slice(2, 7)}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
};

export const MacroFlowsDashboard: React.FC = () => {
  const [data, setData] = useState<TerminalIntelligencePayload>(() => getTerminalIntelligence());
  const [sortCol, setSortCol] = useState<'latestFortnightCr' | 'm1Cr' | 'm3Cr' | 'm6Cr' | 'y1Cr'>('latestFortnightCr');
  const [selectedSector, setSelectedSector] = useState<string>(
    () => data.institutionalFlows.nsdlSectorFpi.sectors[0]?.sector ?? '',
  );
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const coreDrivers = useMemo(
    () =>
      CORE_FII_DRIVER_IDS.map((id) => data.indicators.find((i) => i.id === id)).filter(
        (x): x is MacroIndicator => Boolean(x),
      ),
    [data.indicators],
  );

  const secondaryContext = useMemo(
    () => data.indicators.filter((i) => SECONDARY_CONTEXT_IDS.has(i.id)),
    [data.indicators],
  );

  const flows = data.institutionalFlows;
  const nsdlSectors = useMemo(
    () => [...flows.nsdlSectorFpi.sectors].sort((a, b) => b[sortCol] - a[sortCol]),
    [flows.nsdlSectorFpi.sectors, sortCol],
  );

  const activeSectorRow =
    nsdlSectors.find((s) => s.sector === selectedSector) ?? nsdlSectors[0];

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
        text: `Refreshed FII Drivers, NSE FII/DII & Automated NSDL 1-Year Sector FPI data through ${body.terminal?.asOfDate ?? data.asOfDate}.`,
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

  const maxAbsMonthly = Math.max(
    1,
    ...flows.nsdlMonthly2026.map((m) => Math.abs(m.netEquityCr)),
  );

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">FII Macro Drivers &amp; 1-Year Sector FPI Flows</h1>
            <p className="terminal-subtitle">
              Automatically fetched from FRED, Yahoo Finance, NSE (`fiidiiTradeReact`), and NSDL (`fpi.nsdl.co.in` 24-fortnight sector &amp; 2026 daily/monthly custodian reports).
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

        {/* Top Strip: 6 Core FII Macro Drivers */}
        <div className="macro-grid">
          {coreDrivers.map((m) => (
            <DriverCard key={m.id} item={m} />
          ))}
        </div>

        <div className="flows-stack">
          {/* Automated 1-Year Fortnightly Sector-Wise FPI Flow Leaderboard + Chart */}
          <div className="flows-panel">
            <div className="portfolio-bar">
              <div>
                <h3>
                  NSDL Sector-Wise Fortnightly FPI Equity Flows (Past 1 Year · {flows.nsdlSectorFpi.fortnightsCount} Fortnights)
                </h3>
                <p className="terminal-subtitle">
                  Latest NSDL report: <strong>{flows.nsdlSectorFpi.latestPeriod || 'Unavailable'}</strong>. Click any sector below to view its 1-year (24-fortnight) flow history.
                </p>
              </div>
              <div className="currency-toggle" role="group" aria-label="Sort NSDL sectors by horizon">
                {[
                  { id: 'latestFortnightCr', lbl: 'Latest 1F' },
                  { id: 'm1Cr', lbl: '1M (2F)' },
                  { id: 'm3Cr', lbl: '3M (6F)' },
                  { id: 'm6Cr', lbl: '6M (12F)' },
                  { id: 'y1Cr', lbl: '1Y (24F)' },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    className={`currency-btn ${sortCol === opt.id ? 'active' : ''}`}
                    onClick={() => setSortCol(opt.id as typeof sortCol)}
                  >
                    {opt.lbl}
                  </button>
                ))}
              </div>
            </div>

            {activeSectorRow && (
              <div className="ratio-spotlight" style={{ marginBottom: 14 }}>
                <div className="ratio-spotlight-head" style={{ marginBottom: 8 }}>
                  <div>
                    <div className="ratio-spotlight-title">
                      {activeSectorRow.sector}
                      <span className="basis-pill">AUC: ₹{activeSectorRow.latestAucCr.toLocaleString('en-IN')} Cr</span>
                      {activeSectorRow.matchedRrgIds.length > 0 && (
                        <span className="basis-pill">{activeSectorRow.matchedRrgIds.length} India RRG Indices</span>
                      )}
                    </div>
                    <p className="ratio-purpose">
                      Latest Fortnight ({activeSectorRow.latestPeriod}): <strong className={activeSectorRow.latestFortnightCr >= 0 ? 'pos-text' : 'neg-text'}>{fmtInrCr(activeSectorRow.latestFortnightCr)} Cr</strong>
                      {' · '}3M Cumulative: <strong className={activeSectorRow.m3Cr >= 0 ? 'pos-text' : 'neg-text'}>{fmtInrCr(activeSectorRow.m3Cr)} Cr</strong>
                      {' '}({activeSectorRow.flowPctAuc3M != null ? `${activeSectorRow.flowPctAuc3M > 0 ? '+' : ''}${activeSectorRow.flowPctAuc3M}% of AUC` : '—'})
                      {' · '}1Y Cumulative: <strong className={activeSectorRow.y1Cr >= 0 ? 'pos-text' : 'neg-text'}>{fmtInrCr(activeSectorRow.y1Cr)} Cr</strong>
                    </p>
                  </div>
                </div>
                <SectorFortnightChart row={activeSectorRow} />
              </div>
            )}

            <table className="rrg-table">
              <thead>
                <tr>
                  <th>NSDL Sector</th>
                  <th className="num-col">Latest 1F (Cr)</th>
                  <th className="num-col">Prev 1F (Cr)</th>
                  <th className="num-col">1M / 2F (Cr)</th>
                  <th className="num-col">3M / 6F (Cr)</th>
                  <th className="num-col">6M / 12F (Cr)</th>
                  <th className="num-col">1Y / 24F (Cr)</th>
                  <th className="num-col">3M % AUC</th>
                </tr>
              </thead>
              <tbody>
                {nsdlSectors.map((row) => (
                  <tr
                    key={row.sector}
                    onClick={() => setSelectedSector(row.sector)}
                    style={{
                      cursor: 'pointer',
                      backgroundColor: activeSectorRow?.sector === row.sector ? '#f0f7ff' : undefined,
                    }}
                  >
                    <td>
                      <strong>{row.sector}</strong>
                      {row.matchedRrgIds.length > 0 && <span className="basis-pill">RRG</span>}
                    </td>
                    <td className={`num-col ${row.latestFortnightCr >= 0 ? 'pos-text' : 'neg-text'}`}><strong>{fmtInrCr(row.latestFortnightCr)}</strong></td>
                    <td className={`num-col ${row.prevFortnightCr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.prevFortnightCr)}</td>
                    <td className={`num-col ${row.m1Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m1Cr)}</td>
                    <td className={`num-col ${row.m3Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m3Cr)}</td>
                    <td className={`num-col ${row.m6Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m6Cr)}</td>
                    <td className={`num-col ${row.y1Cr >= 0 ? 'pos-text' : 'neg-text'}`}><strong>{fmtInrCr(row.y1Cr)}</strong></td>
                    <td className="num-col">{row.flowPctAuc3M != null ? `${row.flowPctAuc3M > 0 ? '+' : ''}${row.flowPctAuc3M.toFixed(2)}%` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Market-wide Monthly 2026 NSDL FPI + Daily NSE FII/DII */}
          <div className="crisis-grid">
            <div className="flows-panel">
              <h3>Official NSDL Monthly FPI Equity Net Flows (2026 YTD)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Custodian-confirmed monthly FPI net equity investment (`Yearwise.aspx`, INR Cr).
              </p>
              <div className="horizon-bars">
                {flows.nsdlMonthly2026.map((m) => (
                  <div key={m.month} className="bar-line" style={{ gridTemplateColumns: '115px 1fr 110px' }}>
                    <span className="bar-tag">{m.month}</span>
                    <div className="bar-track">
                      <div
                        className={`bar-fill ${m.netEquityCr >= 0 ? 'pos-bar' : 'neg-bar'}`}
                        style={{ width: `${Math.max(3, (Math.abs(m.netEquityCr) / maxAbsMonthly) * 100)}%` }}
                      />
                    </div>
                    <strong className={m.netEquityCr >= 0 ? 'pos-text' : 'neg-text'} style={{ textAlign: 'right' }}>
                      {fmtInrCr(m.netEquityCr)} Cr
                    </strong>
                  </div>
                ))}
              </div>
            </div>

            <div className="flows-panel">
              <h3>Daily NSDL Confirmed FPI Equity (MTD) &amp; NSE FII/DII</h3>
              <table className="rrg-table" style={{ marginBottom: 14 }}>
                <thead>
                  <tr>
                    <th>NSE Date</th>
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
                        <strong>{fmtInrCr(row.netValueCr)}</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <h4 style={{ margin: '0 0 8px', fontSize: 13 }}>NSDL Confirmed Custodian Daily Equity Flows (Recent Trading Days)</h4>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th className="num-col">Buy (Cr)</th>
                    <th className="num-col">Sell (Cr)</th>
                    <th className="num-col">Net FPI (Cr)</th>
                  </tr>
                </thead>
                <tbody>
                  {[...flows.nsdlDailyMtd].reverse().slice(0, 10).map((d) => (
                    <tr key={d.date}>
                      <td>{d.date}</td>
                      <td className="num-col">{d.buyCr.toLocaleString('en-IN')}</td>
                      <td className="num-col">{d.sellCr.toLocaleString('en-IN')}</td>
                      <td className={`num-col ${d.netEquityCr >= 0 ? 'pos-text' : 'neg-text'}`}>
                        <strong>{fmtInrCr(d.netEquityCr)}</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Secondary Macro Context & Unavailable Feeds Collapsed */}
          <details className="flows-panel">
            <summary style={{ cursor: 'pointer', fontWeight: 700, fontSize: 14 }}>
              Secondary Context: India Economic Cycle &amp; Unavailable Feeds (Expand)
            </summary>
            <div style={{ marginTop: 14 }}>
              <div className="macro-grid">
                {secondaryContext.map((m) => (
                  <DriverCard key={m.id} item={m} />
                ))}
              </div>
              <div className="unavailable-box">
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
          </details>
        </div>
      </div>
    </div>
  );
};
