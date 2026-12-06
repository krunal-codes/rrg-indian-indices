import { useState, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  marketOverview,
  stage2StocksData,
  sectorsAll,
  industriesAll,
  niftyIndicesAll,
  rsScreenStocks,
  setupsSummary,
  announcementsFeed,
  coursesData,
  userProfile,
  subscriptionStatus,
  formatMarketCapCr,
} from '../data/wealthlabData';
import { StockCandleChartWidget } from '../components/widgets/StockCandleChartWidget';
import { FundamentalsCardWidget } from '../components/widgets/FundamentalsCardWidget';
import { ShareholdingCardWidget } from '../components/widgets/ShareholdingCardWidget';

export function AnalyticsBreadthPage({ title }: { title: string }) {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-bold text-slate-900">{title}</h1>
          <p className="text-xs text-slate-500">Latest market snapshot as of {marketOverview.latest_date}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[
          { label: 'Total Universe', value: marketOverview.total_stocks, color: 'text-slate-900' },
          { label: 'Stage 2 Stocks', value: `${marketOverview.stage2_stocks} (${marketOverview.stage2_percentage}%)`, color: 'text-emerald-600' },
          { label: 'Stage 1 (Basing)', value: marketOverview.stage1_stocks, color: 'text-amber-600' },
          { label: 'Stage 3 (Topping)', value: marketOverview.stage3_stocks, color: 'text-orange-600' },
          { label: 'Stage 4 (Declining)', value: marketOverview.stage4_stocks, color: 'text-rose-600' },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{card.label}</div>
            <div className={`mt-1 text-xl font-extrabold ${card.color}`}>{card.value}</div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <h2 className="mb-3 text-sm font-bold text-slate-900">Top Sectors by Stage 2 % &amp; RS</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[10px] font-bold uppercase text-slate-500">
                <th className="py-2 pr-3">Rank</th>
                <th className="py-2 pr-3">Sector</th>
                <th className="py-2 pr-3">Stocks</th>
                <th className="py-2 pr-3">Stage 2 %</th>
                <th className="py-2 pr-3">Avg RS</th>
                <th className="py-2">WoW Δ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sectorsAll.slice(0, 25).map((s) => (
                <tr key={s.name} className="hover:bg-slate-50">
                  <td className="py-2 pr-3 font-semibold text-slate-500">#{s.rank}</td>
                  <td className="py-2 pr-3 font-bold text-slate-900">{s.name}</td>
                  <td className="py-2 pr-3 text-slate-600">{s.total_stocks}</td>
                  <td className="py-2 pr-3 font-semibold text-emerald-600">{s.stage2_percentage}%</td>
                  <td className="py-2 pr-3 font-semibold text-indigo-600">{s.avg_rs_percentile.toFixed(1)}</td>
                  <td className={`py-2 font-semibold ${(s.rs_change_wow ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                    {s.rs_change_wow != null ? `${s.rs_change_wow >= 0 ? '+' : ''}${s.rs_change_wow.toFixed(1)}` : '—'}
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

export function ScreenerPage({ title, mode }: { title: string; mode: 'stage2' | 'rs' | 'equity' | 'tracking' }) {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [minRs, setMinRs] = useState(mode === 'rs' ? 80 : 0);

  const source = mode === 'rs' && Array.isArray(rsScreenStocks) && rsScreenStocks.length > 0
    ? rsScreenStocks
    : stage2StocksData.stocks;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return source
      .filter((s) => (s.rs_percentile ?? 0) >= minRs)
      .filter((s) => !q || s.symbol.toLowerCase().includes(q) || s.name.toLowerCase().includes(q) || s.sector.toLowerCase().includes(q))
      .slice(0, 100);
  }, [source, search, minRs]);

  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-bold text-slate-900">{title}</h1>
          <p className="text-xs text-slate-500">
            Showing {filtered.length} of {source.length} stocks · Updated {stage2StocksData.latest_date}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter symbol, name, sector..."
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs focus:border-blue-500 focus:outline-none"
          />
          <select
            value={minRs}
            onChange={(e) => setMinRs(Number(e.target.value))}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value={0}>All RS</option>
            <option value={70}>RS ≥ 70</option>
            <option value={80}>RS ≥ 80</option>
            <option value={90}>RS ≥ 90</option>
          </select>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Symbol</th>
                <th className="px-4 py-2.5">Sector</th>
                <th className="px-4 py-2.5 text-right">CMP</th>
                <th className="px-4 py-2.5 text-right">1D %</th>
                <th className="px-4 py-2.5 text-right">RS</th>
                <th className="px-4 py-2.5 text-right">Market Cap</th>
                <th className="px-4 py-2.5 text-right">P/E</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((s) => (
                <tr
                  key={s.symbol}
                  onClick={() => navigate(`/stocks/${encodeURIComponent(s.symbol)}`)}
                  className="cursor-pointer hover:bg-blue-50/40"
                >
                  <td className="px-4 py-2.5">
                    <div className="font-bold text-blue-600">{s.symbol}</div>
                    <div className="text-[11px] text-slate-500">{s.name}</div>
                  </td>
                  <td className="px-4 py-2.5 text-slate-600">{s.sector}</td>
                  <td className="px-4 py-2.5 text-right font-semibold text-slate-900">
                    ₹{s.current_price.toFixed(2)}
                  </td>
                  <td className={`px-4 py-2.5 text-right font-semibold ${s.price_change_pct >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                    {s.price_change_pct >= 0 ? '+' : ''}
                    {s.price_change_pct.toFixed(2)}%
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold text-indigo-600">{s.rs_percentile}</td>
                  <td className="px-4 py-2.5 text-right text-slate-600">
                    {formatMarketCapCr(s.market_cap / 1e7)}
                  </td>
                  <td className="px-4 py-2.5 text-right text-slate-600">
                    {s.pe_ratio != null ? s.pe_ratio.toFixed(1) : '—'}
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

export function GroupListPage({ title, kind }: { title: string; kind: 'industries' | 'nifty' }) {
  if (kind === 'nifty') {
    return (
      <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
        <h1 className="text-lg font-bold text-slate-900">{title}</h1>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {niftyIndicesAll.map((item) => (
            <div key={item.tv_symbol} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <div className="text-sm font-bold text-slate-900">{item.name}</div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                  Stage {item.current_stage}
                </span>
              </div>
              <div className="mt-3 flex items-center justify-between text-xs">
                <span className="text-slate-500">{item.category}</span>
                <span className="font-semibold text-indigo-600">RS {item.rs_percentile}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }
  const rows = industriesAll;
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <h1 className="text-lg font-bold text-slate-900">{title}</h1>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {rows.map((item) => (
          <div key={item.name} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between">
              <div className="text-sm font-bold text-slate-900">{item.name}</div>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                #{item.rank}
              </span>
            </div>
            <div className="mt-3 flex items-center justify-between text-xs">
              <span className="text-slate-500">{item.total_stocks} stocks</span>
              <span className="font-semibold text-emerald-600">S2 {item.stage2_percentage}%</span>
              <span className="font-semibold text-indigo-600">RS {item.avg_rs_percentile?.toFixed(1)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function SetupsPage() {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <div>
        <h1 className="text-lg font-bold text-slate-900">Chart Setups ({setupsSummary.setup_type.toUpperCase()})</h1>
        <p className="text-xs text-slate-500">Latest scan: {setupsSummary.latest_date} · {setupsSummary.total} setups</p>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Total VCP Setups</div>
          <div className="mt-1 text-2xl font-extrabold text-slate-900">{setupsSummary.total}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Avg RS</div>
          <div className="mt-1 text-2xl font-extrabold text-indigo-600">{setupsSummary.avg_rs}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Median Base Weeks</div>
          <div className="mt-1 text-2xl font-extrabold text-slate-900">{setupsSummary.median_base_weeks}w</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-[11px] font-semibold uppercase text-slate-500">Median Depth</div>
          <div className="mt-1 text-2xl font-extrabold text-emerald-600">{setupsSummary.median_depth_pct}%</div>
        </div>
      </div>
      <ScreenerPage title="Setup Candidates" mode="stage2" />
    </div>
  );
}

export function AnnouncementsPage() {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <h1 className="text-lg font-bold text-slate-900">Company Updates &amp; Filings</h1>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-bold text-slate-900">Corporate Filings ({announcementsFeed.events.length})</h2>
          <div className="divide-y divide-slate-100">
            {announcementsFeed.events.map((ev) => (
              <div key={ev.id} className="py-2.5 flex items-center justify-between gap-2 text-xs">
                <div>
                  <div className="font-bold text-slate-900">{ev.symbol_name} · <span className="font-normal text-slate-500">{ev.company_name}</span></div>
                  <div className="text-[11px] text-slate-400">{ev.event_date?.slice(0, 10)} · {ev.sector}</div>
                </div>
                <span className="rounded bg-sky-50 px-2 py-0.5 text-[10px] font-semibold text-sky-700">filing</span>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-bold text-slate-900">Earnings Presentations ({announcementsFeed.earnings.length})</h2>
          <div className="divide-y divide-slate-100">
            {announcementsFeed.earnings.map((item) => (
              <div key={item.id} className="py-2.5 flex items-center justify-between gap-2 text-xs">
                <div>
                  <div className="font-bold text-slate-900">{item.symbol_name} · <span className="font-normal text-slate-500">{item.company_name}</span></div>
                  <div className="text-[11px] text-slate-400">{item.quarter_label || 'Q2 FY27'} · {item.event_date?.slice(0, 10)}</div>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">Presentation</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export function StockDetailPage() {
  const { symbol } = useParams();
  const decoded = symbol ? decodeURIComponent(symbol) : 'NSE:MAHABANK';
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-4 space-y-4">
      <h1 className="text-lg font-bold text-slate-900">{decoded}</h1>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="h-[460px] lg:col-span-8">
          <StockCandleChartWidget symbol={decoded} />
        </div>
        <div className="h-[460px] lg:col-span-4">
          <FundamentalsCardWidget symbol={decoded} />
        </div>
        <div className="h-[260px] lg:col-span-6">
          <ShareholdingCardWidget />
        </div>
      </div>
    </div>
  );
}

export function CoursesPage() {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <h1 className="text-lg font-bold text-slate-900">Courses</h1>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(Array.isArray(coursesData) ? coursesData : []).map((c, idx) => (
          <div key={idx} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-sm font-bold text-slate-900">{String(c.title || `Course ${idx + 1}`)}</div>
            <p className="mt-1 text-xs text-slate-500">{String(c.description || 'WealthLab Stage 2 & Momentum Mastery')}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AccountPlanPage({ title }: { title: string }) {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <h1 className="text-lg font-bold text-slate-900">{title}</h1>
      <div className="max-w-xl rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-3 text-xs">
        <div className="flex justify-between">
          <span className="text-slate-500">Name</span>
          <span className="font-bold text-slate-900">{userProfile.name}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-500">Email</span>
          <span className="font-bold text-slate-900">{userProfile.email}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-500">Subscription</span>
          <span className="font-bold text-amber-700">
            {subscriptionStatus.is_trial ? `Trial (${subscriptionStatus.days_remaining} days left)` : 'Active'}
          </span>
        </div>
      </div>
    </div>
  );
}

export function GenericInfoPage({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="wl-scroll flex-1 overflow-y-auto p-5 space-y-4">
      <div>
        <h1 className="text-lg font-bold text-slate-900">{title}</h1>
        <p className="text-xs text-slate-500">{subtitle}</p>
      </div>
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-xs text-slate-600">
        {title} workspace view — connected to WealthLab logged-in session data.
      </div>
    </div>
  );
}
