import { useEffect, useState } from 'react';
import { readApiJson } from '../data/apiResponse';
import { dvmDate, dvmGrade, dvmStatus, type DvmScore } from '../data/dvm';

export function useDvmScores(enabled = true) {
  const [revision, setRevision] = useState(0);
  const [starting, setStarting] = useState(false);
  const [state, setState] = useState<{ stocks: Record<string, DvmScore>; error: string | null; loading: boolean; collector?: {state:string; message:string; total?:number; completed?:number; available?:number; currentSymbol?:string} }>({ stocks: {}, error: null, loading: true });
  const startCollector = async (action: 'collect' | 'login') => {
    setStarting(true);
    try {
      const response = await fetch('/api/india/dvm/collect', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});
      const body = await readApiJson(response);
      if (!response.ok || !body.ok) throw new Error(body.error || 'Could not start collector');
      setState(previous=>({...previous,collector:body.collector,error:null}));
      setRevision(value=>value+1);
    } catch (error) {
      setState(previous=>({...previous,error:error instanceof Error ? error.message : 'Collector unavailable'}));
    } finally { setStarting(false); }
  };
  useEffect(() => {
    if (!enabled) return;
    let stopped = false;
    let controller: AbortController | undefined;
    const load = async () => {
      controller?.abort();
      controller = new AbortController();
      const signal = controller.signal;
      try {
        const response = await fetch('/api/india/dvm', { signal });
        const body = await readApiJson(response);
        if (!response.ok || !body.ok) throw new Error(body.error || 'DVM unavailable');
        if (!stopped && !signal.aborted) setState({ stocks: body.stocks, error: null, loading: false, collector:body.collector });
      } catch {
        if (!stopped && !signal.aborted) setState(previous => ({ ...previous, error: 'DVM cache unavailable', loading: false }));
      }
    };
    void load();
    // Local cache reads only; opening/filtering the dashboard never scrapes the provider.
    const timer = window.setInterval(() => void load(), 5000);
    const focus = () => void load();
    window.addEventListener('focus', focus);
    return () => { stopped = true; controller?.abort(); window.clearInterval(timer); window.removeEventListener('focus', focus); };
  }, [revision, enabled]);
  return {...state,starting,startCollector};
}

export function DvmScores({ symbol, row, loading, serviceError }: { symbol: string; row?: DvmScore; loading: boolean; serviceError: string | null }) {
  const status = serviceError && row ? 'Stale' : dvmStatus(row);
  const hasScores = row && [row.durability, row.valuation, row.momentum].some(value => value != null);
  const title = row ? `Trendlyne · Durability / Valuation / Momentum, each out of 100. Retrieved ${new Date(row.fetchedAt).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST. Provider score update date unavailable.${row.error ? ` ${row.error}` : ''}${serviceError ? ` ${serviceError}` : ''}` : serviceError || 'No observed DVM scores cached for this stock';
  const contents = <><span className="dvm-values">{(['durability','valuation','momentum'] as const).map((metric,i)=>{
    const value=row?.[metric];const grade=dvmGrade(metric,value);const name=['Durability','Valuation','Momentum'][i];
    const label=grade==='good'?'High':grade==='neutral'?'Medium':grade==='low'?'Low':'Unavailable';
    return <span key={metric} className={`dvm-score-card dvm-grade-${grade}`} title={`${name}: ${value==null?'unavailable':`${value} / 100 · ${label}`}`} aria-label={`${name} ${value??'unavailable'}${value!=null?` out of 100, ${label}`:''}`}>
      <abbr title={name}>{['D','V','M'][i]}</abbr><strong>{value==null?'—':Number(value.toFixed(1))}</strong>
      {grade!=='unavailable' && <span className="dvm-score-meter" aria-hidden="true"><span style={{width:`${value}%`}}/></span>}
    </span>;
  })}</span><span className="dvm-date">{loading && !row ? 'Loading…' : `${status}${hasScores ? ` · ${dvmDate(row)}` : ''}`}</span></>;
  return row ? <a className={`dvm-scores${status === 'Stale' ? ' dvm-stale' : ''}`} href={row.sourceUrl} target="_blank" rel="noopener noreferrer" title={title} aria-label={`${symbol} Trendlyne DVM: ${hasScores ? `${row.durability ?? 'unavailable'}, ${row.valuation ?? 'unavailable'}, ${row.momentum ?? 'unavailable'}` : status}`}>{contents}</a> : <span className="dvm-scores" title={title}>{contents}</span>;
}
