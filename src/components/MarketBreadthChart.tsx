import React, { useMemo, useState } from 'react';
import type { Nifty500Breadth200Dma, StockBreadthPoint, TerminalIntelligencePayload } from '../types/terminal';

type BreadthRange = '6M' | '1Y' | '2Y';
type BreadthIndexKey = 'NIFTY_500' | 'NIFTY_50' | 'NIFTY_MIDCAP_150' | 'NIFTY_SMALLCAP_250';

const INDEX_OPTIONS: Array<{ key: BreadthIndexKey; label: string }> = [
  { key: 'NIFTY_500', label: 'Nifty 500' },
  { key: 'NIFTY_50', label: 'Nifty 50' },
  { key: 'NIFTY_MIDCAP_150', label: 'Nifty Midcap 150' },
  { key: 'NIFTY_SMALLCAP_250', label: 'Nifty Smallcap 250' },
];

const RANGE_DAYS: Record<BreadthRange, number> = {
  '6M': 126,
  '1Y': 252,
  '2Y': 504,
};

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function formatMonthTick(isoDate: string): string {
  const [y, m] = isoDate.split('-');
  const mIdx = Number(m) - 1;
  return `${MONTHS[mIdx] ?? m} ${y.slice(-2)}`;
}

function formatFullDate(isoDate: string): string {
  const [y, m, d] = isoDate.split('-');
  const mIdx = Number(m) - 1;
  return `${Number(d)} ${MONTHS[mIdx] ?? m} ${y}`;
}

function buildMonthTicks(pts: StockBreadthPoint[], range: BreadthRange): Array<{ idx: number; label: string }> {
  if (pts.length === 0) return [];
  const stepMonths = range === '6M' ? 1 : range === '1Y' ? 2 : 4;
  const ticks: Array<{ idx: number; label: string }> = [];
  let lastYm = '';
  let monthCounter = 0;

  for (let i = 0; i < pts.length; i++) {
    const ym = pts[i].date.slice(0, 7);
    if (ym !== lastYm) {
      lastYm = ym;
      if (monthCounter % stepMonths === 0 && i > 4 && i < pts.length - 6) {
        ticks.push({ idx: i, label: formatMonthTick(pts[i].date) });
      }
      monthCounter += 1;
    }
  }
  return ticks;
}

function computeYAxis(targetTotal: number): { yMax: number; yTicks: number[] } {
  if (targetTotal <= 50) return { yMax: 50, yTicks: [0, 10, 20, 30, 40, 50] };
  if (targetTotal <= 150) return { yMax: 150, yTicks: [0, 30, 60, 90, 120, 150] };
  if (targetTotal <= 250) return { yMax: 250, yTicks: [0, 50, 100, 150, 200, 250] };
  return { yMax: 500, yTicks: [0, 100, 200, 300, 400, 500] };
}

