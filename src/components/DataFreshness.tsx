import {useEffect,useRef,useState} from 'react';
import {readApiJson} from '../data/apiResponse';
type Report={targetSession:string;calendarNote:string;issues:number;rows:Array<{label:string;date:string|null;status:string}>};
export function DataHealthPill({ active, onOpen }: { active?: boolean; onOpen: () => void }) {
 const [report, setReport] = useState<Report | null>(null);
 const [error, setError] = useState(false);
 const [refreshing, setRefreshing] = useState(false);
 useEffect(() => {
  const controller = new AbortController();
  let running = false;
  const load = () => {
   if (running) return;
   running = true;
   void fetch('/api/data-freshness', { signal: controller.signal })
    .then(readApiJson)
    .then((body) => {
     if (!body.ok) throw new Error();
     setReport(body);
     setError(false);
    })
    .catch(() => { if (!controller.signal.aborted) setError(true); })
    .finally(() => { running = false; });
   void fetch('/api/refresh-jobs/status', { signal: controller.signal })
    .then(readApiJson)
    .then((body) => {
     const busy = ['starting', 'running', 'waiting'].includes(body?.market?.state ?? '') || ['starting', 'running', 'waiting'].includes(body?.slow?.state ?? '');
     setRefreshing(busy);
    })
    .catch(() => {});
  };
  load();
  const timer = window.setInterval(load, 30000);
  window.addEventListener('rrg-refresh-complete', load);
  return () => {
   controller.abort();
   window.clearInterval(timer);
   window.removeEventListener('rrg-refresh-complete', load);
  };
 }, []);
 return (
  <button
   type="button"
   className={`watchlist-chip ${active ? 'active' : ''}`}
   onClick={onOpen}
   title="Open Data Health & Refresh Center"
   style={{ color: error || report?.issues ? 'var(--color-red, #c53a3a)' : undefined }}
  >
   Data Health{refreshing ? ' · updating' : error ? ' · unavailable' : report ? ` · ${report.issues ? `${report.issues} gaps` : 'ok'}` : ' · checking'}
  </button>
 );
}

export function DataFreshness(){
 const [report,setReport]=useState<Report|null>(null),[page,setPage]=useState(0),[error,setError]=useState(false);
 const dialog=useRef<HTMLDialogElement>(null),pageSize=10;
 const pageCount=Math.max(1,Math.ceil((report?.rows.length??0)/pageSize)),currentPage=Math.min(page,pageCount-1),total=report?.rows.length??0;
 useEffect(()=>{
  const controller=new AbortController();let running=false;
  const load=()=>{if(running)return;running=true;void fetch('/api/data-freshness',{signal:controller.signal}).then(readApiJson).then(body=>{
   if(!body.ok)throw new Error();setReport(body);setError(false);
  }).catch(()=>{if(!controller.signal.aborted)setError(true);}).finally(()=>{running=false;});};
  load();const timer=window.setInterval(load,60000);window.addEventListener('rrg-refresh-complete',load);
  return()=>{controller.abort();window.clearInterval(timer);window.removeEventListener('rrg-refresh-complete',load);};
 },[]);
 return <><button type="button" className="watchlist-chip" onClick={()=>{setPage(0);dialog.current?.showModal();}} style={{color:error||report?.issues?'var(--color-red, #c53a3a)':undefined}}>Data status{error?' · unavailable':report?` · ${report.issues?report.issues+' data gaps':'checked'}`:' · checking'}</button>
 <dialog ref={dialog} className="data-freshness-dialog" aria-label="Data freshness">
  <header><h2>Data status</h2><button type="button" className="watchlist-chip" onClick={()=>dialog.current?.close()}>Close</button></header>
  <p>Observation dates · target session {report?.targetSession??'checking…'}</p>
  {error&&<p role="alert">Could not verify freshness. Cached data may be old.</p>}
  {!report&&!error&&<p role="status">Checking source observations…</p>}
  {report&&<><div className="data-freshness-scroll"><table><thead><tr><th>Dataset / source</th><th>Observed through</th><th>Status</th></tr></thead><tbody>{report.rows.slice(currentPage*pageSize,(currentPage+1)*pageSize).map((r,i)=><tr key={i}><td>{r.label}</td><td>{r.date??'Unavailable'}</td><td className={r.status==='Current'?'pos-text':r.status==='Release lag'?'':'neg-text'}>{r.status}</td></tr>)}</tbody></table></div>
  <nav className="ath-pagination" aria-label="Freshness source pages"><span>{total?currentPage*pageSize+1:0}–{Math.min((currentPage+1)*pageSize,total)} of {total} sources</span><div><button className="watchlist-chip" type="button" disabled={currentPage===0} onClick={()=>setPage(currentPage-1)}>Previous</button><button className="watchlist-chip" type="button" disabled={currentPage+1>=pageCount} onClick={()=>setPage(currentPage+1)}>Next</button></div></nav></>}
  <p>{report?.calendarNote}</p><details><summary>Coverage &amp; source notes</summary><p>Market datasets and Screener Stage 2 fundamental coverage. Stock-level source dates appear with each result. Trendlyne DVM and DVMG Research have separate collection dates. A data gap means stale, partial or unavailable evidence; release lag follows each series frequency.</p></details>
 </dialog></>;
}
