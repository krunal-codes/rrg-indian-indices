import { formatDateInTimeZone } from '../data/displayDate';
import {useCallback, useEffect, useRef, useState} from 'react';
import {MoreHorizontal, RefreshCw} from 'lucide-react';
import {readApiJson} from '../data/apiResponse';
import type {AppDatasets} from '../data/liveData';
import './RefreshControls.css';

type Source = {state?: string; completed?: number; total?: number; failures?: number; message?: string};
type Job = Source & {id?: string; lastSuccessfulAt?: string; message?: string; warnings?: string[]; steps?: {label: string; ok: boolean; error?: string}[]; sources?: Record<string, Source>; sourceUpdatedAt?: Record<string, string | null>};
type Status = {market: Job; slow: Job; sources?: Record<string, Source>};
const active = (job: Job) => ['starting', 'running', 'waiting'].includes(job.state ?? '');
const updateTime = new Intl.DateTimeFormat('en-IN', {timeStyle: 'short', timeZone: 'Asia/Kolkata'});
const date = (value?: string | null) => {
  if (!value) return 'No recorded update';
  const day = formatDateInTimeZone(value, 'Asia/Kolkata');
  if (day === '—') return 'No recorded update';
  return value.length === 10 ? day : `${day} · ${updateTime.format(new Date(value))}`;
};

