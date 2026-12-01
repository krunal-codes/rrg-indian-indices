import React, { useMemo, useState } from 'react';
import { AlertTriangle, Eye, EyeOff, ShieldAlert } from 'lucide-react';
import { getBootstrapData, getWorldBootstrapData } from '../data/rrgData';
import { getCrisisReplay, getTerminalIntelligence } from '../data/terminalData';
import { getQuadrant } from '../types/rrg';
import type { CrisisRrgSnapshot } from '../types/terminal';
import { MarketBreadthChart } from './MarketBreadthChart';

const STRESS_CLASS: Record<string, string> = {
  Normal: 'stress-normal',
  Monitor: 'stress-monitor',
  'Elevated Stress': 'stress-elevated',
  'Severe Stress': 'stress-severe',
};

const CRISIS_COLORS = ['#1677ff', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

const CrisisMiniRrg: React.FC<{ snapshots: CrisisRrgSnapshot[] }> = ({ snapshots }) => {
  if (snapshots.length === 0) return null;
  const w = 520;
  const h = 290;
  const pad = { top: 18, right: 20, bottom: 32, left: 42 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const allPts = snapshots.flatMap((s) => (s.tail.length > 0 ? s.tail : [{ rsRatio: s.rsRatio, rsMomentum: s.rsMomentum }]));
  const halfSpan = Math.max(
    8,
    Math.ceil(Math.max(...allPts.map((p) => Math.abs(p.rsRatio - 100)), ...allPts.map((p) => Math.abs(p.rsMomentum - 100))) + 2),
  );
  const minX = 100 - halfSpan;
  const maxX = 100 + halfSpan;
  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX)) * pw;
  const sy = (v: number) => pad.top + ((maxX - v) / (maxX - minX)) * ph;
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
              <polygon points="6,0 -4,-3.8 -2,0 -4,3.8" transform={`translate(${head.x}, ${head.y}) rotate(${ang})`} fill={col} />
            ) : (
              <circle cx={head.x} cy={head.y} r={4} fill={col} />
            )}
            <text x={head.x} y={head.y - 7} textAnchor="middle" fontSize="9.5" fontWeight="600" fill={col} paintOrder="stroke" stroke="#ffffff" strokeWidth={3}>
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

