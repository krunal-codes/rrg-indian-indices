import { formatDisplayDate } from '../data/displayDate';
import React, { useMemo, useRef, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import type { RrgInstrument, RrgPoint, Timeframe } from '../types/rrg';
import { getQuadrant, pickReferenceEndDate, resolveSeriesWindow } from '../types/rrg';

interface RrgChartProps {
  instruments: RrgInstrument[];
  visibleIds: Set<string>;
  timeframe: Timeframe;
  windowEndIndex: number;
  tailLength: number;
  svgRef: React.RefObject<SVGSVGElement | null>;
  renderTooltipExtra?: (instrument: RrgInstrument, point: RrgPoint) => React.ReactNode;
  onSelectInstrument?: (instrumentId: string) => void;
  selectedId?: string | null;
  pinnedIds?: Set<string>;
  /** Pin (100, 100) dead-center with a stable symmetric scale for radar-style replay. */
  symmetricBounds?: boolean;
  /** Draw concentric data-space distance rings (e.g. [2, 5, 8]) around (100, 100). */
  convictionRings?: number[];
}

interface HoveredPoint {
  instrument: RrgInstrument;
  point: RrgPoint;
  cx: number;
  cy: number;
}

interface ZoomBounds {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
}

const CHART_WIDTH = 860;
const CHART_HEIGHT = 560;
const MARGIN = { top: 24, right: 24, bottom: 56, left: 64 };
const PLOT_W = CHART_WIDTH - MARGIN.left - MARGIN.right;
const PLOT_H = CHART_HEIGHT - MARGIN.top - MARGIN.bottom;

/**
 * Converts a sequence of (x, y) coordinates into a smooth Catmull-Rom SVG cubic Bezier path.
 */
function toSmoothSplinePath(pts: Array<{ x: number; y: number }>): string {
  if (pts.length === 0) return '';
  if (pts.length === 1) return `M ${pts[0].x} ${pts[0].y}`;
  if (pts.length === 2) return `M ${pts[0].x} ${pts[0].y} L ${pts[1].x} ${pts[1].y}`;

  let d = `M ${pts[0].x.toFixed(2)} ${pts[0].y.toFixed(2)}`;
  const tension = 0.25;

  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[Math.min(pts.length - 1, i + 2)];

    const cp1x = p1.x + (p2.x - p0.x) * tension;
    const cp1y = p1.y + (p2.y - p0.y) * tension;
    const cp2x = p2.x - (p3.x - p1.x) * tension;
    const cp2y = p2.y - (p3.y - p1.y) * tension;

    d += ` C ${cp1x.toFixed(2)} ${cp1y.toFixed(2)}, ${cp2x.toFixed(2)} ${cp2y.toFixed(2)}, ${p2.x.toFixed(2)} ${p2.y.toFixed(2)}`;
  }

  return d;
}

function generateTicks(min: number, max: number, step: number): number[] {
  const start = Math.ceil(min / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= max + 1e-6; v += step) {
    ticks.push(Number(v.toFixed(2)));
  }
  return ticks;
}

const NICE_STEPS = [0.25, 0.5, 1, 1.5, 2, 2.5, 5, 10];

function pickTickStep(span: number, plotPx: number, targetCellPx = 56): number {
  let bestStep = NICE_STEPS[0];
  let bestDiff = Infinity;
  for (const step of NICE_STEPS) {
    const cellPx = plotPx / (span / step);
    // Avoid overly crowded (< 34px) or overly sparse (> 92px) grid boxes
    const penalty = cellPx < 34 || cellPx > 92 ? 100 : 0;
    const diff = Math.abs(cellPx - targetCellPx) + penalty;
    if (diff < bestDiff) {
      bestDiff = diff;
      bestStep = step;
    }
  }
  return bestStep;
}

