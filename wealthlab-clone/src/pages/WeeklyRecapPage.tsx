import { useState } from 'react';
import {
  Calendar,
  Activity,
  BarChart2,
  Zap,
  Layers,
  Shuffle,
  TrendingUp,
  Maximize2,
} from 'lucide-react';
import { weeklyRecap } from '../data/wealthlabData';

export function WeeklyRecapPage() {
  const [rotTab, setRotTab] = useState<'sector' | 'industry'>('sector');

  const d = weeklyRecap as {
    week_start?: string;
    week_end?: string;
    market_pulse?: {
      nse500_return_pct?: number;
      nse500_start?: number;
      nse500_end?: number;
      rotation?: string;
      advances?: number;
      declines?: number;
      above_200_dma_pct?: number;
    };
    breadth?: {
      above_200_dma?: { value: number; change: number };
      above_100_dma?: { value: number; change: number };
      above_50_dma?: { value: number; change: number };
      highs_52w?: { value: number; change: number };
      lows_52w?: { value: number; change: number };
      stage2_pct?: { value: number; change: number };
    };
    big_movers?: {
      up_4_pct_1d?: number;
      down_4_pct_1d?: number;
      up_10_pct_5d?: number;
      down_10_pct_5d?: number;
    };
    stage2_pipeline?: {
      entries?: unknown[] | number;
      exits?: unknown[] | number;
      net?: number;
      sector_counts?: Array<{ sector: string; entries: number; exits: number; ratio?: string }>;
      by_sector?: Array<{ sector: string; entries: number; exits: number; ratio?: string }>;
    };
    sector_rotation?: Array<{ name?: string; avg_rs_percentile?: number; rs_change_wow?: number | null }>;
    industry_rotation?: Array<{ name?: string; avg_rs_percentile?: number; rs_change_wow?: number | null }>;
    rs_movers?: {
      winners?: Array<{ tv_symbol?: string; symbol_name?: string; symbol?: string; rs_change?: number; change?: number }>;
      losers?: Array<{ tv_symbol?: string; symbol_name?: string; symbol?: string; rs_change?: number; change?: number }>;
    };
  };

  const mp = d.market_pulse ?? {};
  const br = d.breadth ?? {};
  const bm = d.big_movers ?? {};
  const s2p = d.stage2_pipeline ?? {};
  const rotRows = (rotTab === 'sector' ? d.sector_rotation : d.industry_rotation) ?? [];
  const winners = d.rs_movers?.winners ?? [];
  const losers = d.rs_movers?.losers ?? [];

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-5 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-100 text-violet-600">
            <Calendar className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-extrabold text-slate-900">Market Recap</h1>
            <div className="mt-0.5 flex items-center gap-2 text-xs text-slate-500">
              <span className="rounded bg-white px-2 py-0.5 font-semibold text-slate-700 border border-slate-200">
                {d.week_start ?? '2026-11-27'}
              </span>
              <span>→</span>
              <span className="rounded bg-white px-2 py-0.5 font-semibold text-slate-700 border border-slate-200">
                {d.week_end ?? '2026-12-04'}
              </span>
            </div>
          </div>
        </div>
        <div className="text-xs text-slate-400">Click any card to expand for screenshots</div>
      </div>

      {/* 3x2 Bento Grid */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* 1. MARKET PULSE */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <Activity className="h-4 w-4 text-sky-500" />
              <span>MARKET PULSE</span>
            </div>
            <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
          </div>

          <div className="text-center space-y-1 py-1">
            <div className="text-xs font-medium text-slate-500">NSE500 Weekly Return</div>
            <div className="text-4xl font-extrabold text-emerald-500">
              {mp.nse500_return_pct != null ? `${mp.nse500_return_pct >= 0 ? '+' : ''}${mp.nse500_return_pct.toFixed(2)}%` : '+0.49%'}
            </div>
            <div className="text-xs text-slate-400">
              {mp.nse500_start?.toLocaleString('en-IN') ?? '23,949.35'} →{' '}
              {mp.nse500_end?.toLocaleString('en-IN') ?? '24,066.25'}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-center">
            <div className="rounded-xl bg-slate-50 p-3">
              <div className="text-[10px] font-semibold uppercase text-slate-400">ROTATION</div>
              <div className="mt-0.5 text-xs font-extrabold text-amber-600">
                {mp.rotation ?? 'LARGE CAP'}
              </div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <div className="text-[10px] font-semibold uppercase text-slate-400">A/D</div>
              <div className="mt-0.5 text-xs font-extrabold">
                <span className="text-emerald-600">{mp.advances ?? 1091}</span>
                <span className="text-slate-400">/</span>
                <span className="text-rose-600">{mp.declines ?? 1117}</span>
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 p-3 text-center">
            <div className="text-[10px] font-semibold uppercase text-slate-400">% ABOVE 200 DMA</div>
            <div className="mt-0.5 text-sm font-extrabold text-slate-900">
              {mp.above_200_dma_pct != null ? `${mp.above_200_dma_pct.toFixed(2)}%` : '46.57%'}
            </div>
          </div>
        </div>

        {/* 2. BREADTH SNAPSHOT */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <BarChart2 className="h-4 w-4 text-sky-500" />
              <span>BREADTH SNAPSHOT</span>
            </div>
            <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
          </div>

          <div className="space-y-3 text-xs">
            {[
              { label: '> 200 DMA', val: `${br.above_200_dma?.value ?? 46.57}%`, chg: br.above_200_dma?.change ?? -0.8 },
              { label: '> 100 DMA', val: `${br.above_100_dma?.value ?? 44.15}%`, chg: br.above_100_dma?.change ?? 0.6 },
              { label: '> 50 DMA', val: `${br.above_50_dma?.value ?? 56.45}%`, chg: br.above_50_dma?.change ?? -0.8 },
              { label: '52W HIGHS', val: `${br.highs_52w?.value ?? 130}`, chg: br.highs_52w?.change ?? 75.0 },
              { label: '52W LOWS', val: `${br.lows_52w?.value ?? 23}`, chg: br.lows_52w?.change ?? -1.0 },
              { label: 'STAGE 2 %', val: `${br.stage2_pct?.value ?? 27.53}%`, chg: br.stage2_pct?.change ?? 1.0 },
            ].map((row) => (
              <div key={row.label} className="flex items-center justify-between py-0.5">
                <span className="font-medium text-slate-500">{row.label}</span>
                <div className="flex items-center gap-3">
                  <span className="font-extrabold text-slate-900">{row.val}</span>
                  <span
                    className={`w-12 text-right font-semibold ${
                      row.chg >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {row.chg >= 0 ? '+' : ''}
                    {row.chg.toFixed(1)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 3. BIG MOVERS */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <Zap className="h-4 w-4 text-amber-500" />
              <span>BIG MOVERS</span>
            </div>
            <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
          </div>

          <div className="space-y-3">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
              SINGLE DAY (4%+)
            </div>
            <div className="grid grid-cols-2 gap-3 text-center">
              <div className="rounded-xl bg-emerald-50/80 p-3.5">
                <div className="text-2xl font-extrabold text-emerald-600">{bm.up_4_pct_1d ?? 442}</div>
                <div className="mt-0.5 text-[11px] font-medium text-slate-500">Up 4%+</div>
              </div>
              <div className="rounded-xl bg-rose-50/80 p-3.5">
                <div className="text-2xl font-extrabold text-rose-600">{bm.down_4_pct_1d ?? 277}</div>
                <div className="mt-0.5 text-[11px] font-medium text-slate-500">Down 4%+</div>
              </div>
            </div>

            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400 pt-1">
              5-DAY (10%+)
            </div>
            <div className="grid grid-cols-2 gap-3 text-center">
              <div className="rounded-xl bg-emerald-50/80 p-3.5">
                <div className="text-2xl font-extrabold text-emerald-600">{bm.up_10_pct_5d ?? 6}</div>
                <div className="mt-0.5 text-[11px] font-medium text-slate-500">Up 10%+</div>
              </div>
              <div className="rounded-xl bg-rose-50/80 p-3.5">
                <div className="text-2xl font-extrabold text-rose-600">{bm.down_10_pct_5d ?? 3}</div>
                <div className="mt-0.5 text-[11px] font-medium text-slate-500">Down 10%+</div>
              </div>
            </div>
          </div>
        </div>

        {/* 4. STAGE 2 PIPELINE */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <Layers className="h-4 w-4 text-emerald-500" />
              <span>STAGE 2 PIPELINE</span>
            </div>
            <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
          </div>

          <div className="grid grid-cols-3 gap-2.5 text-center">
            {(() => {
              const entriesCount = Array.isArray(s2p.entries) ? s2p.entries.length : (s2p.entries ?? 94);
              const exitsCount = Array.isArray(s2p.exits) ? s2p.exits.length : (s2p.exits ?? 60);
              const netCount = s2p.net ?? entriesCount - exitsCount;
              return (
                <>
                  <div className="rounded-xl bg-emerald-50/80 p-3">
                    <div className="text-2xl font-extrabold text-emerald-600">{entriesCount}</div>
                    <div className="text-[11px] font-medium text-slate-500">Entries</div>
                  </div>
                  <div className="rounded-xl bg-rose-50/80 p-3">
                    <div className="text-2xl font-extrabold text-rose-600">{exitsCount}</div>
                    <div className="text-[11px] font-medium text-slate-500">Exits</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="text-2xl font-extrabold text-emerald-600">
                      {netCount >= 0 ? `+${netCount}` : netCount}
                    </div>
                    <div className="text-[11px] font-medium text-slate-500">Net</div>
                  </div>
                </>
              );
            })()}
          </div>

          <div className="space-y-2 text-xs">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">BY SECTOR</div>
            {(s2p.sector_counts ?? s2p.by_sector ?? [
              { sector: 'Unknown', entries: 5, exits: 1 },
              { sector: 'TEXTILES', entries: 4, exits: 0 },
            ])
              .slice(0, 5)
              .map((row) => (
                <div key={row.sector} className="flex items-center justify-between">
                  <span className="font-semibold text-slate-700">{row.sector}</span>
                  <div className="flex items-center gap-2 font-bold">
                    <span className="text-emerald-600">+{row.entries}</span>
                    <span className="text-rose-600">-{row.exits}</span>
                  </div>
                </div>
              ))}
          </div>
        </div>

        {/* 5. SECTOR ROTATION */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <Shuffle className="h-4 w-4 text-violet-500" />
              <span>SECTOR ROTATION</span>
            </div>
            <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-0.5 text-[10px] font-bold">
              <button
                type="button"
                onClick={() => setRotTab('sector')}
                className={`rounded-md px-2 py-0.5 ${
                  rotTab === 'sector' ? 'bg-violet-600 text-white' : 'text-slate-600'
                }`}
              >
                SECTOR
              </button>
              <button
                type="button"
                onClick={() => setRotTab('industry')}
                className={`rounded-md px-2 py-0.5 ${
                  rotTab === 'industry' ? 'bg-violet-600 text-white' : 'text-slate-600'
                }`}
              >
                INDUSTRY
              </button>
            </div>
          </div>

          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">TOP BY AVG RS</div>
          <div className="space-y-2 text-xs">
            {rotRows.slice(0, 6).map((r, i) => (
              <div key={i} className="flex items-center justify-between">
                <span className="truncate font-semibold text-slate-700">{r.name}</span>
                <div className="flex items-center gap-3 shrink-0">
                  <span className="font-bold text-slate-900">{r.avg_rs_percentile?.toFixed(0) ?? '—'}</span>
                  <span
                    className={`w-10 text-right font-semibold ${
                      (r.rs_change_wow ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {r.rs_change_wow != null
                      ? `${r.rs_change_wow >= 0 ? '+' : ''}${r.rs_change_wow.toFixed(1)}`
                      : '0.0'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 6. RS MOVERS */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-800">
              <TrendingUp className="h-4 w-4 text-emerald-500" />
              <span>RS MOVERS</span>
            </div>
            <Maximize2 className="h-3.5 w-3.5 text-slate-400" />
          </div>

          <div className="grid grid-cols-2 gap-4 text-xs">
            <div className="space-y-2">
              <div className="text-[10px] font-bold uppercase text-emerald-600">WINNERS</div>
              {winners.slice(0, 5).map((w, i) => {
                const label = w.symbol_name ?? w.symbol ?? w.tv_symbol ?? `Winner ${i + 1}`;
                const chg = w.rs_change ?? w.change ?? 0;
                return (
                  <div key={w.tv_symbol ?? label} className="flex items-center justify-between">
                    <span className="truncate font-semibold text-slate-700">
                      {i + 1}. {label.replace('NSE:', '')}
                    </span>
                    <span className="font-bold text-emerald-600">+{chg}</span>
                  </div>
                );
              })}
            </div>
            <div className="space-y-2">
              <div className="text-[10px] font-bold uppercase text-rose-600">LOSERS</div>
              {losers.slice(0, 5).map((l, i) => {
                const label = l.symbol_name ?? l.symbol ?? l.tv_symbol ?? `Loser ${i + 1}`;
                const chg = l.rs_change ?? l.change ?? 0;
                return (
                  <div key={l.tv_symbol ?? label} className="flex items-center justify-between">
                    <span className="truncate font-semibold text-slate-700">
                      {i + 1}. {label.replace('NSE:', '')}
                    </span>
                    <span className="font-bold text-rose-600">{chg}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
