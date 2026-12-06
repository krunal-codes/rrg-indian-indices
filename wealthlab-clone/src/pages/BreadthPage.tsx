import { useState } from 'react';
import { Activity, Play, HelpCircle } from 'lucide-react';
import { marketOverview } from '../data/wealthlabData';

const OSCILLATOR_BARS = [
  120, 260, 180, -140, 210, 320, 90, -220, -180, -90, 150, 80, -310, -240, -160, 60, -190,
  -260, -120, 220, 240, -150, -290, -170, 140, 190, -110, 280, -140, -210, 160, 230, -80,
];

export function BreadthPage() {
  const [tab, setTab] = useState<'overview' | 'highs' | 'ma' | 'rotation'>('overview');
  const [universe, setUniverse] = useState<'NSE500' | 'ALL'>('NSE500');
  const [range, setRange] = useState<'1M' | '3M' | '6M' | '1Y' | 'All'>('6M');

  let cum = 240;
  const linePts = OSCILLATOR_BARS.map((b, i) => {
    cum += b * 0.45;
    const x = 40 + i * 24;
    const y = 110 - cum * 0.12;
    return `${x},${Math.max(15, Math.min(185, y)).toFixed(1)}`;
  }).join(' ');

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-200/80 bg-gradient-to-r from-sky-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
            <Activity className="h-5 w-5 text-blue-600" />
            <span>Market</span>
            <span className="text-blue-600">Breadth</span>
            <span className="ml-1 text-xs font-medium text-slate-400">
              {marketOverview.latest_date || '4 Dec 2026'}
            </span>
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">
            How many stocks are joining the move. Use it to tell a broad, healthy rally from one carried by a few names.
          </p>
        </div>

        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#dc2626] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-red-700"
        >
          <Play className="h-3.5 w-3.5 fill-current" />
          <span>Tutorial</span>
        </button>
      </div>

      {/* Tabs & Universe/Range Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              ['overview', 'OVERVIEW'],
              ['highs', 'HIGHS & STAGE 2'],
              ['ma', 'MA & MOVES'],
              ['rotation', 'ROTATION'],
            ] as const
          ).map(([key, label]) => {
            const active = tab === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setTab(key)}
                className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold tracking-wide transition-colors ${
                  active
                    ? 'bg-[#0f172a] text-white shadow-xs'
                    : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                <span>{label}</span>
                {active && <span className="h-2 w-2 rounded-full bg-blue-400" />}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2 text-xs">
          <div className="flex overflow-hidden rounded-lg border border-slate-200 bg-white font-semibold">
            <button
              type="button"
              onClick={() => setUniverse('NSE500')}
              className={`px-3 py-1.5 ${universe === 'NSE500' ? 'bg-blue-600 text-white' : 'text-slate-600'}`}
            >
              NSE500
            </button>
            <button
              type="button"
              onClick={() => setUniverse('ALL')}
              className={`px-3 py-1.5 ${universe === 'ALL' ? 'bg-blue-600 text-white' : 'text-slate-600'}`}
            >
              All Market
            </button>
          </div>

          <div className="flex overflow-hidden rounded-lg border border-slate-200 bg-white font-semibold">
            {(['1M', '3M', '6M', '1Y', 'All'] as const).map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRange(r)}
                className={`px-2.5 py-1.5 ${range === r ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                {r}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Market Overview KPIs */}
      <div className="space-y-2.5">
        <div className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
          <span>Market Overview</span>
          <HelpCircle className="h-3.5 w-3.5 text-slate-400" />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">A/D RATIO</div>
            <div className="mt-1 text-2xl font-extrabold text-rose-600">0.59</div>
            <div className="mt-1 text-[11px] text-slate-400">184 adv / 311 dec</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">NET HIGHS</div>
            <div className="mt-1 text-2xl font-extrabold text-emerald-600">+12</div>
            <div className="mt-1 text-[11px] text-slate-400">22 H / 10 L</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">AVG MA %</div>
            <div className="mt-1 text-2xl font-extrabold text-rose-600">49.1%</div>
            <div className="mt-1 text-[11px] text-slate-400">Across 50/100/200 DMA</div>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 shadow-xs">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">HEALTH</div>
            <div className="mt-1 text-2xl font-extrabold text-amber-500">Neutral</div>
            <div className="mt-1 text-[11px] text-slate-500">Score: 40/100</div>
          </div>
        </div>
      </div>

      {/* Advance-Decline Oscillator */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
        <div className="flex items-center gap-1.5 text-sm font-bold uppercase tracking-wide text-slate-900">
          <span>ADVANCE-DECLINE OSCILLATOR</span>
          <HelpCircle className="h-3.5 w-3.5 text-slate-400" />
        </div>
        <div className="text-xs text-slate-500">
          Cumulative A/D line (left) · Daily difference bars (right)
        </div>

        <svg viewBox="0 0 840 210" className="h-56 w-full">
          <line x1="40" x2="820" y1="110" y2="110" stroke="#e2e8f0" strokeWidth="1" />
          <line x1="40" x2="820" y1="55" y2="55" stroke="#f1f5f9" strokeDasharray="3 3" />
          <line x1="40" x2="820" y1="165" y2="165" stroke="#f1f5f9" strokeDasharray="3 3" />

          {OSCILLATOR_BARS.map((val, i) => {
            const x = 40 + i * 24;
            const h = Math.abs(val) * 0.25;
            const y = val >= 0 ? 110 - h : 110;
            return (
              <rect
                key={i}
                x={x - 6}
                y={y}
                width={12}
                height={h}
                rx={1}
                fill={val >= 0 ? 'rgba(34, 197, 94, 0.7)' : 'rgba(239, 68, 68, 0.75)'}
              />
            );
          })}

          <polyline fill="none" stroke="#16a34a" strokeWidth="2" points={linePts} />
        </svg>
      </div>
    </div>
  );
}