function resolveLabelPositions(
  heads: Array<{ id: string; x: number; y: number; text: string }>,
): Record<string, { x: number; y: number }> {
  const boxes = heads.map((h) => ({
    id: h.id,
    x: Math.max(MARGIN.left + 32, Math.min(MARGIN.left + PLOT_W - 32, h.x)),
    y: Math.max(MARGIN.top + 16, Math.min(MARGIN.top + PLOT_H - 8, h.y - 11)),
    w: Math.max(44, h.text.length * 6.4 + 10),
    h: 15,
  }));
  for (let pass = 0; pass < 8; pass++) {
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i];
        const b = boxes[j];
        const overlapX = Math.abs(a.x - b.x) < (a.w + b.w) * 0.5;
        const overlapY = Math.abs(a.y - b.y) < (a.h + b.h) * 0.52;
        if (overlapX && overlapY) {
          const pushY = a.y <= b.y ? -7 : 7;
          a.y = Math.max(MARGIN.top + 14, Math.min(MARGIN.top + PLOT_H - 8, a.y + pushY));
          b.y = Math.max(MARGIN.top + 14, Math.min(MARGIN.top + PLOT_H - 8, b.y - pushY));
        }
      }
    }
  }
  const out: Record<string, { x: number; y: number }> = {};
  for (const b of boxes) out[b.id] = { x: b.x, y: b.y };
  return out;
}

