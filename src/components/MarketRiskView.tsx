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

export const MarketRiskView: React.FC = () => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const mr = intel.marketRisk;

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Market Risk &amp; Regime Gatekeeper</h1>
            <p className="terminal-subtitle">
              Verifies liquidity, stress, market breadth, and valuations before riding FPI/DII and NSDL sectoral flows.
            </p>
          </div>
        </div>

        <div className="flows-stack">
          {/* 1. Market Regime & Active Caution Flags */}
          <div className="regime-banner">
            <div>
              <div className="regime-kicker">Current Regime · As of {intel.asOfDate}</div>
              <h2 className="regime-headline">{mr.regimeLabel}</h2>
              <p className="terminal-subtitle" style={{ marginTop: 6 }}>
                Use this gatekeeper to size exposure when following Leading/Improving sectors in India RRG.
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
                  No active quantitative stress or breadth contradictions — regime, credit spreads, and breadth align.
                </p>
              )}
            </div>
          </div>

          {/* 2. Five Risk Pillar Assessments */}
          <div className="flows-panel">
            <h3>Risk Pillar Gatekeeper</h3>
            <table className="rrg-table">
              <thead>
                <tr>
                  <th>Risk Pillar</th>
                  <th>Status</th>
                  <th>Observed Evidence</th>
                </tr>
              </thead>
              <tbody>
                {mr.pillarAssessments.map((p) => (
                  <tr key={p.pillar}>
                    <td><strong>{p.pillar}</strong></td>
                    <td><span className="basis-pill">{p.status}</span></td>
                    <td>{p.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* 3. Global & Indian Stress Gauges */}
          <div className="crisis-grid">
            <div className="flows-panel">
              <h3>Global Risk-Off Stress</h3>
              <div className="stress-grid">
                {mr.globalStress.map((s) => (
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

            <div className="flows-panel">
              <h3>Indian Market Stress</h3>
              <div className="stress-grid">
                {mr.indianStress.map((s) => (
                  <div key={s.id} className="stress-card">
                    <div className="stress-head">
                      <span className="stress-name">{s.name}</span>
                      <span className={`stress-badge ${STRESS_CLASS[s.status] ?? 'stress-normal'}`}>
                        {s.status === 'Monitor' ? <AlertTriangle size={12} /> : null}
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
          </div>

          {/* 4. Nifty 500 Participation (Stocks Above 200-DMA) */}
          <MarketBreadthChart breadth={mr.breadth.nifty500Above200Dma} />

          {/* 5. Live Index Breadth & Valuations */}
          <div className="crisis-grid">
            <div className="flows-panel">
              <h3>Live NSE Index Advance / Decline</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Index</th>
                    <th className="num-col">Advances</th>
                    <th className="num-col">Declines</th>
                    <th className="num-col">A/D Ratio</th>
                  </tr>
                </thead>
                <tbody>
                  {mr.breadth.liveIndicesAd.map((a) => (
                    <tr key={a.index}>
                      <td><strong>{a.index}</strong></td>
                      <td className="num-col pos-text">{a.advances}</td>
                      <td className="num-col neg-text">{a.declines}</td>
                      <td className="num-col">{a.adRatio.toFixed(2)}x</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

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
    </div>
  );
};
