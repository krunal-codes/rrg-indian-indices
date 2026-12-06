import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Play, LayoutGrid, Compass, Search, Bell } from 'lucide-react';
import { stage2StocksData, formatMarketCapCr } from '../data/wealthlabData';

const IDEAS = [
  { group: 'GROWTH', title: 'CANSLIM Earnings', conditions: 6, minRs: 80, minEps: 20 },
  { group: 'GROWTH', title: 'Earnings Acceleration', conditions: 3, minRs: 70, minEps: 15 },
  { group: 'VALUE', title: 'Low PEG Stage 2', conditions: 4, minRs: 75, minEps: 10 },
  { group: 'QUALITY', title: 'High ROE Momentum', conditions: 5, minRs: 85, minEps: 12 },
];

export function EquityScreenPage() {
  const navigate = useNavigate();
  const [tab, setTab] = useState<'build' | 'results'>('build');
  const [metricQuery, setMetricQuery] = useState('');
  const [selectedIdea, setSelectedIdea] = useState(IDEAS[0]);
  const [ideaSearch, setIdeaSearch] = useState('');

  const results = useMemo(() => {
    return stage2StocksData.stocks
      .filter((s) => s.rs_percentile >= selectedIdea.minRs)
      .slice(0, 60);
  }, [selectedIdea]);

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-3">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200/80 bg-gradient-to-r from-amber-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
            <Sparkles className="h-5 w-5 text-amber-500" />
            <span>Equity</span>
            <span className="text-amber-600">Screen</span>
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">
            Compose multi-quarter conditions across P&amp;L, valuation, and shareholding fundamentals.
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

      {/* Tabs */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setTab('build')}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold ${
              tab === 'build'
                ? 'bg-[#0f172a] text-white'
                : 'border border-slate-200 bg-white text-slate-600'
            }`}
          >
            <span>BUILD</span>
            {tab === 'build' && <span className="h-2 w-2 rounded-full bg-amber-400" />}
          </button>
          <button
            type="button"
            onClick={() => setTab('results')}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold ${
              tab === 'results'
                ? 'bg-[#0f172a] text-white'
                : 'border border-slate-200 bg-white text-slate-600'
            }`}
          >
            <span>RESULTS ({results.length})</span>
          </button>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600">
          <Bell className="h-3.5 w-3.5" />
          <span>Get updates</span>
        </div>
      </div>

      {tab === 'build' ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          {/* Left Query Builder */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-8 space-y-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
              <Sparkles className="h-3.5 w-3.5" />
              <span>BUILD YOUR EARNINGS QUERY</span>
            </div>

            <div className="space-y-1.5">
              <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">METRIC</div>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={metricQuery}
                  onChange={(e) => setMetricQuery(e.target.value)}
                  placeholder="Pick a metric, e.g. profit, opm, pe, sector"
                  className="flex-1 min-w-[240px] rounded-lg border border-amber-300 bg-amber-50/40 px-3.5 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-amber-500 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setTab('results')}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <LayoutGrid className="h-3.5 w-3.5" />
                  <span>Browse all fields</span>
                </button>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
              <span className="text-slate-400">Popular</span>
              {['EPS growth', 'Sales growth', 'Operating margin', 'P/E', 'RSI weekly', 'Promoter holding'].map((tag) => (
                <button
                  key={tag}
                  type="button"
                  onClick={() => setMetricQuery(tag)}
                  className="rounded-md bg-slate-100 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-200"
                >
                  {tag}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setTab('results')}
              className="flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:underline"
            >
              <Compass className="h-3.5 w-3.5" />
              <span>start from a Screen Idea</span>
            </button>
          </div>

          {/* Right Saved / Ideas Panel */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs lg:col-span-4 space-y-3">
            <div className="flex items-center border-b border-slate-200 text-xs font-bold">
              <span className="flex-1 pb-2 text-center text-slate-500">
                Saved <span className="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px]">0</span>
              </span>
              <span className="flex-1 border-b-2 border-indigo-600 pb-2 text-center text-indigo-600">
                Ideas <span className="ml-1 rounded bg-indigo-50 px-1.5 py-0.5 text-[10px]">13</span>
              </span>
            </div>

            <div className="flex items-center rounded-lg border border-slate-200 px-2.5 py-1.5">
              <Search className="h-3.5 w-3.5 text-slate-400" />
              <input
                type="search"
                value={ideaSearch}
                onChange={(e) => setIdeaSearch(e.target.value)}
                placeholder="Search ideas"
                className="w-full bg-transparent px-2 text-xs focus:outline-none"
              />
            </div>

            <div className="divide-y divide-slate-100 text-xs">
              {IDEAS.filter((i) => !ideaSearch || i.title.toLowerCase().includes(ideaSearch.toLowerCase())).map((idea) => (
                <button
                  key={idea.title}
                  type="button"
                  onClick={() => {
                    setSelectedIdea(idea);
                    setTab('results');
                  }}
                  className="flex w-full items-center justify-between py-2.5 text-left hover:bg-slate-50 px-1 rounded"
                >
                  <div>
                    <div className="text-[10px] font-bold text-indigo-600">{idea.group}</div>
                    <div className="font-bold text-slate-900">{idea.title}</div>
                  </div>
                  <span className="text-[11px] text-slate-400">{idea.conditions} conditions</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
          <div className="border-b border-slate-200 px-4 py-3 text-xs font-bold text-slate-800">
            {selectedIdea.title} — {results.length} matching stocks
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Stock</th>
                  <th className="px-4 py-2.5">Sector</th>
                  <th className="px-4 py-2.5 text-right">CMP</th>
                  <th className="px-4 py-2.5 text-right">RS</th>
                  <th className="px-4 py-2.5 text-right">P/E</th>
                  <th className="px-4 py-2.5 text-right">MCAP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {results.map((s) => (
                  <tr
                    key={s.symbol}
                    onClick={() => navigate(`/stocks/${encodeURIComponent(s.symbol)}`)}
                    className="cursor-pointer hover:bg-blue-50/40"
                  >
                    <td className="px-4 py-2.5 font-bold text-blue-600">{s.symbol}</td>
                    <td className="px-4 py-2.5 text-slate-600">{s.sector}</td>
                    <td className="px-4 py-2.5 text-right font-semibold">₹{s.current_price.toFixed(2)}</td>
                    <td className="px-4 py-2.5 text-right font-bold text-indigo-600">{s.rs_percentile}</td>
                    <td className="px-4 py-2.5 text-right text-slate-600">{s.pe_ratio?.toFixed(1) ?? '—'}</td>
                    <td className="px-4 py-2.5 text-right text-slate-600">{formatMarketCapCr(s.market_cap / 1e7)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
