import React, { useMemo } from 'react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';
import type { SectorRotationRow } from '../types/terminal';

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

function breadthColor(pct: number | null): string {
  if (pct === null) return '#cbd5e1';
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

export const SectorRotationIntel: React.FC<{
  onFocusInstrument: (id: string) => void;
  onPlotMonthlyRegime?: () => void;
}> = ({ onFocusInstrument, onPlotMonthlyRegime }) => {
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const rot = intel.rotationIntelligence;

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
            <span className="rot-verdict-badge">{rc.label}</span>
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

      {/* Single Unified 5-Column Table */}
      <div className="table-scroll" style={{ marginTop: 12 }}>
        <table className="rrg-table rotation-table">
          <thead>
            <tr>
              <th>Sector / Asset</th>
              <th>Weekly Status</th>
              <th style={{ minWidth: 155 }}>Breadth (&gt;200D)</th>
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
                      <div>
                        <div className="rot-breadth-nums">
                          <span className="rot-breadth-pct">{row.pctAbove200Dma.toFixed(0)}%</span>
                        </div>
                        <div className="rot-breadth-track" aria-hidden="true">
                          <div
                            className="rot-breadth-fill"
                            style={{
                              width: `${Math.max(4, Math.min(100, row.pctAbove200Dma))}%`,
                              backgroundColor: breadthColor(row.pctAbove200Dma),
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
