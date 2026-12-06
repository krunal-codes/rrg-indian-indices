import { GripVertical, ExternalLink, Settings, X } from 'lucide-react';
import { mahabankFundamentals } from '../../data/wealthlabData';

interface Props {
  onRemove?: () => void;
}

export function ShareholdingCardWidget({ onRemove }: Props) {
  const latest = mahabankFundamentals.shareholding[0];
  const promoters = latest?.promoters_pct ?? 73.6;
  const fiis = latest?.fiis_pct ?? 6.5;
  const diis = latest?.diis_pct ?? 13.76;

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-center justify-between border-b border-slate-100 px-3 py-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold tracking-wide text-slate-800">
          <GripVertical className="h-3.5 w-3.5 text-slate-400" />
          <span className="truncate">SHAREHOLDING</span>
        </div>
        <div className="flex items-center gap-1 text-slate-400">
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

      <div className="wl-scroll flex-1 overflow-y-auto p-3.5 space-y-3">
        <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
          {latest?.quarter_label?.toUpperCase() ?? 'SEP 2026'}
        </div>

        <div className="grid grid-cols-3 gap-2">
          <div>
            <div className="text-[10px] font-bold uppercase text-indigo-600">PROMOTERS</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">{promoters.toFixed(2)}%</div>
          </div>
          <div>
            <div className="text-[10px] font-bold uppercase text-sky-600">FIIS</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">{fiis.toFixed(2)}%</div>
          </div>
          <div>
            <div className="text-[10px] font-bold uppercase text-emerald-600">DIIS</div>
            <div className="mt-0.5 text-base font-extrabold text-slate-900">{diis.toFixed(2)}%</div>
          </div>
        </div>

        {/* Stacked bar */}
        <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div style={{ width: `${promoters}%` }} className="bg-indigo-600" />
          <div style={{ width: `${fiis}%` }} className="bg-sky-500" />
          <div style={{ width: `${diis}%` }} className="bg-emerald-500" />
        </div>

        <div className="space-y-1.5 pt-1 text-[11px]">
          {mahabankFundamentals.shareholding.slice(0, 4).map((q) => (
            <div key={q.quarter_label} className="flex items-center justify-between text-slate-600">
              <span className="font-semibold">{q.quarter_label}</span>
              <span>P {q.promoters_pct?.toFixed(1)}%</span>
              <span>F {q.fiis_pct?.toFixed(1)}%</span>
              <span>D {q.diis_pct?.toFixed(1)}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
