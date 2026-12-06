import { useState, useMemo } from 'react';
import { GripVertical, ExternalLink, Settings, X } from 'lucide-react';
import { mahabankFundamentals, formatMarketCapCr, stage2StocksData } from '../../data/wealthlabData';

interface Props {
  symbol: string;
  onRemove?: () => void;
}

export function FundamentalsCardWidget({ symbol, onRemove }: Props) {
  const [period, setPeriod] = useState<'ANNUAL' | 'QUARTERLY'>('QUARTERLY');

  const snapshot = useMemo(() => {
    if (symbol === 'NSE:MAHABANK') return mahabankFundamentals.snapshot;
    const found = stage2StocksData.stocks.find((s) => s.symbol === symbol);
    if (!found) return mahabankFundamentals.snapshot;
    return {
      ...mahabankFundamentals.snapshot,
      market_cap_cr: Math.round(found.market_cap / 1e7),
      current_price: found.current_price,
      high_52w: found.week_high_52,
      low_52w: found.week_low_52,
      pe_ratio: found.pe_ratio ?? mahabankFundamentals.snapshot.pe_ratio,
      roe: found.roe_percent ?? mahabankFundamentals.snapshot.roe,
    };
  }, [symbol]);

  const low = snapshot.low_52w ?? 56;
  const high = snapshot.high_52w ?? 100;
  const cmp = snapshot.current_price ?? 99.99;
  const posPct = Math.min(100, Math.max(0, ((cmp - low) / Math.max(1, high - low)) * 100));
  const fromLowPct = (((cmp - low) / Math.max(1, low)) * 100).toFixed(1);
  const fromHighPct = (((cmp - high) / Math.max(1, high)) * 100).toFixed(1);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 px-3 py-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold tracking-wide text-slate-800">
          <GripVertical className="h-3.5 w-3.5 text-slate-400" />
          <span className="truncate">FUNDAMENTALS</span>
        </div>
        <div className="flex items-center gap-1.5 text-slate-400">
          <button type="button" aria-label="Open full page" className="rounded p-1 hover:bg-slate-100 hover:text-slate-700">
            <ExternalLink className="h-3.5 w-3.5" />
          </button>
          <button type="button" aria-label="Configure" className="rounded p-1 hover:bg-slate-100 hover:text-slate-700">
            <Settings className="h-3.5 w-3.5" />
          </button>
          {onRemove && (
            <button type="button" onClick={onRemove} aria-label="Remove widget" className="rounded p-1 hover:bg-slate-100 hover:text-rose-600">
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Body */}
      <div className="wl-scroll flex-1 overflow-y-auto p-3.5 space-y-4">
        {/* Market Cap */}
        <div>
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            MARKET CAP
          </div>
          <div className="mt-0.5 text-xl font-extrabold tracking-tight text-slate-900">
            {formatMarketCapCr(snapshot.market_cap_cr)}
          </div>
        </div>

        {/* 52W Range */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            <span>52W LOW</span>
            <span>52W HIGH</span>
          </div>
          <div className="relative h-2 w-full rounded-full bg-gradient-to-r from-rose-200 via-amber-100 to-emerald-300">
            <div
              style={{ left: `${posPct}%` }}
              className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-emerald-700 bg-white shadow"
            />
          </div>
          <div className="grid grid-cols-3 text-center text-[11px]">
            <div className="text-left">
              <div className="font-bold text-slate-800">₹{low.toFixed(0)}</div>
              <div className="text-[10px] font-medium text-emerald-600">+{fromLowPct}%</div>
            </div>
            <div>
              <div className="font-bold text-slate-900">₹{cmp.toFixed(0)}</div>
              <div className="text-[10px] font-semibold text-slate-400">CMP</div>
            </div>
            <div className="text-right">
              <div className="font-bold text-slate-800">₹{high.toFixed(0)}</div>
              <div className="text-[10px] font-medium text-rose-600">{fromHighPct}%</div>
            </div>
          </div>
        </div>

        {/* Key Ratios */}
        <div>
          <div className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            KEY RATIOS
          </div>
          <div className="grid grid-cols-3 gap-2">
            {[
              { label: 'P/E', value: snapshot.pe_ratio?.toFixed(1) ?? '9.3' },
              { label: 'PEG', value: snapshot.peg_ratio?.toFixed(1) ?? '0.3' },
              { label: 'P/B', value: snapshot.price_to_book?.toFixed(1) ?? '2.0' },
              { label: 'ROE', value: `${(snapshot.roe ?? 22.6).toFixed(1)}%` },
              { label: 'ROCE', value: `${(snapshot.roce ?? 6.0).toFixed(1)}%` },
              { label: 'DIV YLD', value: `${(snapshot.dividend_yield_pct ?? 2.3).toFixed(1)}%` },
            ].map((item) => (
              <div
                key={item.label}
                className="rounded-lg border border-slate-200 bg-slate-50/60 px-2.5 py-2"
              >
                <div className="text-[10px] font-semibold uppercase text-slate-400">{item.label}</div>
                <div className="mt-0.5 text-sm font-bold text-slate-900">{item.value}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Quarterly / Annual P&L */}
        <div className="space-y-2.5">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            QUARTERLY P&amp;L
          </div>
          <div className="grid grid-cols-2 rounded-lg border border-slate-200 p-0.5 text-[11px] font-bold">
            <button
              type="button"
              onClick={() => setPeriod('ANNUAL')}
              className={`rounded-md py-1 transition-colors ${
                period === 'ANNUAL' ? 'bg-emerald-700 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              ANNUAL
            </button>
            <button
              type="button"
              onClick={() => setPeriod('QUARTERLY')}
              className={`rounded-md py-1 transition-colors ${
                period === 'QUARTERLY' ? 'bg-emerald-700 text-white' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              QUARTERLY
            </button>
          </div>

          <div className="divide-y divide-slate-100 text-[11px]">
            {(period === 'QUARTERLY'
              ? mahabankFundamentals.quarterly.slice(0, 5)
              : mahabankFundamentals.annual_eps.slice(0, 5)
            ).map((row, idx) => {
              const label = 'quarter_label' in row ? row.quarter_label : row.year_label;
              const growth = 'eps_growth_yoy_pct' in row ? row.eps_growth_yoy_pct : row.eps_growth_pct;
              return (
                <div key={idx} className="flex items-center justify-between py-1.5">
                  <span className="font-semibold text-slate-700">{label}</span>
                  <span className="text-slate-600">
                    EPS <b>{row.eps ?? '—'}</b>
                  </span>
                  <span
                    className={`font-semibold ${
                      (growth ?? 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {growth != null ? `${growth >= 0 ? '+' : ''}${growth.toFixed(1)}%` : '—'}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
