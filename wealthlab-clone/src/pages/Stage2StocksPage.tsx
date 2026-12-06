import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Play,
  Search,
  Download,
  SlidersHorizontal,
  BarChart3,
  Table2,
  LayoutGrid,
  Plus,
  ArrowUpDown,
  ChevronDown,
  Eye,
  FileText,
} from 'lucide-react';
import { stage2StocksData, sectorsAll, formatMarketCapCr } from '../data/wealthlabData';

export function Stage2StocksPage() {
  const navigate = useNavigate();
  const [stageTab, setStageTab] = useState<'S1' | 'S2' | 'S3' | 'S4'>('S2');
  const [viewMode, setViewMode] = useState<'table' | 'chart' | 'grid'>('table');
  const [search, setSearch] = useState('');
  const [sectorFilter, setSectorFilter] = useState('ALL');
  const [minRs, setMinRs] = useState(1);
  const [sortAsc, setSortAsc] = useState(true);

  const stocks = stage2StocksData.stocks;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return stocks
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => (s.rs_percentile ?? 0) >= minRs)
      .filter(
        (s) =>
          !q ||
          s.symbol.toLowerCase().includes(q) ||
          s.name.toLowerCase().includes(q) ||
          s.sector.toLowerCase().includes(q)
      )
      .sort((a, b) =>
        sortAsc
          ? a.days_in_stage2 - b.days_in_stage2
          : b.days_in_stage2 - a.days_in_stage2
      );
  }, [stocks, search, sectorFilter, minRs, sortAsc]);

  const handleExportCsv = () => {
    const header = 'Symbol,Name,Sector,Industry,Price,Change%,RS,DaysS2\n';
    const body = filtered
      .slice(0, 200)
      .map(
        (s) =>
          `${s.symbol},"${s.name}",${s.sector},${s.industry},${s.current_price},${s.price_change_pct.toFixed(2)},${s.rs_percentile},${s.days_in_stage2}`
      )
      .join('\n');
    const blob = new Blob([header + body], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'stage2-stocks.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200/80 bg-gradient-to-r from-emerald-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
            <span>🚀</span>
            <span>Stage 2</span>
            <span className="text-emerald-600">Stocks</span>
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-600">
            <span>
              Stage 2 <b className="text-emerald-600">434</b>
            </span>
            <span className="text-slate-300">|</span>
            <span>
              New in S2 this week <b className="text-slate-900">107</b>
            </span>
            <span className="text-slate-300">|</span>
            <span>
              Avg days <b className="text-slate-900">25</b>
            </span>
          </div>
        </div>

        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#dc2626] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-red-700"
        >
          <Play className="h-3.5 w-3.5 fill-current" />
          <span>Tutorial</span>
        </button>
      </div>

      {/* Stage Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ['S1', 'S1 BASE'],
            ['S2', 'S2 ADVANCING'],
            ['S3', 'S3 DISTRIBUTION'],
            ['S4', 'S4 DECLINING'],
          ] as const
        ).map(([key, label]) => {
          const active = stageTab === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setStageTab(key)}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold tracking-wide transition-colors ${
                active
                  ? 'bg-[#0f172a] text-white shadow-xs'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
              }`}
            >
              <span>{label}</span>
              {active && <span className="h-2 w-2 rounded-full bg-emerald-400" />}
            </button>
          );
        })}
      </div>

      {/* Sub-bar */}
      <div className="flex flex-wrap items-center gap-2.5 text-xs">
        <span className="text-slate-600">
          Showing <b className="text-slate-900">{filtered.length}</b> of{' '}
          <b className="text-slate-900">{stocks.length}</b>
        </span>
        <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1">
          <span className="font-semibold text-slate-600">S2*</span>
          <b className="text-blue-600">271</b>
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
            Exclude
          </span>
        </div>
        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
        >
          <BarChart3 className="h-3.5 w-3.5" />
          <span>Distribution</span>
        </button>
        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#f59e0b] px-3 py-1.5 font-bold text-slate-950 shadow-xs"
        >
          <Table2 className="h-3.5 w-3.5" />
          <span>Stocks</span>
          <span className="rounded bg-amber-600/20 px-1.5 py-0.5 text-[11px] font-extrabold">
            {filtered.length}
          </span>
        </button>
      </div>

      {/* Filter Panel */}
      <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs space-y-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-1 min-w-[220px] items-center rounded-lg border border-slate-200 bg-slate-50/50 px-3 py-1.5">
            <Search className="h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search symbol or name"
              className="w-full bg-transparent px-2 text-xs text-slate-800 placeholder:text-slate-400 focus:outline-none"
            />
          </div>
          <button
            type="button"
            onClick={() => {
              setSearch('');
              setSectorFilter('ALL');
              setMinRs(1);
            }}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Reset
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-1.5 text-xs font-bold text-emerald-700 hover:bg-emerald-100"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export {filtered.length}</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            value={sectorFilter}
            onChange={(e) => setSectorFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-medium text-slate-700"
          >
            <option value="ALL">All Sectors</option>
            {sectorsAll.slice(0, 40).map((s) => (
              <option key={s.name} value={s.name}>
                {s.name}
              </option>
            ))}
          </select>

          <select
            value={minRs}
            onChange={(e) => setMinRs(Number(e.target.value))}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 font-medium text-slate-700"
          >
            <option value={1}>RS Percentile: 1 - 100</option>
            <option value={70}>RS ≥ 70</option>
            <option value={80}>RS ≥ 80</option>
            <option value={90}>RS ≥ 90</option>
          </select>

          <button
            type="button"
            className="ml-auto flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 font-semibold text-amber-800"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            <span>+ Advanced</span>
          </button>
        </div>
      </div>

      {/* Table Toolbar & Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3.5 py-2.5">
          <div className="flex items-center gap-1 rounded-lg border border-slate-200 p-0.5 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                viewMode === 'table' ? 'bg-blue-600 text-white' : 'text-slate-600'
              }`}
            >
              <Table2 className="h-3.5 w-3.5" />
              <span>Table</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('chart')}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                viewMode === 'chart' ? 'bg-blue-600 text-white' : 'text-slate-600'
              }`}
            >
              <BarChart3 className="h-3.5 w-3.5" />
              <span>Chart</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('grid')}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 ${
                viewMode === 'grid' ? 'bg-blue-600 text-white' : 'text-slate-600'
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              <span>Grid</span>
            </button>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <button
              type="button"
              className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Add columns</span>
            </button>
            <button
              type="button"
              onClick={() => setSortAsc((v) => !v)}
              className="flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white hover:bg-blue-700"
            >
              <ArrowUpDown className="h-3.5 w-3.5" />
              <span>Days (S2)</span>
              <ChevronDown className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-2.5">STOCK</th>
                <th className="px-4 py-2.5 text-right">PRICE</th>
                <th className="px-4 py-2.5 text-right">RS</th>
                <th className="px-4 py-2.5 text-right">DAYS (S2)</th>
                <th className="px-4 py-2.5 text-right">52WK H/L</th>
                <th className="px-4 py-2.5">SECTOR</th>
                <th className="px-4 py-2.5">INDUSTRY</th>
                <th className="px-4 py-2.5 text-right">MCAP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.slice(0, 100).map((s) => {
                const fromHigh = (((s.current_price - s.week_high_52) / Math.max(1, s.week_high_52)) * 100).toFixed(1);
                const fromLow = (((s.current_price - s.week_low_52) / Math.max(1, s.week_low_52)) * 100).toFixed(1);
                return (
                  <tr
                    key={s.symbol}
                    onClick={() => navigate(`/stocks/${encodeURIComponent(s.symbol)}`)}
                    className="cursor-pointer hover:bg-blue-50/40"
                  >
                    <td className="px-4 py-2.5">
                      <div className="flex items-start gap-2.5">
                        <div className="mt-0.5 flex flex-col items-center gap-1 text-slate-400">
                          <Eye className="h-3.5 w-3.5 text-blue-500/80" />
                          <FileText className="h-3 w-3 text-slate-300" />
                        </div>
                        <div>
                          <div className="flex items-center gap-1.5">
                            <span className="h-2 w-2 rounded-full bg-emerald-500" />
                            <span className="font-bold text-blue-600">{s.symbol}</span>
                          </div>
                          <div className="text-[11px] text-slate-500">{s.name}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="font-bold text-slate-900">₹{s.current_price.toFixed(2)}</div>
                      <div className={`text-[11px] font-semibold ${s.price_change_pct >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                        {s.price_change_pct >= 0 ? '+' : ''}
                        {s.price_change_pct.toFixed(2)}%
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right font-bold text-amber-600">
                      {s.rs_percentile.toFixed(1)}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="font-bold text-emerald-600">{s.days_in_stage2}</div>
                      <div className="text-[10px] text-emerald-600">+0.0%</div>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="font-semibold text-rose-600">{fromHigh}%</div>
                      <div className="text-[11px] font-semibold text-emerald-600">+{fromLow}%</div>
                    </td>
                    <td className="px-4 py-2.5">
                      <span className="font-semibold text-blue-600">{s.sector}</span>
                    </td>
                    <td className="px-4 py-2.5">
                      <span className="font-semibold text-blue-600">{s.industry}</span>
                    </td>
                    <td className="px-4 py-2.5 text-right font-semibold text-slate-800">
                      {formatMarketCapCr(s.market_cap / 1e7)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
