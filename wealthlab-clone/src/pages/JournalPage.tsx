import { useState } from 'react';
import { BookOpen, Play, Plus, Upload, Trash2, ChevronRight } from 'lucide-react';

interface TradeRow {
  symbol: string;
  name: string;
  dir: 'S' | 'L';
  type: string;
  rs: number | null;
  stage: string | null;
  days: string | null;
  qty: number;
  avgEntry: number;
  ltp: number;
  movePct: number;
}

const INITIAL_TRADES: TradeRow[] = [
  {
    symbol: 'NSE:MAHABANK',
    name: 'Bank Of Maharashtra',
    dir: 'S',
    type: 'C',
    rs: null,
    stage: null,
    days: null,
    qty: 50,
    avgEntry: 80.6,
    ltp: 95.73,
    movePct: -18.8,
  },
  {
    symbol: 'NSE:HDFCBANK',
    name: 'Hdfc Bank Ltd',
    dir: 'L',
    type: 'C',
    rs: 67.0,
    stage: 'S1',
    days: '28d',
    qty: 150,
    avgEntry: 742.75,
    ltp: 862.1,
    movePct: 16.1,
  },
];

export function JournalPage() {
  const [trades, setTrades] = useState<TradeRow[]>(INITIAL_TRADES);
  const [tab, setTab] = useState<'trades' | 'stats' | 'ind' | 'rot' | 'stock'>('trades');

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200/80 bg-gradient-to-r from-emerald-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
          <BookOpen className="h-5 w-5 text-emerald-600" />
          <span>Trading</span>
          <span className="text-emerald-600">Journal</span>
        </h1>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            className="flex items-center gap-1.5 rounded-lg bg-[#dc2626] px-3.5 py-1.5 font-bold text-white shadow-xs"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            <span>Tutorial</span>
          </button>
          <button
            type="button"
            onClick={() =>
              setTrades((prev) => [
                ...prev,
                {
                  symbol: 'NSE:CUPID',
                  name: 'Cupid Limited',
                  dir: 'L',
                  type: 'C',
                  rs: 99,
                  stage: 'S2',
                  days: '12d',
                  qty: 100,
                  avgEntry: 410,
                  ltp: 439.9,
                  movePct: 7.3,
                },
              ])
            }
            className="flex items-center gap-1.5 rounded-lg bg-[#16a34a] px-3.5 py-1.5 font-bold text-white shadow-xs hover:bg-emerald-700"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Log new trade</span>
          </button>
          <button
            type="button"
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-semibold text-slate-700"
          >
            My Journal ▾
          </button>
        </div>
      </div>

      {/* Capital & Actions Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-xs">
        <div className="flex flex-wrap items-center gap-6 text-xs">
          <div>
            <div className="text-[10px] font-bold uppercase text-slate-400">NOV &apos;26 CAPITAL</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">₹10,00,000</div>
          </div>
          <div>
            <div className="text-[10px] font-bold uppercase text-slate-400">EXPOSURE</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">₹2.15L</div>
          </div>
          <div>
            <div className="text-[10px] font-bold uppercase text-slate-400">OPEN</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">{trades.length} positions</div>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <button
            type="button"
            className="flex items-center gap-1.5 rounded-lg bg-[#16a34a] px-3.5 py-1.5 font-bold text-white"
          >
            <Upload className="h-3.5 w-3.5" />
            <span>IMPORT TRADEBOOK</span>
          </button>
          <button
            type="button"
            onClick={() => setTrades([])}
            className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-semibold text-slate-600 hover:text-rose-600"
          >
            <Trash2 className="h-3.5 w-3.5" />
            <span>CLEAR ALL</span>
          </button>
        </div>
      </div>

      {/* Month Strip */}
      <div className="flex items-center justify-between overflow-x-auto rounded-xl border border-slate-200 bg-white px-4 py-2 text-[11px] font-bold text-slate-400 shadow-xs">
        <span className="text-slate-700">&lt; 2026 &gt;</span>
        {['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT'].map((m) => (
          <span key={m} className="px-2">
            {m}
          </span>
        ))}
        <span className="border-b-2 border-emerald-500 px-2 pb-1 text-slate-900">
          NOV <span className="block text-[10px] text-emerald-600">+₹77.2K</span>
        </span>
        <span className="px-2">DEC</span>
        <span className="px-2 text-slate-700">
          ALL POSITIONS <span className="block text-[10px] text-slate-400">{trades.length} open</span>
        </span>
      </div>

      {/* Metrics Summary */}
      <div className="grid grid-cols-3 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-9 text-xs">
        {[
          { label: 'REALIZED', val: '+₹38,608', cls: 'text-emerald-600' },
          { label: 'UNREALIZED', val: '+₹38,573', cls: 'text-emerald-600' },
          { label: 'CUM. ROI', val: '+7.7%', cls: 'text-emerald-600' },
          { label: 'W / L', val: '2 / 1', cls: 'text-slate-900' },
          { label: 'BATTING AVG', val: '67%', cls: 'text-slate-900' },
          { label: 'WIN %', val: '+11.9%', cls: 'text-emerald-600' },
          { label: 'LOSS %', val: '-18.8%', cls: 'text-rose-600' },
          { label: 'AVG HELD', val: '29d', cls: 'text-slate-900' },
          { label: 'AVG RS (OPEN)', val: '73.0', cls: 'text-amber-600' },
        ].map((m) => (
          <div key={m.label}>
            <div className="text-[10px] font-bold uppercase text-slate-400">{m.label}</div>
            <div className={`mt-0.5 text-sm font-extrabold ${m.cls}`}>{m.val}</div>
          </div>
        ))}
      </div>

      {/* Sub-tabs */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        {(
          [
            ['trades', 'Trades'],
            ['stats', 'Stats'],
            ['ind', 'Industry RS'],
            ['rot', 'Rotation'],
            ['stock', 'Stock RS'],
          ] as const
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`rounded-lg px-3.5 py-1.5 font-bold ${
              tab === k
                ? 'border border-emerald-300 bg-emerald-50 text-emerald-700'
                : 'border border-slate-200 bg-white text-slate-600'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Trades Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">STOCK</th>
                <th className="px-3 py-2.5 text-center">DIR</th>
                <th className="px-3 py-2.5 text-center">TYPE</th>
                <th className="px-3 py-2.5 text-center">RS</th>
                <th className="px-3 py-2.5 text-center">STG*</th>
                <th className="px-3 py-2.5 text-right">QTY</th>
                <th className="px-3 py-2.5 text-right">AVG E</th>
                <th className="px-3 py-2.5 text-right">AVG X / LTP</th>
                <th className="px-3 py-2.5 text-right">% MOVE</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {trades.map((t) => (
                <tr key={t.symbol} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5">
                    <div className="flex items-center gap-2">
                      <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
                      <div>
                        <div className="font-bold text-slate-900">{t.symbol}</div>
                        <div className="text-[11px] text-slate-500">{t.name}</div>
                      </div>
                    </div>
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                        t.dir === 'S' ? 'bg-rose-50 text-rose-600' : 'bg-emerald-50 text-emerald-600'
                      }`}
                    >
                      {t.dir}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-center text-slate-600">{t.type}</td>
                  <td className="px-3 py-2.5 text-center font-bold text-blue-600">
                    {t.rs != null ? t.rs.toFixed(1) : '—'}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    {t.stage ? (
                      <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-bold text-amber-700">
                        {t.stage} {t.days}
                      </span>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-right font-semibold">{t.qty}</td>
                  <td className="px-3 py-2.5 text-right font-mono">{t.avgEntry.toFixed(2)}</td>
                  <td className="px-3 py-2.5 text-right font-mono">{t.ltp.toFixed(2)}</td>
                  <td
                    className={`px-3 py-2.5 text-right font-bold ${
                      t.movePct >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {t.movePct >= 0 ? '+' : ''}
                    {t.movePct.toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
