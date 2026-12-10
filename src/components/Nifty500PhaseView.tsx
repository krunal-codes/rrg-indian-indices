import React, { useEffect, useMemo, useRef, useState } from 'react';
import { findPointOnOrBefore, type ConnectedChartWindow } from '../data/chartConnection';
import { useAppDatasets } from '../data/liveData';
import type { MarketPhaseName, Nifty500PhasePoint } from '../types/terminal';

type PhaseRange = '6M' | '1Y' | '2Y' | '5Y' | '10Y';

const RANGE_DAYS: Record<PhaseRange, number> = {
  '6M': 126,
  '1Y': 252,
  '2Y': 504,
  '5Y': 1260,
  '10Y': 2520,
};

const PHASE_META: Record<
  MarketPhaseName,
  {
    stage: string;
    color: string;
    ribbonColor: string;
    bandFill: string;
    pillClass: string;
  }
> = {
  'Sideways Market': {
    stage: 'Stage 1 · Range Consolidation',
    color: '#1d4ed8',
    ribbonColor: '#3b82f6',
    bandFill: 'rgba(59, 130, 246, 0.15)',
    pillClass: 'phase-sideways',
  },
  'Trending Market': {
    stage: 'Stage 2 · Uptrend Markup',
    color: '#047857',
    ribbonColor: '#10b981',
    bandFill: 'rgba(16, 185, 129, 0.17)',
    pillClass: 'phase-trending',
  },
  'Distribution Phase': {
    stage: 'Stage 3 · Topping / Stalling',
    color: '#b45309',
    ribbonColor: '#f59e0b',
    bandFill: 'rgba(245, 158, 11, 0.22)',
    pillClass: 'phase-distribution',
  },
  Downtrend: {
    stage: 'Stage 4 · Markdown',
    color: '#b91c1c',
    ribbonColor: '#ef4444',
    bandFill: 'rgba(239, 68, 68, 0.18)',
    pillClass: 'phase-downtrend',
  },
};

const STAGE_ORDER: MarketPhaseName[] = [
  'Sideways Market',
  'Trending Market',
  'Distribution Phase',
  'Downtrend',
];

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const FULL_MONTH_NUM: Record<string, string> = {
  January: '01', February: '02', March: '03', April: '04', May: '05', June: '06',
  July: '07', August: '08', September: '09', October: '10', November: '11', December: '12',
};

function formatCroreSigned(v: number): string {
  const abs = Math.abs(v);
  const sign = v >= 0 ? '+' : '−';
  if (abs >= 10000) return `${sign}₹${(abs / 1000).toFixed(1)}k`;
  return `${sign}₹${Math.round(abs).toLocaleString('en-IN')}`;
}

function formatFullDate(isoDate: string): string {
  const [y, m, d] = isoDate.split('-');
  return `${Number(d)} ${MONTHS[Number(m) - 1] ?? m} ${y}`;
}

function buildTimeTicks(pts: Nifty500PhasePoint[], range: PhaseRange): Array<{ idx: number; label: string }> {
  if (pts.length === 0) return [];
  const ticks: Array<{ idx: number; label: string }> = [];

  if (range === '5Y' || range === '10Y') {
    let lastY = '';
    for (let i = 0; i < pts.length; i++) {
      const y = pts[i].date.slice(0, 4);
      if (y !== lastY) {
        lastY = y;
        if (i > 8 && i < pts.length - 12) ticks.push({ idx: i, label: y });
      }
    }
    return ticks;
  }

  const stepMonths = range === '6M' ? 1 : range === '1Y' ? 2 : 4;
  let lastYm = '';
  let cnt = 0;
  for (let i = 0; i < pts.length; i++) {
    const ym = pts[i].date.slice(0, 7);
    if (ym !== lastYm) {
      lastYm = ym;
      if (cnt % stepMonths === 0 && i > 4 && i < pts.length - 6) {
        const [y, m] = ym.split('-');
        ticks.push({ idx: i, label: `${MONTHS[Number(m) - 1] ?? m} ${y.slice(-2)}` });
      }
      cnt += 1;
    }
  }
  return ticks;
}

