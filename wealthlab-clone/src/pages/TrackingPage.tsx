import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, Play, Star, Settings, Plus, Upload, Search, Filter, Trash2 } from 'lucide-react';
import { stage2StocksData } from '../data/wealthlabData';

export function TrackingPage() {
  const navigate = useNavigate();
  const [tracked, setTracked] = useState<string[]>([]);
  const [showPicker, setShowPicker] = useState(false);

  const trackedRows = stage2StocksData.stocks.filter((s) => tracked.includes(s.symbol));

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-200/80 bg-gradient-to-r from-sky-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-extrabold tracking-tight text-slate-900">
          <Eye className="h-5 w-5 text-blue-600" />
          <span>Tracking</span>
          <span className="text-blue-600">List</span>
        </h1>
        <button
          type="button"
          className="flex items-center gap-1.5 rounded-lg bg-[#dc2626] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-red-700"
        >
          <Play className="h-3.5 w-3.5 fill-current" />
          <span>Tutorial</span>
        </button>
      </div>

      {/* Watchlist Pill */}
      <div className="flex items-center gap-2">
        <button
          type="button"
          className="flex items-center gap-2 rounded-lg bg-[#2563eb] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs"
        >
          <Star className="h-3.5 w-3.5 fill-current" />
          <span>My Watchlist</span>
          <span className="rounded bg-white/20 px-1.5 py-0.5 text-[10px]">{tracked.length}</span>
        </button>
        <button type="button" aria-label="Watchlist settings" className="rounded-lg p-1.5 text-slate-500 hover:bg-white">
          <Settings className="h-4 w-4" />
        </button>
      </div>

      {trackedRows.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center shadow-xs">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-slate-100 text-slate-400">
            <Eye className="h-6 w-6" />
          </div>
          <h2 className="mt-4 text-base font-bold text-slate-900">No stocks tracked yet</h2>
          <p className="mt-1.5 max-w-md text-xs text-slate-500">
            Start tracking stocks to monitor their performance. Visit any stock detail page and click the Track button.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-2.5">
            <button
              type="button"
              onClick={() => setShowPicker((v) => !v)}
              className="flex items-center gap-1.5 rounded-lg bg-[#7c3aed] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-violet-700"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Add Stocks</span>
            </button>
            <button
              type="button"
              onClick={() => setTracked(['NSE:MAHABANK', 'NSE:PCJEWELLER', 'NSE:CUPID'])}
              className="flex items-center gap-1.5 rounded-lg bg-[#2563eb] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-blue-700"
            >
              <Upload className="h-3.5 w-3.5" />
              <span>Import from TV/Excel</span>
            </button>
            <Link
              to="/rs-screen"
              className="flex items-center gap-1.5 rounded-lg bg-[#16a34a] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700"
            >
              <Search className="h-3.5 w-3.5" />
              <span>Explore RS Screen</span>
            </Link>
            <Link
              to="/stage2-stocks"
              className="flex items-center gap-1.5 rounded-lg bg-[#334155] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-slate-800"
            >
              <Filter className="h-3.5 w-3.5" />
              <span>Browse Stage 2 Stocks</span>
            </Link>
          </div>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Stock</th>
                <th className="px-4 py-2.5 text-right">CMP</th>
                <th className="px-4 py-2.5 text-right">RS</th>
                <th className="px-4 py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {trackedRows.map((s) => (
                <tr key={s.symbol} className="hover:bg-slate-50">
                  <td
                    onClick={() => navigate(`/stocks/${encodeURIComponent(s.symbol)}`)}
                    className="cursor-pointer px-4 py-2.5 font-bold text-blue-600"
                  >
                    {s.symbol} <span className="font-normal text-slate-500">· {s.name}</span>
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold">₹{s.current_price.toFixed(2)}</td>
                  <td className="px-4 py-2.5 text-right font-bold text-indigo-600">{s.rs_percentile}</td>
                  <td className="px-4 py-2.5 text-right">
                    <button
                      type="button"
                      onClick={() => setTracked((prev) => prev.filter((x) => x !== s.symbol))}
                      className="text-slate-400 hover:text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showPicker && (
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="mb-2 text-xs font-bold text-slate-800">Quick-add from Stage 2 Stocks</div>
          <div className="flex flex-wrap gap-2">
            {stage2StocksData.stocks.slice(0, 12).map((s) => (
              <button
                key={s.symbol}
                type="button"
                onClick={() => {
                  setTracked((prev) => (prev.includes(s.symbol) ? prev : [...prev, s.symbol]));
                  setShowPicker(false);
                }}
                className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-blue-600 hover:bg-blue-50"
              >
                + {s.symbol}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
