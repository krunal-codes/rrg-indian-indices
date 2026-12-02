import React, { useMemo, useState } from 'react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';
import type { SectorRotationRow } from '../types/terminal';

type ShortlistFilter = 'shortlist' | 'all' | 'bullish' | 'ne' | 'caution';

const CORE_SHORTLIST_IDS = new Set([
  'NIFTY_FMCG',
  'NIFTY_BANK',
  'NIFTY_FINANCIAL_SERVICES',
  'NIFTY_PHARMA',
  'NIFTY_IT',
  'NIFTY_INDIA_MANUFACTURING',
  'NIFTY_AUTO',
  'NIFTY_METAL',
  'NIFTY_REALTY',
  'NIFTY_MIDCAP_150',
  'NIFTY_SMALLCAP_250',
  'GOLD_BEES',
  'SILVER_BEES',
]);

const QUADRANT_BADGE: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

function fmtSigned(v: number | null, suffix = '%'): string {
  if (v === null) return '—';
  return `${v > 0 ? '+' : ''}${v.toFixed(1)}${suffix}`;
}

function fmtInrCr(v: number | null): string {
  if (v === null) return '—';
  const absStr = Math.abs(Math.round(v)).toLocaleString('en-IN');
  return v > 0 ? `+₹${absStr}` : v < 0 ? `-₹${absStr}` : '₹0';
}

function headingColor(deg: number, speed: number): string {
  if (speed < 1e-4) return '#64748b';
  if (deg >= 0 && deg <= 90) return '#059669';
  if (deg >= 150 && deg <= 300) return '#dc2626';
  return '#475569';
}

function breadthColor(pct: number | null): string {
  if (pct === null) return '#cbd5e1';
  if (pct >= 60) return '#10b981';
  if (pct >= 35) return '#f59e0b';
  return '#ef4444';
}

function patternClass(p: string): string {
  if (p.includes('Deteriorat') || p.includes('Failed')) return 'pat-warn';
  return 'pat-bull';
}

/** Crisp 22x22 SVG compass gauge rotated clockwise from North = 0° */
const MiniCompass: React.FC<{ deg: number; speed: number }> = ({ deg, speed }) => {
  const color = headingColor(deg, speed);
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" className="rot-compass-svg" aria-hidden="true">
      <circle cx="12" cy="12" r="10" fill="#f8fafc" stroke="#cbd5e1" strokeWidth="1.2" />
      <line x1="12" y1="2.5" x2="12" y2="21.5" stroke="#e2e8f0" strokeWidth="0.8" />
      <line x1="2.5" y1="12" x2="21.5" y2="12" stroke="#e2e8f0" strokeWidth="0.8" />
      <g transform={`rotate(${deg} 12 12)`}>
        <line x1="12" y1="13" x2="12" y2="4.2" stroke={color} strokeWidth="2.1" strokeLinecap="round" />
        <polygon points="12,2.6 9.5,6.8 14.5,6.8" fill={color} />
      </g>
    </svg>
  );
};

