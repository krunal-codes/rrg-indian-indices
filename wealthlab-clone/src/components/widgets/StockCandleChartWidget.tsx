import { useState, useMemo } from 'react';
import {
  Search,
  Plus,
  ChevronDown,
  BarChart2,
  Eye,
  MousePointer,
  TrendingUp,
  SlidersHorizontal,
  Brush,
  Type,
  Ruler,
  Settings,
} from 'lucide-react';
import type { StockDetail } from '../../types/wealthlab';
import { mahabankDetail, stage2StocksData } from '../../data/wealthlabData';

interface Props {
  symbol: string;
  onSelectSymbol?: (symbol: string) => void;
}

export function StockCandleChartWidget({ symbol }: Props) {
  const [timeframe, setTimeframe] = useState<'1D' | '1W' | '1M'>('1W');
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  // Use MAHABANK real price_history when MAHABANK is selected, or scale/derive for other stocks
  const stockInfo = useMemo(() => {
    if (symbol === 'NSE:MAHABANK') return mahabankDetail;
    const found = stage2StocksData.stocks.find((s) => s.symbol === symbol);
    if (!found) return mahabankDetail;
    const ratio = found.current_price / mahabankDetail.current_price;
    return {
      ...mahabankDetail,
      symbol: found.symbol,
      name: found.name,
      sector: found.sector,
      industry: found.industry,
      current_price: found.current_price,
      price_change_pct: found.price_change_pct,
      rs_percentile: found.rs_percentile,
      price_history: mahabankDetail.price_history.map((c) => ({
        ...c,
        open: +(c.open * ratio).toFixed(2),
        high: +(c.high * ratio).toFixed(2),
        low: +(c.low * ratio).toFixed(2),
        close: +(c.close * ratio).toFixed(2),
        sma_50: c.sma_50 ? +(c.sma_50 * ratio).toFixed(2) : null,
        sma_150: c.sma_150 ? +(c.sma_150 * ratio).toFixed(2) : null,
        sma_200: c.sma_200 ? +(c.sma_200 * ratio).toFixed(2) : null,
      })),
    } as StockDetail;
  }, [symbol]);

  const candles = useMemo(() => {
    const raw = stockInfo.price_history.slice(-65);
    return raw;
  }, [stockInfo]);

  const activeCandle = hoverIdx !== null ? candles[hoverIdx] : candles[candles.length - 1];

  const width = 620;
  const height = 270;
  const padLeft = 8;
  const padRight = 58;
  const padTop = 18;
  const padBottom = 36;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const { minP, maxP, maxVol } = useMemo(() => {
    let min = Infinity;
    let max = -Infinity;
    let mv = 1;
    for (const c of candles) {
      if (c.low < min) min = c.low;
      if (c.high > max) max = c.high;
      if (c.sma_200 && c.sma_200 < min) min = c.sma_200;
      if (c.volume > mv) mv = c.volume;
    }
    const pad = (max - min) * 0.08 || 1;
    return { minP: min - pad, maxP: max + pad, maxVol: mv };
  }, [candles]);

  const yOf = (p: number) => padTop + ((maxP - p) / (maxP - minP)) * plotH;
  const stepX = plotW / Math.max(1, candles.length);
  const xOf = (i: number) => padLeft + i * stepX + stepX / 2;

  const buildLine = (key: 'sma_50' | 'sma_150' | 'sma_200') =>
    candles
      .map((c, i) => {
        const v = c[key];
        return v != null ? `${i === 0 ? 'M' : 'L'}${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}` : '';
      })
      .filter(Boolean)
      .join(' ');

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => maxP - t * (maxP - minP));

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      {/* Top toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3 py-2">
        <div className="flex items-center gap-2">
          <img src="/logo.svg" alt="" className="h-5 w-4 object-contain" />
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-bold text-slate-900">
            <span>{stockInfo.symbol}</span>
            <Search className="h-3.5 w-3.5 text-slate-400" />
          </div>
          <button
            type="button"
            aria-label="Compare symbol"
            className="flex h-6 w-6 items-center justify-center rounded-full border border-slate-200 text-slate-500 hover:bg-slate-100"
          >
            <Plus className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setTimeframe((t) => (t === '1W' ? '1D' : t === '1D' ? '1M' : '1W'))}
            className="flex items-center gap-1 rounded-md px-2 py-1 text-xs font-bold text-slate-800 hover:bg-slate-100"
          >
            <span>{timeframe}</span>
            <ChevronDown className="h-3 w-3 text-slate-400" />
          </button>
          <button
            type="button"
            className="flex items-center gap-1 rounded-md px-1.5 py-1 text-slate-600 hover:bg-slate-100"
            title="Candles"
          >
            <BarChart2 className="h-3.5 w-3.5" />
            <ChevronDown className="h-3 w-3 text-slate-400" />
          </button>
          <button
            type="button"
            className="flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <span>Indicators</span>
            <ChevronDown className="h-3 w-3 text-slate-400" />
          </button>
        </div>

        <button
          type="button"
          aria-label="Toggle visibility"
          className="rounded-md p-1 text-slate-500 hover:bg-slate-100"
        >
          <Eye className="h-4 w-4" />
        </button>
      </div>

      {/* Main Chart Body */}
      <div className="relative flex flex-1 min-h-[260px]">
        {/* Left drawing rail */}
        <div className="flex w-9 shrink-0 flex-col items-center gap-2 border-r border-slate-200 py-2.5 text-slate-500">
          <button type="button" className="rounded p-1 bg-slate-100 text-slate-900" title="Cursor">
            <MousePointer className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="rounded p-1 hover:bg-slate-100" title="Trendline">
            <TrendingUp className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="rounded p-1 hover:bg-slate-100" title="Fib Retracement">
            <SlidersHorizontal className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="rounded p-1 hover:bg-slate-100" title="Brush">
            <Brush className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="rounded p-1 hover:bg-slate-100" title="Text">
            <Type className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="rounded p-1 hover:bg-slate-100" title="Measure">
            <Ruler className="h-3.5 w-3.5" />
          </button>
          <button type="button" className="mt-auto rounded p-1 hover:bg-slate-100" title="Settings">
            <Settings className="h-3.5 w-3.5" />
          </button>
        </div>

        {/* SVG Chart */}
        <div className="relative flex-1 overflow-hidden bg-white">
          {/* OHLC + SMA + RS overlay */}
          <div className="pointer-events-none absolute left-3 top-2 z-10 space-y-0.5 rounded bg-white/85 px-1.5 py-0.5 text-[11px] leading-tight backdrop-blur-[1px]">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-bold text-slate-900">
                {stockInfo.symbol} · {timeframe}
              </span>
              {activeCandle && (
                <span className="font-mono text-[11px] text-slate-600">
                  O <b className="text-emerald-600">{activeCandle.open.toFixed(2)}</b>{' '}
                  H <b className="text-emerald-600">{activeCandle.high.toFixed(2)}</b>{' '}
                  L <b className="text-emerald-600">{activeCandle.low.toFixed(2)}</b>{' '}
                  C <b className="text-emerald-600">{activeCandle.close.toFixed(2)}</b>{' '}
                  <span className={stockInfo.price_change_pct >= 0 ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                    {stockInfo.price_change_pct >= 0 ? '+' : ''}
                    {stockInfo.price_change_pct.toFixed(2)}%
                  </span>
                </span>
              )}
            </div>
            <div className="text-slate-600">
              Vol <span className="font-semibold text-slate-800">{((activeCandle?.volume ?? 0) / 1e7).toFixed(2)}Cr</span>
            </div>
            <div className="flex items-center gap-2 text-[11px]">
              <span className="text-slate-500">SMA (10W, 30W, 40W)</span>
              <span className="font-semibold text-emerald-600">{(activeCandle?.sma_50 ?? stockInfo.sma_50)?.toFixed(2)}</span>
              <span className="font-semibold text-amber-500">{(activeCandle?.sma_150 ?? stockInfo.sma_150)?.toFixed(2)}</span>
              <span className="font-semibold text-rose-600">{(activeCandle?.sma_200 ?? stockInfo.sma_200)?.toFixed(2)}</span>
            </div>
            <div className="text-[11px]">
              <span className="text-slate-500">RS </span>
              <span className="font-bold text-indigo-600">{stockInfo.rs_percentile}</span>
            </div>
          </div>

          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-full w-full select-none"
            preserveAspectRatio="none"
            onMouseLeave={() => setHoverIdx(null)}
          >
            {/* Horizontal grid lines & Y axis */}
            {yTicks.map((tick, i) => {
              const y = yOf(tick);
              return (
                <g key={i}>
                  <line x1={padLeft} x2={width - padRight} y1={y} y2={y} stroke="#f1f5f9" strokeWidth="1" />
                  <text
                    x={width - padRight + 6}
                    y={y + 3}
                    fontSize="10"
                    fill="#64748b"
                    fontFamily="Inter, sans-serif"
                  >
                    {tick.toFixed(2)}
                  </text>
                </g>
              );
            })}

            {/* Volume bars */}
            {candles.map((c, i) => {
              const barH = (c.volume / maxVol) * 42;
              const isUp = c.close >= c.open;
              return (
                <rect
                  key={`v-${i}`}
                  x={xOf(i) - stepX * 0.32}
                  y={height - padBottom - barH}
                  width={Math.max(2, stepX * 0.64)}
                  height={barH}
                  fill={isUp ? 'rgba(22, 163, 74, 0.25)' : 'rgba(220, 38, 38, 0.25)'}
                />
              );
            })}

            {/* SMA lines */}
            <path d={buildLine('sma_50')} fill="none" stroke="#16a34a" strokeWidth="1.4" />
            <path d={buildLine('sma_150')} fill="none" stroke="#f59e0b" strokeWidth="1.4" />
            <path d={buildLine('sma_200')} fill="none" stroke="#dc2626" strokeWidth="1.4" />

            {/* Candlesticks */}
            {candles.map((c, i) => {
              const isUp = c.close >= c.open;
              const color = isUp ? '#16a34a' : '#dc2626';
              const cx = xOf(i);
              const bodyTop = yOf(Math.max(c.open, c.close));
              const bodyBot = yOf(Math.min(c.open, c.close));
              return (
                <g key={`c-${i}`} onMouseEnter={() => setHoverIdx(i)}>
                  <line x1={cx} x2={cx} y1={yOf(c.high)} y2={yOf(c.low)} stroke={color} strokeWidth="1.1" />
                  <rect
                    x={cx - stepX * 0.32}
                    y={bodyTop}
                    width={Math.max(2.5, stepX * 0.64)}
                    height={Math.max(1.5, bodyBot - bodyTop)}
                    fill={color}
                  />
                  <rect
                    x={cx - stepX / 2}
                    y={padTop}
                    width={stepX}
                    height={plotH}
                    fill="transparent"
                  />
                </g>
              );
            })}

            {/* Current price dashed line & pill */}
            {(() => {
              const last = candles[candles.length - 1];
              if (!last) return null;
              const cy = yOf(last.close);
              return (
                <g>
                  <line
                    x1={padLeft}
                    x2={width - padRight}
                    y1={cy}
                    y2={cy}
                    stroke="#16a34a"
                    strokeDasharray="3 3"
                    strokeWidth="1"
                  />
                  <rect x={width - padRight} y={cy - 9} width={54} height={18} rx={3} fill="#16a34a" />
                  <text x={width - padRight + 5} y={cy + 3.5} fontSize="10" fontWeight="700" fill="#ffffff">
                    {last.close.toFixed(2)}
                  </text>
                </g>
              );
            })()}

            {/* X-axis dates */}
            {candles
              .filter((_, i) => i % 16 === 0)
              .map((c, idx) => (
                <text
                  key={idx}
                  x={xOf(idx * 16)}
                  y={height - 12}
                  fontSize="10"
                  fill="#64748b"
                  textAnchor="middle"
                >
                  {c.date.slice(0, 7)}
                </text>
              ))}
          </svg>

          {/* Watermark */}
          <img
            src="/chart-watermark.png"
            alt=""
            className="pointer-events-none absolute bottom-10 left-3 h-7 w-7 opacity-80"
          />
        </div>
      </div>
    </div>
  );
}
