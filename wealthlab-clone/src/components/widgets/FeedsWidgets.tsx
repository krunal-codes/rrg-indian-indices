import { GripVertical, ChevronDown, FileText } from 'lucide-react';
import { announcementsFeed } from '../../data/wealthlabData';

export function EarningsUpdatesWidget() {
  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-center gap-2 border-b border-slate-100 px-3 py-2.5">
        <GripVertical className="h-3.5 w-3.5 text-slate-400 shrink-0" />
        <button type="button" className="flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">
          <span>20 / 20 sectors</span>
          <ChevronDown className="h-3 w-3 text-slate-400" />
        </button>
        <button type="button" className="flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">
          <span>28 / 28 industries</span>
          <ChevronDown className="h-3 w-3 text-slate-400" />
        </button>
      </div>

      <div className="wl-scroll flex-1 divide-y divide-slate-100 overflow-y-auto px-3">
        {announcementsFeed.earnings.slice(0, 15).map((item) => (
          <div key={item.id} className="py-2.5 space-y-1">
            <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
              {item.quarter_label || 'UNKNOWN'} · {item.event_date?.slice(0, 7) || 'DEC 2026'}
            </div>
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-extrabold text-slate-900">{item.symbol_name}</span>
              <div className="flex items-center gap-1">
                <span className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                  <FileText className="h-2.5 w-2.5" />
                  Presentation
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AnnouncementsFeedWidget() {
  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-center gap-2 border-b border-slate-100 px-3 py-2.5">
        <GripVertical className="h-3.5 w-3.5 text-slate-400 shrink-0" />
        <button type="button" className="flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">
          <span>21 / 21 sectors</span>
          <ChevronDown className="h-3 w-3 text-slate-400" />
        </button>
        <button type="button" className="flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">
          <span>35 / 35 industries</span>
          <ChevronDown className="h-3 w-3 text-slate-400" />
        </button>
      </div>

      <div className="wl-scroll flex-1 divide-y divide-slate-100 overflow-y-auto px-3">
        {announcementsFeed.events.slice(0, 15).map((ev) => (
          <div key={ev.id} className="flex items-start justify-between gap-2 py-2.5">
            <div className="min-w-0">
              <div className="text-[10px] font-semibold uppercase text-slate-400">
                {ev.event_date?.slice(0, 10) || "04 DEC'26"}
              </div>
              <div className="mt-0.5 text-xs font-extrabold text-slate-900">{ev.symbol_name}</div>
              <div className="truncate text-[11px] text-slate-500">{ev.company_name}</div>
            </div>
            <span className="shrink-0 rounded-md bg-sky-50 px-2 py-0.5 text-[10px] font-semibold text-sky-700">
              filing
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
