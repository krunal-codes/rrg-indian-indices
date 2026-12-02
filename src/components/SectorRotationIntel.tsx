import React, { useMemo, useState } from 'react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';
import type { SectorRotationRow } from '../types/terminal';

const QUADRANT_BADGE: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

const REGIME_DEFINITIONS = [
  {
    label: 'Risk-On',
    tone: 'regime-risk-on',
    desc: 'Broad cyclicals + Midcap 150 & Smallcap 250 lead Nifty 50 while Gold trails. Equities favored.',
  },
  {
    label: 'Mild Risk-On',
    tone: 'regime-mild-risk-on',
    desc: 'Cyclical sectors are constructive, though Smallcaps are not yet broadly leading.',
  },
  {
    label: 'Neutral / Mixed',
    tone: 'regime-neutral',
    desc: 'Mixed tape with no clear cyclical or safe-haven edge. Stick to selective sector leaders.',
  },
  {
    label: 'Risk-Off',
    tone: 'regime-risk-off',
    desc: 'Safe havens (Gold/Silver, FMCG, Pharma) lead while Smallcaps lag Nifty 50. Favor defense.',
  },
] as const;

function regimeBadgeClass(label: string): string {
  if (label === 'Risk-On') return 'regime-risk-on';
  if (label === 'Mild Risk-On') return 'regime-mild-risk-on';
  if (label === 'Risk-Off') return 'regime-risk-off';
  return 'regime-neutral';
}

function fmtSigned(v: number | null, suffix = '%'): string {
  if (v === null) return '—';
  return `${v > 0 ? '+' : ''}${v.toFixed(1)}${suffix}`;
}

function fmtInrCr(v: number | null): string {
  if (v === null) return '—';
  const absStr = Math.abs(Math.round(v)).toLocaleString('en-IN');
  return v > 0 ? `+₹${absStr}` : v < 0 ? `-₹${absStr}` : '₹0';
}

function breadthTrendColor(pct: number, delta: number | null): string {
  if (delta !== null && delta >= 5) return '#10b981';
  if (delta !== null && delta <= -5) return '#ef4444';
  if (pct >= 60) return '#10b981';
  if (pct >= 35) return '#f59e0b';
  return '#ef4444';
}

function conciseAlert(row: SectorRotationRow): { label: string; cls: string } | null {
  if (row.patterns.some((p) => p.includes('Failed'))) {
    return { label: 'Failed Rotation', cls: 'pat-warn' };
  }
  if (row.patterns.some((p) => p.includes('Deteriorat'))) {
    return { label: 'Deteriorating', cls: 'pat-warn' };
  }
  if (row.patterns.some((p) => p.includes('Hook'))) {
    return { label: 'Rebounding ↑', cls: 'pat-bull' };
  }
  return null;
}