export const Nifty500PhaseView: React.FC<{
  compact?: boolean;
  cursorDate?: string | null;
  onCursorDateChange?: (date: string | null) => void;
  onChartWindowChange?: (window: ConnectedChartWindow | null) => void;
  chartsOnly?: boolean;
  embedded?: boolean;
  analysisDate?: string | null;
  showBreadth?: boolean;
  showFlows?: boolean;
  onOpenStressBreadth?: () => void;
  onOpenIndiaRrg?: () => void;
}> = ({ onOpenStressBreadth, onOpenIndiaRrg, chartsOnly = false, embedded = false, analysisDate, showBreadth = true, showFlows = true, cursorDate, onCursorDateChange, onChartWindowChange, compact = false }) => {
  const Heading = embedded ? 'h2' : 'h1';
  const compactPanelRef = useRef<HTMLDivElement>(null);
  const [panelSize, setPanelSize] = useState({ enabled: false, width: 640, height: 540, chrome: 140 });
  useEffect(() => {
    const panel = compactPanelRef.current;
    if (!compact || !panel) return;
    const update = () => {
      const style = getComputedStyle(panel);
      const width = panel.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const height = panel.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
      const headers = panel.querySelectorAll('.breadth-header-bar, .risk-breadth-head, .breadth-legend');
      const chrome = Array.from(headers).reduce((sum, node) => sum + node.getBoundingClientRect().height, 0);
      const next = { enabled: window.innerWidth >= 960, width: Math.round(width), height: Math.round(height), chrome: Math.round(chrome) };
      setPanelSize((previous) => Object.keys(next).every((key) => previous[key as keyof typeof next] === next[key as keyof typeof next]) ? previous : next);
    };
    const observer = new ResizeObserver(update);
    observer.observe(panel);
    panel.querySelectorAll('.breadth-header-bar, .risk-breadth-head, .breadth-legend').forEach((node) => observer.observe(node));
    update();
    return () => observer.disconnect();
  }, [compact, analysisDate]);
  const { terminal: intel } = useAppDatasets();
  const sourceData = intel.nifty500Phase;
  const data = useMemo(() => {
    if (!analysisDate || !sourceData) return sourceData;
    const series = sourceData.series.filter((p) => p.date <= analysisDate);
    const point = series.at(-1);
    if (!point) return { ...sourceData, series };
    let streak = 0;
    for (let i = series.length - 1; i >= 0 && series[i].phase === point.phase; i--) streak++;
    return { ...sourceData, series, latestDate: point.date, currentPhase: point.phase,
      phaseStreakDays: streak, latestClose: point.close, latestSma200: point.sma200,
      latestSma50: point.sma50, latestDist200Pct: point.dist200Pct,
      latestSlope200Pct: point.slope200Pct, latestRet63Pct: point.ret63Pct, latestDd52Pct: point.dd52Pct };
  }, [sourceData, analysisDate]);

  const [range, setRange] = useState<PhaseRange>(chartsOnly ? '10Y' : '2Y');
  const [showSma50, setShowSma50] = useState<boolean>(false);
  const [localHoverIdx, setLocalHoverIdx] = useState<number | null>(null);
  const [breadthIndex, setBreadthIndex] = useState<'NIFTY_500' | 'NIFTY_50' | 'NIFTY_MIDCAP_150' | 'NIFTY_SMALLCAP_250'>('NIFTY_500');
  const breadthNames = { NIFTY_500: 'Nifty 500', NIFTY_50: 'Nifty 50', NIFTY_MIDCAP_150: 'Nifty Midcap 150', NIFTY_SMALLCAP_250: 'Nifty Smallcap 250' };

  const visiblePoints = useMemo(() => {
    if (!data || data.series.length === 0) return [];
    if (range === '10Y') {
      const cutoff = new Date(`${data.series.at(-1)!.date}T00:00:00Z`);
      cutoff.setUTCFullYear(cutoff.getUTCFullYear() - 10);
      return data.series.filter(point => point.date >= cutoff.toISOString().slice(0, 10));
    }
    return data.series.slice(-RANGE_DAYS[range]);
  }, [data, range]);

  const externalHoverIndex = cursorDate ? findPointOnOrBefore(visiblePoints, cursorDate, (point) => point.date) : -1;
  const hoverIdx = cursorDate ? (externalHoverIndex >= 0 ? externalHoverIndex : null) : localHoverIdx;
  const setHoverIdx = (index: number | null) => {
    setLocalHoverIdx(index);
    onCursorDateChange?.(index === null ? null : visiblePoints[index]?.date ?? null);
  };
  useEffect(() => {
    const first = visiblePoints[0];
    const last = visiblePoints.at(-1);
    onChartWindowChange?.(first && last ? { startDate: first.date, endDate: last.date } : null);
  }, [visiblePoints, onChartWindowChange]);

  const alignedBreadth = useMemo(() => {
    const raw = intel.marketRisk?.breadth?.byIndex?.[breadthIndex]?.series ?? [];
    if (raw.length === 0 || visiblePoints.length === 0) {
      return visiblePoints.map(() => null);
    }
    const firstDate = raw[0].date;
    let ptr = 0;
    return visiblePoints.map((pt) => {
      if (pt.date < firstDate) return null;
      while (ptr + 1 < raw.length && raw[ptr + 1].date <= pt.date) {
        ptr++;
      }
      const b = raw[ptr];
      if (!b || b.evaluatedCount <= 0) return null;
      return {
        date: b.date,
        pct: (b.aboveCount / b.evaluatedCount) * 100,
        aboveCount: b.aboveCount,
        evaluatedCount: b.evaluatedCount,
      };
    });
  }, [intel, visiblePoints, breadthIndex]);

  const phaseSpans = useMemo(() => {
    const spans: Array<{ phase: MarketPhaseName; startIdx: number; endIdx: number }> = [];
    for (let i = 0; i < visiblePoints.length; i++) {
      const p = visiblePoints[i].phase;
      const last = spans[spans.length - 1];
      if (last && last.phase === p) {
        last.endIdx = i;
      } else {
        spans.push({ phase: p, startIdx: i, endIdx: i });
      }
    }
    return spans;
  }, [visiblePoints]);

  const breakdown = useMemo(() => {
    const counts: Record<MarketPhaseName, number> = {
      'Sideways Market': 0,
      'Trending Market': 0,
      'Distribution Phase': 0,
      Downtrend: 0,
    };
    for (const pt of visiblePoints) counts[pt.phase] += 1;
    return counts;
  }, [visiblePoints]);

  if (!data || visiblePoints.length < 2) {
    return (
      <div className="terminal-page">
        <div className="terminal-card">
          <Heading className="rrg-title">{embedded ? 'Price & market phase' : 'Nifty 500 Daily & Market Phase'}</Heading>
          <div className="empty-state">Nifty 500 daily phase data is currently unavailable.</div>
        </div>
      </div>
    );
  }

  const curMeta = PHASE_META[data.currentPhase];

  const fit = compact && panelSize.enabled;
  const plotSpace = Math.max(150, panelSize.height - panelSize.chrome - 32);
  const w = fit ? Math.max(280, panelSize.width) : 940;
  const h = fit ? Math.max(70, Math.floor(plotSpace * 0.46)) : 365;
  const pad = { top: 20, right: 24, bottom: 34, left: 62 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const allVals = visiblePoints.flatMap((p) =>
    showSma50 ? [p.close, p.sma200, p.sma50] : [p.close, p.sma200],
  );
  const rawMin = Math.min(...allVals);
  const rawMax = Math.max(...allVals);
  const margin = Math.max(100, (rawMax - rawMin) * 0.08);
  const yMin = Math.floor((rawMin - margin) / 250) * 250;
  const yMax = Math.ceil((rawMax + margin) / 250) * 250;
  const yTicks = Array.from({ length: fit && h < 180 ? 3 : 6 }, (_, i) => Math.round(yMin + ((yMax - yMin) * i) / (fit && h < 180 ? 2 : 5)));

  const toX = (i: number) => pad.left + (i / (visiblePoints.length - 1)) * pw;
  const toY = (v: number) => pad.top + ((yMax - v) / Math.max(1, yMax - yMin)) * ph;

  const closePath = visiblePoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(p.close).toFixed(1)}`)
    .join(' ');
  const sma200Path = visiblePoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(p.sma200).toFixed(1)}`)
    .join(' ');
  const sma50Path = visiblePoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(p.sma50).toFixed(1)}`)
    .join(' ');

  const xTicks = buildTimeTicks(visiblePoints, range);
  const activePt = hoverIdx !== null && visiblePoints[hoverIdx] ? visiblePoints[hoverIdx] : null;
  const activeBreadth =
    hoverIdx !== null && alignedBreadth[hoverIdx]
      ? alignedBreadth[hoverIdx]
      : alignedBreadth[alignedBreadth.length - 1] ?? null;
  const activeX = hoverIdx !== null ? toX(hoverIdx) : 0;
  const activeY = activePt ? toY(activePt.close) : 0;
  const tooltipW = 258;
  const tooltipH = 94;
  const tooltipX =
    activeX + 12 + tooltipW > w - pad.right ? Math.max(pad.left, activeX - tooltipW - 12) : activeX + 12;
  const tooltipY = Math.max(pad.top, Math.min(pad.top + ph - tooltipH, activeY - tooltipH / 2));

  // Synchronized Breadth SVG dimensions (shares exact pad.left / pad.right for 1:1 X alignment)
  const hb = fit ? Math.max(44, Math.floor(plotSpace * 0.27)) : 172;
  const padB = { top: 14, right: pad.right, bottom: 26, left: pad.left };
  const phB = hb - padB.top - padB.bottom;
  const toYB = (pct: number) => padB.top + ((100 - Math.max(0, Math.min(100, pct))) / 100) * phB;
  const breadthValidPts = alignedBreadth
    .map((b, idx) => (b ? { idx, x: toX(idx), y: toYB(b.pct), b } : null))
    .filter((v): v is { idx: number; x: number; y: number; b: NonNullable<typeof alignedBreadth[number]> } => v !== null);
  const breadthLinePath = breadthValidPts
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`)
    .join(' ');
  const breadthAreaPath =
    breadthValidPts.length >= 2
      ? `${breadthLinePath} L ${breadthValidPts[breadthValidPts.length - 1].x.toFixed(1)} ${toYB(0).toFixed(1)} L ${breadthValidPts[0].x.toFixed(1)} ${toYB(0).toFixed(1)} Z`
      : '';
  const yB20 = toYB(20);
  const yB50 = toYB(50);
  const yB80 = toYB(80);

  // Paired cash-market monthly totals share the price chart date axis.
  const monthlyCashRows = intel.institutionalFlows?.monthlyCashComparison ?? [];
  const flowHistoryStart = monthlyCashRows[0]?.month ?? 'unavailable';
  const flowByYm = new Map<string, (typeof monthlyCashRows)[number]>();
  for (const row of monthlyCashRows) {
    const [mName, yr] = row.month.split(' ');
    const mm = FULL_MONTH_NUM[mName];
    if (mm && yr) flowByYm.set(`${yr}-${mm}`, row);
  }
  const monthSpans: Array<{
    ym: string;
    startIdx: number;
    endIdx: number;
    row: (typeof monthlyCashRows)[number];
  }> = [];
  if (flowByYm.size > 0) {
    let curYm = '';
    let startIdx = 0;
    for (let i = 0; i < visiblePoints.length; i++) {
      const ym = visiblePoints[i].date.slice(0, 7);
      if (ym !== curYm) {
        if (curYm && flowByYm.has(curYm)) {
          monthSpans.push({ ym: curYm, startIdx, endIdx: i - 1, row: flowByYm.get(curYm)! });
        }
        curYm = ym;
        startIdx = i;
      }
    }
    if (curYm && flowByYm.has(curYm)) {
      monthSpans.push({ ym: curYm, startIdx, endIdx: visiblePoints.length - 1, row: flowByYm.get(curYm)! });
    }
  }
  const activeYm = (activePt ?? visiblePoints[visiblePoints.length - 1]).date.slice(0, 7);
  const activeFlow = flowByYm.get(activeYm) ?? null;
  const hf = fit ? Math.max(44, Math.floor(plotSpace * 0.27)) : 160;
  const padF = { top: 14, right: pad.right, bottom: 26, left: pad.left };
  const phF = hf - padF.top - padF.bottom;
  const maxAbsFlow = Math.max(5000, ...monthSpans.map((m) => Math.abs(m.row.combinedNetCr)));
  const zeroYF = padF.top + phF / 2;
  const toYF = (v: number) => zeroYF - (v / maxAbsFlow) * (phF / 2);

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        {!chartsOnly && <div className="terminal-section-header">
          <div>
            <Heading className="rrg-title">{embedded ? 'Price & market phase' : 'Nifty 500 Daily Trend & Automatic Market Phase'}</Heading>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {onOpenStressBreadth && (
              <button type="button" className="watchlist-chip" onClick={onOpenStressBreadth}>
                10Y Breadth &amp; Stress →
              </button>
            )}
            {onOpenIndiaRrg && (
              <button type="button" className="watchlist-chip" onClick={onOpenIndiaRrg}>
                India Sector RRG →
              </button>
            )}
          </div>
        </div>

        }
        <div className="flows-stack">
          {!chartsOnly && <>
          {/* 1. Automatic Phase Detection Banner */}
          <div className={`phase-hero-banner ${curMeta.pillClass}`}>
            <div>
              <div className="regime-kicker">
                Detected Phase ({curMeta.stage}) · As of {formatFullDate(data.latestDate)}
              </div>
              <div className="phase-headline-row">
                <h2 className="regime-headline" style={{ color: curMeta.color }}>
                  {data.currentPhase}
                </h2>
                <span className={`phase-badge ${curMeta.pillClass}`}>
                  {data.phaseStreakDays} trading {data.phaseStreakDays === 1 ? 'day' : 'days'} in phase
                </span>
              </div>
            </div>
          </div>

          {/* 2. 4-Stage Visual Cycle Bar */}
          <div className="phase-stage-strip" role="list" aria-label="4 market cycle stages">
            {STAGE_ORDER.map((stageName) => {
              const meta = PHASE_META[stageName];
              const isActive = data.currentPhase === stageName;
              const pct = ((breakdown[stageName] / visiblePoints.length) * 100).toFixed(0);
              return (
                <div
                  key={stageName}
                  role="listitem"
                  className={`phase-stage-card ${meta.pillClass} ${isActive ? 'is-active' : ''}`}
                >
                  <div className="phase-stage-head">
                    <strong>{stageName}</strong>
                    {isActive && <span className="phase-now-tag">NOW</span>}
                  </div>
                  <div className="phase-stage-sub">{meta.stage}</div>
                  <div className="phase-stage-pct">{pct}% of {range} days</div>
                </div>
              );
            })}
          </div>

          {/* 3. Five Daily Structure Metrics */}
          <div className="phase-kpi-grid">
            <div className="macro-card">
              <span className="macro-group">Latest Close ({formatFullDate(data.latestDate)})</span>
              <div className="macro-val" style={{ marginTop: 4 }}>
                {data.latestClose.toLocaleString('en-IN', { maximumFractionDigits: 1 })}
              </div>
              <span className="macro-units">Nifty 500 Index (INR)</span>
            </div>
            <div className="macro-card">
              <span className="macro-group">200-Day SMA</span>
              <div className="macro-val" style={{ marginTop: 4 }}>
                {data.latestSma200.toLocaleString('en-IN', { maximumFractionDigits: 1 })}
              </div>
              <span className={`macro-delta ${data.latestDist200Pct >= 0 ? 'pos-text' : 'neg-text'}`}>
                {data.latestDist200Pct >= 0 ? '+' : ''}{data.latestDist200Pct.toFixed(2)}% vs 200-DMA
              </span>
            </div>
            <div className="macro-card">
              <span className="macro-group">200-DMA Slope (20D)</span>
              <div className={`macro-val ${data.latestSlope200Pct >= 0 ? 'pos-text' : 'neg-text'}`} style={{ marginTop: 4 }}>
                {data.latestSlope200Pct >= 0 ? '+' : ''}{data.latestSlope200Pct.toFixed(2)}%
              </div>
            </div>
            <div className="macro-card">
              <span className="macro-group">50-Day SMA &amp; 3M Return</span>
              <div className="macro-val" style={{ marginTop: 4 }}>
                {data.latestSma50.toLocaleString('en-IN', { maximumFractionDigits: 1 })}
              </div>
              <span className={`macro-delta ${data.latestRet63Pct >= 0 ? 'pos-text' : 'neg-text'}`}>
                3M Return: {data.latestRet63Pct >= 0 ? '+' : ''}{data.latestRet63Pct.toFixed(2)}%
              </span>
            </div>
            <div className="macro-card">
              <span className="macro-group">Distance from 52W High</span>
              <div className={`macro-val ${data.latestDd52Pct < -5 ? 'neg-text' : 'pos-text'}`} style={{ marginTop: 4 }}>
                {data.latestDd52Pct.toFixed(2)}%
              </div>
            </div>
          </div>

          </>}
          {/* 4. Interactive Daily Price + 200-DMA Chart with Phase Shading */}
          <div ref={compactPanelRef} className="flows-panel connected-plot-panel">
            <div className="breadth-header-bar">
              <div className="breadth-title-group">
                <h3>Nifty 500 Daily Close vs 200-Day SMA ({range})</h3>
                {chartsOnly && <span className="terminal-subtitle">{activePt?.phase ?? data.currentPhase} · {formatFullDate(activePt?.date ?? data.latestDate)}</span>}
              </div>
              <div className="breadth-controls">
                <button
                  type="button"
                  className={`watchlist-chip ${showSma50 ? 'active-chip' : ''}`}
                  onClick={() => setShowSma50((v) => !v)}
                >
                  50-DMA {showSma50 ? 'On' : 'Off'}
                </button>
                <div className="currency-toggle" role="group" aria-label="Nifty 500 phase chart timeframe">
                  {(['6M', '1Y', '2Y', '5Y', '10Y'] as PhaseRange[]).map((r) => (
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
              </div>
            </div>

            <svg
              viewBox={`0 0 ${w} ${h}`}
              className="breadth-svg"
              style={{ marginTop: 10, maxHeight: 'none', height: fit ? h : 'auto', flexShrink: 0 }}
              role="img"
              aria-label={`Nifty 500 daily price and 200-day SMA with detected market phases over ${range}`}
              onMouseLeave={() => { if (!onCursorDateChange) setHoverIdx(null); }}
            >
              {/* Contiguous Phase Background Bands + Crisp Top Timeline Ribbon */}
              {phaseSpans.map((sp) => {
                const x1 = sp.startIdx === 0 ? pad.left : (toX(sp.startIdx - 1) + toX(sp.startIdx)) / 2;
                const x2 =
                  sp.endIdx === visiblePoints.length - 1
                    ? pad.left + pw
                    : (toX(sp.endIdx) + toX(sp.endIdx + 1)) / 2;
                const bw = Math.max(1, x2 - x1);
                return (
                  <g key={`${sp.startIdx}-${sp.phase}`}>
                    <rect
                      x={x1}
                      y={pad.top}
                      width={bw}
                      height={ph}
                      fill={PHASE_META[sp.phase].bandFill}
                    />
                    <rect
                      x={x1}
                      y={pad.top - 7}
                      width={bw}
                      height={5}
                      fill={PHASE_META[sp.phase].ribbonColor}
                    />
                  </g>
                );
              })}

              {/* Horizontal Gridlines */}
              {yTicks.map((tick) => (
                <g key={tick}>
                  <line
                    x1={pad.left}
                    x2={w - pad.right}
                    y1={toY(tick)}
                    y2={toY(tick)}
                    stroke="#cbd5e1"
                    strokeOpacity={0.7}
                    strokeDasharray="4 4"
                  />
                  <text x={pad.left - 8} y={toY(tick) + 4} textAnchor="end" fontSize="11" fill="#64748b">
                    {tick.toLocaleString('en-IN')}
                  </text>
                </g>
              ))}

              {/* X-Axis Ticks */}
              {xTicks.map((t) => (
                <g key={`${t.idx}-${t.label}`}>
                  <line x1={toX(t.idx)} x2={toX(t.idx)} y1={pad.top + ph} y2={pad.top + ph + 5} stroke="#94a3b8" />
                  <text x={toX(t.idx)} y={h - 10} textAnchor="middle" fontSize="11" fill="#64748b">
                    {t.label}
                  </text>
                </g>
              ))}

              {/* Optional 50-Day SMA (Cyan Dashed) */}
              {showSma50 && (
                <path
                  d={sma50Path}
                  fill="none"
                  stroke="#0891b2"
                  strokeWidth={1.65}
                  strokeDasharray="5 3"
                  opacity={0.9}
                />
              )}

              {/* 200-Day SMA (Vivid Violet — sharp contrast vs all 4 background bands) */}
              <path
                d={sma200Path}
                fill="none"
                stroke="#7c3aed"
                strokeWidth={2.5}
                strokeLinejoin="round"
                strokeLinecap="round"
              />

              {/* Nifty 500 Daily Close */}
              <path
                d={closePath}
                fill="none"
                stroke="var(--text-primary)"
                strokeWidth={range === '10Y' ? 1.7 : 2.1}
                strokeLinejoin="round"
                strokeLinecap="round"
              />

              {/* Interactive Hover Crosshair */}
              {activePt && (
                <g pointerEvents="none">
                  <line
                    x1={activeX}
                    x2={activeX}
                    y1={pad.top}
                    y2={pad.top + ph}
                    stroke="#64748b"
                    strokeDasharray="3 3"
                  />
                  <circle
                    cx={activeX}
                    cy={activeY}
                    r={4.5}
                    fill={PHASE_META[activePt.phase].color}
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
                  <text x={tooltipX + 10} y={tooltipY + 17} fontSize="11" fontWeight="700" fill="#f8fafc">
                    {formatFullDate(activePt.date)} · {activePt.phase}
                  </text>
                  <text x={tooltipX + 10} y={tooltipY + 35} fontSize="11" fill="#e2e8f0">
                    Close: {activePt.close.toLocaleString('en-IN')} ({activePt.dist200Pct >= 0 ? '+' : ''}{activePt.dist200Pct.toFixed(1)}% vs 200D)
                  </text>
                  <text x={tooltipX + 10} y={tooltipY + 51} fontSize="11" fill="#c4b5fd">
                    200-DMA: {activePt.sma200.toLocaleString('en-IN')} (Slope {activePt.slope200Pct >= 0 ? '+' : ''}{activePt.slope200Pct.toFixed(2)}%)
                  </text>
                  <text x={tooltipX + 10} y={tooltipY + 67} fontSize="10" fill="#cbd5e1">
                    52W High Dist: {activePt.dd52Pct.toFixed(1)}% · 3M: {activePt.ret63Pct >= 0 ? '+' : ''}{activePt.ret63Pct.toFixed(1)}%
                  </text>
                  <text x={tooltipX + 10} y={tooltipY + 83} fontSize="10.5" fontWeight="600" fill="#93c5fd">
                    {showBreadth ? `>200D Breadth: ${activeBreadth ? `${activeBreadth.pct.toFixed(1)}% (${activeBreadth.aboveCount}/${activeBreadth.evaluatedCount})` : 'N/A'}` : ''}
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

            {/* Synchronized Nifty 500 >200-DMA Breadth Chart */}
            {showBreadth && breadthValidPts.length > 0 && (
              <div id={embedded ? 'overview-breadth' : undefined} className="phase-synced-breadth" style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border-subtle)' }}>
                <div className="risk-breadth-head" style={{ marginBottom: 6 }}>
                  <div>
                    <strong style={{ fontSize: 13.5 }}>{breadthNames[breadthIndex]} &gt;200-DMA Breadth</strong>
                    {onCursorDateChange && <label className="connected-breadth-picker">
                      <span className="sr-only">Breadth index</span>
                      <select aria-label="Breadth index" value={breadthIndex} onChange={(event) => setBreadthIndex(event.target.value as typeof breadthIndex)}>
                        {Object.entries(breadthNames).filter(([key]) => Boolean(intel.marketRisk.breadth.byIndex?.[key as typeof breadthIndex])).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
                      </select>
                    </label>}
                    <span className="terminal-subtitle" style={{ marginLeft: 8 }}>
                      {activeBreadth ? formatFullDate(activeBreadth.date) : 'Unavailable'}
                    </span>
                  </div>
                  <div className="risk-breadth-readout">
                    {activeBreadth ? (
                      <>
                        <strong style={{ fontSize: 13.5 }}>{activeBreadth.pct.toFixed(1)}%</strong>
                        <span className="terminal-subtitle">
                          ({activeBreadth.aboveCount} / {activeBreadth.evaluatedCount} stocks &gt;200D)
                        </span>
                        <span
                          className={`quadrant-badge ${
                            activeBreadth.pct < 20
                              ? 'badge-leading'
                              : activeBreadth.pct < 40
                                ? 'badge-lagging'
                                : activeBreadth.pct < 60
                                  ? 'badge-weakening'
                                  : 'badge-leading'
                          }`}
                        >
                          {activeBreadth.pct < 20
                            ? 'Deep Oversold'
                            : activeBreadth.pct < 40
                              ? 'Weak'
                              : activeBreadth.pct < 60
                                ? 'Neutral'
                                : activeBreadth.pct < 80
                                  ? 'Healthy'
                                  : 'Extended'}
                        </span>
                      </>
                    ) : (
                      <span className="terminal-subtitle">Unavailable for selected date</span>
                    )}
                  </div>
                </div>

                <svg
                  viewBox={`0 0 ${w} ${hb}`}
                  className="breadth-svg"
                  style={{ maxHeight: 'none', height: fit ? hb : 'auto', flexShrink: 0 }}
                  role="img"
                  aria-label={`Synchronized ${breadthNames[breadthIndex]} >200-DMA breadth over ${range}`}
                  onMouseLeave={() => { if (!onCursorDateChange) setHoverIdx(null); }}
                >
                  <defs>
                    <linearGradient id="phase-breadth-area-grad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#0d6efd" stopOpacity="0.22" />
                      <stop offset="100%" stopColor="#0d6efd" stopOpacity="0.02" />
                    </linearGradient>
                  </defs>

                  {/* >80% Extended Zone */}
                  <rect x={padB.left} y={padB.top} width={pw} height={Math.max(0, yB80 - padB.top)} fill="rgba(245, 158, 11, 0.10)" />
                  <line x1={padB.left} x2={w - padB.right} y1={yB80} y2={yB80} stroke="#d97706" strokeDasharray="4 4" strokeWidth={1.1} />
                  <text x={w - padB.right - 6} y={yB80 - 4} textAnchor="end" fontSize="10" fontWeight="700" fill="#d97706">
                    &gt;80% Extended
                  </text>

                  {/* <20% Deep Oversold Zone */}
                  <rect x={padB.left} y={yB20} width={pw} height={Math.max(0, toYB(0) - yB20)} fill="rgba(16, 185, 129, 0.13)" />
                  <line x1={padB.left} x2={w - padB.right} y1={yB20} y2={yB20} stroke="#059669" strokeDasharray="5 3" strokeWidth={1.2} />
                  <text x={w - padB.right - 6} y={yB20 + 13} textAnchor="end" fontSize="10" fontWeight="700" fill="#059669">
                    &lt;20% Deep Oversold
                  </text>

                  {/* 50% Midline & Baseline */}
                  <line x1={padB.left} x2={w - padB.right} y1={yB50} y2={yB50} stroke="var(--chart-axis)" strokeDasharray="3 4" strokeWidth={0.9} opacity={0.65} />
                  <line x1={padB.left} x2={w - padB.right} y1={toYB(0)} y2={toYB(0)} stroke="var(--border-subtle)" strokeWidth={1} />

                  {/* Y-axis Ticks */}
                  <text x={padB.left - 8} y={toYB(100) + 4} textAnchor="end" fontSize="10" fill="#64748b">100%</text>
                  <text x={padB.left - 8} y={yB80 + 3.5} textAnchor="end" fontSize="10" fontWeight="600" fill="#d97706">80%</text>
                  <text x={padB.left - 8} y={yB50 + 3.5} textAnchor="end" fontSize="10" fill="#64748b">50%</text>
                  <text x={padB.left - 8} y={yB20 + 3.5} textAnchor="end" fontSize="10" fontWeight="600" fill="#059669">20%</text>
                  <text x={padB.left - 8} y={toYB(0) + 3} textAnchor="end" fontSize="10" fill="#64748b">0%</text>

                  {/* Shared X-Axis Ticks */}
                  {xTicks.map((t) => (
                    <g key={`bx-${t.idx}-${t.label}`}>
                      <line x1={toX(t.idx)} x2={toX(t.idx)} y1={toYB(0)} y2={toYB(0) + 4} stroke="#94a3b8" />
                      <text x={toX(t.idx)} y={hb - 6} textAnchor="middle" fontSize="10.5" fill="#64748b">
                        {t.label}
                      </text>
                    </g>
                  ))}

                  {/* Breadth Area + Line */}
                  {breadthAreaPath && <path d={breadthAreaPath} fill="url(#phase-breadth-area-grad)" />}
                  {breadthLinePath && (
                    <path d={breadthLinePath} fill="none" stroke="#0d6efd" strokeWidth={1.9} strokeLinejoin="round" strokeLinecap="round" />
                  )}

                  {/* Synced Hover Crosshair */}
                  {activePt && (
                    <g pointerEvents="none">
                      <line x1={activeX} x2={activeX} y1={padB.top} y2={toYB(0)} stroke="#64748b" strokeDasharray="3 3" />
                      {activeBreadth && (
                        <>
                          <circle cx={activeX} cy={toYB(activeBreadth.pct)} r={7} fill="#0d6efd" fillOpacity={0.2} />
                          <circle cx={activeX} cy={toYB(activeBreadth.pct)} r={4} fill="#0d6efd" stroke="var(--bg-card)" strokeWidth={1.6} />
                        </>
                      )}
                    </g>
                  )}

                  <rect
                    x={padB.left}
                    y={padB.top}
                    width={pw}
                    height={phB}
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
              </div>
            )}

            {/* 3. Synchronized Combined Net FPI + DII Cash Equity Flow (Monthly) */}
            {showFlows && monthSpans.length > 0 && (
              <div id={embedded ? 'overview-flows' : undefined} className="phase-synced-flows" style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border-subtle)' }}>
                <div className="risk-breadth-head" style={{ marginBottom: 6, flexWrap: 'wrap', gap: 8 }}>
                  <div>
                    <strong style={{ fontSize: 13.5 }}>Combined Net Cash Equity Flow: FPI + DII (Synced Monthly)</strong>
                    <span className="terminal-subtitle" style={{ marginLeft: 8 }}>
                      {activeFlow ? `${activeFlow.month}${activeFlow.isPartial ? ' (MTD)' : ''}` : 'Excludes F&O & Debt'}
                    </span>
                  </div>
                  <div className="risk-breadth-readout" style={{ flexWrap: 'wrap' }}>
                    {activeFlow ? (
                      <>
                        <span className="terminal-subtitle">
                          FPI:{' '}
                          <strong className={activeFlow.fiiNetCr >= 0 ? 'pos-text' : 'neg-text'}>
                            {formatCroreSigned(activeFlow.fiiNetCr)} Cr
                          </strong>
                        </span>
                        <span className="terminal-subtitle">
                          DII:{' '}
                          <strong className={activeFlow.diiNetCr >= 0 ? 'pos-text' : 'neg-text'}>
                            {formatCroreSigned(activeFlow.diiNetCr)} Cr
                          </strong>
                        </span>
                        <strong style={{ fontSize: 13.5 }} className={activeFlow.combinedNetCr >= 0 ? 'pos-text' : 'neg-text'}>
                          Net: {formatCroreSigned(activeFlow.combinedNetCr)} Cr
                        </strong>
                        <span className={`quadrant-badge ${activeFlow.combinedNetCr >= 0 ? 'badge-leading' : 'badge-lagging'}`}>
                          {activeFlow.combinedNetCr >= 0 ? 'Net Addition' : 'Net Removal'}
                        </span>
                      </>
                    ) : (
                      <span className="terminal-subtitle">No cash-flow data for this month</span>
                    )}
                  </div>
                </div>

                <svg
                  viewBox={`0 0 ${w} ${hf}`}
                  className="breadth-svg"
                  style={{ maxHeight: 'none', height: fit ? hf : 'auto', flexShrink: 0 }}
                  role="img"
                  aria-label={`Synchronized combined net FPI plus DII cash equity flows over ${range}`}
                  onMouseLeave={() => { if (!onCursorDateChange) setHoverIdx(null); }}
                >
                  <line x1={padF.left} x2={w - padF.right} y1={padF.top} y2={padF.top} stroke="var(--border-subtle)" strokeDasharray="3 3" />
                  <line x1={padF.left} x2={w - padF.right} y1={zeroYF} y2={zeroYF} stroke="var(--chart-axis)" strokeWidth={1.1} />
                  <line x1={padF.left} x2={w - padF.right} y1={padF.top + phF} y2={padF.top + phF} stroke="var(--border-subtle)" strokeDasharray="3 3" />

                  <text x={padF.left - 8} y={padF.top + 4} textAnchor="end" fontSize="10" fill="#059669">
                    {formatCroreSigned(maxAbsFlow)}
                  </text>
                  <text x={padF.left - 8} y={zeroYF + 3.5} textAnchor="end" fontSize="10" fill="#64748b">
                    0
                  </text>
                  <text x={padF.left - 8} y={padF.top + phF + 3} textAnchor="end" fontSize="10" fill="#dc2626">
                    {formatCroreSigned(-maxAbsFlow)}
                  </text>

                  {monthSpans[0].startIdx > 10 && (
                    <text x={padF.left + 10} y={zeroYF - 8} fontSize="10.5" fill="var(--text-muted)">
                      Cash-flow history starts {flowHistoryStart}
                    </text>
                  )}

                  {monthSpans.map((sp) => {
                    const x1 = toX(sp.startIdx);
                    const x2 = toX(sp.endIdx);
                    const bw = Math.max(1, x2 - x1 - 1);
                    const bx = x1 + 1;
                    const yVal = toYF(sp.row.combinedNetCr);
                    const isPos = sp.row.combinedNetCr >= 0;
                    const isHoveredMonth = sp.ym === activeYm && activePt !== null;
                    return (
                      <rect
                        key={sp.ym}
                        x={bx}
                        y={Math.min(zeroYF, yVal)}
                        width={bw}
                        height={Math.max(2, Math.abs(yVal - zeroYF))}
                        rx={2}
                        fill={isPos ? '#10b981' : '#ef4444'}
                        fillOpacity={isHoveredMonth ? 1 : 0.82}
                        stroke={isHoveredMonth ? 'var(--text-primary)' : 'none'}
                        strokeWidth={isHoveredMonth ? 1 : 0}
                      >
                        <title>{`${sp.row.month}${sp.row.isPartial ? ' (MTD)' : ''}\nFPI Net: ${formatCroreSigned(sp.row.fiiNetCr)} Cr\nDII Net: ${formatCroreSigned(sp.row.diiNetCr)} Cr\nCombined (FPI + DII): ${formatCroreSigned(sp.row.combinedNetCr)} Cr`}</title>
                      </rect>
                    );
                  })}

                  {/* Shared X-Axis Ticks */}
                  {xTicks.map((t) => (
                    <g key={`fx-${t.idx}-${t.label}`}>
                      <line x1={toX(t.idx)} x2={toX(t.idx)} y1={padF.top + phF} y2={padF.top + phF + 4} stroke="#94a3b8" />
                      <text x={toX(t.idx)} y={hf - 6} textAnchor="middle" fontSize="10.5" fill="#64748b">
                        {t.label}
                      </text>
                    </g>
                  ))}

                  {/* Synced Hover Crosshair */}
                  {activePt && (
                    <line x1={activeX} x2={activeX} y1={padF.top} y2={padF.top + phF} stroke="#64748b" strokeDasharray="3 3" pointerEvents="none" />
                  )}

                  <rect
                    x={padF.left}
                    y={padF.top}
                    width={pw}
                    height={phF}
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
              </div>
            )}

            <div className="breadth-legend" style={{ marginTop: 10 }}>
              <span className="breadth-legend-item">
                <span className="breadth-legend-swatch" style={{ background: '#090d16' }} />
                Nifty 500 Close
              </span>
              <span className="breadth-legend-item">
                <span className="breadth-legend-swatch" style={{ background: '#7c3aed' }} />
                200-Day SMA
              </span>
              {showSma50 && (
                <span className="breadth-legend-item">
                  <span className="breadth-legend-swatch" style={{ background: '#0891b2' }} />
                  50-Day SMA
                </span>
              )}
              {STAGE_ORDER.map((nm) => (
                <span key={nm} className="breadth-legend-item">
                  <span
                    className="breadth-legend-swatch"
                    style={{
                      width: 14,
                      height: 11,
                      background: PHASE_META[nm].bandFill,
                      borderTop: `3px solid ${PHASE_META[nm].ribbonColor}`,
                      borderLeft: `1px solid ${PHASE_META[nm].ribbonColor}`,
                      borderRight: `1px solid ${PHASE_META[nm].ribbonColor}`,
                      borderBottom: `1px solid ${PHASE_META[nm].ribbonColor}`,
                    }}
                  />
                  {nm}
                </span>
              ))}
            </div>

            {!chartsOnly && <p className="breadth-footnote">
              Rule-based transparent classifier (price vs 200-Day SMA, 20D slope, 50-DMA trend, 3M momentum, and 52W drawdown; zero look-ahead). Source: {data.source}.
            </p>}
          </div>
        </div>
      </div>
    </div>
  );
};
