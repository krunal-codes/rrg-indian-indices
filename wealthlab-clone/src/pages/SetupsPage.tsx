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
  Target,
} from 'lucide-react';
import { setupsSummary, stage2StocksData, sectorsAll } from '../data/wealthlabData';
import { StockCandleChartWidget } from '../components/widgets/StockCandleChartWidget';

export function SetupsPage() {
  const navigate = useNavigate();
  const [patternTab, setPatternTab] = useState<'cup' | 'htf' | 'myb' | 'ipo'>('cup');
  const [phase, setPhase] = useState<'all' | 'forming' | 'breakout' | 'continuation'>('forming');
  const [viewMode, setViewMode] = useState<'table' | 'chart' | 'grid'>('grid');
  const [search, setSearch] = useState('');
  const [sectorFilter, setSectorFilter] = useState('ALL');

  const candidates = useMemo(() => {
    const q = search.trim().toLowerCase();
    return stage2StocksData.stocks
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => !q || s.symbol.toLowerCase().includes(q) || s.name.toLowerCase().includes(q))
      .slice(0, 32);
  }, [search, sectorFilter]);

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200/80 bg-gradient-to-r from-rose-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
          <Target className="h-5 w-5 text-rose-600" />
          <span>Chart</span>
          <span className="text-rose-600">Setups</span>
        </h1>
        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#dc2626] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-red-700"
        >
          <Play className="h-3.5 w-3.5 fill-current" />
          <span>Tutorial</span>
        </button>
      </div>

      {/* Pattern Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ['cup', 'CUP & HANDLE', 59],
            ['htf', 'HIGH TIGHT FLAG', 21],
            ['myb', 'MULTI-YEAR BREAKOUT', 150],
            ['ipo', 'IPO BASE', 22],
          ] as const
        ).map(([key, label, count]) => {
          const active = patternTab === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setPatternTab(key)}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold tracking-wide transition-colors ${
                active
                  ? 'bg-[#0f172a] text-white shadow-xs'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <span>{label}</span>
              <span className={active ? 'text-slate-300' : 'text-slate-400'}>{count}</span>
              {active && <span className="h-2 w-2 rounded-full bg-rose-400" />}
            </button>
          );
        })}
      </div>

      {/* Sub-bar */}
      <div className="flex flex-wrap items-center gap-2.5 text-xs">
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
          <span>Setups</span>
          <span className="rounded bg-amber-600/20 px-1.5 py-0.5 text-[11px] font-extrabold">
            {candidates.length}
          </span>
        </button>
      </div>

      {/* Phase Pills & Summary */}
      <div className="space-y-2">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {(
            [
              ['all', 'All', 59],
              ['forming', 'Forming', 32],
              ['breakout', 'Fresh Breakouts', 5],
              ['continuation', 'Continuation', 22],
            ] as const
          ).map(([key, label, count]) => {
            const active = phase === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setPhase(key)}
                className={`rounded-full px-3 py-1 font-semibold transition-colors ${
                  active
                    ? 'border border-rose-300 bg-rose-50 text-rose-700'
                    : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {label} <span className="ml-1 font-bold">{count}</span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600">
          <span>
            Avg RS <b className="text-slate-900">{setupsSummary.avg_rs}</b>
          </span>
          <span>
            Median Base <b className="text-slate-900">{setupsSummary.median_base_weeks}w</b>
          </span>
          <span>
            Median Depth <b className="text-slate-900">{setupsSummary.median_depth_pct}%</b>
          </span>
          <span>
            Detections <b className="text-slate-900">{candidates.length}</b> of {setupsSummary.total}
          </span>
        </div>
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
            }}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Reset
          </button>
          <button
            type="button"
            className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-1.5 text-xs font-bold text-emerald-700"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export {candidates.length}</span>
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

          <button
            type="button"
            className="ml-auto flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 font-semibold text-amber-800"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            <span>+ Advanced</span>
          </button>
        </div>
      </div>

      {/* View Switcher + Grid of Charts */}
      <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs space-y-3">
        <div className="flex items-center justify-between">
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
        </div>

        <div className="rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-1.5 text-[11px] font-medium text-amber-900">
          Double-click a chart (or use the icon) to open its full view · Click the symbol to open the stock page.
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {candidates.slice(0, 6).map((s) => (
            <div
              key={s.symbol}
              onDoubleClick={() => navigate(`/stocks/${encodeURIComponent(s.symbol)}`)}
              className="h-[340px]"
            >
              <StockCandleChartWidget symbol={s.symbol} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