const Breadth4WTrend: React.FC<{
  latest: number;
  pts?: { date: string; pct: number }[];
  delta4w?: number | null;
}> = ({ latest, pts, delta4w }) => {
  const series = pts && pts.length > 0 ? pts : [{ date: 'Latest', pct: latest }];
  const d =
    delta4w !== undefined && delta4w !== null
      ? delta4w
      : series.length >= 2
        ? Number((series[series.length - 1].pct - series[0].pct).toFixed(1))
        : null;
  const accent = breadthTrendColor(latest, d);
  const deltaRounded = d !== null ? Math.round(d) : null;
  const deltaLabel =
    deltaRounded === null
      ? null
      : deltaRounded > 0
        ? `▲ +${deltaRounded}%`
        : deltaRounded < 0
          ? `▼ ${deltaRounded}%`
          : '0%';
  const deltaClass =
    deltaRounded === null || deltaRounded === 0
      ? 'flat'
      : deltaRounded > 0
        ? 'up'
        : 'down';

  const tooltip = series.map((s) => `${s.date}: ${s.pct.toFixed(1)}%`).join(' → ');
  const barW = 9;
  const gap = 4;
  const svgW = series.length * barW + (series.length - 1) * gap;
  const svgH = 26;

  return (
    <div className="rot-breadth-4w" title={`Weekly >200D Breadth: ${tooltip}`}>
      <svg
        width={svgW}
        height={svgH}
        viewBox={`0 0 ${svgW} ${svgH}`}
        className="rot-breadth-svg"
        aria-hidden="true"
      >
        {series.map((s, idx) => {
          const x = idx * (barW + gap);
          const h = Math.max(3, Math.round((Math.min(100, Math.max(0, s.pct)) / 100) * (svgH - 2)));
          const y = svgH - h;
          const isLast = idx === series.length - 1;
          return (
            <g key={s.date}>
              <rect x={x} y={2} width={barW} height={svgH - 2} rx={2.5} fill="#e2e8f0" opacity={0.55} />
              <rect
                x={x}
                y={y}
                width={barW}
                height={h}
                rx={2.5}
                fill={accent}
                opacity={isLast ? 1 : 0.42 + idx * 0.14}
              />
            </g>
          );
        })}
      </svg>

      <div className="rot-breadth-meta">
        <div className="rot-breadth-top">
          <span className="rot-breadth-pct">{Math.round(latest)}%</span>
          {deltaLabel && <span className={`rot-delta-pill ${deltaClass}`}>{deltaLabel}</span>}
        </div>
        {series.length >= 2 && (
          <div className="rot-breadth-trail">
            {series.map((s) => Math.round(s.pct)).join(' → ')}%
          </div>
        )}
      </div>
    </div>
  );
};

