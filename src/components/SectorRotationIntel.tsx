import React, { useMemo, useState } from 'react';
import { getTerminalIntelligence } from '../data/terminalData';
import riskRegimeRaw from '../data/riskRegimeData.json';
import { getQuadrant, type Quadrant, type RrgInstrument } from '../types/rrg';
import type { MarketRiskRegimeLabel, RiskRegimeDatasetPayload } from '../types/riskRegime';
import type { SectorRotationRow } from '../types/terminal';

const QUADRANT_BADGE: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

const REGIME_TONE: Record<MarketRiskRegimeLabel, string> = {
  'Risk-On': 'rrg-reg-on',
  'Mild Risk-On': 'rrg-reg-mild-on',
  'Neutral / Mixed': 'rrg-reg-neutral',
  'Mild Risk-Off': 'rrg-reg-mild-off',
  'Risk-Off': 'rrg-reg-off',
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
  labelPrefix?: string;
}> = ({ latest, pts, delta4w, labelPrefix = 'Weekly' }) => {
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
    <div className="rot-breadth-4w" title={`${labelPrefix} >200D Breadth: ${tooltip}`}>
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
  instruments?: RrgInstrument[];
  onFocusInstrument: (id: string) => void;
  onDrillSectorStocks?: (sectorId: string) => void;
  onOpenRiskRegime?: () => void;
  onOpenMacroFlows?: () => void;
}> = ({ instruments = [], onFocusInstrument, onDrillSectorStocks, onOpenRiskRegime, onOpenMacroFlows }) => {
  const [rotTimeframe, setRotTimeframe] = useState<'weekly' | 'monthly'>('weekly');
  const [viewMode, setViewMode] = useState<'detailed' | 'compact' | 'heatmap'>('detailed');
  const [searchText, setSearchText] = useState('');
  const [quadFilter, setQuadFilter] = useState<'All' | Quadrant>('All');
  const intel = useMemo(() => getTerminalIntelligence(), []);
  const canonicalRegime = useMemo(
    () => (riskRegimeRaw as unknown as RiskRegimeDatasetPayload).monthly.summary,
    [],
  );
  const rot = intel.rotationIntelligence;

  const monthlyData = useMemo(() => {
    if (!rot || rot.sectors.length === 0) return { asOfDate: '', rows: [] as Array<SectorRotationRow & { monthly3mPct: number | null }> };
    const instMap = new Map(instruments.map((i) => [i.id, i]));
    const qOrder: Record<Quadrant, number> = { Leading: 0, Improving: 1, Weakening: 2, Lagging: 3 };
    let latestMonthDate = '';

    const mapped = rot.sectors.map((row) => {
      const inst = instMap.get(row.id);
      const pts = inst?.seriesByBenchmark?.['NIFTY_50']?.monthly ?? inst?.series?.monthly ?? [];
      const completed = pts.filter((p) => !p.isPartial);
      if (completed.length === 0) {
        return { ...row, monthly3mPct: null as number | null };
      }
      const last = completed[completed.length - 1];
      const prev = completed.length >= 2 ? completed[completed.length - 2] : null;
      const prev3m = completed.length >= 4 ? completed[completed.length - 4] : null;
      if (!latestMonthDate && last.date) latestMonthDate = last.date;

      const q = getQuadrant(last.rsRatio, last.rsMomentum);
      const prevQ = prev ? getQuadrant(prev.rsRatio, prev.rsMomentum) : q;
      let streak = 1;
      for (let i = completed.length - 2; i >= 0; i--) {
        if (getQuadrant(completed[i].rsRatio, completed[i].rsMomentum) === q) streak++;
        else break;
      }
      const transition = prevQ !== q ? `${prevQ} → ${q}` : `${q} (${streak}m)`;
      const m1Pct = prev && prev.price && prev.price > 0 && last.price
        ? Number((((last.price / prev.price) - 1) * 100).toFixed(1))
        : null;
      const m3Pct = prev3m && prev3m.price && prev3m.price > 0 && last.price
        ? Number((((last.price / prev3m.price) - 1) * 100).toFixed(1))
        : null;

      const patterns: string[] = [];
      if (prev) {
        if ((q === 'Leading' || q === 'Improving') && last.rsMomentum < prev.rsMomentum - 0.3) {
          patterns.push('Deteriorating');
        } else if ((q === 'Weakening' || q === 'Lagging') && last.rsMomentum > prev.rsMomentum + 0.3) {
          patterns.push('Hook');
        }
      }

      return {
        ...row,
        quadrant: q,
        transition,
        patterns,
        capWeight4wPct: m1Pct,
        monthly3mPct: m3Pct,
        _rsRatio: last.rsRatio,
        _rsMomentum: last.rsMomentum,
      };
    });

    mapped.sort((a, b) => {
      const qa = qOrder[a.quadrant] ?? 9;
      const qb = qOrder[b.quadrant] ?? 9;
      if (qa !== qb) return qa - qb;
      const ma = (a as { _rsMomentum?: number })._rsMomentum ?? 0;
      const mb = (b as { _rsMomentum?: number })._rsMomentum ?? 0;
      if (mb !== ma) return mb - ma;
      const ra = (a as { _rsRatio?: number })._rsRatio ?? 0;
      const rb = (b as { _rsRatio?: number })._rsRatio ?? 0;
      return rb - ra;
    });

    return { asOfDate: latestMonthDate || canonicalRegime.confirmedDate, rows: mapped };
  }, [rot, instruments, canonicalRegime.confirmedDate]);

  if (!rot || rot.sectors.length === 0) return null;

  const isMonthly = rotTimeframe === 'monthly';
  const baseRows = isMonthly ? monthlyData.rows : rot.sectors;
  const activeRows = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    return baseRows.filter((row) => {
      if (quadFilter !== 'All' && row.quadrant !== quadFilter) return false;
      if (q && !row.name.toLowerCase().includes(q) && !(row.nsdlSector || '').toLowerCase().includes(q)) return false;
      return true;
    });
  }, [baseRows, searchText, quadFilter]);
  const maxAbsFpi = useMemo(() => {
    let m = 1;
    for (const r of baseRows) {
      if (r.nsdlLatest1FCr !== null && r.nsdlLatest1FCr !== undefined) {
        m = Math.max(m, Math.abs(r.nsdlLatest1FCr));
      }
    }
    return m;
  }, [baseRows]);
  const periodLabel = isMonthly ? `Month ending ${monthlyData.asOfDate}` : `Week ending ${rot.asOfCompletedDate}`;

  return (
    <section className="rotation-intel-card" aria-label={isMonthly ? 'Monthly sector rotation' : 'Weekly sector rotation'}>
      {/* Header Row */}
      <div className="rotation-intel-head">
        <div>
          <div className="rot-title-row">
            <h2 className="rrg-title" style={{ fontSize: 18 }}>
              {isMonthly ? 'Monthly Sector Rotation' : 'Weekly Sector Rotation'}
            </h2>
            <div className="segmented-control" role="tablist" aria-label="Sector rotation timeframe" style={{ padding: 2 }}>
              <button
                type="button"
                role="tab"
                aria-selected={!isMonthly}
                className={`seg-btn ${!isMonthly ? 'active' : ''}`}
                style={{ padding: '4px 10px', fontSize: 12 }}
                onClick={() => setRotTimeframe('weekly')}
              >
                Weekly
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={isMonthly}
                className={`seg-btn ${isMonthly ? 'active' : ''}`}
                style={{ padding: '4px 10px', fontSize: 12 }}
                onClick={() => setRotTimeframe('monthly')}
              >
                Monthly
              </button>
            </div>
            <span className="basis-pill">vs {rot.benchmark}</span>
            <span className="basis-pill">{periodLabel}</span>
            <span className="basis-pill">All ({activeRows.length})</span>
          </div>
          <p className="terminal-subtitle" style={{ marginTop: 4 }}>
            RRG-style {isMonthly ? 'monthly' : 'weekly'} sector summary (completed candles). Click any row to plot on RRG above. Relative strength ≠ verified FPI flow.
          </p>
        </div>

        <div className="rot-regime-inline">
          <span className="rot-submeta" style={{ marginTop: 0 }}>
            Monthly Regime ({canonicalRegime.confirmedDate}):
          </span>
          <span className={`rrg-regime-pill ${REGIME_TONE[canonicalRegime.regime]}`}>
            {canonicalRegime.regime} ({canonicalRegime.totalScore > 0 ? `+${canonicalRegime.totalScore}` : canonicalRegime.totalScore}/8)
          </span>
          {onOpenRiskRegime && (
            <button
              type="button"
              className="watchlist-chip"
              style={{ fontSize: 11, padding: '3px 9px' }}
              onClick={onOpenRiskRegime}
            >
              Risk Regime →
            </button>
          )}
          {onOpenMacroFlows && (
            <button
              type="button"
              className="watchlist-chip"
              style={{ fontSize: 11, padding: '3px 9px' }}
              onClick={onOpenMacroFlows}
            >
              FPI Radar →
            </button>
          )}
        </div>
      </div>

      {/* Filter & View Mode Toolbar */}
      <div className="rot-toolbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <input
            type="text"
            className="rot-search-input"
            placeholder="Filter sectors or NSDL category..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            aria-label="Filter sector rotation"
          />
          <div className="mode-pills">
            {(['All', 'Leading', 'Improving', 'Weakening', 'Lagging'] as const).map((q) => (
              <button
                key={q}
                type="button"
                className={`mode-pill ${quadFilter === q ? 'active' : ''}`}
                onClick={() => setQuadFilter(q)}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
        <div className="segmented-control" role="tablist" aria-label="Sector rotation view mode" style={{ padding: 2 }}>
          {([
            { id: 'detailed', label: 'Detailed' },
            { id: 'compact', label: 'Compact' },
            { id: 'heatmap', label: 'Heatmap' },
          ] as const).map((vm) => (
            <button
              key={vm.id}
              type="button"
              role="tab"
              aria-selected={viewMode === vm.id}
              className={`seg-btn ${viewMode === vm.id ? 'active' : ''}`}
              style={{ padding: '4px 10px', fontSize: 11.5 }}
              onClick={() => setViewMode(vm.id)}
            >
              {vm.label}
            </button>
          ))}
        </div>
      </div>

      {viewMode === 'heatmap' ? (
        <div className="rot-heatmap-grid">
          {activeRows.map((row) => {
            const bVal = isMonthly ? (row.pctAbove200DmaMonthly ?? row.pctAbove200Dma) : row.pctAbove200Dma;
            return (
              <button
                key={row.id}
                type="button"
                className={`rot-heat-tile q-${row.quadrant}`}
                onClick={() => onFocusInstrument(row.id)}
                title={`Click to plot ${row.name} on RRG above`}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                  <strong style={{ fontSize: 12.5, color: 'var(--text-primary)' }}>{row.name}</strong>
                  <span className={`quadrant-badge ${QUADRANT_BADGE[row.quadrant]}`}>{row.quadrant}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8, fontSize: 11.5, color: 'var(--text-secondary)' }}>
                  <span>{isMonthly ? '1M' : '4W'}: <strong className={row.capWeight4wPct !== null && row.capWeight4wPct >= 0 ? 'pos-text' : 'neg-text'}>{fmtSigned(row.capWeight4wPct)}</strong></span>
                  <span>&gt;200D: <strong>{bVal !== null && bVal !== undefined ? `${Math.round(bVal)}%` : 'ETF'}</strong></span>
                </div>
              </button>
            );
          })}
        </div>
      ) : (
      /* Single Unified 5-Column Table */
      <div className="table-scroll" style={{ marginTop: 12 }}>
        <table className="rrg-table rotation-table">
          <thead>
            <tr>
              <th>Sector / Asset</th>
              <th>{isMonthly ? 'Monthly Status' : 'Weekly Status'}</th>
              <th style={{ minWidth: 190 }}>{isMonthly ? 'Breadth (4M >200D)' : 'Breadth (4W >200D)'}</th>
              <th>{isMonthly ? '1M / 3M Return' : '4W Return'}</th>
              <th>Verified NSDL FPI</th>
            </tr>
          </thead>
          <tbody>
            {activeRows.map((row) => {
              const alert = conciseAlert(row);
              const m3 = (row as { monthly3mPct?: number | null }).monthly3mPct ?? null;
              return (
                <tr
                  key={row.id}
                  onClick={() => onFocusInstrument(row.id)}
                  title={`Click to add ${row.name} onto the RRG chart above`}
                >
                  <td>
                    <div className="rot-sector-name">{row.name}</div>
                    <div className="rot-submeta" style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                      <span>{row.constituentCount ? `${row.constituentCount} stocks` : row.category}</span>
                      {onDrillSectorStocks && row.constituentCount && row.constituentCount > 0 && (
                        <button
                          type="button"
                          className="watchlist-chip"
                          style={{ fontSize: 10, padding: '1px 6px' }}
                          title={`Plot all ${row.constituentCount} stocks inside ${row.name} (Weekly / Monthly)`}
                          onClick={(e) => {
                            e.stopPropagation();
                            onDrillSectorStocks(row.id);
                          }}
                        >
                          Stocks ↗
                        </button>
                      )}
                    </div>
                  </td>

                  <td>
                    <div className="rot-status-top">
                      <span className={`quadrant-badge ${QUADRANT_BADGE[row.quadrant]}`}>
                        {row.quadrant}
                      </span>
                      {viewMode === 'detailed' && alert && (
                        <span className={`rot-pat-pill ${alert.cls}`}>
                          {alert.label}
                        </span>
                      )}
                    </div>
                    {viewMode === 'detailed' && <div className="rot-submeta">{row.transition}</div>}
                  </td>

                  <td>
                    {(isMonthly ? (row.pctAbove200DmaMonthly ?? row.pctAbove200Dma) : row.pctAbove200Dma) !== null ? (
                      viewMode === 'compact' ? (
                        <strong>{Math.round((isMonthly ? (row.pctAbove200DmaMonthly ?? row.pctAbove200Dma) : row.pctAbove200Dma) as number)}%</strong>
                      ) : (
                        <Breadth4WTrend
                          latest={(isMonthly ? (row.pctAbove200DmaMonthly ?? row.pctAbove200Dma) : row.pctAbove200Dma) as number}
                          pts={isMonthly ? (row.pctAbove200Dma4m ?? row.pctAbove200Dma4w) : row.pctAbove200Dma4w}
                          delta4w={isMonthly ? (row.pctAbove200DmaDelta4m ?? row.pctAbove200DmaDelta4w) : row.pctAbove200DmaDelta4w}
                          labelPrefix={isMonthly ? 'Monthly' : 'Weekly'}
                        />
                      )
                    ) : (
                      <span className="rot-submeta">Single-Asset ETF</span>
                    )}
                  </td>

                    <td className="rot-num-cell">
                      <div
                        className={row.capWeight4wPct !== null && row.capWeight4wPct >= 0 ? 'pos-text' : 'neg-text'}
                        style={{ fontWeight: 700 }}
                      >
                        {fmtSigned(row.capWeight4wPct)}
                      </div>
                      {viewMode === 'detailed' && isMonthly && m3 !== null && (
                        <div className="rot-submeta">3M: {fmtSigned(m3)}</div>
                      )}
                    </td>

                    <td
                      className="rot-num-cell"
                      title={
                        row.nsdlSector
                          ? `Broad NSDL Category: ${row.nsdlSector} (${row.nsdlLatestPeriod ?? ''}) — category-level attribution`
                          : 'NSDL reports verified FPI flows for broad equity categories only'
                      }
                    >
                      {row.nsdlSector ? (
                        <>
                          <div className="div-fpi-wrap">
                            <div className="div-fpi-track" aria-hidden="true">
                              {row.nsdlLatest1FCr !== null && row.nsdlLatest1FCr !== undefined && (
                                <div
                                  className={row.nsdlLatest1FCr >= 0 ? 'div-fpi-pos' : 'div-fpi-neg'}
                                  style={{ width: `${Math.min(48, Math.round((Math.abs(row.nsdlLatest1FCr) / maxAbsFpi) * 48))}%` }}
                                />
                              )}
                            </div>
                            <span className={row.nsdlLatest1FCr !== null && row.nsdlLatest1FCr >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                              {fmtInrCr(row.nsdlLatest1FCr)} Cr
                            </span>
                          </div>
                          {viewMode === 'detailed' && (
                            <div className="rot-submeta">
                              3M: {fmtInrCr(row.nsdlM3Cr)} Cr
                              <span className="attrib-chip" title={`Broad NSDL category: ${row.nsdlSector}`}>
                                {row.nsdlSector}
                              </span>
                            </div>
                          )}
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
