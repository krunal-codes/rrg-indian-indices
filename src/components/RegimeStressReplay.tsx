import React, { useMemo, useState } from 'react';
import { AlertTriangle, Eye, EyeOff, ShieldAlert } from 'lucide-react';
import { getCrisisReplay, getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';
import type { CrisisRrgSnapshot } from '../types/terminal';

const CRISIS_COLORS = ['#1677ff', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

const CrisisMiniRrg: React.FC<{ snapshots: CrisisRrgSnapshot[] }> = ({ snapshots }) => {
  if (snapshots.length === 0) return null;
  const w = 520;
  const h = 300;
  const pad = { top: 18, right: 20, bottom: 32, left: 42 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const allPts = snapshots.flatMap((s) => (s.tail.length > 0 ? s.tail : [{ rsRatio: s.rsRatio, rsMomentum: s.rsMomentum }]));
  const xs = allPts.map((p) => p.rsRatio);
  const ys = allPts.map((p) => p.rsMomentum);
  const halfSpan = Math.max(
    8,
    Math.ceil(Math.max(...xs.map((x) => Math.abs(x - 100)), ...ys.map((y) => Math.abs(y - 100))) + 2),
  );
  const minX = 100 - halfSpan;
  const maxX = 100 + halfSpan;
  const minY = 100 - halfSpan;
  const maxY = 100 + halfSpan;

  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX)) * pw;
  const sy = (v: number) => pad.top + ((maxY - v) / (maxY - minY)) * ph;
  const midX = sx(100);
  const midY = sy(100);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="crisis-rrg-svg" role="img" aria-label="Crisis Point-in-Time RRG">
      <rect x={pad.left} y={pad.top} width={midX - pad.left} height={midY - pad.top} fill="#eef2ff" />
      <rect x={midX} y={pad.top} width={pad.left + pw - midX} height={midY - pad.top} fill="#ecfdf5" />
      <rect x={pad.left} y={midY} width={midX - pad.left} height={pad.top + ph - midY} fill="#fef2f2" />
      <rect x={midX} y={midY} width={pad.left + pw - midX} height={pad.top + ph - midY} fill="#fefce8" />
      <line x1={midX} x2={midX} y1={pad.top} y2={pad.top + ph} stroke="#94a3b8" strokeDasharray="3 3" />
      <line x1={pad.left} x2={pad.left + pw} y1={midY} y2={midY} stroke="#94a3b8" strokeDasharray="3 3" />
      <text x={pad.left + 6} y={pad.top + 13} fontSize="10" fill="#4338ca" fontWeight="600">Improving</text>
      <text x={pad.left + pw - 6} y={pad.top + 13} textAnchor="end" fontSize="10" fill="#15803d" fontWeight="600">Leading</text>
      <text x={pad.left + 6} y={pad.top + ph - 6} fontSize="10" fill="#b91c1c" fontWeight="600">Lagging</text>
      <text x={pad.left + pw - 6} y={pad.top + ph - 6} textAnchor="end" fontSize="10" fill="#a16207" fontWeight="600">Weakening</text>

      {snapshots.map((snap, i) => {
        const col = CRISIS_COLORS[i % CRISIS_COLORS.length];
        const pts = snap.tail.length > 0 ? snap.tail : [{ date: '', rsRatio: snap.rsRatio, rsMomentum: snap.rsMomentum }];
        const coords = pts.map((p) => ({ x: sx(p.rsRatio), y: sy(p.rsMomentum) }));
        const head = coords[coords.length - 1];
        const prev = coords.length > 1 ? coords[coords.length - 2] : null;
        const d = coords.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
        const ang = prev ? (Math.atan2(head.y - prev.y, head.x - prev.x) * 180) / Math.PI : 0;
        return (
          <g key={snap.id}>
            <path d={d} fill="none" stroke={col} strokeWidth={1.8} />
            {coords.slice(0, -1).map((p, j) => (
              <circle key={j} cx={p.x} cy={p.y} r={2.2} fill={col} />
            ))}
            {prev ? (
              <polygon
                points="6,0 -4,-3.8 -2,0 -4,3.8"
                transform={`translate(${head.x}, ${head.y}) rotate(${ang})`}
                fill={col}
              />
            ) : (
              <circle cx={head.x} cy={head.y} r={4} fill={col} />
            )}
            <text
              x={head.x}
              y={head.y - 7}
              textAnchor="middle"
              fontSize="9.5"
              fontWeight="600"
              fill={col}
              paintOrder="stroke"
              stroke="#ffffff"
              strokeWidth={3}
            >
              {snap.label.replace(' (USD)', '').replace(' (GLD)', '').replace(' (TLT)', '').replace(' (HYG)', '')}
            </text>
          </g>
        );
      })}
      <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize="10.5" fill="#475569">
        RS-Ratio (10/30 SMA) vs S&amp;P 500 ({minX}..{maxX})
      </text>
    </svg>
  );
};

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
                  <>
                    <CrisisMiniRrg snapshots={selectedCrisis.rrgSnapshot} />
                    <table className="rrg-table" style={{ marginTop: 10 }}>
                      <thead>
                        <tr>
                          <th>Asset</th>
                          <th>Quadrant</th>
                          <th className="num-col">RS-Ratio</th>
                          <th className="num-col">RS-Mom</th>
                          <th className="num-col">Tail</th>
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
                            <td className="num-col">{row.tail.length}M</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </>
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