export const SectorRotationIntel: React.FC<{
  onFocusInstrument: (id: string) => void;
  onPlotMonthlyRegime?: () => void;
}> = ({ onFocusInstrument, onPlotMonthlyRegime }) => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const rot = intel.rotationIntelligence;
  const [filter, setFilter] = useState<ShortlistFilter>('shortlist');

  const filteredRows = useMemo(() => {
    if (!rot) return [];
    const list = rot.sectors;
    if (filter === 'all') return list;
    if (filter === 'bullish') {
      return list.filter(
        (r) =>
          r.quadrant === 'Improving' ||
          r.quadrant === 'Leading' ||
          r.patterns.some((p) => p.includes('Leading') || p.includes('Turn')),
      );
    }
    if (filter === 'ne') {
      return list.filter((r) => r.headingDeg >= 0 && r.headingDeg <= 90 && r.speed > 1e-4);
    }
    if (filter === 'caution') {
      return list.filter((r) =>
        r.patterns.some((p) => p.includes('Deteriorat') || p.includes('Failed')),
      );
    }
    return list.filter(
      (r) =>
        CORE_SHORTLIST_IDS.has(r.id) ||
        r.patterns.some((p) => p.includes('Transition') || p.includes('Hook') || p.includes('Turn')),
    );
  }, [rot, filter]);

  if (!rot || rot.sectors.length === 0) return null;
  const mc = rot.macroConfirmation;
  const rc = rot.rotationCharacter;

  return (
    <section className="rotation-intel-card" aria-label="Weekly rotation research shortlist">
      {/* Header Row */}
      <div className="rotation-intel-head">
        <div>
          <div className="rot-title-row">
            <h2 className="rrg-title" style={{ fontSize: 18 }}>
              Weekly Rotation Research Shortlist
            </h2>
            <span className="basis-pill">vs {rot.benchmark}</span>
            <span className="basis-pill">Week ending {rot.asOfCompletedDate}</span>
          </div>
          <p className="terminal-subtitle" style={{ marginTop: 4 }}>
            Independent RRG-style approximation (North = 0° clockwise · completed weekly bars only). Relative strength ≠ verified FPI flow.
          </p>
        </div>

        <div className="currency-toggle" role="group" aria-label="Filter rotation shortlist">
          {[
            { id: 'shortlist', label: 'Core Shortlist' },
            { id: 'bullish', label: 'Improving / Leading' },
            { id: 'ne', label: 'NE (0°–90°)' },
            { id: 'caution', label: 'Deteriorating' },
            { id: 'all', label: `All (${rot.sectors.length})` },
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              className={`currency-btn ${filter === opt.id ? 'active' : ''}`}
              onClick={() => setFilter(opt.id as ShortlistFilter)}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Unified Visual Context Grid: Rotation Character (Left) + Macro Tape (Right) */}
      <div className="rot-overview-grid">
        {rc && (
          <div className="rot-verdict-card">
            <div className="rot-verdict-top">
              <span className="regime-kicker">
                Rotation Character ({rc.timeframe ?? 'Monthly RRG'} · {rc.asOfCompletedDate ?? ''})
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="rot-verdict-badge">{rc.label}</span>
                {onPlotMonthlyRegime && (
                  <button
                    type="button"
                    className="watchlist-chip"
                    style={{ fontSize: 11, padding: '2px 8px' }}
                    onClick={onPlotMonthlyRegime}
                    title="Plot Midcap 150, Smallcap 250, Gold BeES, Silver BeES & FMCG on Monthly RRG vs Nifty 50"
                  >
                    Plot Monthly RRG ↗
                  </button>
                )}
              </div>
            </div>
            <div className="rot-pulse-split">
              <div>
                <span className="rot-pulse-lbl">Cyclical / Smallcap</span>
                <p>{rc.cyclicalSummary}</p>
              </div>
              <div>
                <span className="rot-pulse-lbl">Defensive / Safe-Haven</span>
                <p>{rc.defensiveSummary}</p>
              </div>
            </div>
          </div>
        )}

        <div className="rot-macro-mini-grid">
          <div className="rot-macro-cell">
            <span>Market Regime</span>
            <strong>{mc.regimeLabel}</strong>
          </div>
          <div className="rot-macro-cell">
            <span>Nifty 500 Phase</span>
            <strong>{mc.marketPhase}</strong>
          </div>
          <div className="rot-macro-cell">
            <span>India / US VIX</span>
            <strong>
              {mc.indiaVix ?? '—'} / {mc.usVix ?? '—'}
            </strong>
          </div>
          <div className="rot-macro-cell">
            <span>USD/INR · Brent</span>
            <strong>
              {mc.usdInr ?? '—'} · ${mc.brentCrude ?? '—'}
            </strong>
          </div>
          <div className="rot-macro-cell">
            <span>NSE Cash (FII / DII)</span>
            <strong>
              <span className={mc.nseFiiNetCr !== null && mc.nseFiiNetCr >= 0 ? 'pos-text' : 'neg-text'}>
                {fmtInrCr(mc.nseFiiNetCr)}
              </span>
              {' / '}
              <span className={mc.nseDiiNetCr !== null && mc.nseDiiNetCr >= 0 ? 'pos-text' : 'neg-text'}>
                {fmtInrCr(mc.nseDiiNetCr)} Cr
              </span>
            </strong>
          </div>
          <div className="rot-macro-cell" title={rot.externalChecks.join(' · ')}>
            <span>External Checks</span>
            <strong style={{ fontSize: 11.5, color: '#475569' }}>Sharpely · Trendlyne</strong>
          </div>
        </div>
      </div>

      {/* Main Scannable Research Shortlist */}
      {filteredRows.length === 0 ? (
        <div className="empty-state" style={{ marginTop: 12 }}>
          No sectors match this rotation filter on {rot.asOfCompletedDate}.
        </div>
      ) : (
        <div className="table-scroll" style={{ marginTop: 12 }}>
          <table className="rrg-table rotation-table">
            <thead>
              <tr>
                <th>Sector / Asset</th>
                <th>Quadrant</th>
                <th>Pattern</th>
                <th title="North = 0°, increasing clockwise">Heading</th>
                <th>Speed &amp; Persistence</th>
                <th style={{ minWidth: 165 }}>Breadth (&gt;50D / &gt;200D)</th>
                <th>Eq-Wt 4W</th>
                <th>Verified NSDL FPI</th>
              </tr>
            </thead>
            <tbody>
              {filteredRows.map((row: SectorRotationRow) => (
                <tr
                  key={row.id}
                  onClick={() => onFocusInstrument(row.id)}
                  title={`Click to add ${row.name} onto the RRG chart above`}
                >
                  <td>
                    <div className="rot-sector-name">{row.name}</div>
                    <div className="rot-submeta">
                      {row.category}
                      {row.constituentCount ? ` · ${row.constituentCount} stocks` : ''}
                    </div>
                  </td>

                  <td>
                    <span className={`quadrant-badge ${QUADRANT_BADGE[row.quadrant]}`}>
                      {row.quadrant}
                    </span>
                    <div className="rot-submeta">{row.transition}</div>
                  </td>

                  <td>
                    {row.patterns.length > 0 ? (
                      <div className="rot-pat-list">
                        {row.patterns.map((p) => (
                          <span key={p} className={`rot-pat-pill ${patternClass(p)}`}>
                            {p}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <span className="rot-submeta">—</span>
                    )}
                  </td>

                  <td>
                    <div className="rot-heading-cell">
                      <MiniCompass deg={row.headingDeg} speed={row.speed} />
                      <div>
                        <span
                          className="rot-heading-deg"
                          style={{ color: headingColor(row.headingDeg, row.speed) }}
                        >
                          {row.headingDeg.toFixed(0)}°
                        </span>
                        <span className="rot-submeta" style={{ marginLeft: 4 }}>
                          {row.compass}
                        </span>
                      </div>
                    </div>
                  </td>

                  <td>
                    <div className="rot-speed-main">
                      <span>{row.speed.toFixed(2)}</span>
                      <span className={row.speedAccel >= 0 ? 'pos-text' : 'neg-text'}>
                        {row.speedAccel >= 0 ? '▲' : '▼'} {Math.abs(row.speedAccel).toFixed(2)}
                      </span>
                    </div>
                    <div className="rot-submeta">
                      Tail {row.tailDistance6w.toFixed(2)} · {row.neStreakWeeks}w NE
                    </div>
                  </td>

                  <td>
                    {row.pctAbove50Dma !== null ? (
                      <div>
                        <div className="rot-breadth-nums">
                          <span className="rot-breadth-pct">{row.pctAbove50Dma.toFixed(0)}%</span>
                          <span className="rot-submeta">
                            200D: <strong>{row.pctAbove200Dma !== null ? `${row.pctAbove200Dma.toFixed(0)}%` : '—'}</strong>
                          </span>
                        </div>
                        <div className="rot-breadth-track" aria-hidden="true">
                          <div
                            className="rot-breadth-fill"
                            style={{
                              width: `${Math.max(4, Math.min(100, row.pctAbove50Dma))}%`,
                              backgroundColor: breadthColor(row.pctAbove50Dma),
                            }}
                          />
                        </div>
                      </div>
                    ) : (
                      <span className="rot-submeta">Single-Asset ETF</span>
                    )}
                  </td>

                  <td className="rot-num-cell">
                    {row.equalWeight4wPct !== null ? (
                      <>
                        <div className={row.equalWeight4wPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                          {fmtSigned(row.equalWeight4wPct)}
                        </div>
                        <div className="rot-submeta">Cap {fmtSigned(row.capWeight4wPct)}</div>
                      </>
                    ) : (
                      <div className={row.capWeight4wPct !== null && row.capWeight4wPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                        {fmtSigned(row.capWeight4wPct)}
                      </div>
                    )}
                  </td>

                  <td className="rot-num-cell" title={row.nsdlSector ? `NSDL Sector: ${row.nsdlSector} (${row.nsdlLatestPeriod ?? ''})` : undefined}>
                    {row.nsdlSector ? (
                      <>
                        <div className={row.nsdlLatest1FCr !== null && row.nsdlLatest1FCr >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                          {fmtInrCr(row.nsdlLatest1FCr)} Cr
                        </div>
                        <div className="rot-submeta">3M: {fmtInrCr(row.nsdlM3Cr)} Cr</div>
                      </>
                    ) : (
                      <span className="rot-submeta">Unmapped</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
};
