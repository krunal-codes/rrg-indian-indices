import React, { useMemo, useState } from 'react';
import { AlertTriangle, Eye, EyeOff, ShieldAlert } from 'lucide-react';
import { getCrisisReplay, getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';

const QUADRANT_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

const STRESS_CLASS: Record<string, string> = {
  Normal: 'stress-normal',
  Monitor: 'stress-monitor',
  'Elevated Stress': 'stress-elevated',
  'Severe Stress': 'stress-severe',
};

export const RegimeStressReplay: React.FC = () => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const { crises } = useMemo(() => getCrisisReplay(), []);
  const [subTab, setSubTab] = useState<'regime' | 'stress' | 'crisis'>('regime');
  const [crisisId, setCrisisId] = useState<string>(crises[2]?.id ?? crises[0]?.id ?? '');
  const [revealOutcomes, setRevealOutcomes] = useState<boolean>(false);

  const selectedCrisis = crises.find((c) => c.id === crisisId) ?? crises[0];

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Market Regime, Financial Stress &amp; Crisis Replay</h1>
            <p className="terminal-subtitle">
              Evidence-based macro regime classification, multi-factor systemic stress monitor, and strict point-in-time crisis replays.
            </p>
          </div>
          <div className="currency-toggle">
            <button
              type="button"
              className={`currency-btn ${subTab === 'regime' ? 'active' : ''}`}
              onClick={() => setSubTab('regime')}
            >
              Market Regime
            </button>
            <button
              type="button"
              className={`currency-btn ${subTab === 'stress' ? 'active' : ''}`}
              onClick={() => setSubTab('stress')}
            >
              Stress Monitor ({intel.stressMonitor.length})
            </button>
            <button
              type="button"
              className={`currency-btn ${subTab === 'crisis' ? 'active' : ''}`}
              onClick={() => {
                setSubTab('crisis');
                setRevealOutcomes(false);
              }}
            >
              Crisis Replay ({crises.length})
            </button>
          </div>
        </div>

        {subTab === 'regime' && (
          <div className="regime-wrap">
            <div className="regime-banner">
              <div>
                <div className="regime-kicker">Rule-Based Macroeconomic Classification · As of {intel.regime.asOfDate}</div>
                <h2 className="regime-headline">{intel.regime.currentRegime}</h2>
                <div className="regime-prev">Prior baseline comparison: {intel.regime.previousRegime}</div>
              </div>
              <div className="regime-india-box">
                <div className="regime-kicker">India Portfolio Implications</div>
                <p>{intel.regime.indiaImplications}</p>
              </div>
            </div>

            <div className="regime-cols">
              <div className="regime-panel">
                <h3>Supporting Evidence (Observed Series)</h3>
                <ul>
                  {intel.regime.supportingEvidence.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="regime-panel">
                <h3>Contradictory / Cross-Currents</h3>
                {intel.regime.contradictoryEvidence.length > 0 ? (
                  <ul>
                    {intel.regime.contradictoryEvidence.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="terminal-subtitle">No major quantitative contradictions triggered across active rules.</p>
                )}
              </div>
              <div className="regime-panel">
                <h3>Explicit Data Limitations</h3>
                <ul>
                  {intel.regime.dataLimitations.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {subTab === 'stress' && (
          <div className="stress-grid">
            {intel.stressMonitor.map((s) => (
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
                <div className="stress-meta">Thresholds: {s.thresholds} · Obs: {s.observationDate}</div>
                <p className="stress-desc">
                  <strong>Mechanism:</strong> {s.why}
                </p>
                <p className="stress-desc">
                  <strong>India Impact:</strong> {s.indiaImpact}
                </p>
              </div>
            ))}
          </div>
        )}

        {subTab === 'crisis' && selectedCrisis && (
          <div className="crisis-wrap">
            <div className="crisis-toolbar">
              <div className="watchlist-chips">
                {crises.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    className={`watchlist-chip ${selectedCrisis.id === c.id ? 'active-chip' : ''}`}
                    onClick={() => {
                      setCrisisId(c.id);
                      setRevealOutcomes(false);
                    }}
                  >
                    {c.date.slice(0, 4)} · {c.title.split('(')[0].trim()}
                  </button>
                ))}
              </div>
              <button
                type="button"
                className={`animate-btn ${revealOutcomes ? 'active-reveal' : ''}`}
                onClick={() => setRevealOutcomes((v) => !v)}
              >
                {revealOutcomes ? <EyeOff size={14} /> : <Eye size={14} />}
                <span>{revealOutcomes ? 'Hide Subsequent Outcomes' : 'Reveal Subsequent 3M/6M/12M Outcomes'}</span>
              </button>
            </div>

            <div className="crisis-header-box">
              <h2>
                {selectedCrisis.title} <span className="basis-pill">PIT Cutoff: {selectedCrisis.date}</span>
              </h2>
              <p className="terminal-subtitle">{selectedCrisis.summary}</p>
            </div>

            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>Point-in-Time RRG State (Strictly &lt;= {selectedCrisis.date})</h3>
                {selectedCrisis.rrgSnapshot.length > 0 ? (
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Asset</th>
                        <th>Quadrant</th>
                        <th className="num-col">RS-Ratio</th>
                        <th className="num-col">RS-Momentum</th>
                        <th>Tail Points</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedCrisis.rrgSnapshot.map((row) => (
                        <tr key={row.id}>
                          <td>
                            <strong>{row.label}</strong>
                            {row.shortWindow && <span className="basis-pill"> &lt;39p</span>}
                          </td>
                          <td>
                            <span className={`quadrant-badge ${QUADRANT_BADGE_CLASS[row.quadrant]}`}>
                              {row.quadrant}
                            </span>
                          </td>
                          <td className="num-col">{row.rsRatio.toFixed(2)}</td>
                          <td className="num-col">{row.rsMomentum.toFixed(2)}</td>
                          <td>{row.tail.length}M</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="empty-state">
                    Point-in-time RRG series unavailable for {selectedCrisis.date} (predates ETF price history).
                  </div>
                )}
              </div>

              <div className="flows-panel">
                <h3>Point-in-Time Macro Readings (&lt;= {selectedCrisis.date})</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Macro Series</th>
                      <th className="num-col">Last Observed Value</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(selectedCrisis.pitMacro).map(([k, v]) => (
                      <tr key={k}>
                        <td>{k}</td>
                        <td className="num-col">{v !== null ? v.toFixed(2) : 'Unavailable'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {revealOutcomes && (
              <div className="flows-panel" style={{ marginTop: 16 }}>
                <h3>Post-Cutoff Realized Forward Returns (Look-Ahead Isolated Reveal)</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Instrument</th>
                      <th className="num-col">+3M Return</th>
                      <th className="num-col">+6M Return</th>
                      <th className="num-col">+12M Return</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(selectedCrisis.subsequentOutcomes).map(([ticker, o]) => (
                      <tr key={ticker}>
                        <td><strong>{ticker}</strong></td>
                        {(['m3', 'm6', 'm12'] as const).map((k) => {
                          const v = o[k];
                          return (
                            <td key={k} className={`num-col ${v != null ? (v >= 0 ? 'pos-text' : 'neg-text') : ''}`}>
                              {v != null ? `${v >= 0 ? '+' : ''}${v.toFixed(2)}%` : 'Unavailable'}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