export const SectorRotationIntel: React.FC<{
  onFocusInstrument: (id: string) => void;
  onPlotMonthlyRegime?: () => void;
}> = ({ onFocusInstrument, onPlotMonthlyRegime }) => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const rot = intel.rotationIntelligence;
  const [showRegimeGuide, setShowRegimeGuide] = useState(false);

  if (!rot || rot.sectors.length === 0) return null;
  const rc = rot.rotationCharacter;

  return (
    <section className="rotation-intel-card" aria-label="Weekly sector rotation">
      {/* Header Row */}
      <div className="rotation-intel-head">
        <div>
          <div className="rot-title-row">
            <h2 className="rrg-title" style={{ fontSize: 18 }}>
              Weekly Sector Rotation
            </h2>
            <span className="basis-pill">vs {rot.benchmark}</span>
            <span className="basis-pill">Week ending {rot.asOfCompletedDate}</span>
            <span className="basis-pill">All ({rot.sectors.length})</span>
          </div>
          <p className="terminal-subtitle" style={{ marginTop: 4 }}>
            RRG-style weekly sector summary (completed candles). Relative strength ≠ verified FPI flow.
          </p>
        </div>

        {rc && (
          <div className="rot-regime-inline">
            <span className="rot-submeta" style={{ marginTop: 0 }}>
              Monthly Regime ({rc.asOfCompletedDate ?? ''}):
            </span>
            <span
              className={`rot-verdict-badge ${regimeBadgeClass(rc.label)}`}
              title={rc.meaning ?? rc.label}
            >
              {rc.label}
            </span>
            <button
              type="button"
              className="rot-help-btn"
              onClick={() => setShowRegimeGuide((v) => !v)}
              aria-expanded={showRegimeGuide}
              title="Explain Risk-On, Mild Risk-On, Neutral / Mixed, and Risk-Off regimes"
            >
              ?
            </button>
            {onPlotMonthlyRegime && (
              <button
                type="button"
                className="watchlist-chip"
                style={{ fontSize: 11, padding: '3px 9px' }}
                onClick={onPlotMonthlyRegime}
                title="Plot Midcap 150, Smallcap 250, Gold BeES, Silver BeES & FMCG on Monthly RRG vs Nifty 50"
              >
                Plot Monthly RRG ↗
              </button>
            )}
          </div>
        )}
      </div>

      {rc && showRegimeGuide && (
        <div className="rot-regime-guide" role="region" aria-label="Monthly Regime Types">
          {REGIME_DEFINITIONS.map((item) => {
            const isActive = item.label === rc.label;
            return (
              <div key={item.label} className={`rot-regime-guide-item ${isActive ? 'active' : ''}`}>
                <div className="rot-regime-guide-top">
                  <span className={`rot-verdict-badge ${item.tone}`}>{item.label}</span>
                  {isActive && <span className="rot-submeta" style={{ marginTop: 0, fontWeight: 700, color: '#0f172a' }}>Current</span>}
                </div>
                <p>{item.desc}</p>
              </div>
            );
          })}
        </div>
      )}

      {/* Single Unified 5-Column Table */}
      <div className="table-scroll" style={{ marginTop: 12 }}>
        <table className="rrg-table rotation-table">
          <thead>
            <tr>
              <th>Sector / Asset</th>
              <th>Weekly Status</th>
              <th style={{ minWidth: 190 }}>Breadth (4W &gt;200D)</th>
              <th>4W Return</th>
              <th>Verified NSDL FPI</th>
            </tr>
          </thead>
          <tbody>
            {rot.sectors.map((row: SectorRotationRow) => {
              const alert = conciseAlert(row);
              return (
                <tr
                  key={row.id}
                  onClick={() => onFocusInstrument(row.id)}
                  title={`Click to add ${row.name} onto the RRG chart above`}
                >
                  <td>
                    <div className="rot-sector-name">{row.name}</div>
                    <div className="rot-submeta">
                      {row.constituentCount ? `${row.constituentCount} stocks` : row.category}
                    </div>
                  </td>

                  <td>
                    <div className="rot-status-top">
                      <span className={`quadrant-badge ${QUADRANT_BADGE[row.quadrant]}`}>
                        {row.quadrant}
                      </span>
                      {alert && (
                        <span className={`rot-pat-pill ${alert.cls}`}>
                          {alert.label}
                        </span>
                      )}
                    </div>
                    <div className="rot-submeta">{row.transition}</div>
                  </td>

                  <td>
                    {row.pctAbove200Dma !== null ? (
                      <Breadth4WTrend
                        latest={row.pctAbove200Dma}
                        pts={row.pctAbove200Dma4w}
                        delta4w={row.pctAbove200DmaDelta4w}
                      />
                    ) : (
                      <span className="rot-submeta">Single-Asset ETF</span>
                    )}
                  </td>

                    <td className="rot-num-cell">
                      {row.equalWeight4wPct !== null ? (
                        <>
                          <div className={row.equalWeight4wPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                            {fmtSigned(row.equalWeight4wPct)} <span className="rot-submeta">Eq-Wt</span>
                          </div>
                          <div className="rot-submeta">Cap {fmtSigned(row.capWeight4wPct)}</div>
                        </>
                      ) : (
                        <div className={row.capWeight4wPct !== null && row.capWeight4wPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                          {fmtSigned(row.capWeight4wPct)}
                        </div>
                      )}
                    </td>

                    <td
                      className="rot-num-cell"
                      title={
                        row.nsdlSector
                          ? `NSDL Sector: ${row.nsdlSector} (${row.nsdlLatestPeriod ?? ''})`
                          : 'NSDL reports verified FPI flows for equity sectors only'
                      }
                    >
                      {row.nsdlSector ? (
                        <>
                          <div className={row.nsdlLatest1FCr !== null && row.nsdlLatest1FCr >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                            {fmtInrCr(row.nsdlLatest1FCr)} Cr
                          </div>
                          <div className="rot-submeta">3M: {fmtInrCr(row.nsdlM3Cr)} Cr</div>
                        </>
                      ) : (
                        <span className="rot-submeta">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
    </section>
  );
};
