import React, { useMemo } from 'react';
import { AlertTriangle, ShieldAlert } from 'lucide-react';
import { getTerminalIntelligence } from '../data/terminalData';
import { MarketBreadthChart } from './MarketBreadthChart';

const STRESS_CLASS: Record<string, string> = {
  Normal: 'stress-normal',
  Monitor: 'stress-monitor',
  'Elevated Stress': 'stress-elevated',
  'Severe Stress': 'stress-severe',
};

export const MarketRiskView: React.FC<{
  onOpenRiskRegime?: () => void;
  onOpenNifty500Phase?: () => void;
}> = ({ onOpenRiskRegime, onOpenNifty500Phase }) => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const mr = intel.marketRisk;
  const stressTriggers = useMemo(
    () => [...mr.globalStress, ...mr.indianStress],
    [mr.globalStress, mr.indianStress],
  );

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Stress Triggers, 10Y Breadth &amp; Valuations</h1>
            <p className="terminal-subtitle">
              Global &amp; Indian volatility checks, 4-index 200-DMA market participation, and NSE index valuation multiples.
            </p>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {onOpenRiskRegime && (
              <button type="button" className="watchlist-chip" onClick={onOpenRiskRegime}>
                Monthly Risk Regime →
              </button>
            )}
            {onOpenNifty500Phase && (
              <button type="button" className="watchlist-chip" onClick={onOpenNifty500Phase}>
                Nifty 500 Phase →
              </button>
            )}
          </div>
        </div>

        <div className="flows-stack">
          {/* 1. Stress Gatekeeper & Active Caution Flags */}
          <div className="regime-banner">
            <div>
              <div className="regime-kicker">Stress Gatekeeper · As of {intel.asOfDate}</div>
              <h2 className="regime-headline">{mr.regimeLabel}</h2>
              <p className="terminal-subtitle" style={{ marginTop: 6 }}>
                Use stress triggers alongside Monthly Risk Regime before sizing cyclical or mid/small-cap exposure in India RRG.
              </p>
            </div>
            <div className="regime-india-box">
              <div className="regime-kicker">Active Caution Flags</div>
              {mr.contradictions.length > 0 ? (
                <ul style={{ margin: '6px 0 0', paddingLeft: 18, fontSize: 12.5, lineHeight: 1.5 }}>
                  {mr.contradictions.map((c, i) => (
                    <li key={`c-${i}`}>{c}</li>
                  ))}
                </ul>
              ) : (
                <p style={{ margin: '6px 0 0', fontSize: 12.5, lineHeight: 1.5 }}>
                  No active stress or breadth contradictions — regime, credit spreads, and breadth align.
                </p>
              )}
            </div>
          </div>

          {/* 2. Unified Global & Indian Risk-Off Stress Triggers */}
          <div className="flows-panel">
            <h3>Risk-Off Stress Triggers (Global &amp; India)</h3>
            <div className="stress-grid">
              {stressTriggers.map((s) => (
                <div key={s.id} className="stress-card">
                  <div className="stress-head">
                    <span className="stress-name">{s.name}</span>
                    <span className={`stress-badge ${STRESS_CLASS[s.status] ?? 'stress-normal'}`}>
                      {s.status === 'Elevated Stress' || s.status === 'Severe Stress' ? (
                        <ShieldAlert size={12} />
                      ) : s.status === 'Monitor' ? (
                        <AlertTriangle size={12} />
                      ) : null}
                      {s.status}
                    </span>
                  </div>
                  <div className="stress-val-row">
                    <span className="stress-val">{s.value}</span>
                    <span className="macro-units"> {s.units}</span>
                  </div>
                  <div className="stress-meta">{s.source} · {s.observationDate}</div>
                  <p className="stress-desc">{s.thresholds}</p>
                </div>
              ))}
            </div>
          </div>

          {/* 3. Multi-Index 10-Year Market Breadth */}
          <MarketBreadthChart
            breadth={mr.breadth.nifty500Above200Dma}
            byIndex={mr.breadth.byIndex}
          />

          {/* 4. NSE Index Valuations */}
          <div className="flows-panel">
            <h3>NSE Index Valuations</h3>
            <table className="rrg-table">
              <thead>
                <tr>
                  <th>Index</th>
                  <th className="num-col">Last</th>
                  <th className="num-col">P/E</th>
                  <th className="num-col">P/B</th>
                  <th className="num-col">vs 52W Hi</th>
                </tr>
              </thead>
              <tbody>
                {mr.valuations.map((v) => (
                  <tr key={v.index}>
                    <td><strong>{v.index}</strong></td>
                    <td className="num-col">{v.last?.toLocaleString('en-IN') ?? '—'}</td>
                    <td className="num-col"><strong>{v.pe?.toFixed(2) ?? '—'}</strong></td>
                    <td className="num-col">{v.pb?.toFixed(2) ?? '—'}</td>
                    <td className={`num-col ${v.pctFrom52WHigh != null && v.pctFrom52WHigh < -5 ? 'neg-text' : ''}`}>
                      {v.pctFrom52WHigh != null ? `${v.pctFrom52WHigh.toFixed(2)}%` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
