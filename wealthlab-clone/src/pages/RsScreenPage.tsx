import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Gauge,
  Play,
  BarChart3,
  Table2,
  LayoutGrid,
  Search,
  Download,
  SlidersHorizontal,
  Plus,
  ArrowUpDown,
  ChevronDown,
  Eye,
  FileText,
} from 'lucide-react';
import { rsScreenStocks, stage2StocksData, sectorsAll, formatMarketCapCr } from '../data/wealthlabData';

export function RsScreenPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [sectorFilter, setSectorFilter] = useState('ALL');
  const [minRs, setMinRs] = useState(81);

  const source = Array.isArray(rsScreenStocks) && rsScreenStocks.length > 0 ? rsScreenStocks : stage2StocksData.stocks;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return source
      .filter((s) => (s.rs_percentile ?? 0) >= minRs)
      .filter((s) => (sectorFilter === 'ALL' ? true : s.sector === sectorFilter))
      .filter((s) => !q || s.symbol.toLowerCase().includes(q) || s.name.toLowerCase().includes(q));
  }, [source, search, sectorFilter, minRs]);

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-200/80 bg-gradient-to-r from-indigo-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
            <Gauge className="h-5 w-5 text-blue-600" />
            <span>RS</span>
            <span className="text-blue-600">Screen</span>
          </h1>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-600">
            <span>
              High RS <b className="text-blue-600">{filtered.length}</b>
            </span>
            <span className="text-slate-300">|</span>
            <span>
              Small Cap <b className="text-purple-600">23%</b>
            </span>
            <span className="text-slate-300">|</span>
            <span>
              In Stage 2 <b className="text-emerald-600">62%</b>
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

      {/* Sub-bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-2">
          <button
            type="button"
            className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-semibold text-slate-700"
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

        <div className="flex items-center gap-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">RS BAND</span>
          <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-bold text-blue-600">
            RS {minRs} – 100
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
              setMinRs(81);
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
            <span>Export {filtered.length}</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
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

          <div className="flex items-center gap-2">
            <span className="text-slate-500 font-medium">RS Percentile:</span>
            <input
              type="range"
              min={50}
              max={98}
              value={minRs}
              onChange={(e) => setMinRs(Number(e.target.value))}
              className="w-32 accent-amber-500"
            />
            <span className="font-bold text-slate-800">{minRs} – 100</span>
          </div>

          <button
            type="button"
            className="ml-auto flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 font-semibold text-amber-800"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            <span>+ Advanced</span>
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="flex items-center justify-between border-b border-slate-200 px-3.5 py-2.5 text-xs">
          <div className="flex items-center gap-1 rounded-lg border border-slate-200 p-0.5 font-semibold">
            <span className="flex items-center gap-1 rounded-md bg-blue-600 px-2.5 py-1 text-white">
              <Table2 className="h-3.5 w-3.5" /> Table
            </span>
            <span className="flex items-center gap-1 rounded-md px-2.5 py-1 text-slate-600">
              <BarChart3 className="h-3.5 w-3.5" /> Chart
            </span>
            <span className="flex items-center gap-1 rounded-md px-2.5 py-1 text-slate-600">
              <LayoutGrid className="h-3.5 w-3.5" /> Grid
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button type="button" className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-700">
              <Plus className="h-3.5 w-3.5" /> Add columns
            </button>
            <button type="button" className="flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white">
              <ArrowUpDown className="h-3.5 w-3.5" /> RS <ChevronDown className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">STOCK</th>
                <th className="px-4 py-2.5 text-right">PRICE</th>
                <th className="px-4 py-2.5 text-right">RS</th>
                <th className="px-4 py-2.5 text-center">STAGE</th>
                <th className="px-4 py-2.5 text-right">DAYS</th>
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
                      <div className="flex items-start gap-2">
                        <div className="mt-0.5 flex flex-col gap-1 text-slate-400">
                          <Eye className="h-3.5 w-3.5 text-blue-500/80" />
                          <FileText className="h-3 w-3 text-slate-300" />
                        </div>
                        <div>
                          <div className="font-bold text-blue-600">{s.symbol}</div>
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
                    <td className="px-4 py-2.5 text-center">
                      <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                        S{s.current_stage}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right font-bold text-amber-600">{s.days_in_stage2}</td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="font-semibold text-rose-600">{fromHigh}%</div>
                      <div className="text-[11px] font-semibold text-emerald-600">+{fromLow}%</div>
                    </td>
                    <td className="px-4 py-2.5 font-semibold text-blue-600">{s.sector}</td>
                    <td className="px-4 py-2.5 font-semibold text-blue-600">{s.industry}</td>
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
