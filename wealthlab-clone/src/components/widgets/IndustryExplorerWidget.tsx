import { GripVertical, ExternalLink } from 'lucide-react';
import { sectorsAll } from '../../data/wealthlabData';

export function IndustryExplorerWidget() {
  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-center justify-between border-b border-slate-100 px-3 py-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold tracking-wide text-slate-800">
          <GripVertical className="h-3.5 w-3.5 text-slate-400" />
          <span>INDUSTRY EXPLORER</span>
        </div>
        <ExternalLink className="h-3.5 w-3.5 text-slate-400" />
      </div>

      <div className="wl-scroll flex-1 divide-y divide-slate-100 overflow-y-auto px-3">
        {sectorsAll.slice(0, 20).map((sec) => (
          <div key={sec.name} className="flex items-center justify-between py-2 text-xs">
            <div className="min-w-0 pr-2">
              <div className="truncate font-semibold text-slate-800">{sec.name}</div>
              <div className="text-[10px] text-slate-400">
                Rank #{sec.rank} · {sec.total_stocks} stocks
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-bold text-emerald-700">
                S2 {sec.stage2_percentage}%
              </span>
              <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700">
                RS {sec.avg_rs_percentile.toFixed(0)}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
