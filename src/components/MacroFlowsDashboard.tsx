import React, { useMemo, useState } from 'react';
import { RefreshCw, X } from 'lucide-react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { MacroSeriesPoint, TerminalIntelligencePayload } from '../types/terminal';

const Sparkline: React.FC<{ series: MacroSeriesPoint[]; color?: string }> = ({
  series,
  color = '#1677ff',
}) => {
  if (series.length < 2) return null;
  const w = 180;
  const h = 42;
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

export const MacroFlowsDashboard: React.FC = () => {
  const [data, setData] = useState<TerminalIntelligencePayload>(() => getTerminalIntelligence());
  const [subTab, setSubTab] = useState<'macro' | 'flows'>('macro');
  const [groupFilter, setGroupFilter] = useState<string>('All');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const macroGroups = useMemo(() => {
    const set = new Set<string>(data.macro.map((m) => m.group));
    return ['All', ...Array.from(set)];
  }, [data.macro]);

  const filteredMacro = useMemo(
    () => (groupFilter === 'All' ? data.macro : data.macro.filter((m) => m.group === groupFilter)),
    [data.macro, groupFilter],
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
      const next = body.terminal ?? (body as unknown as TerminalIntelligencePayload);
      setData(next);
      setRefreshMsg({ kind: 'ok', text: `Refreshed FRED, Yahoo, Stress & NSE FII/DII feeds through ${next.asOfDate}.` });
    } catch (e) {
      setRefreshMsg({
        kind: 'err',
        text: `Refresh failed (${e instanceof Error ? e.message : 'network error'}). Showing cached snapshot.`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Global Macro & Capital Flows</h1>
            <p className="terminal-subtitle">
              Free public feeds (FRED CSV, Yahoo Finance, NSE India FII/DII). Lagged or restricted feeds are explicitly labeled; nothing is fabricated.
            </p>
          </div>
          <div className="timeframe-group">
            <div className="currency-toggle">
              <button
                type="button"
                className={`currency-btn ${subTab === 'macro' ? 'active' : ''}`}
                onClick={() => setSubTab('macro')}
              >
                Macro Intelligence ({data.macro.length})
              </button>
              <button
                type="button"
                className={`currency-btn ${subTab === 'flows' ? 'active' : ''}`}
                onClick={() => setSubTab('flows')}
              >
                Capital Flows
              </button>
            </div>
            <button
              type="button"
              className="refresh-btn"
              onClick={handleRefresh}
              disabled={isRefreshing}
            >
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

        {subTab === 'macro' ? (
          <>
            <div className="watchlist-chips" style={{ marginBottom: 14 }}>
              {macroGroups.map((g) => (
                <button
                  key={g}
                  type="button"
                  className={`watchlist-chip ${groupFilter === g ? 'active-chip' : ''}`}
                  onClick={() => setGroupFilter(g)}
                >
                  {g}
                </button>
              ))}
            </div>

            <div className="macro-grid">
              {filteredMacro.map((m) => {
                const statusLower = m.status.toLowerCase();
                const delta =
                  m.delta != null
                    ? m.delta
                    : m.latestValue != null && m.priorValue != null
                      ? m.latestValue - m.priorValue
                      : null;
                return (
                  <div key={m.id} className="macro-card">
                    <div className="macro-card-head">
                      <span className="macro-group">{m.group} · {m.freq}</span>
                      <span
                        className={`status-pill ${
                          statusLower.includes('delay') ? 'delayed' : statusLower.includes('deriv') ? 'derived' : 'live'
                        }`}
                      >
                        {m.status}
                      </span>
                    </div>
                    <div className="macro-name">{m.name}</div>
                    <div className="macro-value-row">
                      <div>
                        <span className="macro-val">
                          {m.latestValue != null ? m.latestValue.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : 'Unavailable'}
                        </span>
                        <span className="macro-units"> {m.units}</span>
                      </div>
                      {delta != null && (
                        <span className={`macro-delta ${delta >= 0 ? 'pos-text' : 'neg-text'}`}>
                          {delta >= 0 ? '+' : ''}
                          {delta.toFixed(2)} vs prior
                        </span>
                      )}
                    </div>
                    <Sparkline series={m.series} />
                    <div className="macro-foot">
                      <span>{m.source}</span>
                      <span>Obs: {m.observationDate ?? 'N/A'}</span>
                    </div>
                  </div>
                );
              })}
            </div>

            {data.unavailableMacro.length > 0 && (
              <div className="unavailable-box">
                <h3>Explicitly Unavailable / Gated Macro Feeds</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Indicator</th>
                      <th>Group</th>
                      <th>Status</th>
                      <th>Reason / Alternative</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.unavailableMacro.map((u, idx) => (
                      <tr key={idx}>
                        <td>{u.name}</td>
                        <td>{u.group ?? 'Macro'}</td>
                        <td>
                          <span className="status-pill unavail">{u.status}</span>
                        </td>
                        <td>{u.note}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        ) : (
          <div className="flows-stack">
            <div className="flows-panel">
              <h3>India Institutional Cash Market Flows — NSE Daily FII / FPI &amp; DII Activity</h3>
              {data.capitalFlows.indiaFiiDii.length > 0 ? (
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Category</th>
                      <th className="num-col">Buy Value (INR Cr)</th>
                      <th className="num-col">Sell Value (INR Cr)</th>
                      <th className="num-col">Net Flow (INR Cr)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.capitalFlows.indiaFiiDii.map((row, idx) => (
                      <tr key={idx}>
                        <td>{row.date}</td>
                        <td><strong>{row.category}</strong></td>
                        <td className="num-col">{row.buyValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                        <td className="num-col">{row.sellValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</td>
                        <td className={`num-col ${row.netValueCr >= 0 ? 'pos-text' : 'neg-text'}`}>
                          <strong>
                            {row.netValueCr >= 0 ? '+' : ''}
                            {row.netValueCr.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
                          </strong>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="empty-state">NSE FII/DII live endpoint did not return rows on last refresh.</div>
              )}
            </div>

            <div className="flows-panel">
              <h3>Global &amp; India ETF Dollar / INR Turnover Activity (Not Net Creation Flows)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Derived from 20-day average daily Price × Volume vs 60-day baseline. Measures institutional trading intensity, explicitly distinct from net fund creation/redemption flows.
              </p>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>ETF</th>
                    <th>Market</th>
                    <th className="num-col">20D Avg Turnover</th>
                    <th className="num-col">20D / 60D Activity</th>
                    <th className="num-col">20D Price Return</th>
                    <th>As Of</th>
                  </tr>
                </thead>
                <tbody>
                  {data.capitalFlows.etfTurnover.map((row) => (
                    <tr key={row.symbol}>
                      <td>
                        <strong>{row.label}</strong> <span className="basis-pill">{row.symbol}</span>
                      </td>
                      <td>{row.market}</td>
                      <td className="num-col">
                        {row.currency === 'INR' ? '₹' : '$'}
                        {row.avg20dTurnover >= 1000
                          ? `${(row.avg20dTurnover / 1000).toFixed(2)}B`
                          : `${row.avg20dTurnover.toFixed(1)}M`}
                      </td>
                      <td className="num-col">{row.turnoverRatio20v60.toFixed(2)}x</td>
                      <td className={`num-col ${row.priceReturn20d >= 0 ? 'pos-text' : 'neg-text'}`}>
                        {row.priceReturn20d >= 0 ? '+' : ''}
                        {row.priceReturn20d.toFixed(2)}%
                      </td>
                      <td>{row.asOfDate}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="unavailable-box">
              <h3>Restricted / Paid Capital Flow Datasets (Not Mocked)</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Dataset</th>
                    <th>Status</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {data.capitalFlows.unavailable.map((u, idx) => (
                    <tr key={idx}>
                      <td>{u.name}</td>
                      <td><span className="status-pill unavail">{u.status}</span></td>
                      <td>{u.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
