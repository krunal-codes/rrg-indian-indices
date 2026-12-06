import { useState, useMemo } from 'react';
import {
  Building2,
  FileText,
  Table2,
  BarChart3,
  LayoutGrid,
  Plus,
  Download,
} from 'lucide-react';
import industryIndicesFixture from '../data/fixtures/industryIndicesAll.json';

interface IndustryIndexItem {
  name: string;
  sector?: string;
  category?: string;
  total_stocks?: number;
  stocks_count?: number;
  pe_ratio?: number | null;
  ratio_vs_n500?: number | null;
  rs_percentile?: number;
  rs_change_wow?: number | null;
  rs_change_5w?: number | null;
  current_stage?: number;
  is_stage2_candidate?: boolean;
  stage2_percentage?: number;
  change_1d_pct?: number | null;
  change_1w_pct?: number | null;
}

const rawIndustries = (
  Array.isArray(industryIndicesFixture)
    ? industryIndicesFixture
    : (industryIndicesFixture as { industries?: IndustryIndexItem[]; data?: IndustryIndexItem[] })
        .industries ??
      (industryIndicesFixture as { data?: IndustryIndexItem[] }).data ??
      []
) as IndustryIndexItem[];

export function IndustriesPage() {
  const [activeTab, setActiveTab] = useState<'explorer' | 'rs_trend' | 'momentum' | 'rotation'>('explorer');
  const [viewMode, setViewMode] = useState<'table' | 'chart' | 'grid'>('table');
  const [stageFilter, setStageFilter] = useState<string>('ALL');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [minRs, setMinRs] = useState<number>(0);

  const sectorsList = useMemo(() => {
    const s = new Set<string>();
    rawIndustries.forEach((r) => {
      if (r.sector || r.category) s.add((r.sector || r.category)!);
    });
    return Array.from(s).sort();
  }, []);

  const filtered = useMemo(() => {
    return rawIndustries
      .filter((r) => (sectorFilter === 'ALL' ? true : (r.sector || r.category) === sectorFilter))
      .filter((r) => (r.rs_percentile ?? 0) >= minRs)
      .filter((r) => {
        if (stageFilter === 'ALL') return true;
        if (stageFilter === 'S2*') return r.is_stage2_candidate;
        return `S${r.current_stage}` === stageFilter;
      });
  }, [sectorFilter, minRs, stageFilter]);

  const topRs = rawIndustries[0];

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-200/80 bg-gradient-to-r from-sky-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
            <Building2 className="h-5 w-5 text-sky-600" />
            <span>WL</span>
            <span className="text-sky-600">Industries</span>
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-4 text-xs text-slate-600">
            <span>
              Top RS <b className="text-blue-600">{topRs?.name ?? 'EXPLOSIVES'} {topRs?.rs_percentile ?? 100}</b>
            </span>
            <span>
              Top WoW <b className="text-emerald-600">AROMA CHEMICALS +31.0</b>
            </span>
            <span>
              Top MoM <b className="text-sky-600">INVESTMENT COM... +30.0</b>
            </span>
            <span>
              Stage 2 <b className="text-slate-900">27%</b>
            </span>
          </div>
          <div className="mt-1 text-xs text-slate-500">
            WL Industries <b className="text-slate-900">{rawIndustries.length}</b>
          </div>
        </div>

        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#0f766e] px-3.5 py-2 text-xs font-bold text-white shadow-xs hover:bg-teal-800"
        >
          <FileText className="h-3.5 w-3.5" />
          <span>Fact sheets</span>
        </button>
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
              {active && <span className="h-2 w-2 rounded-full bg-sky-400" />}
            </button>
          );
        })}
      </div>

      {/* Filter Sliders */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs sm:grid-cols-4">
        <div>
          <div className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">STAGE</div>
          <div className="flex flex-wrap gap-1">
            {['S1', 'S2', 'S2*', 'S3', 'S4'].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStageFilter((prev) => (prev === st ? 'ALL' : st))}
                className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${
                  stageFilter === st
                    ? 'border-blue-500 bg-blue-50 text-blue-700'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase tracking-wider text-slate-500">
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
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase tracking-wider text-slate-500">
            <span>STAGE 2 %</span>
            <span className="text-emerald-600">0% - 100%</span>
          </div>
          <input type="range" min={0} max={100} defaultValue={0} className="w-full accent-emerald-500" />
        </div>

        <div>
          <div className="mb-1.5 flex justify-between text-[10px] font-bold uppercase tracking-wider text-slate-500">
            <span>RATIO VS N500</span>
            <span className="text-purple-600">0.00 - 12.20</span>
          </div>
          <input type="range" min={0} max={12} defaultValue={0} className="w-full accent-purple-500" />
        </div>
      </div>

      {/* Table Toolbar & Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3.5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 rounded-lg border border-slate-200 p-0.5 font-semibold">
              <button
                type="button"
                onClick={() => setViewMode('table')}
                className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                  viewMode === 'table' ? 'bg-sky-700 text-white' : 'text-slate-600'
                }`}
              >
                <Table2 className="h-3.5 w-3.5" />
                <span>Table</span>
              </button>
              <button
                type="button"
                onClick={() => setViewMode('chart')}
                className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                  viewMode === 'chart' ? 'bg-sky-700 text-white' : 'text-slate-600'
                }`}
              >
                <BarChart3 className="h-3.5 w-3.5" />
                <span>Chart</span>
              </button>
              <button
                type="button"
                onClick={() => setViewMode('grid')}
                className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                  viewMode === 'grid' ? 'bg-sky-700 text-white' : 'text-slate-600'
                }`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
                <span>Grid</span>
              </button>
            </div>

            <select
              value={sectorFilter}
              onChange={(e) => setSectorFilter(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-medium text-slate-700"
            >
              <option value="ALL">All Sectors</option>
              {sectorsList.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Columns</span>
            </button>
            <button
              type="button"
              className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-1.5 font-bold text-emerald-700"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Export to Excel</span>
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Industry</th>
                <th className="px-3 py-2.5">Sector</th>
                <th className="px-3 py-2.5 text-right">Stocks</th>
                <th className="px-3 py-2.5 text-right">P/E</th>
                <th className="px-3 py-2.5 text-right">Ratio vs N500</th>
                <th className="px-3 py-2.5 text-right">RS</th>
                <th className="px-3 py-2.5 text-right">ΔWoW</th>
                <th className="px-3 py-2.5 text-right">Δ5W</th>
                <th className="px-3 py-2.5 text-center">Stage</th>
                <th className="px-3 py-2.5 text-right">Stage 2 %</th>
                <th className="px-3 py-2.5 text-right">1D %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((r, idx) => (
                <tr key={`${r.name}-${idx}`} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-bold text-slate-900">
                    <span className="mr-2 inline-block h-1.5 w-1.5 rounded-full bg-rose-400" />
                    {r.name}
                  </td>
                  <td className="px-3 py-2.5">
                    <span className="rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-600">
                      {r.sector || r.category || 'GENERAL'}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right text-slate-700">
                    {r.total_stocks ?? r.stocks_count ?? '—'}
                  </td>
                  <td className="px-3 py-2.5 text-right text-slate-700">
                    {r.pe_ratio != null ? r.pe_ratio.toFixed(1) : '—'}
                  </td>
                  <td className="px-3 py-2.5 text-right font-semibold text-purple-600">
                    {r.ratio_vs_n500 != null ? r.ratio_vs_n500.toFixed(2) : '—'}
                  </td>
                  <td className="px-3 py-2.5 text-right font-bold text-blue-600">
                    {r.rs_percentile ?? '—'}
                  </td>
                  <td
                    className={`px-3 py-2.5 text-right font-semibold ${
                      (r.rs_change_wow ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {r.rs_change_wow != null
                      ? `${r.rs_change_wow > 0 ? '+' : ''}${r.rs_change_wow.toFixed(1)}`
                      : '0.0'}
                  </td>
                  <td className="px-3 py-2.5 text-right text-slate-600">
                    {r.rs_change_5w != null ? r.rs_change_5w.toFixed(1) : '0.0'}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                      {r.is_stage2_candidate ? 'S2*' : `S${r.current_stage ?? 2}`}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right font-bold text-emerald-600">
                    {r.stage2_percentage != null ? `${r.stage2_percentage.toFixed(2)}%` : '—'}
                  </td>
                  <td
                    className={`px-3 py-2.5 text-right font-semibold ${
                      (r.change_1d_pct ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {r.change_1d_pct != null
                      ? `${r.change_1d_pct >= 0 ? '+' : ''}${r.change_1d_pct.toFixed(2)}%`
                      : '—'}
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