export const MarketBreadthChart: React.FC<{
  breadth?: Nifty500Breadth200Dma | null;
  byIndex?: TerminalIntelligencePayload['marketRisk']['breadth']['byIndex'];
}> = ({ breadth, byIndex }) => {
  const [selectedIndex, setSelectedIndex] = useState<BreadthIndexKey>('NIFTY_500');
  const [range, setRange] = useState<BreadthRange>('1Y');
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const availableOptions = INDEX_OPTIONS.filter((opt) =>
    byIndex ? Boolean(byIndex[opt.key]) : opt.key === 'NIFTY_500' && Boolean(breadth),
  );

  const activeBreadth =
    byIndex?.[selectedIndex] ?? (selectedIndex === 'NIFTY_500' ? breadth : null) ?? breadth;

  const visiblePoints = useMemo(() => {
    if (!activeBreadth || activeBreadth.series.length === 0) return [];
    const n = RANGE_DAYS[range];
    return activeBreadth.series.slice(-n);
  }, [activeBreadth, range]);

  if (!activeBreadth || visiblePoints.length < 2) {
    return (
      <div className="flows-panel">
        <div className="breadth-header-bar">
          <h3>Market Breadth</h3>
        </div>
        <div className="empty-state">200-DMA stock breadth data is currently unavailable.</div>
      </div>
    );
  }

  const w = 920;
  const h = 320;
  const pad = { top: 20, right: 24, bottom: 34, left: 48 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const universeTotal = activeBreadth.constituentCount || 500;
  const { yMax, yTicks } = computeYAxis(universeTotal);

  const toX = (i: number) => pad.left + (i / (visiblePoints.length - 1)) * pw;
  const toY = (v: number) => pad.top + ((yMax - v) / yMax) * ph;

  const linePath = visiblePoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(p.aboveCount).toFixed(1)}`)
    .join(' ');

  const xTicks = buildMonthTicks(visiblePoints, range);
  const latest = visiblePoints[visiblePoints.length - 1];
  const latestPct = latest.evaluatedCount > 0 ? ((latest.aboveCount / latest.evaluatedCount) * 100).toFixed(1) : '0.0';
  const isFullCoverage = latest.evaluatedCount >= universeTotal;

  const activePt = hoverIdx !== null && visiblePoints[hoverIdx] ? visiblePoints[hoverIdx] : null;
  const activeX = hoverIdx !== null ? toX(hoverIdx) : 0;
  const activeY = activePt ? toY(activePt.aboveCount) : 0;
  const tooltipW = 215;
  const tooltipH = 56;
  const tooltipX =
    activeX + 12 + tooltipW > w - pad.right ? Math.max(pad.left, activeX - tooltipW - 12) : activeX + 12;
  const tooltipY = Math.max(pad.top, Math.min(pad.top + ph - tooltipH, activeY - tooltipH / 2));

  return (
    <div className="flows-panel breadth-panel">
      <div className="breadth-header-bar">
        <div className="breadth-title-group">
          <h3>Market Breadth</h3>
          <span className="breadth-stat-summary">
            <strong>{latest.aboveCount}</strong> / {universeTotal} stocks above 200 DMA ({latestPct}%
            {!isFullCoverage ? ` of ${latest.evaluatedCount} eligible` : ''})
          </span>
        </div>
        <div className="breadth-controls">
          {availableOptions.length > 1 && (
            <div className="currency-toggle" role="group" aria-label="Market breadth universe">
              {availableOptions.map((opt) => (
                <button
                  key={opt.key}
                  type="button"
                  className={`currency-btn ${selectedIndex === opt.key ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedIndex(opt.key);
                    setHoverIdx(null);
                  }}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          )}
          <div className="currency-toggle" role="group" aria-label="Market breadth timeframe">
            {(['6M', '1Y', '2Y'] as BreadthRange[]).map((r) => (
              <button
                key={r}
                type="button"
                className={`currency-btn ${range === r ? 'active' : ''}`}
                onClick={() => {
                  setRange(r);
                  setHoverIdx(null);
                }}
              >
                {r}
              </button>
            ))}
          </div>
          <div className="breadth-pills">
            <span className="breadth-tag">{activeBreadth.universe}</span>
            <span className="breadth-tag">200 DMA Trend</span>
          </div>
        </div>
      </div>

      <div className="breadth-chart-subtitle">
        {activeBreadth.universe} — 200 DMA Trend (Number of Stocks)
      </div>

      <svg
        viewBox={`0 0 ${w} ${h}`}
        className="breadth-svg"
        role="img"
        aria-label={`${activeBreadth.universe} number of stocks above 200 DMA`}
        onMouseLeave={() => setHoverIdx(null)}
      >
        {yTicks.map((tick) => (
          <g key={tick}>
            <line
              x1={pad.left}
              x2={w - pad.right}
              y1={toY(tick)}
              y2={toY(tick)}
              stroke={tick === 0 ? '#cbd5e1' : '#e2e8f0'}
              strokeDasharray={tick === 0 ? undefined : '4 4'}
            />
            <text x={pad.left - 10} y={toY(tick) + 4} textAnchor="end" fontSize="11.5" fill="#64748b">
              {tick}
            </text>
          </g>
        ))}

        {xTicks.map((t) => (
          <g key={`${t.idx}-${t.label}`}>
            <line x1={toX(t.idx)} x2={toX(t.idx)} y1={pad.top + ph} y2={pad.top + ph + 5} stroke="#cbd5e1" />
            <text x={toX(t.idx)} y={h - 10} textAnchor="middle" fontSize="11.5" fill="#64748b">
              {t.label}
            </text>
          </g>
        ))}

        <path
          d={linePath}
          fill="none"
          stroke="#0d6efd"
          strokeWidth={2.25}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {activePt && (
          <g pointerEvents="none">
            <line
              x1={activeX}
              x2={activeX}
              y1={pad.top}
              y2={pad.top + ph}
              stroke="#94a3b8"
              strokeDasharray="3 3"
            />
            <circle cx={activeX} cy={activeY} r={4.5} fill="#0d6efd" stroke="#ffffff" strokeWidth={2} />
            <rect
              x={tooltipX}
              y={tooltipY}
              width={tooltipW}
              height={tooltipH}
              rx={7}
              fill="#0f172a"
              fillOpacity={0.93}
            />
            <text x={tooltipX + 10} y={tooltipY + 18} fontSize="11" fontWeight="700" fill="#f8fafc">
              {formatFullDate(activePt.date)}
            </text>
            <text x={tooltipX + 10} y={tooltipY + 35} fontSize="11.5" fontWeight="600" fill="#60a5fa">
              Above 200 DMA: {activePt.aboveCount} / {universeTotal}
            </text>
            <text x={tooltipX + 10} y={tooltipY + 49} fontSize="10.5" fill="#cbd5e1">
              Eligible (&ge;200d): {activePt.evaluatedCount} ({((activePt.aboveCount / Math.max(1, activePt.evaluatedCount)) * 100).toFixed(1)}%)
            </text>
          </g>
        )}

        <rect
          x={pad.left}
          y={pad.top}
          width={pw}
          height={ph}
          fill="transparent"
          style={{ cursor: 'crosshair' }}
          onMouseMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const relX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
            const idx = Math.round(relX * (visiblePoints.length - 1));
            setHoverIdx(idx);
          }}
        />
      </svg>

      <div className="breadth-legend">
        <span className="breadth-legend-item">
          <span className="breadth-legend-swatch" />
          Stocks above 200 DMA
        </span>
      </div>

      <p className="breadth-footnote">
        {activeBreadth.disclosure} Source: {activeBreadth.source} · As of {formatFullDate(latest.date)}.
      </p>
    </div>
  );
};