export const MarketRiskView: React.FC = () => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const { crises } = useMemo(() => getCrisisReplay(), []);
  const indiaBoot = useMemo(() => getBootstrapData(), []);
  const worldBoot = useMemo(() => getWorldBootstrapData(), []);

  const [subTab, setSubTab] = useState<'overview' | 'pillars' | 'crisis'>('overview');
  const [crisisId, setCrisisId] = useState<string>(crises[0]?.id ?? '');
  const [revealOutcomes, setRevealOutcomes] = useState<boolean>(false);

  const selectedCrisis = crises.find((c) => c.id === crisisId) ?? crises[0];
  const mr = intel.marketRisk;

  // Build dynamic plain-English answers for all 10 Ride-the-Whale CIO questions
  const summaryQa = useMemo(() => {
    const liq = intel.indicators.find((i) => i.id === 'US_NET_LIQUIDITY');
    const usM2 = intel.indicators.find((i) => i.id === 'M2SL');
    const fii = intel.institutionalFlows.fiiDiiDaily.find((r) => r.category.includes('FII'));
    const dii = intel.institutionalFlows.fiiDiiDaily.find((r) => r.category.includes('DII'));
    const goldInst = indiaBoot.instruments.find((i) => i.id === 'GOLD_BEES');
    const silverInst = indiaBoot.instruments.find((i) => i.id === 'SILVER_BEES');
    const gW = goldInst?.seriesByBenchmark?.NIFTY_50?.weekly.slice(-1)[0] ?? goldInst?.series.weekly.slice(-1)[0];
    const gM = goldInst?.seriesByBenchmark?.NIFTY_50?.monthly.slice(-1)[0] ?? goldInst?.series.monthly.slice(-1)[0];
    const sW = silverInst?.seriesByBenchmark?.NIFTY_50?.weekly.slice(-1)[0] ?? silverInst?.series.weekly.slice(-1)[0];
    const sM = silverInst?.seriesByBenchmark?.NIFTY_50?.monthly.slice(-1)[0] ?? silverInst?.series.monthly.slice(-1)[0];
    const niftyPe = mr.valuations.find((v) => v.index === 'NIFTY 50')?.pe;
    const midPe = mr.valuations.find((v) => v.index === 'NIFTY MIDCAP 150')?.pe;
    const smallPe = mr.valuations.find((v) => v.index === 'NIFTY SMALLCAP 250')?.pe;

    const improvingSectors = indiaBoot.instruments
      .filter((i) => i.assetType === 'Index' && i.watchlist === 'Sectoral')
      .map((i) => {
        const pt = i.series.weekly[i.series.weekly.length - 1];
        return pt ? { name: i.name, q: getQuadrant(pt.rsRatio, pt.rsMomentum), r: pt.rsRatio } : null;
      })
      .filter((x): x is NonNullable<typeof x> => Boolean(x));

    const leadingSec = improvingSectors.filter((s) => s.q === 'Leading').map((s) => s.name).slice(0, 4);
    const improvingSec = improvingSectors.filter((s) => s.q === 'Improving').map((s) => s.name).slice(0, 4);
    const nseiWorld = worldBoot.instruments.find((i) => i.id === 'NSEI')?.series.monthly.slice(-1)[0];

    return [
      {
        q: '1. Is global liquidity expanding or contracting?',
        a: `US Net Liquidity stands at ${liq?.latestValue ?? 'N/A'} Bn USD (13W Δ: ${liq && liq.delta >= 0 ? '+' : ''}${liq?.delta ?? 0} Bn USD as of ${liq?.observationDate ?? 'N/A'}). US M2 is ${usM2?.latestValue ?? 'N/A'}% YoY (${usM2?.observationDate ?? ''}).`,
      },
      {
        q: '2. Where is global capital rotating (World RRG USD)?',
        a: `India (Nifty 50 USD monthly) is at RS-Ratio ${nseiWorld?.rsRatio ?? 'N/A'} / Momentum ${nseiWorld?.rsMomentum ?? 'N/A'} (${nseiWorld ? getQuadrant(nseiWorld.rsRatio, nseiWorld.rsMomentum) : 'N/A'}). Use World RRG's "Global Macro Proxies" button to contrast Equities vs Gold/Silver/Copper/Crude/USD.`,
      },
      {
        q: '3. Is India attracting or losing foreign capital?',
        a: `${fii ? `Latest NSE FII/FPI cash (${fii.date}): ${fii.netValueCr >= 0 ? '+' : ''}₹${fii.netValueCr.toLocaleString('en-IN')} Cr vs DII ${dii && dii.netValueCr >= 0 ? '+' : ''}₹${dii?.netValueCr.toLocaleString('en-IN') ?? 'N/A'} Cr.` : 'Latest NSE FII cash flow unavailable.'} Automated 1-year NSDL fortnightly sector flows are tracked in Macro & Flows.`,
      },
      {
        q: '4–5. Which Indian sectors show improving/leading relative strength?',
        a: `Weekly Leading sectors vs Nifty 50: ${leadingSec.join(', ') || 'None'}. Improving sectors entering early leadership: ${improvingSec.join(', ') || 'None'}.`,
      },
      {
        q: '6. Is positioning supported by valuations & earnings?',
        a: `NSE P/E snapshot: Nifty 50 at ${niftyPe ?? 'N/A'}x, Midcap 150 at ${midPe ?? 'N/A'}x, Smallcap 250 at ${smallPe ?? 'N/A'}x. Verify consensus EPS revisions inside Trendlyne / Sharpely.`,
      },
      {
        q: '7. Is the market environment risk-on or risk-off?',
        a: `Rule-based regime: ${mr.regimeLabel}. Nifty 500 live A/D stands at ${mr.breadth.liveIndicesAd.find((x) => x.index === 'NIFTY 500')?.advances ?? 'N/A'} adv / ${mr.breadth.liveIndicesAd.find((x) => x.index === 'NIFTY 500')?.declines ?? 'N/A'} dec; ${mr.breadth.nifty500Above200Dma ? `${mr.breadth.nifty500Above200Dma.latestAboveCount}/${mr.breadth.nifty500Above200Dma.latestEvaluatedCount} Nifty 500 stocks` : `${mr.breadth.sectorIndexBreadth.pctAbove50Dma ?? 'N/A'}% of NSE indices`} trade above ${mr.breadth.nifty500Above200Dma ? '200 DMA' : '50DMA'}.`,
      },
      {
        q: '8. Are gold and silver strengthening vs Nifty 50 (India RRG)?',
        a: `Gold BeES vs Nifty 50 sits in ${gW ? `${getQuadrant(gW.rsRatio, gW.rsMomentum)} (${gW.rsRatio}/${gW.rsMomentum})` : 'N/A'} weekly vs ${gM ? `${getQuadrant(gM.rsRatio, gM.rsMomentum)} (${gM.rsRatio}/${gM.rsMomentum})` : 'N/A'} monthly. Silver BeES sits in ${sW ? `${getQuadrant(sW.rsRatio, sW.rsMomentum)} (${sW.rsRatio}/${sW.rsMomentum})` : 'N/A'} weekly vs ${sM ? `${getQuadrant(sM.rsRatio, sM.rsMomentum)} (${sM.rsRatio}/${sM.rsMomentum})` : 'N/A'} monthly.`,
      },
      {
        q: '9. Where are potential crowding or distribution signs?',
        a: mr.contradictions.length > 0 ? mr.contradictions.join(' ') : 'No major quantitative contradictions flagged; verify institutional crowding and distribution directly inside Sharpely & Trendlyne.',
      },
      {
        q: '10. Research & capital allocation framing (India Equities, Gold/Silver, Cash vs Zenith Homes)',
        a: 'Monitor Leading/Improving Indian sectors aligned with sustained NSDL FPI inflows and validate individual stocks inside Sharpely & Trendlyne rather than reacting to single-day moves. Retaining cash preserves optionality, while deploying capital into Zenith Homes carries operating, occupancy, and illiquidity risk (not risk-free).',
      },
    ];
  }, [intel, mr, indiaBoot.instruments, worldBoot.instruments]);

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Market Risk &amp; Regime Gatekeeper</h1>
            <p className="terminal-subtitle">
              Evaluates global stress, Indian stress, breadth, valuations, and earnings context separately before riding institutional flows. No blind buy/sell calls.
            </p>
          </div>
          <div className="currency-toggle" role="group" aria-label="Market Risk sections">
            <button type="button" className={`currency-btn ${subTab === 'overview' ? 'active' : ''}`} onClick={() => setSubTab('overview')}>
              Regime &amp; Assessment
            </button>
            <button type="button" className={`currency-btn ${subTab === 'pillars' ? 'active' : ''}`} onClick={() => setSubTab('pillars')}>
              Stress, Breadth &amp; Valuations
            </button>
            <button
              type="button"
              className={`currency-btn ${subTab === 'crisis' ? 'active' : ''}`}
              onClick={() => {
                setSubTab('crisis');
                setRevealOutcomes(false);
              }}
            >
              Historical Crises (5)
            </button>
          </div>
        </div>

        {subTab === 'overview' && (
          <div className="flows-stack">
            <div className="regime-banner">
              <div>
                <div className="regime-kicker">Transparent Rule-Based Classification · As of {intel.asOfDate}</div>
                <h2 className="regime-headline">{mr.regimeLabel}</h2>
                <p className="terminal-subtitle" style={{ marginTop: 6 }}>
                  {mr.earningsRiskNote}
                </p>
              </div>
              <div className="regime-india-box">
                <div className="regime-kicker">Contradictions &amp; Uncertainties</div>
                <ul style={{ margin: '6px 0 0', paddingLeft: 18, fontSize: 12.5, lineHeight: 1.5 }}>
                  {mr.contradictions.map((c, i) => <li key={`c-${i}`}>{c}</li>)}
                  {mr.uncertainties.map((u, i) => <li key={`u-${i}`}>{u}</li>)}
                </ul>
              </div>
            </div>

            <div className="flows-panel">
              <h3>Separate Risk Pillar Assessments (No Combined Black-Box Score)</h3>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Risk Pillar</th>
                    <th>Assessment</th>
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

            <div className="flows-panel">
              <h3>Plain-English Market Environment Summary (“Ride the Whale” Decision Checklist)</h3>
              <div className="cio-grid">
                {summaryQa.map((item) => (
                  <div key={item.q} className="cio-item">
                    <h4>{item.q}</h4>
                    <p>{item.a}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {subTab === 'pillars' && (
          <div className="flows-stack">
            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>1. Global Financial Stress</h3>
                <div className="stress-grid">
                  {mr.globalStress.map((s) => (
                    <div key={s.id} className="stress-card">
                      <div className="stress-head">
                        <span className="stress-name">{s.name}</span>
                        <span className={`stress-badge ${STRESS_CLASS[s.status] ?? 'stress-normal'}`}>
                          {s.status === 'Elevated Stress' || s.status === 'Severe Stress' ? <ShieldAlert size={12} /> : s.status === 'Monitor' ? <AlertTriangle size={12} /> : null}
                          {s.status}
                        </span>
                      </div>
                      <div className="stress-val-row"><span className="stress-val">{s.value}</span><span className="macro-units"> {s.units}</span></div>
                      <div className="stress-meta">{s.source} · {s.observationDate}</div>
                      <p className="stress-desc">{s.thresholds}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flows-panel">
                <h3>2. Indian Market Stress</h3>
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
                      <div className="stress-val-row"><span className="stress-val">{s.value}</span><span className="macro-units"> {s.units}</span></div>
                      <div className="stress-meta">{s.source} · {s.observationDate}</div>
                      <p className="stress-desc">{s.thresholds}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <MarketBreadthChart breadth={mr.breadth.nifty500Above200Dma} />

            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>3B. Live NSE Indices A/D &amp; Index-Level DMA Proxy</h3>
                <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                  {mr.breadth.sectorIndexBreadth.disclosure}
                </p>
                <div className="rvol-chips" style={{ marginBottom: 10 }}>
                  <span className="basis-pill">Indices &gt; 50DMA: <strong>{mr.breadth.sectorIndexBreadth.pctAbove50Dma ?? '—'}%</strong></span>
                  <span className="basis-pill">Indices &gt; 200DMA: <strong>{mr.breadth.sectorIndexBreadth.pctAbove200Dma ?? '—'}%</strong></span>
                  <span className="basis-pill">Near 52W High: <strong>{mr.breadth.sectorIndexBreadth.near52WHighCount}</strong> / Low: <strong>{mr.breadth.sectorIndexBreadth.near52WLowCount}</strong></span>
                </div>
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
                <h3>4 &amp; 5. Indian Index Valuations &amp; Earnings Risk Disclosure</h3>
                <p className="terminal-subtitle" style={{ marginBottom: 8 }}>
                  High valuations reflect elevated embedded expectations, NOT immediate crash timing. {mr.earningsRiskNote}
                </p>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Index</th>
                      <th className="num-col">Last</th>
                      <th className="num-col">P/E</th>
                      <th className="num-col">P/B</th>
                      <th className="num-col">Div Yield</th>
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
                        <td className="num-col">{v.dy != null ? `${v.dy.toFixed(2)}%` : '—'}</td>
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
        )}

        {subTab === 'crisis' && selectedCrisis && (
          <div className="flows-stack">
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
              <h2>{selectedCrisis.title} <span className="basis-pill">PIT Cutoff &lt;= {selectedCrisis.date}</span></h2>
              <p className="terminal-subtitle">{selectedCrisis.summary}</p>
            </div>

            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>Point-in-Time RRG State (USD-Normalized vs S&amp;P 500)</h3>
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
                        <td><strong>{row.label}</strong>{row.shortWindow && <span className="basis-pill"> &lt;39p</span>}</td>
                        <td><span className="basis-pill">{row.quadrant}</span></td>
                        <td className="num-col">{row.rsRatio.toFixed(2)}</td>
                        <td className="num-col">{row.rsMomentum.toFixed(2)}</td>
                        <td className="num-col">{row.tail.length}M</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="flows-panel">
                <h3>Point-in-Time Macro &amp; Stress (&lt;= {selectedCrisis.date})</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Indicator</th>
                      <th className="num-col">Observed Value</th>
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
              <div className="flows-panel">
                <h3>Post-Cutoff Realized Forward Returns (Isolated Reveal)</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Instrument</th>
                      <th className="num-col">+3M</th>
                      <th className="num-col">+6M</th>
                      <th className="num-col">+12M</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(selectedCrisis.subsequentOutcomes).map(([lbl, o]) => (
                      <tr key={lbl}>
                        <td><strong>{lbl}</strong></td>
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
