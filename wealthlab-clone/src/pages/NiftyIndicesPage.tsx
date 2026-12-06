import { useState, useMemo } from 'react';
import { TrendingUp, Table2, BarChart3, LayoutGrid, Plus, Download } from 'lucide-react';
import niftyIndicesFixture from '../data/fixtures/niftyIndicesAll.json';

interface NiftyItem {
  tv_symbol: string;
  name: string;
  category: string;
  stocks_count?: number;
  total_stocks?: number;
  pe_ratio?: number | null;
  ratio_vs_n500?: number | null;
  rs_percentile: number;
  rs_change_wow: number | null;
  rs_change_5w?: number | null;
  current_stage: number;
  is_stage2_candidate?: boolean;
  stage2_percentage?: number | null;
  change_1d_pct?: number | null;
  change_1w_pct?: number | null;
}

const rawIndices = niftyIndicesFixture as NiftyItem[];

export function NiftyIndicesPage() {
  const [activeTab, setActiveTab] = useState<'explorer' | 'rs_trend' | 'momentum' | 'rotation'>('explorer');
  const [catFilter, setCatFilter] = useState<string>('All');
  const [minRs, setMinRs] = useState(0);

  const filtered = useMemo(() => {
    return rawIndices
      .filter((r) => (catFilter === 'All' ? true : r.category.toLowerCase() === catFilter.toLowerCase()))
      .filter((r) => (r.rs_percentile ?? 0) >= minRs);
  }, [catFilter, minRs]);

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header */}
      <div className="rounded-xl border border-sky-200/80 bg-gradient-to-r from-sky-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
          <TrendingUp className="h-5 w-5 text-sky-600" />
          <span>Nifty</span>
          <span className="text-blue-600">Indices</span>
        </h1>
        <div className="mt-1 flex flex-wrap items-center gap-4 text-xs text-slate-600">
          <span>
            Top RS <b className="text-blue-600">{rawIndices[0]?.name ?? 'NIFTY CAPITAL MARKETS'} 100</b>
          </span>
          <span>
            Top WoW <b className="text-emerald-600">NIFTY ALPHA 50 +36.0</b>
          </span>
          <span>
            Top MoM <b className="text-sky-600">NIFTY50 VALUE 20 +53.0</b>
          </span>
          <span>
            Stage 2 <b className="text-emerald-600">60%</b>
          </span>
          <span>
            Indices <b className="text-slate-900">{rawIndices.length}</b>
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ['explorer', 'EXPLORER'],
            ['rs_trend', 'RS TREND'],
            ['momentum', 'MOMENTUM'],
            ['rotation', 'ROTATION'],
          ] as const
        ).map(([key, label]) => {
          const active = activeTab === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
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

      {/* Sliders */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs sm:grid-cols-4">
        <div>
          <div className="mb-1.5 text-[10px] font-bold uppercase text-slate-500">STAGE</div>
          <div className="flex gap-1">
            {['S1', 'S2', 'S2*', 'S3', 'S4'].map((s) => (
              <span key={s} className="rounded border border-slate-200 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                {s}
              </span>
            ))}
          </div>
        </div>
        <div>
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase text-slate-500">
            <span>RS</span>
            <span className="text-sky-600">{minRs} - 100</span>
          </div>
          <input
            type="range"
            min={0}
            max={95}
            value={minRs}
            onChange={(e) => setMinRs(Number(e.target.value))}
            className="w-full accent-sky-500"
          />
        </div>
        <div>
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase text-slate-500">
            <span>STAGE 2 %</span>
            <span className="text-emerald-600">0% - 100%</span>
          </div>
          <input type="range" min={0} max={100} defaultValue={0} className="w-full accent-emerald-500" />
        </div>
        <div>
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase text-slate-500">
            <span>RATIO VS N500</span>
            <span className="text-purple-600">0.00 - 2.00</span>
          </div>
          <input type="range" min={0} max={2} step={0.1} defaultValue={0} className="w-full accent-purple-500" />
        </div>
      </div>

      {/* Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3.5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 rounded-lg border border-slate-200 p-0.5 font-semibold">
              <span className="flex items-center gap-1 rounded-md bg-sky-700 px-2.5 py-1 text-white">
                <Table2 className="h-3.5 w-3.5" /> Table
              </span>
              <span className="flex items-center gap-1 rounded-md px-2.5 py-1 text-slate-600">
                <BarChart3 className="h-3.5 w-3.5" /> Chart
              </span>
              <span className="flex items-center gap-1 rounded-md px-2.5 py-1 text-slate-600">
                <LayoutGrid className="h-3.5 w-3.5" /> Grid
              </span>
            </div>

            {['All', 'Sectoral', 'Market Cap', 'Thematic', 'Factor'].map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCatFilter(c)}
                className={`rounded-full px-3 py-1 font-semibold ${
                  catFilter === c
                    ? 'bg-[#0f172a] text-white'
                    : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {c}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <button type="button" className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-700">
              <Plus className="h-3.5 w-3.5" /> Columns
            </button>
            <button type="button" className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-1.5 font-bold text-emerald-700">
              <Download className="h-3.5 w-3.5" /> Export to Excel
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Index</th>
                <th className="px-3 py-2.5">Category</th>
                <th className="px-3 py-2.5 text-right">Stocks</th>
                <th className="px-3 py-2.5 text-right">P/E</th>
                <th className="px-3 py-2.5 text-right">Ratio vs N500</th>
                <th className="px-3 py-2.5 text-right">RS</th>
                <th className="px-3 py-2.5 text-right">ΔWoW</th>
                <th className="px-3 py-2.5 text-right">Δ5W</th>
                <th className="px-3 py-2.5 text-center">Stage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((r) => (
                <tr key={r.tv_symbol} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-bold text-slate-900">
                    <span className="mr-2 inline-block h-1.5 w-1.5 rounded-full bg-sky-500" />
                    {r.name}
                  </td>
                  <td className="px-3 py-2.5">
                    <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-0.5 text-[10px] font-semibold text-sky-700">
                      {r.category}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right text-slate-700">{r.stocks_count ?? r.total_stocks ?? '—'}</td>
                  <td className="px-3 py-2.5 text-right text-slate-700">{r.pe_ratio != null ? r.pe_ratio.toFixed(1) : '—'}</td>
                  <td className="px-3 py-2.5 text-right font-semibold text-purple-600">
                    {r.ratio_vs_n500 != null ? r.ratio_vs_n500.toFixed(2) : '—'}
                  </td>
                  <td className="px-3 py-2.5 text-right font-bold text-blue-600">{r.rs_percentile}</td>
                  <td className={`px-3 py-2.5 text-right font-semibold ${(r.rs_change_wow ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                    {r.rs_change_wow != null ? `${r.rs_change_wow > 0 ? '+' : ''}${r.rs_change_wow.toFixed(1)}` : '0.0'}
                  </td>
                  <td className={`px-3 py-2.5 text-right font-semibold ${(r.rs_change_5w ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                    {r.rs_change_5w != null ? `${r.rs_change_5w > 0 ? '+' : ''}${r.rs_change_5w.toFixed(1)}` : '0.0'}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                      S{r.current_stage}
                    </span>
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