export function RefreshControls({onMarketUpdated}: {onMarketUpdated: (payloads: Partial<AppDatasets>) => void}) {
  const [status, setStatus] = useState<Status>({market: {state: 'idle'}, slow: {state: 'idle'}});
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [menu, setMenu] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const delivered = useRef<string | undefined>(undefined);
  const slowDelivered = useRef<string | undefined>(undefined);
  const callback = useRef(onMarketUpdated);
  callback.current = onMarketUpdated;
  const load = useCallback(async (signal?: AbortSignal) => {
    const response = await fetch('/api/refresh-jobs/status', {signal});
    const result = await readApiJson(response) as Status & {ok: boolean; error?: string};
    if (!response.ok || !result.ok) throw new Error(result.error || 'Refresh status unavailable');
    if (signal?.aborted) return;
    setStatus(result); setLoaded(true);
    if (result.slow.id && !active(result.slow) && slowDelivered.current !== result.slow.id) {
      slowDelivered.current = result.slow.id;
      window.dispatchEvent(new Event('rrg-refresh-complete'));
    }
    if (result.market.id && !active(result.market) && delivered.current !== result.market.id) {
      const response = await fetch('/api/refresh-jobs/result', {signal});
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error('Updated market datasets could not be loaded');
      if (!signal?.aborted && data.id === result.market.id) {
        callback.current(data.payloads ?? {});
        delivered.current = data.id;
        window.dispatchEvent(new Event('rrg-refresh-complete'));
      } else if (!signal?.aborted) delivered.current = result.market.id;
    }
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try { await load(controller.signal); setError(''); }
      catch (err) { if (!controller.signal.aborted) setError(err instanceof Error ? err.message : 'Refresh status unavailable'); }
      if (!controller.signal.aborted) timer = setTimeout(() => { void poll(); }, 3000);
    };
    void poll();
    return () => {controller.abort(); clearTimeout(timer);};
  }, [load]);
  useEffect(() => {
    if (!menu) return;
    const close = (event: MouseEvent) => {if (!menuRef.current?.contains(event.target as Node)) setMenu(false);};
    const escape = (event: KeyboardEvent) => {if (event.key === 'Escape') setMenu(false);};
    document.addEventListener('click', close); document.addEventListener('keydown', escape);
    return () => {document.removeEventListener('click', close); document.removeEventListener('keydown', escape);};
  }, [menu]);
  const start = async (mode: 'market' | 'slow' | 'everything') => {
    setPending(true); setMenu(false); setError('');
    try {
      const response = await fetch('/api/refresh-jobs/start', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({mode})});
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Refresh could not start');
      await load();
    } catch (err) {setError(err instanceof Error ? err.message : 'Refresh could not start');}
    finally {setPending(false);}
  };
  const sourceRunning = Object.values(status.sources ?? {}).some(source => ['starting','running'].includes(source.state ?? ''));
  return <div className="refresh-controls">
    {(['market', 'slow'] as const).map(kind => {
      const job = status[kind];
      const busy = active(job);
      const title = kind === 'market' ? 'Refresh Market Data' : 'Refresh Fundamentals';
      const sources = kind === 'slow' ? {...job.sources, ...status.sources} : undefined;
      const externallyBusy = kind === 'slow' && Object.values(status.sources ?? {}).some(source => ['starting','running'].includes(source.state ?? ''));
      const runningSources = Object.values(sources ?? {}).filter(source => ['starting','running'].includes(source.state ?? '') && source.total);
      const progressTotal = runningSources.length ? runningSources.reduce((sum, source) => sum + (source.total ?? 0), 0) : job.total || 1;
      const progressValue = runningSources.length ? runningSources.reduce((sum, source) => sum + (source.completed ?? 0), 0) : job.completed || 0;
      return <div className="refresh-control" key={kind}>
        <button className="refresh-all-btn" disabled={!loaded || pending || busy || externallyBusy} onClick={() => {void start(kind);}}
          title={kind === 'market' ? 'Prices, India & World RRG, technical screens and verified Top-Down calculations' : 'Screener consolidated fundamentals at safe provider pacing'}>
          <RefreshCw size={13} className={busy || externallyBusy ? 'spin' : undefined}/>{title}
        </button>
        <small role="status" className="refresh-control-status">
          {busy || externallyBusy ? kind === 'slow' && sources ? Object.entries(sources).map(([key, source]) => `${key === 'screener' ? 'Screener' : key}: ${['starting','running'].includes(source.state ?? '') && source.total ? `${source.completed ?? 0}/${source.total}` : source.state?.replaceAll('_', ' ')}`).join(' · ') : `${job.message} · ${job.completed ?? 0}/${job.total ?? 0}` : externallyBusy ? 'Source collection already running' : job.state === 'idle' ? '' : job.message}
          {kind === 'market' ? <span>Last successful refresh: {date(job.lastSuccessfulAt)}</span> : <><span>Screener updated: {date(job.sourceUpdatedAt?.screener)}</span><span>DVM updated: {date(job.sourceUpdatedAt?.dvm)}</span></>}
        </small>
        {(busy || externallyBusy) && <progress aria-label={`${title} progress`} max={progressTotal} value={progressValue}/>}
        {kind === 'slow' && sources && <details className="refresh-source-details"><summary>Source status</summary><div>
          {Object.entries(sources).map(([key, source]) => <p key={key}><strong>{key === 'screener' ? 'Screener.in' : 'Trendlyne DVM'}</strong> · {source.state?.replaceAll('_', ' ')}
            {source.total ? ` · ${source.completed ?? 0}/${source.total}` : ''}{source.failures ? ` · ${source.failures} unavailable` : ''}
            {source.message && <span>{source.message}</span>}
            <span>Latest successful observation: {date(job.sourceUpdatedAt?.[key])}</span></p>)}
        </div></details>}
        {job.steps?.some(s => !s.ok) && <details className="refresh-source-details"><summary>Update issues</summary><div>{job.steps.filter(s => !s.ok).map(s => <p key={s.label}>{s.label}: {s.error}</p>)}</div></details>}
        {!!job.warnings?.length && <details className="refresh-source-details"><summary>{job.warnings.length} data warnings</summary><div>{job.warnings.map((warning, index) => <p key={index}>{warning}</p>)}</div></details>}
      </div>;
    })}
    <div className="refresh-menu" ref={menuRef}>
      <button className="refresh-all-btn" aria-label="More refresh options" aria-expanded={menu} onClick={() => setMenu(!menu)}><MoreHorizontal size={17}/></button>
      {menu && <div className="refresh-menu-content"><button disabled={!loaded || pending || active(status.market) || active(status.slow) || sourceRunning} onClick={() => {void start('everything');}}>Refresh Everything</button><small>Market data first, fundamentals & scores last.</small></div>}
    </div>
    {error && <span className="refresh-controls-error" role="alert">{error}</span>}
  </div>;
}
