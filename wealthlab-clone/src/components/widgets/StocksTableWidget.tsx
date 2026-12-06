import { useState, useMemo } from 'react';
import {
  GripVertical,
  ArrowLeft,
  ExternalLink,
  Plus,
  ArrowUpDown,
  ChevronDown,
  SlidersHorizontal,
  Eye,
  FileText,
} from 'lucide-react';
import { stage2StocksData } from '../../data/wealthlabData';

interface Props {
  title?: string;
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
}

export function StocksTableWidget({ title = '49 / 2,265 stocks', selectedSymbol, onSelectSymbol }: Props) {
  const [sortDesc, setSortDesc] = useState(true);
  const [filterText, setFilterText] = useState('');
  const [showFilter, setShowFilter] = useState(false);

  const rows = useMemo(() => {
    const base = stage2StocksData.stocks.slice(0, 49);
    const filtered = filterText.trim()
      ? base.filter(
          (s) =>
            s.symbol.toLowerCase().includes(filterText.toLowerCase()) ||
            s.name.toLowerCase().includes(filterText.toLowerCase())
        )
      : base;
    return [...filtered].sort((a, b) =>
      sortDesc ? b.rs_percentile - a.rs_percentile : a.rs_percentile - b.rs_percentile
    );
  }, [sortDesc, filterText]);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 px-3 py-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
          <GripVertical className="h-3.5 w-3.5 text-slate-400" />
          <span>{title}</span>
          <button
            type="button"
            onClick={() => setFilterText('')}
            className="flex items-center gap-0.5 text-[11px] font-medium text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-3 w-3" />
            <span>Back</span>
          </button>
        </div>
        <button type="button" aria-label="Open full page" className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700">
          <ExternalLink className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Controls */}
      <div className="flex items-center justify-between gap-2 border-b border-slate-100 px-3 py-2">
        <button
          type="button"
          aria-label="Customise Columns"
          className="flex h-7 w-7 items-center justify-center rounded-md border border-slate-200 text-slate-600 hover:bg-slate-50"
        >
          <Plus className="h-3.5 w-3.5" />
        </button>

        <div className="flex items-center overflow-hidden rounded-md bg-blue-600 text-white shadow-xs">
          <button
            type="button"
            onClick={() => setSortDesc((d) => !d)}
            className="flex items-center gap-1 px-2.5 py-1 text-xs font-semibold hover:bg-blue-700"
            title={sortDesc ? 'Descending — click to sort ascending' : 'Ascending'}
          >
            <ArrowUpDown className="h-3 w-3" />
            <ChevronDown className="h-3 w-3" />
          </button>
        </div>

        <button
          type="button"
          onClick={() => setShowFilter((v) => !v)}
          aria-label="Filter and configure this table"
          className="flex h-7 w-7 items-center justify-center rounded-md border border-slate-200 text-slate-600 hover:bg-slate-50"
        >
          <SlidersHorizontal className="h-3.5 w-3.5" />
        </button>
      </div>

      {showFilter && (
        <div className="border-b border-slate-100 px-3 py-1.5">
          <input
            type="search"
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Filter symbols..."
            className="w-full rounded border border-slate-200 px-2 py-1 text-xs focus:border-blue-500 focus:outline-none"
          />
        </div>
      )}

      {/* Column header */}
      <div className="border-b border-slate-100 bg-slate-50/80 px-3 py-1.5 text-center text-[10px] font-bold uppercase tracking-wider text-slate-500">
        STOCK
      </div>

      {/* Rows */}
      <div className="wl-scroll flex-1 divide-y divide-slate-100 overflow-y-auto">
        {rows.map((stock, idx) => {
          const isSelected = stock.symbol === selectedSymbol;
          const badge = idx % 4 === 2 ? 'MYB' : idx % 4 === 3 ? 'HTF' : null;
          return (
            <button
              key={stock.symbol}
              type="button"
              onClick={() => onSelectSymbol(stock.symbol)}
              className={`flex w-full items-start gap-2.5 px-3 py-2.5 text-left transition-colors hover:bg-blue-50/50 ${
                isSelected ? 'bg-blue-50/80' : ''
              }`}
            >
              <div className="mt-0.5 flex flex-col items-center gap-1 text-slate-400">
                <Eye className="h-3.5 w-3.5 text-blue-500/80" />
                <FileText className="h-3 w-3 text-slate-300" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5">
                  {stock.current_stage === 2 && (
                    <span className="h-2 w-2 shrink-0 rounded-full bg-emerald-500" />
                  )}
                  <span className="truncate text-xs font-bold text-blue-600">{stock.symbol}</span>
                  {badge && (
                    <span className="rounded bg-sky-100 px-1.5 py-0.5 text-[9px] font-bold text-sky-700">
                      {badge}
                    </span>
                  )}
                </div>
                <div className="mt-0.5 truncate text-[11px] text-slate-500">{stock.name}</div>
              </div>
              <div className="text-right text-[11px]">
                <div className="font-semibold text-slate-800">₹{stock.current_price.toFixed(1)}</div>
                <div className="text-[10px] font-semibold text-emerald-600">RS {stock.rs_percentile}</div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
