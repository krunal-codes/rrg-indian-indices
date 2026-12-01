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

function headingClass(deg: number, speed: number): string {
  if (speed < 1e-4) return 'hd-flat';
  if (deg >= 0 && deg <= 90) return 'hd-ne';
  if (deg >= 150 && deg <= 300) return 'hd-sw';
  return 'hd-flat';
}

function compassArrow(deg: number, speed: number): string {
  if (speed < 1e-4) return '•';
  if (deg < 22.5 || deg >= 337.5) return '↑';
  if (deg < 67.5) return '↗';
  if (deg < 112.5) return '→';
  if (deg < 157.5) return '↘';
  if (deg < 202.5) return '↓';
  if (deg < 247.5) return '↙';
  if (deg < 292.5) return '←';
  return '↖';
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

export const SectorRotationIntel: React.FC<{
  onFocusInstrument: (id: string) => void;
}> = ({ onFocusInstrument }) => {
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

  return (
    <section className="rotation-intel-card" aria-label="Weekly rotation research shortlist">
      <div className="rotation-intel-head">
        <div>
          <h2 className="rrg-title" style={{ fontSize: 18 }}>
            Weekly Rotation Research Shortlist (vs {rot.benchmark})
          </h2>
          <p className="terminal-subtitle" style={{ marginTop: 3 }}>
            {rot.methodology} Completed week ending <strong>{rot.asOfCompletedDate}</strong>.
          </p>
        </div>

        <div className="currency-toggle" role="group" aria-label="Filter rotation shortlist">
          {[
            { id: 'shortlist', label: 'Core Shortlist' },
            { id: 'bullish', label: 'Improving / Leading' },
            { id: 'ne', label: 'NE Heading (0°–90°)' },
            { id: 'caution', label: 'Deteriorating / Failed' },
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

      {/* Macro Risk, Liquidity & External Checks Strip */}
      <div className="rotation-confirm-bar">
        <span className="basis-pill">Regime: {mc.regimeLabel}</span>
        <span className="basis-pill">Nifty 500: {mc.marketPhase}</span>
        {mc.indiaVix !== null && <span className="basis-pill">India VIX: {mc.indiaVix}</span>}
        {mc.usVix !== null && <span className="basis-pill">US VIX: {mc.usVix}</span>}
        {mc.usdInr !== null && <span className="basis-pill">USD/INR: {mc.usdInr}</span>}
        {mc.brentCrude !== null && <span className="basis-pill">Brent: ${mc.brentCrude}</span>}
        {mc.nseFiiNetCr !== null && (
          <span className="basis-pill">
            NSE Cash FII: {fmtInrCr(mc.nseFiiNetCr)} Cr · DII: {fmtInrCr(mc.nseDiiNetCr)} Cr
          </span>
        )}
        <span className="rotation-ext-note">
          External checks (Sharpely / Trendlyne): {rot.externalChecks.join(' · ')}
        </span>
      </div>

      {/* Live Risk-On vs Risk-Off Rotation Character Comparison */}
      {rot.rotationCharacter && (
        <div className="rot-char-grid">
          <div className="rot-char-box">
            <span className="regime-kicker">Cyclical Risk-On Pulse (Mid / Smallcap)</span>
            <p>{rot.rotationCharacter.cyclicalSummary}</p>
          </div>
          <div className="rot-char-box">
            <span className="regime-kicker">Defensive &amp; Safe-Haven Pulse (FMCG / Metals)</span>
            <p>{rot.rotationCharacter.defensiveSummary}</p>
          </div>
          <div className="rot-char-box verdict">
            <span className="regime-kicker">Detected Rotation Character</span>
            <strong>{rot.rotationCharacter.label}</strong>
            <p style={{ marginTop: 3 }}>{rot.rotationCharacter.note}</p>
          </div>
        </div>
      )}

      {filteredRows.length === 0 ? (
        <div className="empty-state" style={{ marginTop: 10 }}>
          No sectors match this rotation filter on {rot.asOfCompletedDate}.
        </div>
      ) : (
        <div className="table-scroll" style={{ marginTop: 10 }}>
          <table className="rrg-table rotation-table">
            <thead>
              <tr>
                <th>Sector / Asset</th>
                <th>Quadrant</th>
                <th>Pattern Detection</th>
                <th className="num-col" title="North = 0°, clockwise">Heading</th>
                <th>Speed &amp; Persistence</th>
                <th style={{ minWidth: 145 }}>Sector Breadth (50D / 200D)</th>
                <th>Eq-Wt 4W vs Cap</th>
                <th>Verified NSDL FPI (Delayed)</th>
              </tr>
            </thead>
            <tbody>
              {filteredRows.map((row: SectorRotationRow) => (
                <tr
                  key={row.id}
                  onClick={() => onFocusInstrument(row.id)}
                  title={`Click to add ${row.name} onto the RRG chart above`}
                  style={{ cursor: 'pointer' }}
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
                  <td className="num-col">
                    <span className={`rot-heading ${headingClass(row.headingDeg, row.speed)}`}>
                      {compassArrow(row.headingDeg, row.speed)} {row.headingDeg.toFixed(0)}°
                    </span>
                    <div className="rot-submeta">{row.compass}</div>
                  </td>
                  <td>
                    <div style={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>
                      Spd {row.speed.toFixed(2)}{' '}
                      <span className={row.speedAccel >= 0 ? 'pos-text' : 'neg-text'} style={{ fontSize: 11 }}>
                        ({row.speedAccel >= 0 ? '+' : ''}{row.speedAccel.toFixed(2)})
                      </span>
                    </div>
                    <div className="rot-submeta">
                      6W Tail {row.tailDistance6w.toFixed(2)} · {row.neStreakWeeks}w NE ({row.neShare6wPct.toFixed(0)}%)
                    </div>
                  </td>
                  <td>
                    {row.pctAbove50Dma !== null ? (
                      <div>
                        <div className="rot-breadth-nums">
                          <strong>{row.pctAbove50Dma.toFixed(0)}%</strong>
                          <span className="rot-submeta">
                            &gt;50D · 200D: {row.pctAbove200Dma !== null ? `${row.pctAbove200Dma.toFixed(0)}%` : '—'}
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
                  <td style={{ fontVariantNumeric: 'tabular-nums' }}>
                    {row.equalWeight4wPct !== null ? (
                      <>
                        <div className={row.equalWeight4wPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 600 }}>
                          Eq {fmtSigned(row.equalWeight4wPct)}
                        </div>
                        <div className="rot-submeta">
                          Cap {fmtSigned(row.capWeight4wPct)} ({fmtSigned(row.equalVsCap4wPct)})
                        </div>
                      </>
                    ) : (
                      <div className={row.capWeight4wPct !== null && row.capWeight4wPct >= 0 ? 'pos-text' : 'neg-text'}>
                        {fmtSigned(row.capWeight4wPct)} 4W
                      </div>
                    )}
                  </td>
                  <td style={{ fontVariantNumeric: 'tabular-nums' }}>
                    {row.nsdlSector ? (
                      <>
                        <div className={row.nsdlLatest1FCr !== null && row.nsdlLatest1FCr >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 600 }}>
                          1F: {fmtInrCr(row.nsdlLatest1FCr)} Cr
                        </div>
                        <div className="rot-submeta">
                          3M: {fmtInrCr(row.nsdlM3Cr)} Cr ({row.nsdlSector})
                        </div>
                      </>
                    ) : (
                      <span className="rot-submeta">Unmapped in NSDL</span>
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
