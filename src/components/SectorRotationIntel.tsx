import React, { useMemo, useState } from 'react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { Quadrant } from '../types/rrg';
import type { SectorRotationRow } from '../types/terminal';

type ShortlistFilter = 'shortlist' | 'all' | 'bullish' | 'caution';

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

function breadthColor(pct: number | null): string {
  if (pct === null) return '#cbd5e1';
  if (pct >= 60) return '#10b981';
  if (pct >= 35) return '#f59e0b';
  return '#ef4444';
}

function stripDirectionTokens(summary: string): string {
  return summary
    .replace(/\d+°\s*[NSEW]{1,2}(?:,\s*)?/g, '')
    .replace(/\(\s*\)/g, '')
    .replace(/\)\s*\(([^)]+)\)/g, ', $1)')
    .replace(/\s{2,}/g, ' ')
    .trim();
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
    if (filter === 'caution') {
      return list.filter(
        (r) =>
          r.quadrant === 'Weakening' ||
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
              Weekly Rotation Shortlist
            </h2>
            <span className="basis-pill">vs {rot.benchmark}</span>
            <span className="basis-pill">Week ending {rot.asOfCompletedDate}</span>
          </div>
          <p className="terminal-subtitle" style={{ marginTop: 4 }}>
            RRG-style weekly sector snapshot (completed candles). Relative strength ≠ verified FPI flow.
          </p>
        </div>

        <div className="currency-toggle" role="group" aria-label="Filter rotation shortlist">
          {[
            { id: 'shortlist', label: 'Core Shortlist' },
            { id: 'bullish', label: 'Improving / Leading' },
            { id: 'caution', label: 'Weakening / Caution' },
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

      {/* Streamlined Context Grid: Monthly Regime (Left) + Essential Macro Strip (Right) */}
      <div className="rot-overview-grid">
        {rc && (
          <div className="rot-verdict-card">
            <div className="rot-verdict-top">
              <span className="regime-kicker">
                Monthly Regime · {rc.asOfCompletedDate ?? ''}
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
                <span className="rot-pulse-lbl">Risk-On (Mid &amp; Small)</span>
                <p>{stripDirectionTokens(rc.cyclicalSummary)}</p>
              </div>
              <div>
                <span className="rot-pulse-lbl">Safe-Haven &amp; Defensive</span>
                <p>{stripDirectionTokens(rc.defensiveSummary)}</p>
              </div>
            </div>
          </div>
        )}

        <div className="rot-macro-mini-grid rot-macro-compact">
          <div className="rot-macro-cell">
            <span>Market Regime</span>
            <strong>{mc.regimeLabel}</strong>
          </div>
          <div className="rot-macro-cell">
            <span>Nifty 500 Phase</span>
            <strong>{mc.marketPhase}</strong>
          </div>
          <div className="rot-macro-cell">
            <span>India VIX · USD/INR</span>
            <strong>
              {mc.indiaVix ?? '—'} · ₹{mc.usdInr ?? '—'}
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
        </div>
      </div>

      {/* High-Signal 5-Column Shortlist */}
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
                <th>Weekly Status</th>
                <th style={{ minWidth: 165 }}>Breadth (&gt;50D / &gt;200D)</th>
                <th>4W Return</th>
                <th>Verified NSDL FPI</th>
              </tr>
            </thead>
            <tbody>
              {filteredRows.map((row: SectorRotationRow) => {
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
      )}
    </section>
  );
};