export const RrgChart: React.FC<RrgChartProps> = ({
  instruments,
  visibleIds,
  timeframe,
  windowEndIndex,
  tailLength,
  svgRef,
  renderTooltipExtra,
  onSelectInstrument,
  selectedId,
  pinnedIds,
  symmetricBounds = false,
  convictionRings,
}) => {
  const [hovered, setHovered] = useState<HoveredPoint | null>(null);
  const [zoom, setZoom] = useState<ZoomBounds | null>(null);
  const [dragBox, setDragBox] = useState<{
    startX: number;
    startY: number;
    currX: number;
    currY: number;
  } | null>(null);

  const containerRef = useRef<HTMLDivElement>(null);

  const visibleSeries = useMemo(() => {
    const refEndDate = pickReferenceEndDate(instruments, timeframe, windowEndIndex);

    return instruments
      .filter((inst) => visibleIds.has(inst.id))
      .map((inst) => {
        const { slice } = resolveSeriesWindow(
          inst.series[timeframe],
          windowEndIndex,
          tailLength,
          refEndDate,
        );
        return { instrument: inst, points: slice };
      })
      .filter((s) => s.points.length > 0);
  }, [instruments, visibleIds, timeframe, windowEndIndex, tailLength]);

  const autoBounds = useMemo<ZoomBounds>(() => {
    if (symmetricBounds) {
      let halfX = 11;
      let halfY = 7;
      const allPts = visibleSeries.flatMap((s) => s.points);
      if (allPts.length > 0) {
        const maxDx = Math.max(...allPts.map((p) => Math.abs(p.rsRatio - 100)));
        const maxDy = Math.max(...allPts.map((p) => Math.abs(p.rsMomentum - 100)));
        halfX = Math.max(11, Math.ceil((maxDx + 1.2) * 2) / 2);
        halfY = Math.max(7, Math.ceil((maxDy + 0.9) * 2) / 2);
      }
      return {
        minX: 100 - halfX,
        maxX: 100 + halfX,
        minY: 100 - halfY,
        maxY: 100 + halfY,
      };
    }

    let minX = 93.5;
    let maxX = 108;
    let minY = 95;
    let maxY = 103.5;

    const allPts = visibleSeries.flatMap((s) => s.points);
    if (allPts.length > 0) {
      const xs = allPts.map((p) => p.rsRatio);
      const ys = allPts.map((p) => p.rsMomentum);
      const dataMinX = Math.min(...xs, 99);
      const dataMaxX = Math.max(...xs, 101);
      const dataMinY = Math.min(...ys, 99);
      const dataMaxY = Math.max(...ys, 101);

      const spanX = Math.max(1, dataMaxX - dataMinX);
      const spanY = Math.max(1, dataMaxY - dataMinY);
      const padX = Math.max(1.5, spanX * 0.08);
      const padY = Math.max(1.5, spanY * 0.08);

      minX = Math.floor((dataMinX - padX) * 2) / 2;
      maxX = Math.ceil((dataMaxX + padX) * 2) / 2;
      minY = Math.floor((dataMinY - padY) * 2) / 2;
      maxY = Math.ceil((dataMaxY + padY) * 2) / 2;

      // Ensure comfortable minimum span around 100,100
      minX = Math.min(minX, 93.5);
      maxX = Math.max(maxX, 108);
      minY = Math.min(minY, 95);
      maxY = Math.max(maxY, 103.5);
    }

    return { minX, maxX, minY, maxY };
  }, [visibleSeries, symmetricBounds]);

  const bounds = zoom ?? autoBounds;

  const scaleX = (val: number) =>
    MARGIN.left + ((val - bounds.minX) / (bounds.maxX - bounds.minX)) * PLOT_W;

  const scaleY = (val: number) =>
    MARGIN.top + PLOT_H - ((val - bounds.minY) / (bounds.maxY - bounds.minY)) * PLOT_H;

  const invertX = (px: number) =>
    bounds.minX + ((px - MARGIN.left) / PLOT_W) * (bounds.maxX - bounds.minX);

  const invertY = (py: number) =>
    bounds.minY + ((MARGIN.top + PLOT_H - py) / PLOT_H) * (bounds.maxY - bounds.minY);

  const centerX = Math.min(Math.max(scaleX(100), MARGIN.left), MARGIN.left + PLOT_W);
  const centerY = Math.min(Math.max(scaleY(100), MARGIN.top), MARGIN.top + PLOT_H);

  const xStep = pickTickStep(bounds.maxX - bounds.minX, PLOT_W, 36);
  const xCellPx = PLOT_W / ((bounds.maxX - bounds.minX) / xStep);
  const yStep = pickTickStep(bounds.maxY - bounds.minY, PLOT_H, xCellPx);
  const xTicks = generateTicks(bounds.minX, bounds.maxX, xStep);
  const yTicks = generateTicks(bounds.minY, bounds.maxY, yStep);

  const getSvgCoords = (e: React.MouseEvent<SVGSVGElement>) => {
    const svg = svgRef.current;
    if (!svg) return { x: 0, y: 0 };
    const rect = svg.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) / rect.width) * CHART_WIDTH,
      y: ((e.clientY - rect.top) / rect.height) * CHART_HEIGHT,
    };
  };

  const handleMouseDown = (e: React.MouseEvent<SVGSVGElement>) => {
    const { x, y } = getSvgCoords(e);
    if (
      x >= MARGIN.left &&
      x <= MARGIN.left + PLOT_W &&
      y >= MARGIN.top &&
      y <= MARGIN.top + PLOT_H
    ) {
      setDragBox({ startX: x, startY: y, currX: x, currY: y });
    }
  };

  const handleMouseMove = (e: React.MouseEvent<SVGSVGElement>) => {
    if (!dragBox) return;
    const { x, y } = getSvgCoords(e);
    const clampedX = Math.min(Math.max(x, MARGIN.left), MARGIN.left + PLOT_W);
    const clampedY = Math.min(Math.max(y, MARGIN.top), MARGIN.top + PLOT_H);
    setDragBox((prev) => (prev ? { ...prev, currX: clampedX, currY: clampedY } : null));
  };

  const handleMouseUp = () => {
    if (!dragBox) return;
    const dx = Math.abs(dragBox.currX - dragBox.startX);
    const dy = Math.abs(dragBox.currY - dragBox.startY);
    if (dx > 18 && dy > 18) {
      const x1 = invertX(Math.min(dragBox.startX, dragBox.currX));
      const x2 = invertX(Math.max(dragBox.startX, dragBox.currX));
      const y1 = invertY(Math.max(dragBox.startY, dragBox.currY));
      const y2 = invertY(Math.min(dragBox.startY, dragBox.currY));
      setZoom({
        minX: Number(x1.toFixed(2)),
        maxX: Number(x2.toFixed(2)),
        minY: Number(y1.toFixed(2)),
        maxY: Number(y2.toFixed(2)),
      });
    }
    setDragBox(null);
  };

  const clipId = 'rrg-plot-clip';

  return (
    <div ref={containerRef} className="rrg-chart-wrap">
      {zoom && (
        <button
          type="button"
          className="reset-zoom-btn"
          onClick={() => setZoom(null)}
        >
          <RotateCcw size={13} />
          Reset zoom
        </button>
      )}

      <svg
        ref={svgRef}
        viewBox={`0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`}
        className="rrg-svg"
        role="img"
        aria-label="Relative Rotation Graph scatter spline chart"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={() => {
          setDragBox(null);
          setHovered(null);
        }}
      >
        <defs>
          <clipPath id={clipId}>
            <rect x={MARGIN.left} y={MARGIN.top} width={PLOT_W} height={PLOT_H} />
          </clipPath>
        </defs>

        {/* Chart background */}
        <rect x={0} y={0} width={CHART_WIDTH} height={CHART_HEIGHT} fill="var(--bg-card)" />

        {/* Quadrant background fills clipped to plot area */}
        <g clipPath={`url(#${clipId})`}>
          {/* Improving (Top-Left) */}
          <rect
            x={MARGIN.left}
            y={MARGIN.top}
            width={Math.max(0, centerX - MARGIN.left)}
            height={Math.max(0, centerY - MARGIN.top)}
            fill="var(--sem-improving-bg)"
          />
          {/* Leading (Top-Right) */}
          <rect
            x={centerX}
            y={MARGIN.top}
            width={Math.max(0, MARGIN.left + PLOT_W - centerX)}
            height={Math.max(0, centerY - MARGIN.top)}
            fill="var(--sem-leading-bg)"
          />
          {/* Lagging (Bottom-Left) */}
          <rect
            x={MARGIN.left}
            y={centerY}
            width={Math.max(0, centerX - MARGIN.left)}
            height={Math.max(0, MARGIN.top + PLOT_H - centerY)}
            fill="var(--sem-lagging-bg)"
          />
          {/* Weakening (Bottom-Right) */}
          <rect
            x={centerX}
            y={centerY}
            width={Math.max(0, MARGIN.left + PLOT_W - centerX)}
            height={Math.max(0, MARGIN.top + PLOT_H - centerY)}
            fill="var(--sem-weakening-bg)"
          />

          {/* Gridlines */}
          {xTicks.map((t) => {
            const x = scaleX(t);
            return (
              <line
                key={`gx-${t}`}
                x1={x}
                y1={MARGIN.top}
                x2={x}
                y2={MARGIN.top + PLOT_H}
                stroke="var(--chart-grid)"
                strokeWidth={0.75}
              />
            );
          })}
          {yTicks.map((t) => {
            const y = scaleY(t);
            return (
              <line
                key={`gy-${t}`}
                x1={MARGIN.left}
                y1={y}
                x2={MARGIN.left + PLOT_W}
                y2={y}
                stroke="var(--chart-grid)"
                strokeWidth={0.75}
              />
            );
          })}

          {/* Center (100, 100) reference axes */}
          <line
            x1={centerX}
            y1={MARGIN.top}
            x2={centerX}
            y2={MARGIN.top + PLOT_H}
            stroke="var(--chart-axis)"
            strokeWidth={1.1}
          />
          <line
            x1={MARGIN.left}
            y1={centerY}
            x2={MARGIN.left + PLOT_W}
            y2={centerY}
            stroke="var(--chart-axis)"
            strokeWidth={1.1}
          />

          {/* Concentric Conviction Rings around (100, 100) */}
          {convictionRings && convictionRings.length > 0 && (() => {
            const pxPerUnitX = PLOT_W / (bounds.maxX - bounds.minX);
            const pxPerUnitY = PLOT_H / (bounds.maxY - bounds.minY);
            const sortedRings = [...convictionRings].sort((a, b) => b - a);
            const minRing = sortedRings[sortedRings.length - 1];
            return (
              <g className="rrg-conviction-rings" pointerEvents="none">
                {sortedRings.map((r) => {
                  const rx = r * pxPerUnitX;
                  const ry = r * pxPerUnitY;
                  const isInner = r === minRing;
                  return (
                    <g key={`ring-${r}`}>
                      <ellipse
                        cx={centerX}
                        cy={centerY}
                        rx={rx}
                        ry={ry}
                        fill={isInner ? 'rgba(148, 163, 184, 0.09)' : 'none'}
                        stroke="var(--chart-axis)"
                        strokeOpacity={isInner ? 0.55 : 0.35}
                        strokeWidth={isInner ? 1.1 : 0.9}
                        strokeDasharray="3 3"
                      />
                      <text
                        x={centerX + 4}
                        y={Math.max(MARGIN.top + 10, centerY - ry + 11)}
                        fontSize="9.5"
                        fontWeight="600"
                        fill="var(--text-muted)"
                        opacity={0.78}
                      >
                        {isInner ? `Neutral r≤${r}` : `r=${r}`}
                      </text>
                    </g>
                  );
                })}
              </g>
            );
          })()}

          {/* Radial tether from (100, 100) to hovered point */}
          {convictionRings && hovered && (
            <line
              x1={centerX}
              y1={centerY}
              x2={hovered.cx}
              y2={hovered.cy}
              stroke={hovered.instrument.color}
              strokeWidth={1.25}
              strokeDasharray="4 3"
              opacity={0.65}
              pointerEvents="none"
            />
          )}

          {/* Quadrant corner labels */}
          <text x={MARGIN.left + 12} y={MARGIN.top + 22} className="quadrant-label q-improving">
            Improving
          </text>
          <text
            x={MARGIN.left + PLOT_W - 12}
            y={MARGIN.top + 22}
            textAnchor="end"
            className="quadrant-label q-leading"
          >
            Leading
          </text>
          <text
            x={MARGIN.left + 12}
            y={MARGIN.top + PLOT_H - 12}
            className="quadrant-label q-lagging"
          >
            Lagging
          </text>
          <text
            x={MARGIN.left + PLOT_W - 12}
            y={MARGIN.top + PLOT_H - 12}
            textAnchor="end"
            className="quadrant-label q-weakening"
          >
            Weakening
          </text>

          {/* Subtle Watermark */}
          <g opacity={0.32} pointerEvents="none">
            <text
              x={MARGIN.left + PLOT_W / 2}
              y={MARGIN.top - 10}
              textAnchor="middle"
              fontSize="11"
              fontWeight="500"
              fill="#94a3b8"
            >
              RRG-Style Relative Strength · Think Globally, Invest Locally
            </text>
          </g>

          {/* RRG Series Trails & Markers */}
          {(() => {
            const seriesCoords = visibleSeries.map(({ instrument, points }) => {
              const coords = points.map((p) => ({
                x: scaleX(p.rsRatio),
                y: scaleY(p.rsMomentum),
                raw: p,
              }));
              return { instrument, coords, head: coords[coords.length - 1] };
            });
            const labelPos = resolveLabelPositions(
              seriesCoords.map((sc) => ({
                id: sc.instrument.id,
                x: sc.head.x,
                y: sc.head.y,
                text: sc.instrument.shortCode,
              })),
            );

            return seriesCoords.map(({ instrument, coords, head }) => {
              const pathD = toSmoothSplinePath(coords);
              const isSelected = selectedId === instrument.id || pinnedIds?.has(instrument.id);
              const isDimmed = hovered !== null && hovered.instrument.id !== instrument.id && !pinnedIds?.has(instrument.id);
              const lbl = labelPos[instrument.id] ?? { x: head.x, y: head.y - 10 };

              return (
                <g
                  key={instrument.id}
                  style={{
                    opacity: isDimmed ? 0.16 : 1,
                    transition: 'opacity 150ms ease',
                  }}
                >
                  <path
                    d={pathD}
                    fill="none"
                    stroke={instrument.color}
                    strokeWidth={hovered?.instrument.id === instrument.id || isSelected ? 3 : 2}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    style={{ cursor: 'pointer' }}
                    onClick={() => onSelectInstrument?.(instrument.id)}
                    onMouseEnter={() =>
                      setHovered({
                        instrument,
                        point: head.raw,
                        cx: head.x,
                        cy: head.y,
                      })
                    }
                    onMouseLeave={() => setHovered(null)}
                  />

                {coords.map((pt, idx) => {
                  const isHead = idx === coords.length - 1;
                  const isHoveredPt =
                    hovered?.instrument.id === instrument.id &&
                    hovered?.point.date === pt.raw.date;
                  const prevPt = idx > 0 ? coords[idx - 1] : null;
                  const dx = prevPt ? pt.x - prevPt.x : 0;
                  const dy = prevPt ? pt.y - prevPt.y : 0;
                  const hasArrow = isHead && prevPt && Math.hypot(dx, dy) > 1.5;
                  const angleDeg = hasArrow ? (Math.atan2(dy, dx) * 180) / Math.PI : 0;

                  return (
                    <g key={`${instrument.id}-${pt.raw.date}-${idx}`}>
                      {isHoveredPt && (
                        <circle
                          cx={pt.x}
                          cy={pt.y}
                          r={isHead ? 11 : 8}
                          fill={instrument.color}
                          fillOpacity={0.22}
                        />
                      )}
                      {hasArrow ? (
                        <g
                          transform={`translate(${pt.x}, ${pt.y}) rotate(${angleDeg})`}
                          style={{ cursor: 'pointer' }}
                          onClick={() => onSelectInstrument?.(instrument.id)}
                          onMouseEnter={() =>
                            setHovered({
                              instrument,
                              point: pt.raw,
                              cx: pt.x,
                              cy: pt.y,
                            })
                          }
                          onMouseLeave={() => setHovered(null)}
                        >
                          <polygon
                            points="7,0 -5,-4.6 -2.6,0 -5,4.6"
                            fill={instrument.color}
                            stroke="var(--bg-card)"
                            strokeWidth={1}
                            strokeLinejoin="round"
                          />
                        </g>
                      ) : (
                        <circle
                          cx={pt.x}
                          cy={pt.y}
                          r={isHead ? 5.2 : convictionRings ? 2.4 + (idx / Math.max(1, coords.length - 1)) * 1.4 : 3}
                          fill={instrument.color}
                          fillOpacity={
                            convictionRings && !isHead
                              ? 0.35 + (idx / Math.max(1, coords.length - 1)) * 0.65
                              : 1
                          }
                          stroke="var(--bg-card)"
                          strokeWidth={isHead ? 1.2 : 0.6}
                          style={{ cursor: 'pointer' }}
                          onClick={() => onSelectInstrument?.(instrument.id)}
                          onMouseEnter={() =>
                            setHovered({
                              instrument,
                              point: pt.raw,
                              cx: pt.x,
                              cy: pt.y,
                            })
                          }
                          onMouseLeave={() => setHovered(null)}
                        />
                      )}
                    </g>
                  );
                })}

                {/* Head Label (collision-avoided) */}
                <text
                  x={lbl.x}
                  y={lbl.y}
                  textAnchor="middle"
                  fill={instrument.color}
                  fontSize="11"
                  fontWeight="700"
                  pointerEvents="none"
                  paintOrder="stroke"
                  stroke="var(--bg-card)"
                  strokeWidth={3.5}
                  strokeLinejoin="round"
                >
                  {instrument.shortCode}
                </text>
              </g>
            );
          });
          })()}

          {/* Drag-to-zoom selection rectangle */}
          {dragBox && (
            <rect
              x={Math.min(dragBox.startX, dragBox.currX)}
              y={Math.min(dragBox.startY, dragBox.currY)}
              width={Math.abs(dragBox.currX - dragBox.startX)}
              height={Math.abs(dragBox.currY - dragBox.startY)}
              fill="rgba(0, 122, 255, 0.12)"
              stroke="#007AFF"
              strokeWidth={1}
              strokeDasharray="4 3"
            />
          )}
        </g>

        {/* Outer plot border */}
        <rect
          x={MARGIN.left}
          y={MARGIN.top}
          width={PLOT_W}
          height={PLOT_H}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth={1}
        />

        {/* Y-Axis Ticks & Label */}
        {yTicks.map((t) => {
          const y = scaleY(t);
          return (
            <text
              key={`yt-${t}`}
              x={MARGIN.left - 8}
              y={y + 3.5}
              textAnchor="end"
              fontSize="10.5"
              fill="#64748b"
            >
              {t}
            </text>
          );
        })}
        <text
          x={18}
          y={MARGIN.top + PLOT_H / 2}
          transform={`rotate(-90, 18, ${MARGIN.top + PLOT_H / 2})`}
          textAnchor="middle"
          fontSize="11.5"
          fill="#475569"
          fontWeight="500"
        >
          RS-Momentum (9 SMA)
        </text>

        {/* X-Axis Ticks & Label */}
        {xTicks.map((t) => {
          const x = scaleX(t);
          return (
            <text
              key={`xt-${t}`}
              x={x}
              y={MARGIN.top + PLOT_H + 17}
              textAnchor="middle"
              fontSize="10.5"
              fill="#64748b"
            >
              {t}
            </text>
          );
        })}
        <text
          x={MARGIN.left + PLOT_W / 2}
          y={CHART_HEIGHT - 8}
          textAnchor="middle"
          fontSize="11.5"
          fill="#475569"
          fontWeight="500"
        >
          RS-Ratio (10/30 SMA)
        </text>
      </svg>

      {/* Floating Tooltip */}
      {hovered && (() => {
        const sEntry = visibleSeries.find((s) => s.instrument.id === hovered.instrument.id);
        const pts = sEntry?.points ?? [];
        const ptIdx = pts.findIndex((p) => p.date === hovered.point.date);
        const prevPt = ptIdx > 0 ? pts[ptIdx - 1] : null;
        const curQ = getQuadrant(hovered.point.rsRatio, hovered.point.rsMomentum);
        const prevQ = prevPt ? getQuadrant(prevPt.rsRatio, prevPt.rsMomentum) : curQ;
        const dRatio = prevPt ? hovered.point.rsRatio - prevPt.rsRatio : null;
        const dMom = prevPt ? hovered.point.rsMomentum - prevPt.rsMomentum : null;
        return (
          <div
            className="rrg-tooltip"
            style={{
              left: `${(hovered.cx / CHART_WIDTH) * 100}%`,
              top: `${(hovered.cy / CHART_HEIGHT) * 100}%`,
              borderColor: hovered.instrument.color,
              background: 'var(--bg-elevated)',
              color: 'var(--text-primary)',
            }}
          >
            <div className="rrg-tooltip-date" style={{ color: 'var(--text-primary)' }}>
              {hovered.instrument.shortCode} · {curQ}{prevQ !== curQ ? ` (${prevQ} → ${curQ})` : ''}
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>
              {formatDisplayDate(hovered.point.date)}{hovered.point.isPartial ? ' (Partial)' : ''}
            </div>
            <div className="rrg-tooltip-row">
              <span>RS-Ratio:</span>
              <strong>
                {hovered.point.rsRatio.toFixed(2)}
                {dRatio !== null ? ` (${dRatio >= 0 ? '+' : ''}${dRatio.toFixed(2)})` : ''}
              </strong>
            </div>
            <div className="rrg-tooltip-row">
              <span>RS-Momentum:</span>
              <strong>
                {hovered.point.rsMomentum.toFixed(2)}
                {dMom !== null ? ` (${dMom >= 0 ? '+' : ''}${dMom.toFixed(2)})` : ''}
              </strong>
            </div>
            {convictionRings && (() => {
              const dist = Math.hypot(hovered.point.rsRatio - 100, hovered.point.rsMomentum - 100);
              const tier = dist <= (convictionRings[0] ?? 2) ? 'Low / Neutral' : dist >= (convictionRings[convictionRings.length - 1] ?? 8) ? 'High Conviction' : 'Moderate';
              return (
                <div className="rrg-tooltip-row">
                  <span>Conviction (r):</span>
                  <strong>{dist.toFixed(2)} ({tier})</strong>
                </div>
              );
            })()}
            {renderTooltipExtra?.(hovered.instrument, hovered.point)}
          </div>
        );
      })()}
    </div>
  );
};
