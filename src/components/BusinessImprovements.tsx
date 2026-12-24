import { formatDisplayDate } from '../data/displayDate';
import {useEffect,useState} from 'react';
import snapshots from '../data/screenerBusinessHighlights.json';
import { screenerBusinessChanges, type ScreenerBusinessSnapshot } from '../data/businessChanges';
import {readApiJson} from '../data/apiResponse';
export interface BusinessSnapshot extends ScreenerBusinessSnapshot {state?:string;financialPeriod?:string;error?:string;lastAttemptOn?:string;}
interface Collector {nextAllowedAt?:string;available?:number;coverageTotal?:number;state:string;completed?:number;total?:number;message?:string;}
const pilots=snapshots as Record<string,BusinessSnapshot>;
export function useBusinessFundamentals(_symbols:string[]){
  const [state,setState]=useState<{stocks:Record<string,BusinessSnapshot>;collector?:Collector;error?:string}>({stocks:pilots});
  useEffect(()=>{
    let stopped=false;let controller:AbortController|undefined;
    const load=async()=>{
      controller?.abort();controller=new AbortController();
      try{
        const response=await fetch('/api/india/business-fundamentals',{signal:controller.signal});
        const body=await readApiJson(response);
        if(!response.ok||!body.ok)throw new Error();
        if(!stopped)setState({stocks:{...pilots,...body.stocks},collector:body.collector});
      }catch{if(!stopped&&!controller.signal.aborted)setState(previous=>({...previous,error:'Screener cache unavailable — retained snapshots may be stale'}));}
    };
    void load();const timer=window.setInterval(()=>void load(),10000);
    const focus=()=>void load();window.addEventListener('focus',focus);window.addEventListener('rrg-refresh-complete',focus);
    return()=>{stopped=true;controller?.abort();window.clearInterval(timer);window.removeEventListener('focus',focus);window.removeEventListener('rrg-refresh-complete',focus);};
  },[]);
  return state;
}
export function BusinessImprovements({symbol,snapshot,serviceError}:{symbol:string;snapshot?:BusinessSnapshot;serviceError?:string}){
  const changes=snapshot?screenerBusinessChanges(snapshot):[];
  const pending=!snapshot;
  const stale=Boolean(serviceError)||snapshot?.state==='stale';
  const unavailable=snapshot?.state==='unavailable';
  return <section className="business-improvements" aria-label={`${symbol} business improvements`}>
    <header><strong>Positive fundamentals</strong><span>{snapshot?.period||'Screener.in only'}</span></header>
    {changes.map(change=><div className="business-change improving" key={change.id} title={`${change.detail} Source evidence: ${change.evidence}`}>
      <span className="business-change-label"><i aria-hidden="true">↗</i>{change.label}</span>
      <strong>{change.comparison}</strong>
    </div>)}
    {changes.length===0&&<span className="business-empty">{pending?'Awaiting Screener data':unavailable?'Consolidated Screener data unavailable':'No qualifying positive changes in available Screener data'}</span>}
    <footer><a href={snapshot?.sourceUrl||`https://www.screener.in/company/${encodeURIComponent(symbol)}/consolidated/`} target="_blank" rel="noopener noreferrer" title={`${snapshot?.collectionMode||'Collection pending'}. Source-reported fundamentals only; not proven causes of technical Stage 2 entry.`}>Screener.in{snapshot?.retrievedOn?` · ${stale?'stale snapshot':snapshot.state==='delayed'?'older results · snapshot':'snapshot'} ${formatDisplayDate(snapshot.retrievedOn)}`:''}</a></footer>
  </section>;
}
