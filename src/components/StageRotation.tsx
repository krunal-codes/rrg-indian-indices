import { formatDisplayDate } from '../data/displayDate';
import { readApiJson } from '../data/apiResponse';
import { useEffect, useState } from 'react';
import { type Timeframe, type Quadrant } from '../types/rrg';
export interface RotationPoint { date: string; rsRatio: number; rsMomentum: number; partial: boolean }
export interface RotationSeries { points: RotationPoint[]; status: string; asOf: string | null; quadrant?: Quadrant | null }
export interface RotationItem { id?: string; name?: string; sector?: string; benchmark: string | null; reason?: string; series: Partial<Record<Timeframe, RotationSeries>> }
export interface RotationData { sectors: (RotationItem & { id: string; name: string })[]; stocks: Record<string, RotationItem> }
export function useStageRotation(symbolKey: string, asOf: string, source: unknown) {
  const [state, setState] = useState<{key: string; data?: RotationData; error?: string}>({key: ''});
  const key = `${symbolKey}|${asOf}`;
  useEffect(() => {
    const controller = new AbortController();
    if (!JSON.parse(symbolKey).length) {
      setState({key, data:{sectors:[], stocks:{}}});
      return ()=>controller.abort();
    }
    setState({key});
    void fetch('/api/india/stage-rotation', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({symbols:JSON.parse(symbolKey), asOf}), signal:controller.signal })
      .then(async r => { const body = await readApiJson(r); if (!r.ok || !body.ok) throw new Error(body.error || 'Rotation unavailable'); if (!controller.signal.aborted) setState({key, data:body}); })
      .catch(e => { if (!controller.signal.aborted) setState({key, error: e instanceof Error ? e.message : 'Rotation unavailable'}); });
    return () => controller.abort();
  }, [key, symbolKey, asOf, source]);
  return state.key === key ? state : {key};
}
export function RotationBadge({item, timeframe}: {item?: RotationItem; timeframe:Timeframe}) {
  const series = item?.series[timeframe];
  return <span title={item?.benchmark ? `${item.benchmark.replaceAll('_',' ')} · ${series?.asOf ? formatDisplayDate(series.asOf) : 'Unavailable'}${series?.status === 'short_window' ? ' · Short history' : ''}${series?.points.at(-1)?.partial ? ' · Partial period' : ''}` : item?.reason ?? 'Rotation unavailable'}>{series?.quadrant ? <span className={`quadrant-badge badge-${series.quadrant.toLowerCase()}`}>{series.quadrant}{series.status === 'short_window' ? '*' : ''}{series.points.at(-1)?.partial ? ' ◦' : ''}</span> : <span className="terminal-subtitle">Unavailable</span>}</span>;
}
