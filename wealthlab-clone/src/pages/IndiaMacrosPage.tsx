import { useState } from 'react';
import { indiaMacros } from '../data/wealthlabData';

interface MacroRow {
  name?: string;
  indicator?: string;
  units?: string;
  unit?: string;
  values?: Record<string, number | string | null> | Array<number | string | null>;
}

interface MacroGroup {
  title: string;
  months?: string[];
  rows?: MacroRow[];
  indicators?: MacroRow[];
}

export function IndiaMacrosPage() {
  const data = indiaMacros as {
    generated_at?: string;
    months?: string[];
    groups?: MacroGroup[];
    insight_index?: Array<{ version: string; label: string; headline: string; published_at: string; count: number }>;
  };

  const groups = data.groups ?? [];
  const months = (data.months ?? []).slice(0, 12);
  const [activeGroupIdx, setActiveGroupIdx] = useState(0);
  const activeGroup = groups[activeGroupIdx] ?? groups[0];
  const rows = activeGroup?.rows ?? activeGroup?.indicators ?? [];
  const latestInsight = data.insight_index?.[0];

  return (
    <div className="wl-scroll flex-1 overflow-y-auto bg-[#f3f5f9] p-4 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200/80 bg-gradient-to-r from-teal-50/90 via-white to-white px-5 py-3.5 shadow-xs">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">
            Indian <span className="text-teal-600">Economy</span> (HF Macros)
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">
            High-frequency macro indicators · {groups.length} categories · Updated{' '}
            {data.generated_at?.slice(0, 10) ?? '2026-11-26'}
          </p>
        </div>
        {latestInsight && (
          <div className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs">
            <span className="font-bold text-teal-800">{latestInsight.label}:</span>{' '}
            <span className="text-teal-700">{latestInsight.headline}</span>
          </div>
        )}
      </div>

      {/* Group Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {groups.map((g, idx) => {
          const active = idx === activeGroupIdx;
          return (
            <button
              key={g.title}
              type="button"
              onClick={() => setActiveGroupIdx(idx)}
              className={`rounded-lg px-3.5 py-2 text-xs font-bold transition-colors ${
                active
                  ? 'bg-[#0f172a] text-white shadow-xs'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {g.title}
            </button>
          );
        })}
      </div>

      {/* Macro Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="border-b border-slate-200 px-4 py-3 text-sm font-bold text-slate-900">
          {activeGroup?.title ?? 'Macro Indicators'}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Indicator</th>
                <th className="px-3 py-2.5">Unit</th>
                {months.map((m) => (
                  <th key={m} className="px-3 py-2.5 text-right">
                    {m}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r, i) => (
                <tr key={i} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-semibold text-slate-900">
                    {r.name ?? r.indicator ?? `Indicator ${i + 1}`}
                  </td>
                  <td className="px-3 py-2.5 text-slate-500">{r.units ?? r.unit ?? '—'}</td>
                  {months.map((m, mIdx) => {
                    const val = Array.isArray(r.values) ? r.values[mIdx] : r.values?.[m];
                    return (
                      <td key={m} className="px-3 py-2.5 text-right font-mono text-slate-700">
                        {val != null ? String(val) : '—'}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
