import React, { useId, useMemo, useState } from 'react';
import type { Nifty500Breadth200Dma, StockBreadthPoint, TerminalIntelligencePayload } from '../types/terminal';

type BreadthRange = '6M' | '1Y' | '2Y' | '5Y' | '10Y';
type BreadthUnit = 'pct' | 'count';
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
  '5Y': 1260,
  '10Y': 2520,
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

function buildTimeTicks(pts: StockBreadthPoint[], range: BreadthRange): Array<{ idx: number; label: string }> {
  if (pts.length === 0) return [];
  const ticks: Array<{ idx: number; label: string }> = [];

  if (range === '5Y' || range === '10Y') {
    const yearStep = range === '10Y' ? 1 : 1;
    let lastY = '';
    for (let i = 0; i < pts.length; i++) {
      const y = pts[i].date.slice(0, 4);
      if (y !== lastY) {
        lastY = y;
        if (i > 8 && i < pts.length - 12 && Number(y) % yearStep === 0) {
          ticks.push({ idx: i, label: y });
        }
      }
    }
    return ticks;
  }

  const stepMonths = range === '6M' ? 1 : range === '1Y' ? 2 : 4;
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

function computeCountYAxis(targetTotal: number): { yMax: number; yTicks: number[] } {
  if (targetTotal <= 50) return { yMax: 50, yTicks: [0, 10, 20, 30, 40, 50] };
  if (targetTotal <= 150) return { yMax: 150, yTicks: [0, 30, 60, 90, 120, 150] };
  if (targetTotal <= 250) return { yMax: 250, yTicks: [0, 50, 100, 150, 200, 250] };
  return { yMax: 500, yTicks: [0, 100, 200, 300, 400, 500] };
}

function pctOfPoint(p: StockBreadthPoint): number {
  return p.evaluatedCount > 0 ? (p.aboveCount / p.evaluatedCount) * 100 : 0;
}

export const MarketBreadthChart: React.FC<{
  chartsOnly?: boolean;
  analysisDate?: string | null;
  breadth?: Nifty500Breadth200Dma | null;
  byIndex?: TerminalIntelligencePayload['marketRisk']['breadth']['byIndex'];
}> = ({ breadth, byIndex, analysisDate, chartsOnly = false }) => {
  const uid = useId().replace(/:/g, '');
  const [selectedIndex, setSelectedIndex] = useState<BreadthIndexKey>('NIFTY_500');
  const [range, setRange] = useState<BreadthRange>('5Y');
  const [unit, setUnit] = useState<BreadthUnit>('pct');
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const availableOptions = INDEX_OPTIONS.filter((opt) =>
    byIndex ? Boolean(byIndex[opt.key]) : opt.key === 'NIFTY_500' && Boolean(breadth),
  );

  const activeBreadth =
    byIndex?.[selectedIndex] ?? (selectedIndex === 'NIFTY_500' ? breadth : null) ?? breadth;

  const visiblePoints = useMemo(() => {
    if (!activeBreadth || activeBreadth.series.length === 0) return [];
    const n = RANGE_DAYS[range];
    const series = analysisDate ? activeBreadth.series.filter((p) => p.date <= analysisDate) : activeBreadth.series;
    return series.slice(-n);
  }, [activeBreadth, range, analysisDate]);

  const stats = useMemo(() => {
    if (visiblePoints.length === 0) return null;
    let below20Days = 0;
    let lastBelow20Date: string | null = null;
    let lowest = visiblePoints[0];
    let lowestPct = pctOfPoint(visiblePoints[0]);

    for (const pt of visiblePoints) {
      const p = pctOfPoint(pt);
      if (p < 20) {
        below20Days += 1;
        lastBelow20Date = pt.date;
      }
      if (p < lowestPct) {
        lowestPct = p;
        lowest = pt;
      }
    }
    return { below20Days, lastBelow20Date, lowest, lowestPct };
  }, [visiblePoints]);

  if (!activeBreadth || visiblePoints.length < 2 || !stats) {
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
  const h = 340;
  const pad = { top: 20, right: 24, bottom: 34, left: 50 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const universeTotal = activeBreadth.constituentCount || 500;
  const { yMax: countMax, yTicks: countTicks } = computeCountYAxis(universeTotal);
  const yMax = unit === 'pct' ? 100 : countMax;
  const yTicks = unit === 'pct' ? [0, 20, 40, 60, 80, 100] : countTicks;
  const thresholdLow = unit === 'pct' ? 20 : universeTotal * 0.2;
  const thresholdHigh = unit === 'pct' ? 80 : universeTotal * 0.8;

  const valOf = (p: StockBreadthPoint) => (unit === 'pct' ? pctOfPoint(p) : p.aboveCount);
  const toX = (i: number) => pad.left + (i / (visiblePoints.length - 1)) * pw;
  const toY = (v: number) => pad.top + ((yMax - v) / yMax) * ph;

  const linePath = visiblePoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(valOf(p)).toFixed(1)}`)
    .join(' ');

  const areaPath = `${linePath} L ${toX(visiblePoints.length - 1).toFixed(1)} ${(pad.top + ph).toFixed(1)} L ${toX(0).toFixed(1)} ${(pad.top + ph).toFixed(1)} Z`;

  const xTicks = buildTimeTicks(visiblePoints, range);
  const latest = visiblePoints[visiblePoints.length - 1];
  const latestPct = pctOfPoint(latest);
  const isFullCoverage = latest.evaluatedCount >= universeTotal;
  const yLow = toY(thresholdLow);
  const yHigh = toY(thresholdHigh);

  const activePt = hoverIdx !== null && visiblePoints[hoverIdx] ? visiblePoints[hoverIdx] : null;
  const activePct = activePt ? pctOfPoint(activePt) : 0;
  const activeX = hoverIdx !== null ? toX(hoverIdx) : 0;
  const activeY = activePt ? toY(valOf(activePt)) : 0;
  const tooltipW = 228;
  const tooltipH = 60;
  const tooltipX =
    activeX + 12 + tooltipW > w - pad.right ? Math.max(pad.left, activeX - tooltipW - 12) : activeX + 12;
  const tooltipY = Math.max(pad.top, Math.min(pad.top + ph - tooltipH, activeY - tooltipH / 2));

  return (
    <div className="flows-panel breadth-panel">
      <div className="breadth-header-bar">
        <div className="breadth-title-group">
          <h3>Market Breadth</h3>
          <span className="breadth-stat-summary">
            <strong>{latestPct.toFixed(1)}%</strong> ({latest.aboveCount} / {universeTotal} stocks above 200 DMA
            {!isFullCoverage ? ` · ${latest.evaluatedCount} eligible` : ''})
            {chartsOnly && ` · ${formatFullDate(latest.date)}`}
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
            {(['6M', '1Y', '2Y', '5Y', '10Y'] as BreadthRange[]).map((r) => (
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
          <div className="currency-toggle" role="group" aria-label="Breadth unit">
            <button
              type="button"
              className={`currency-btn ${unit === 'pct' ? 'active' : ''}`}
              onClick={() => setUnit('pct')}
            >
              %
            </button>
            <button
              type="button"
              className={`currency-btn ${unit === 'count' ? 'active' : ''}`}
              onClick={() => setUnit('count')}
            >
              #
            </button>
          </div>
        </div>
      </div>

      {/* Insight Strip */}
      {!chartsOnly && <div className="breadth-insights-row">
        <span className={`breadth-insight-pill ${stats.below20Days > 0 ? 'zone-buy' : ''}`}>
          Dips &lt; 20% ({range}): <strong>{stats.below20Days} trading days</strong>
          {stats.lastBelow20Date ? ` · Last: ${formatFullDate(stats.lastBelow20Date)}` : ''}
        </span>
        <span className="breadth-insight-pill">
          {range} Cycle Low: <strong>{stats.lowestPct.toFixed(1)}%</strong> ({stats.lowest.aboveCount}/{stats.lowest.evaluatedCount}) on {formatFullDate(stats.lowest.date)}
        </span>
      </div>

      }
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className="breadth-svg"
        role="img"
        aria-label={`${activeBreadth.universe} ${range} 200 DMA breadth`}
        onMouseLeave={() => setHoverIdx(null)}
      >
        <defs>
          <linearGradient id={`area-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0d6efd" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#0d6efd" stopOpacity="0.01" />
          </linearGradient>
          <clipPath id={`clip-buy-${uid}`}>
            <rect x={pad.left} y={yLow} width={pw} height={pad.top + ph - yLow} />
          </clipPath>
        </defs>

        {/* > 80% Extended Zone Shading */}
        <rect
          x={pad.left}
          y={pad.top}
          width={pw}
          height={Math.max(0, yHigh - pad.top)}
          fill="rgba(245, 158, 11, 0.08)"
        />
        <line
          x1={pad.left}
          x2={w - pad.right}
          y1={yHigh}
          y2={yHigh}
          stroke="#d97706"
          strokeWidth={1.1}
          strokeDasharray="4 4"
        />
        <text x={w - pad.right - 6} y={yHigh - 5} textAnchor="end" fontSize="10" fontWeight="600" fill="#b45309">
          &gt;80% Extended
        </text>

        {/* < 20% Contrarian Accumulation Zone Shading */}
        <rect
          x={pad.left}
          y={yLow}
          width={pw}
          height={Math.max(0, pad.top + ph - yLow)}
          fill="rgba(16, 185, 129, 0.13)"
        />
        <line
          x1={pad.left}
          x2={w - pad.right}
          y1={yLow}
          y2={yLow}
          stroke="#059669"
          strokeWidth={1.3}
          strokeDasharray="5 3"
        />
        <text x={w - pad.right - 6} y={yLow + 14} textAnchor="end" fontSize="10.5" fontWeight="700" fill="#047857">
          &lt;20% Deep Oversold (Accumulation Zone{unit === 'count' ? ` · ${Math.round(thresholdLow)}` : ''})
        </text>

        {/* Gridlines & Y Ticks */}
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
            <text x={pad.left - 10} y={toY(tick) + 4} textAnchor="end" fontSize="11" fill="#64748b">
              {unit === 'pct' ? `${tick}%` : tick}
            </text>
          </g>
        ))}

        {/* X Axis Ticks */}
        {xTicks.map((t) => (
          <g key={`${t.idx}-${t.label}`}>
            <line x1={toX(t.idx)} x2={toX(t.idx)} y1={pad.top + ph} y2={pad.top + ph + 5} stroke="#cbd5e1" />
            <text x={toX(t.idx)} y={h - 10} textAnchor="middle" fontSize="11" fill="#64748b">
              {t.label}
            </text>
          </g>
        ))}

        {/* Main Area & Line */}
        <path d={areaPath} fill={`url(#area-${uid})`} />
        <path
          d={linePath}
          fill="none"
          stroke="#0d6efd"
          strokeWidth={range === '10Y' ? 1.75 : 2.15}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {/* Emerald Highlight Overlay Strictly Below 20% */}
        <path
          d={areaPath}
          fill="rgba(5, 150, 105, 0.28)"
          clipPath={`url(#clip-buy-${uid})`}
        />
        <path
          d={linePath}
          fill="none"
          stroke="#059669"
          strokeWidth={range === '10Y' ? 2.1 : 2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
          clipPath={`url(#clip-buy-${uid})`}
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
            <circle
              cx={activeX}
              cy={activeY}
              r={4.5}
              fill={activePct < 20 ? '#059669' : '#0d6efd'}
              stroke="var(--bg-card)"
              strokeWidth={2}
            />
            <rect
              x={tooltipX}
              y={tooltipY}
              width={tooltipW}
              height={tooltipH}
              rx={7}
              fill="#0f172a"
              fillOpacity={0.94}
            />
            <text x={tooltipX + 10} y={tooltipY + 18} fontSize="11" fontWeight="700" fill="#f8fafc">
              {formatFullDate(activePt.date)}
            </text>
            <text
              x={tooltipX + 10}
              y={tooltipY + 36}
              fontSize="11.5"
              fontWeight="700"
              fill={activePct < 20 ? '#34d399' : '#60a5fa'}
            >
              Above 200 DMA: {activePct.toFixed(1)}% ({activePt.aboveCount}/{activePt.evaluatedCount})
            </text>
            <text x={tooltipX + 10} y={tooltipY + 51} fontSize="10" fill="#cbd5e1">
              {activePct < 20 ? 'Below 20% Contrarian Accumulation Zone' : activePct > 80 ? 'Above 80% Extended Breadth' : 'Mid-cycle Breadth (20–80%)'}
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
          Above 200 DMA ({unit === 'pct' ? '%' : '#'})
        </span>
        <span className="breadth-legend-item">
          <span className="breadth-legend-swatch zone-buy-swatch" />
          &lt; 20% Deep Oversold Zone (Watch for Accumulation)
        </span>
        <span className="breadth-legend-item">
          <span className="breadth-legend-swatch zone-warn-swatch" />
          &gt; 80% Extended
        </span>
      </div>

      {!chartsOnly && <p className="breadth-footnote">
        {analysisDate ? 'Current constituents backfilled; delisted historical members are absent (survivorship bias). Listings require 200 trading days.' : activeBreadth.disclosure} Source: {activeBreadth.source} · As of {formatFullDate(latest.date)}.
      </p>}
    </div>
  );
};
