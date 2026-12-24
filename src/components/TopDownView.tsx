import { formatDisplayDate } from '../data/displayDate';
import {useEffect,useMemo,useRef,useState} from 'react';
import snapshotUrl from '../data/topDown.json?url';
import {loadAsset} from '../data/loadAsset';
import {readApiJson} from '../data/apiResponse';
import {combinations,defaultFilters,opportunityFilterErrors,filterOpportunity,uniqueStocks,opportunityCatalog,opportunityGroups,priorities,sectorSort,type NumericFilter} from '../data/topDown';
import type {OpportunityStock,TopDownPayload,OpportunityMode} from '../types/topDown';
import {SaveStockButton} from './SaveStockButton';
import {useSavedStocks} from '../data/savedStocks';
import {useAppDatasets} from '../data/liveData';
import {stockLinks} from '../data/stockLinks';
import './TopDownView.css';

const format=(n:number|null|undefined,suffix='')=>n==null?'—':`${n.toLocaleString('en-IN',{maximumFractionDigits:2})}${suffix}`;
const tone=(n:number|null|undefined)=>n==null?'td-muted':n>0?'td-positive':n<0?'td-negative':'';
const priorityTitles:Record<string,string>={P1:'Early Turn',P2:'Confirmed Momentum',P3:'Pullback Recovery',P4:'Sustained Leadership'};

const columns=[
 ['cap','Market cap','Screener consolidated snapshot in ₹ crore; source date shown.'],
 ['price','Weekly close','Latest completed weekly adjusted closing price.'],
 ['stage','Stage','Independent 30-week framework; candidate thresholds are research assumptions.'],
 ['resistance','Resistance / dist','Close-based repeated swing-high resistance; (close / resistance − 1) × 100. Frozen at confirmed breakout.'],
 ['age','Breakout age','Completed weeks since original confirmed breakout; week of breakout is 0.'],
 ['mrs','Mansfield RS (52W)','((stock / Nifty 50 TRI) / its 52-week average − 1) × 100. Arrow compares four weeks.'],
 ['slope','30W SMA slope','(30-week SMA / its value four weeks ago − 1) × 100. Flat tolerance is configurable.'],
 ['volume','Rel volume','Completed weekly volume / average of previous 10 completed weeks; missing sessions withheld.'],
 ['base','Base duration','Longest 8–26 week bounded range with separated confirmed swing highs; close-based support/resistance.'],
 ['dist30','Dist / 30W SMA','(weekly close / 30-week SMA − 1) × 100.'],
 ['high','History high dist','(weekly close / available-history adjusted closing high − 1) × 100. Not intraday ATH.'],
 ['dma','Price / 200 DMA','(weekly close / 200 daily close SMA at week end − 1) × 100; separate from 30W SMA.']
] as const;

const ranges:[NumericFilter,string,string,string][]=[
 ['relativeVolume','Relative volume','1.5',''],
 ['distance','Resistance distance %','-10','10'],
 ['breakoutAge','Breakout age (weeks)','','4'],
 ['baseWeeks','Base duration (weeks)','8','26'],
 ['dist30','30W SMA distance %','','20'],
 ['distHigh','History high distance %','-30','0']
];

function Spark({values}:{values:(number|null)[]}){
 const valid=values.filter((v):v is number=>v!=null);
 if(valid.length<2)return <span className="td-muted">History unavailable</span>;
 const lo=Math.min(...valid),hi=Math.max(...valid);
 const last=valid.at(-1)??0;
 const stroke=last>=0?'var(--sem-leading)':'var(--sem-weakening)';
 return (
  <svg className="td-spark" width="84" height="22" viewBox="0 0 84 22" aria-label="Mansfield RS history">
   <polyline fill="none" stroke={stroke} strokeWidth="1.6" points={values.map((v,i)=>v==null?'':`${i/(values.length-1)*84},${20-(v-lo)/(hi-lo||1)*18}`).join(' ')}/>
  </svg>
 );
}

interface Candle {date:string;open:number;high:number;low:number;close:number}

function EvidenceChart({stock,kind,candles=[]}:{stock:OpportunityStock;kind:'price'|'mrs'|'volume';candles?:Candle[]}){
 const pts=stock.chart;
 candles=candles.filter(c=>pts.some(p=>p.date===c.date));
 const width=780,height=kind==='price'?240:115,pad=30;
 const keys=kind==='price'?['close','sma30','sma200'] as const:kind==='mrs'?['mrs'] as const:['volume'] as const;
 const values=pts.flatMap(p=>keys.map(k=>p[k]).filter((x):x is number=>x!=null));
 if(kind==='price')values.push(...candles.flatMap(c=>[c.high,c.low]));
 if(kind==='price')values.push(...[stock.resistance,stock.support].filter((x):x is number=>x!=null));
 if(!values.length)return <p className="td-muted td-chart-empty">Chart unavailable.</p>;
 if(kind==='mrs'||kind==='volume')values.push(0);
 const lo=Math.min(...values),hi=Math.max(...values);
 const x=(i:number)=>pad+i/(pts.length-1||1)*(width-pad*2);
 const y=(v:number)=>height-pad-(v-lo)/(hi-lo||1)*(height-pad*2);
 const segments=(key:typeof keys[number])=>{
  const out:string[]=[];
  let segment='';
  pts.forEach((p,i)=>{
   const v=p[key];
   if(v==null){if(segment)out.push(segment);segment='';}
   else segment+=`${x(i)},${y(v)} `;
  });
  if(segment)out.push(segment);
  return out;
 };
 return (
  <figure className="td-chart-figure">
   <figcaption>
    {kind==='price'?'Weekly adjusted close · blue / 30W SMA · amber / 200 DMA · purple':kind==='mrs'?'Mansfield RS (52W) · zero line':'Completed weekly volume'}
   </figcaption>
   <svg role="img" aria-label={`${stock.symbol} ${kind} chart`} viewBox={`0 0 ${width} ${height}`}>
    {kind==='price'&&stock.baseStart&&stock.baseEnd&&(
     <rect
      x={x(Math.max(0,pts.findIndex(p=>p.date>=stock.baseStart!)))}
      y={pad}
      width={Math.max(0,x(Math.max(0,pts.findIndex(p=>p.date>=stock.baseEnd!)))-x(Math.max(0,pts.findIndex(p=>p.date>=stock.baseStart!))))}
      height={height-pad*2}
      fill="var(--td-base)"
     />
    )}
    {kind==='price'&&[stock.resistance,stock.support].map((v,i)=>v!=null&&(
     <g key={i}>
      <line x1={pad} x2={width-pad} y1={y(v)} y2={y(v)} stroke={i?'#8897aa':'#13a77b'} strokeDasharray="5 4"/>
      <text x={pad+5} y={y(v)-4}>{i?'Support':'Resistance'} {format(v)}</text>
     </g>
    ))}
    {kind==='price'&&candles.map(c=>{
     const i=pts.findIndex(p=>p.date===c.date);
     if(i<0)return null;
     const color=c.close>=c.open?'#13a77b':'#cf5862';
     return (
      <g key={c.date}>
       <line x1={x(i)} x2={x(i)} y1={y(c.high)} y2={y(c.low)} stroke={color}/>
       <rect x={x(i)-2.5} y={y(Math.max(c.open,c.close))} width="5" height={Math.max(1,Math.abs(y(c.open)-y(c.close)))} fill={color}/>
      </g>
     );
    })}
    {kind==='mrs'&&<line x1={pad} x2={width-pad} y1={y(0)} y2={y(0)} stroke="#8897aa" strokeDasharray="5 4"/>}
    {keys.map((k,j)=>kind==='volume'
     ? pts.map((p,i)=>p.volume!=null&&<rect key={i} x={x(i)-2} y={y(p.volume)} width="4" height={y(0)-y(p.volume)} fill="#6688ad"/>)
     : segments(k).map((segment,i)=><polyline key={`${k}-${i}`} points={segment} fill="none" stroke={['#4285ee','#e7a638','#ac80d6'][j]} strokeWidth="2"/>)
    )}
    {kind==='price'&&stock.breakoutDate&&(
     <g>
      <line x1={x(pts.findIndex(p=>p.date===stock.breakoutDate))} x2={x(pts.findIndex(p=>p.date===stock.breakoutDate))} y1={pad} y2={height-pad} stroke="#13a77b"/>
      <text x={width-pad} y={15} textAnchor="end">Breakout {formatDisplayDate(stock.breakoutDate)}</text>
     </g>
    )}
    <text x={0} y={pad}>{format(hi)}</text>
    <text x={0} y={height-pad}>{format(lo)}</text>
    <text x={pad} y={height-5}>{formatDisplayDate(pts[0]?.date)}</text>
    <text x={width-pad} y={height-5} textAnchor="end">{formatDisplayDate(pts.at(-1)?.date)}</text>
   </svg>
  </figure>
 );
}

const savedSnapshot=await loadAsset<TopDownPayload>(snapshotUrl);

export function TopDownView(){
 const [data,setData]=useState<TopDownPayload>(()=>savedSnapshot);
 const [filters,setFilters]=useState(defaultFilters);
 const [focusedGroupId,setFocusedGroupId]=useState<string|null>(null);
 const [visible,setVisible]=useState<string[]>(['cap','price','stage','resistance','age','mrs','slope','volume']);
 const [selected,setSelected]=useState<OpportunityStock|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [recalculating,setRecalculating]=useState(false);
 const [sectorOrder,setSectorOrder]=useState('priority');
 const about=useRef<HTMLDialogElement>(null);
 const drawer=useRef<HTMLDialogElement>(null);
 const saved=useSavedStocks();
 const datasets=useAppDatasets();
 const requestInFlight=useRef(false);

 const load=async()=>{
  if(requestInFlight.current)return;
  requestInFlight.current=true;
  setBusy(true);
  try{
   const response=await fetch('/api/india/top-down');
   const body=await readApiJson(response);
   if(!response.ok||!body.ok)throw new Error(body.error||'Top-down API unavailable');
   setData(body.payload);
   setRecalculating(Boolean(body.recalculating));
   setError(body.recalculationError?'Recalculation failed. Showing the last saved snapshot.':'');
  }catch(e){
   setError(`${e instanceof Error?e.message:'Refresh failed'}. Showing saved snapshot.`);
  }finally{
   requestInFlight.current=false;
   setBusy(false);
  }
 };

 useEffect(()=>{void load();},[datasets.india,datasets.stage2]);
 useEffect(()=>{
  const id=window.setInterval(()=>void load(),recalculating?3000:60000);
  const resume=()=>{if(document.visibilityState==='visible')void load();};
  window.addEventListener('focus',resume);
  document.addEventListener('visibilitychange',resume);
  window.addEventListener('rrg-refresh-complete',resume);
  return()=>{
   window.clearInterval(id);
   window.removeEventListener('focus',resume);
   document.removeEventListener('visibilitychange',resume);
   window.removeEventListener('rrg-refresh-complete',resume);
  };
 },[recalculating]);

 const filterErrors=opportunityFilterErrors(filters);
 const groups=useMemo(()=>opportunityGroups(data,filters),[data,filters]);
 const catalog=opportunityCatalog(data,filters.mode);
 const isSubIndustry=filters.mode==='sub-industry';
 const groupLabel=isSubIndustry?'Basic industry':filters.mode==='industry'?'Industry':'Sector';
 const groupPlural=isSubIndustry?'basic industries':filters.mode==='industry'?'industries':'sectors';
 const unmappedSetups=data.stocks.filter(s=>!s.classification&&filterOpportunity(s,filters)==='pass');
 const shownGroups=[...groups].sort((a,b)=>sectorSort(a,b,sectorOrder));

 const activeGroup=useMemo(()=>shownGroups.find(g=>g.sector.id===focusedGroupId)??null,[shownGroups,focusedGroupId]);

 const blotterRows=useMemo(()=>{
  if(activeGroup)return activeGroup.stocks.map(stock=>({stock,group:activeGroup.sector}));
  const seen=new Set<string>();
  const rows:{stock:OpportunityStock;group:typeof shownGroups[number]['sector']}[]=[];
  for(const g of shownGroups){
   for(const stock of g.stocks){
    if(seen.has(stock.symbol))continue;
    seen.add(stock.symbol);
    rows.push({stock,group:g.sector});
   }
  }
  return rows;
 },[shownGroups,activeGroup]);

 const all=uniqueStocks(groups.flatMap(g=>g.stocks));
 const insufficient=uniqueStocks(opportunityGroups(data,filters,true).flatMap(g=>g.insufficient));
 const uncapped=filters.capEnabled?uniqueStocks(opportunityGroups(data,{...filters,capEnabled:false}).flatMap(g=>g.stocks)):all;
 const overview=opportunityGroups(data,{...filters,priorities:[...priorities]});

 // Keep the sticky right-hand inspector populated with a valid stock whenever results change.
 useEffect(()=>{
  if(!blotterRows.length){
   if(selected&&!insufficient.some(s=>s.symbol===selected.symbol))setSelected(null);
   return;
  }
  if(!selected||!blotterRows.some(r=>r.stock.symbol===selected.symbol)){
   setSelected(blotterRows[0].stock);
  }
 },[blotterRows]);

 const changeMode=(mode:OpportunityMode)=>{
  if(mode===filters.mode)return;
  setFocusedGroupId(null);
  setFilters(f=>({...f,mode,sectors:[],priorities:[...priorities]}));
 };

 const patch=(p:Partial<typeof filters>)=>setFilters(f=>({...f,...p}));
 const date=data.stocks.map(s=>s.asOf||'').sort().at(-1);
 const stale=!date||Date.now()-Date.parse(date)>7*86400000;
 const regime=datasets.riskRegime as unknown as {monthly?:unknown;weekly?:unknown};
 const [research,setResearch]=useState('');
 const [candles,setCandles]=useState<Candle[]>([]);
 const [candleError,setCandleError]=useState('');
 const [candleBusy,setCandleBusy]=useState(false);

 useEffect(()=>{
  setCandles([]);
  setCandleError('');
  setResearch('');
  if(!selected?.asOf)return;
  const controller=new AbortController();
  setCandleBusy(true);
  void fetch(`/api/india/top-down/candles?symbol=${encodeURIComponent(selected.symbol)}&asOf=${selected.asOf}`,{signal:controller.signal})
   .then(r=>readApiJson(r))
   .then(b=>{
    if(!b.ok)throw new Error(b.error||'OHLC unavailable');
    const points=b.payload.points as Candle[];
    const last=points.at(-1);
    if(!last||last.date!==selected.asOf||!selected.price||Math.abs(last.close/selected.price-1)>.005){
     throw new Error('OHLC source does not match the cached close/date; candles withheld');
    }
    setCandles(points);
   })
   .catch(e=>{if(!controller.signal.aborted)setCandleError(e instanceof Error?e.message:'OHLC unavailable');})
   .finally(()=>{if(!controller.signal.aborted)setCandleBusy(false);});
  return()=>controller.abort();
 },[selected?.symbol,selected?.asOf]);

 const researchPrompt=(s:OpportunityStock)=>setResearch(
  `Research ${s.name} (${s.symbol}) using connected Screener.in only for company fundamentals. Require verified consolidated statements and source-reported growth ratios; no standalone or other-provider fallback. Top-down technical observation through ${formatDisplayDate(s.asOf)}: ${s.stage}; ${s.reason}. Sector ${s.sector}; resistance ${s.resistance}; breakout ${s.breakoutDate ? formatDisplayDate(s.breakoutDate) : 'awaiting'}; 52W Mansfield RS ${s.mrs}; 30W slope ${s.slope}. These are unvalidated technical hypotheses, not evidence of future multibagger returns. Review business, source-reported TTM growth, valuation, cash flow, leverage, risks and missing evidence. Cite periods, financial basis and source URLs. Source: ${stockLinks(s.symbol).screener}`
 );

 const [scores,setScores]=useState<Record<string,unknown>>({});
 useEffect(()=>{
  if(!selected||scores[selected.symbol])return;
  const controller=new AbortController();
  void fetch('/api/india/dvmg',{signal:controller.signal})
   .then(r=>readApiJson(r))
   .then(b=>{
    if(b.ok)setScores(Object.fromEntries((b.payload.stocks as {symbol:string;scores?:unknown}[]).map(s=>[s.symbol,s.scores])));
   })
   .catch(()=>{});
  return()=>controller.abort();
 },[selected?.symbol]);

 const openModalInspector=(stock:OpportunityStock)=>{
  setSelected(stock);
  drawer.current?.showModal();
 };

 return (
  <main className="terminal-page td-page">
   <header className="td-terminal-header td-panel">
    <div className="td-header-left">
     <div className="td-title-row">
      <h1 className="rrg-title">Top-Down Opportunity Screener</h1>
      <div className="td-mode-switch" role="group" aria-label="Opportunity grouping">
       {([['sector','NSE Sectors'],['industry','NSE Industries'],['sub-industry','NSE Basic Industries']] as const).map(([mode,label])=>(
        <button key={mode} aria-pressed={filters.mode===mode} onClick={()=>changeMode(mode)}>
         {label} ({opportunityCatalog(data,mode).length})
        </button>
       ))}
      </div>
     </div>
     <p className="terminal-subtitle">
      RRG-style · Nifty 50 TRI <span className="td-regime-inline" title="Market regime">{regimeText(regime.weekly)}</span>
     </p>
    </div>

    <div className="td-header-right">
     <div className="td-header-controls">
      <input
       className="td-quick-search"
       aria-label="Search opportunities"
       placeholder="Search ticker or company..."
       value={filters.search}
       onChange={e=>patch({search:e.target.value})}
      />
      <label className="td-cap-toggle">
       <input type="checkbox" checked={filters.capEnabled} onChange={e=>patch({capEnabled:e.target.checked})}/>
       <span>Cap ≥ ₹{filters.minCap||'0'} Cr</span>
      </label>
      <button className="watchlist-chip" disabled={busy} onClick={()=>void load()}>{busy?'Refreshing…':'Refresh'}</button>
      <button className="td-text-button td-how-btn" onClick={()=>about.current?.showModal()} aria-label="About this screener">How it works</button>
     </div>
     <div className="td-freshness">
      <span className={stale?'td-negative':'td-muted'}>{stale?'Stale':'Delayed / end-of-day'} · weekly through {date||'unavailable'}</span>
      <small>{recalculating?'Updating calculations · showing saved snapshot · ':'Updated '}{new Date(data.generatedAt).toLocaleString('en-IN')}</small>
     </div>
    </div>
   </header>

   {error&&<p role="alert" className="td-notice">{error}</p>}
   {filterErrors.length>0&&<p className="td-notice" role="alert">{filterErrors.join(' ')}</p>}
   {filters.capEnabled&&uncapped.length>all.length&&(
    <p className="td-notice">
     {uncapped.length-all.length} additional unique technical setup(s) pass the other filters but do not pass the enabled ₹{filters.minCap||'0'}–₹{filters.maxCap||'unlimited'} Cr market-cap filter.{' '}
     <button className="watchlist-chip" onClick={()=>patch({capEnabled:false})}>Disable market-cap filter</button>
    </p>
   )}
   {saved.error&&<p role="alert" className="td-notice">{saved.error}</p>}

   {/* 3-Pane Institutional Trader Workspace */}
   <div className="td-terminal-grid">
    {/* LEFT RAIL: Priority Funnel + Technical Filters */}
    <aside className="td-rail" aria-label="Priority funnel and filters">
     <section className="td-panel td-rail-section" aria-label={`${groupLabel} priorities`}>
      <div className="td-pane-header">
       <h2>Priority Funnel (P1–P4)</h2>
       <button className="td-text-button td-select-all" onClick={()=>patch({priorities:[...priorities]})}>Select all</button>
      </div>
      <div className="td-priorities">
       {priorities.map((p,i)=>{
        const g=overview.filter(g=>g.sector.priority===p);
        const stocks=uniqueStocks(g.flatMap(g=>g.stocks));
        const preCount=stocks.filter(s=>s.stage==='Pre-Stage 2').length;
        const earlyCount=stocks.filter(s=>s.stage==='Early Stage 2').length;
        const active=filters.priorities.includes(p);
        return (
         <button
          key={p}
          className={`td-priority ${active?'selected':''}`}
          aria-pressed={active}
          title={`Monthly / weekly: ${combinations[i]}`}
          onClick={()=>patch({priorities:active?filters.priorities.filter(x=>x!==p):[...filters.priorities,p]})}
         >
          <div className="td-priority-top">
           <span className={`td-badge td-${p}`}>{p}</span>
           <span className="td-priority-title">{priorityTitles[p]}</span>
           <small className="td-priority-groups">{g.length} {g.length===1?groupLabel.toLowerCase():groupPlural}</small>
          </div>
          <div className="td-priority-quad">M: {combinations[i].split(' / ')[0]} · W: {combinations[i].split(' / ')[1]}</div>
          <div className="td-priority-counts">
           <span className="td-pre-count">{preCount} Pre-S2</span>
           <span>·</span>
           <span className="td-early-count">{earlyCount} Early S2</span>
           <span className="td-muted">({stocks.length} total)</span>
          </div>
         </button>
        );
       })}
      </div>
     </section>

     <section className="td-panel td-rail-section" aria-label="Technical filters">
      <div className="td-pane-header">
       <h2>Stage &amp; Filters</h2>
       <button className="td-text-button td-select-all" onClick={()=>{setFocusedGroupId(null);setFilters(defaultFilters(filters.mode));}}>Reset</button>
      </div>
      <div className="td-rail-filters">
       <div className="td-stage-segment" role="group" aria-label="Stage filter">
        {(['Both','Pre-Stage 2','Early Stage 2'] as const).map(st=>(
         <button key={st} aria-pressed={filters.stage===st} onClick={()=>patch({stage:st})}>
          {st==='Both'?'Both':st==='Pre-Stage 2'?'Pre-S2':'Early S2'}
         </button>
        ))}
       </div>

       <label className="td-field">
        <span>Universe</span>
        <select value={filters.universe} onChange={e=>patch({universe:e.target.value})}>
         {['All',...new Set(data.stocks.map(s=>s.universe))].map(s=><option key={s}>{s}</option>)}
        </select>
       </label>

       {filters.capEnabled&&(
        <div className="td-cap-inputs">
         <label className="td-field">
          <span>Min Cap (₹ Cr)</span>
          <input aria-label="Minimum market cap" type="number" min="0" value={filters.minCap} onChange={e=>patch({minCap:e.target.value})}/>
         </label>
         <label className="td-field">
          <span>Max Cap</span>
          <input aria-label="Maximum market cap" placeholder="None" type="number" min="0" value={filters.maxCap} onChange={e=>patch({maxCap:e.target.value})}/>
         </label>
        </div>
       )}

       <div className="td-check-list">
        {([['above200','Above 200 DMA'],['mrsRising','Mansfield RS improving'],['mrsPositive','Mansfield RS > 0']] as const).map(([key,label])=>(
         <label key={key} className="td-check-row">
          <input type="checkbox" checked={Boolean(filters[key])} onChange={e=>patch({[key]:e.target.checked})}/>
          <span>{label}</span>
         </label>
        ))}
       </div>

       <details className="td-rail-disclosure">
        <summary>{groupPlural.charAt(0).toUpperCase()+groupPlural.slice(1)} {filters.sectors.length?`(${filters.sectors.length})`:`(all ${catalog.length})`}</summary>
        <div className="td-disclosure-body">
         {catalog.map(s=>(
          <label key={s.id} className="td-check-row" title={`${s.fullIndexMembers??0} verified members · ${s.priority||s.basketReason||s.monthly.reason||s.monthly.quadrant||'Priority unavailable'}`}>
           <input type="checkbox" checked={filters.sectors.includes(s.id)} onChange={()=>patch({sectors:filters.sectors.includes(s.id)?filters.sectors.filter(x=>x!==s.id):[...filters.sectors,s.id]})}/>
           <span>{s.name}{s.fullIndexMembers===0?' · No members':''}</span>
          </label>
         ))}
        </div>
       </details>

       <details className="td-rail-disclosure">
        <summary>Numeric range filters</summary>
        <div className="td-disclosure-body">
         {ranges.map(([key,label,min,max])=>{
          const r=filters.ranges[key]??{enabled:false,min,max};
          return (
           <div key={key} className="td-range-item">
            <label className="td-check-row">
             <input type="checkbox" checked={r.enabled} onChange={e=>patch({ranges:{...filters.ranges,[key]:{...r,enabled:e.target.checked}}})}/>
             <span>{label}</span>
            </label>
            <div className="td-range-inputs">
             <input type="number" aria-label={`${label} minimum`} placeholder="Min" value={r.min} onChange={e=>patch({ranges:{...filters.ranges,[key]:{...r,min:e.target.value}}})}/>
             <input type="number" aria-label={`${label} maximum`} placeholder="Max" value={r.max} onChange={e=>patch({ranges:{...filters.ranges,[key]:{...r,max:e.target.value}}})}/>
            </div>
           </div>
          );
         })}
        </div>
       </details>

       <details className="td-rail-disclosure">
        <summary>Visible columns ({visible.length}/{columns.length})</summary>
        <div className="td-disclosure-body">
         {columns.map(([key,label])=>(
          <label key={key} className="td-check-row">
           <input type="checkbox" checked={visible.includes(key)} onChange={()=>setVisible(v=>v.includes(key)?v.filter(x=>x!==key):[...v,key])}/>
           <span>{label}</span>
          </label>
         ))}
        </div>
       </details>
      </div>
     </section>
    </aside>

    {/* CENTER PANE: Priority Groups Table + Stock Opportunities Blotter */}
    <section className="td-center" aria-label="Groups and stock blotter">
     <section className="td-panel td-groups-card" aria-label={`${groupLabel} summary`}>
      <div className="td-pane-header">
       <div className="td-pane-title">
        <h2>{groupLabel} Opportunities</h2>
        <span className="td-count-pill">{shownGroups.length} {shownGroups.length===1?groupLabel.toLowerCase():groupPlural}</span>
        {activeGroup&&(
         <button className="td-filter-chip" onClick={()=>setFocusedGroupId(null)}>
          Focused: {activeGroup.sector.name} ✕
         </button>
        )}
       </div>
       <label className="td-inline-select">
        <span>Sort</span>
        <select aria-label={`Sort ${groupPlural}`} value={sectorOrder} onChange={e=>setSectorOrder(e.target.value)}>
         <option value="priority">Priority</option>
         <option value="breadth">Breadth</option>
         <option value="stocks">Qualifying stocks</option>
        </select>
       </label>
      </div>

      <div className="td-scroll td-groups-scroll">
       <table>
        <thead>
         <tr>
          {['Priority',groupLabel,'Monthly','Weekly','Breadth','Pre-S2','Early S2','Matches'].map(t=>(
           <th key={t} title={t==='Breadth'?'Eligible sector stocks above 200 DMA / eligible stocks with valid 200 DMA.':t==='Matches'?'Qualifying stocks / total sector stocks in your selected universe.':t}>{t}</th>
          ))}
         </tr>
        </thead>
        <tbody>
         {shownGroups.map(g=>{
          const isFocused=focusedGroupId===g.sector.id;
          return (
           <tr key={g.sector.id} className={isFocused?'td-row-active':''} onClick={()=>setFocusedGroupId(isFocused?null:g.sector.id)}>
            <td><span className={`td-badge td-${g.sector.priority}`}>{g.sector.priority||'—'}</span></td>
            <th>
             <button
              className="td-text-button"
              title={`${g.sector.membershipBasis||''}${g.sector.basketHistoryStart?` · Observed history from ${g.sector.basketHistoryStart} · ${format((g.sector.basketCoverage??0)*100,'%')} return coverage`:g.sector.basketReason?` · ${g.sector.basketReason}`:''}`}
              onClick={e=>{e.stopPropagation();setFocusedGroupId(isFocused?null:g.sector.id);}}
             >
              {g.sector.name}
             </button>
             {g.sector.basketReason&&g.sector.basketAsOf&&<small title={g.sector.basketReason}>Observed through {g.sector.basketAsOf}</small>}
            </th>
            <td>
             <span className={`td-quadrant td-quadrant-${g.sector.monthly.quadrant?.toLowerCase()}`}>{g.sector.monthly.quadrant||'Unavailable'}</span>
             <small>Prev: {g.sector.monthly.previous||'—'}</small>
            </td>
            <td>
             <span className={`td-quadrant td-quadrant-${g.sector.weekly.quadrant?.toLowerCase()}`}>{g.sector.weekly.quadrant||'Unavailable'}</span>
            </td>
            <td>
             {g.sector.membershipStatus==='unavailable'?'Unavailable':format(g.breadth,'%')}
             <small>{g.coverage}/{g.eligible}</small>
            </td>
            <td className="td-num-pre">{g.pre}</td>
            <td className="td-num-early">{g.early}</td>
            <td>
             <strong>{g.stocks.length}</strong>
             <small>{g.sector.membershipStatus==='unavailable'?'No membership':`of ${g.total}`}</small>
            </td>
           </tr>
          );
         })}
        </tbody>
       </table>
       {!groups.length&&(
        <p className="td-empty">
         No {groupPlural} match the selected P1–P4 priorities.
         {catalog.every(g=>!g.monthly.quadrant)&&<> Monthly basket history is still insufficient for confirmed priorities.</>}
        </p>
       )}
      </div>
     </section>

     <section className="td-panel td-blotter-card" aria-label="Stock opportunities blotter">
      <div className="td-pane-header">
       <div className="td-pane-title">
        <h2>Stock Opportunities Blotter</h2>
        <span className="td-results-count">{blotterRows.length} {blotterRows.length===1?'qualified':'qualified'}</span>
        {activeGroup&&<span className="td-muted td-blotter-sub">in {activeGroup.sector.name}</span>}
       </div>
       <label className="td-inline-select">
        <span>Order</span>
        <select value={filters.sort} onChange={e=>patch({sort:e.target.value})}>
         <option value="discovery">Discovery order</option>
         <option value="mrsChange">Mansfield improvement</option>
         <option value="relativeVolume">Relative volume</option>
         <option value="marketCapCr">Market cap</option>
         <option value="slope">30W slope</option>
         <option value="proximity">Nearest resistance</option>
         <option value="breakoutAge">Newest breakout</option>
         <option value="baseWeeks">Base duration</option>
         <option value="dist30">30W SMA distance</option>
         <option value="distHigh">History high distance</option>
         <option value="dist200">200 DMA distance</option>
        </select>
       </label>
      </div>

      <div className="td-scroll td-blotter-scroll">
       <table>
        <thead>
         <tr>
          <th className="td-frozen">Stock / watchlist</th>
          <th>Group</th>
          {columns.filter(([k])=>visible.includes(k)).map(([k,l,t])=>(
           <th key={k} title={t}>{l}</th>
          ))}
         </tr>
        </thead>
        <tbody>
         {blotterRows.map(({stock:s,group})=>{
          const isSelected=selected?.symbol===s.symbol;
          return (
           <tr key={s.symbol} className={isSelected?'td-row-active':''} onClick={()=>setSelected(s)}>
            <th className="td-frozen">
             <div className="td-stock-name">
              <SaveStockButton symbol={s.symbol}/>
              <button className="td-text-button td-ticker-btn" onClick={e=>{e.stopPropagation();setSelected(s);}}>{s.symbol}</button>
             </div>
             <small>{s.name}</small>
            </th>
            <td>
             <span className={`td-badge td-${group.priority}`}>{group.priority}</span>
             <small className="td-group-cell-name">{group.name}</small>
            </td>
            {columns.filter(([k])=>visible.includes(k)).map(([key])=>(
             <td key={key}>{cell(s,key)}</td>
            ))}
           </tr>
          );
         })}
        </tbody>
       </table>
       {!blotterRows.length&&(
        <p className="td-empty">
         {activeGroup
          ? activeGroup.sector.membershipStatus==='unavailable'
            ? 'Sector priority confirmed; verified constituent membership unavailable. Stock results withheld.'
            : `No qualifying Pre-Stage 2 or Early Stage 2 stocks in ${activeGroup.sector.name} under current filters.`
          : 'No qualifying Pre-Stage 2 or Early Stage 2 stocks match the current priority and technical filters.'}
        </p>
       )}
      </div>
     </section>
    </section>

    {/* RIGHT PANE: Sticky Stock Evidence Inspector */}
    <aside className="td-inspector td-panel" aria-label="Stock evidence inspector">
     {selected ? (
      <div className="td-inspector-body">
       <header className="td-inspector-header">
        <div>
         <div className="td-inspector-title-row">
          <h2>{selected.symbol}</h2>
          <span className={`td-stage ${selected.stage==='Pre-Stage 2'?'pre':selected.stage==='Early Stage 2'?'early':'neutral'}`}>{selected.stage}</span>
         </div>
         <p className="td-inspector-company">{selected.name}</p>
         {selected.classification ? (
          <a
           className="td-taxonomy-link"
           href={selected.classification.sourceUrl}
           target="_blank"
           rel="noreferrer"
           title={`${selected.classification.classificationProvider||'NSE'} classification`}
          >
           {[selected.classification.sector,selected.classification.nseIndustry,selected.classification.industry].filter(Boolean).join(' → ')} ↗
          </a>
         ) : (
          <span className="td-muted td-taxonomy-link">{isSubIndustry?selected.subIndustry||selected.sector:selected.sector}</span>
         )}
        </div>
        <div className="td-inspector-price-block">
         <strong className="td-inspector-price">₹{format(selected.price)}</strong>
         <small>{selected.asOf ? formatDisplayDate(selected.asOf) : 'Price unavailable'}</small>
        </div>
       </header>

       <p className="td-inspector-reason">{selected.reason}</p>

       <div className="td-inspector-actions">
        <SaveStockButton symbol={selected.symbol}/>
        <a className="watchlist-chip td-link-chip" href={stockLinks(selected.symbol).screener} target="_blank" rel="noreferrer">Screener.in ↗</a>
        <button className="watchlist-chip" onClick={()=>openModalInspector(selected)}>Expand</button>
        <button className="watchlist-chip" onClick={()=>researchPrompt(selected)}>ChatGPT prompt</button>
       </div>

       <div className="td-inspector-charts">
        <p className="td-candle-note">
         {candleBusy?'Loading adjusted weekly candles…':candles.length?'Adjusted weekly candles · aligned to cached signal date':`Close chart · ${candleError||'no observed OHLC'}`}
        </p>
        <EvidenceChart stock={selected} kind="price" candles={candles}/>
        <EvidenceChart stock={selected} kind="mrs"/>
        <EvidenceChart stock={selected} kind="volume"/>
       </div>

       <section className="td-inspector-section">
        <h3>Independent D / V / M / G Factors</h3>
        <DvmgSummary scores={scores[selected.symbol]}/>
       </section>

       <section className="td-inspector-section">
        <h3>Base &amp; Technical Snapshot</h3>
        <div className="td-kv-grid">
         <div><small>Base Window</small><strong>{selected.baseStart||'—'} → {selected.baseEnd||'—'}</strong></div>
         <div><small>Support / Resistance</small><strong>₹{format(selected.support)} / ₹{format(selected.resistance)}</strong></div>
         <div><small>Breakout</small><strong>{selected.breakoutDate||'Awaiting'}</strong></div>
         <div><small>Market Cap</small><strong>{selected.marketCapCr==null?'—':`₹${selected.marketCapCr.toLocaleString('en-IN',{maximumFractionDigits:0})} Cr`}</strong></div>
        </div>
        <p className="td-muted td-inspector-meta">
         Missing: {selected.missing?.join(', ')||'None'} · Cap source: {selected.marketCapSource||'unavailable'} ({selected.marketCapAsOf||'—'})
        </p>
       </section>

       {research&&(
        <section className="td-inspector-section">
         <div className="td-pane-header">
          <h3>ChatGPT Research Prompt</h3>
          <a href="https://chatgpt.com/" target="_blank" rel="noreferrer">Open ChatGPT ↗</a>
         </div>
         <textarea className="td-research-box" aria-label="Top-down research prompt" value={research} onChange={e=>setResearch(e.target.value)}/>
        </section>
       )}
      </div>
     ) : (
      <div className="td-empty">
       Select any stock in the blotter (or from the insufficient-data list below) to inspect its weekly chart, Mansfield RS, volume, and D/V/M/G factors.
      </div>
     )}
    </aside>
   </div>

   {/* Collapsed Audit & Diagnostic Footer */}
   <div className="td-footer-audits">
    <details className="td-panel td-audit td-flow">
     <summary>Data coverage · {recalculating?'Updating from India RRG':error?'Showing saved verification':data.dataFlow?.status==='matched'?'India RRG matched':'Awaiting verification'}</summary>
     {data.dataFlow?(
      <>
       <p>{data.dataFlow.mappedStocks.toLocaleString('en-IN')} / {data.dataFlow.totalStocks.toLocaleString('en-IN')} stocks mapped · {data.dataFlow.priceCoveredStocks.toLocaleString('en-IN')} with observed prices · {data.dataFlow.stocksWithoutPrices.length} without prices.</p>
       <div className="td-scroll">
        <table aria-label="India RRG to Top-Down data flow">
         <thead><tr>{['Level','Catalog','With members','Weekly ready','Monthly ready','P1–P4'].map(label=><th key={label}>{label}</th>)}</tr></thead>
         <tbody>
          {data.dataFlow.levels.map(level=>(
           <tr key={level.level}>
            <th>{level.level==='basic'?'Basic industries':level.level==='industry'?'Industries':'Sectors'}</th>
            <td>{level.catalog}</td><td>{level.represented}</td><td>{level.weeklyReady}</td><td>{level.monthlyReady}</td><td>{level.priorityGroups}</td>
           </tr>
          ))}
         </tbody>
        </table>
       </div>
       <p>Category codes, complete stock memberships and {data.dataFlow.confirmedChecks} confirmed monthly/weekly signals match India RRG against {data.dataFlow.benchmark}. Checked {new Date(data.dataFlow.checkedAt).toLocaleString('en-IN')}.</p>
       <p>Mapping sources: {Object.entries(data.dataFlow.mappingSources).map(([name,count])=>`${name} ${count.toLocaleString('en-IN')}`).join(' · ')}.</p>
       {data.dataFlow.levels.filter(level=>level.level===(filters.mode==='sub-industry'?'basic':filters.mode)).map(level=>(
        <details key={level.level}>
         <summary>Groups without monthly signals ({level.awaitingHistory.length+level.noMembers.length})</summary>
         {level.noMembers.map(name=><p key={name}>{name} · No mapped members</p>)}
         {level.awaitingHistory.map(group=><p key={group.name}>{group.name} · {group.reason}</p>)}
        </details>
       ))}
       {data.dataFlow.stocksWithoutPrices.length>0&&(
        <details><summary>Price history unavailable ({data.dataFlow.stocksWithoutPrices.length})</summary><p>{data.dataFlow.stocksWithoutPrices.join(', ')}</p></details>
       )}
      </>
     ):<p>Refresh to calculate and verify the shared NSE memberships and confirmed signals.</p>}
    </details>

    {insufficient.length>0&&(
     <details className="td-panel td-audit">
      <summary>{insufficient.length} stocks need more data</summary>
      {insufficient.map(s=>(
       <p key={s.symbol}>
        <button className="td-text-button" onClick={()=>openModalInspector(s)}>{s.symbol}</button> · {s.stage==='Insufficient data'?s.reason:'Missing market cap or an indicator required by your filters'}
       </p>
      ))}
     </details>
    )}

    {unmappedSetups.length>0&&(
     <details className="td-panel td-audit">
      <summary>{unmappedSetups.length} technical setups await industry mapping</summary>
      <p>These stocks pass the selected stock filters. Industry priority cannot be confirmed until their classification is verified.</p>
      {unmappedSetups.map(s=>(
       <p key={s.symbol}><button className="td-text-button" onClick={()=>openModalInspector(s)}>{s.symbol}</button> · {s.stage}</p>
      ))}
     </details>
    )}
   </div>

   <dialog className="td-about" ref={about}>
    <header><h2>About this screener</h2><button className="watchlist-chip" onClick={()=>about.current?.close()}>Close</button></header>
    <p>RRG-style calculations use Nifty 50 TRI and completed monthly/weekly periods. Stage discovery uses the 30-week SMA, consolidation resistance and the original breakout date. Established trends are excluded.</p>
    <p>NSE Sectors, NSE Industries and NSE Basic Industries share India RRG’s current universe, official memberships, observed equal-weight baskets and Nifty 50 TRI benchmark. Each level independently assigns P1 (Improving / Improving), P2 (Improving / Leading), P3 (Leading / Improving) or P4 (Leading / Leading), using confirmed monthly / weekly periods. Tables show only qualifying Pre-Stage 2 and Early Stage 2 setups in the selected priorities.</p>
    <p>Baskets require two observed member returns and 80% coverage. Gaps restart warmup; singleton and insufficient-history groups cannot receive a confirmed priority. {data.subIndustryCoverage&&<>{data.subIndustryCoverage.mappedStocks} / {data.subIndustryCoverage.totalStocks} stocks have mapped classifications; {data.subIndustryCoverage.unmappedStocks} remain unverified.</>}</p>
    <p>Market cap uses consolidated Screener.in data. The market-cap filter is off by default. When enabled, it starts at ₹500 crore with no maximum. Unknown values remain unavailable.</p>
    <p>{data.priceBasis}</p>
    {[data.limitations[0],data.limitations.at(-1)].filter((l):l is string=>Boolean(l)).map(l=><p key={l}>{l}</p>)}
   </dialog>

   <dialog className="td-drawer" ref={drawer} onClose={()=>{setResearch('');}}>
    {selected&&(
     <>
      <header>
       <div>
        <h2>{selected.symbol} · {selected.name}</h2>
        <p>{isSubIndustry?selected.subIndustry||selected.sector:selected.sector} · {selected.asOf ? formatDisplayDate(selected.asOf) : 'Price unavailable'}</p>
       </div>
       <button className="watchlist-chip" onClick={()=>drawer.current?.close()}>Close</button>
      </header>
      <p>{selected.classification&&<a href={selected.classification.sourceUrl} target="_blank" rel="noreferrer">{[selected.classification.macro,selected.classification.sector,selected.classification.nseIndustry,selected.classification.industry].filter(Boolean).join(' → ')} ↗</a>}</p>
      <p><span className={`td-stage ${selected.stage==='Pre-Stage 2'?'pre':'early'}`}>{selected.stage}</span> {selected.reason}</p>
      <p>{candleBusy?'Loading adjusted weekly candles…':candles.length?'Adjusted weekly candles · fetched on demand, aligned to cached signal date.':`Close chart · candles unavailable: ${candleError||'no observed OHLC'}`}</p>
      <EvidenceChart stock={selected} kind="price" candles={candles}/>
      <EvidenceChart stock={selected} kind="volume"/>
      <EvidenceChart stock={selected} kind="mrs"/>
      <div className="td-detail-grid">{columns.map(([key,label])=><div key={key}><small>{label}</small>{cell(selected,key)}</div>)}</div>
      <p>Base: {selected.baseStart ? formatDisplayDate(selected.baseStart) : 'unavailable'} → {selected.baseEnd ? formatDisplayDate(selected.baseEnd) : 'unavailable'} · Support ₹{format(selected.support)} · Breakout {selected.breakoutDate ? formatDisplayDate(selected.breakoutDate) : 'awaiting / not observed'}</p>
      <p>Missing: {selected.missing?.join(', ')||'No missing technical indicators reported'}. Market cap: {selected.marketCapSource||'unavailable'} · {selected.marketCapAsOf ? formatDisplayDate(selected.marketCapAsOf) : 'date unavailable'}</p>
      <div className="td-detail-actions">
       <SaveStockButton symbol={selected.symbol}/>
       <span>Saved Stocks</span>
       <a href={stockLinks(selected.symbol).screener} target="_blank" rel="noreferrer">Screener.in ↗</a>
       <button className="watchlist-chip" onClick={()=>researchPrompt(selected)}>Prepare ChatGPT research</button>
      </div>
      {research&&<><textarea aria-label="Top-down research prompt" value={research} onChange={e=>setResearch(e.target.value)}/><a href="https://chatgpt.com/" target="_blank" rel="noreferrer">Open ChatGPT ↗</a></>}
      <details><summary>Existing DVMG evidence (independent factors)</summary><DvmgSummary scores={scores[selected.symbol]}/></details>
     </>
    )}
   </dialog>
  </main>
 );
}

function regimeText(value:unknown):string{
 if(!value||typeof value!=='object')return 'Unavailable';
 const v=value as Record<string,unknown>;
 for(const key of ['regime','label','state','marketRegime'])if(typeof v[key]==='string')return String(v[key]);
 if(v.summary)return regimeText(v.summary);
 if(Array.isArray(v.points))return regimeText(v.points.at(-1));
 if(Array.isArray(v.history))return regimeText(v.history.at(-1));
 return 'See Market Overview for existing regime details';
}

function cell(s:OpportunityStock,key:string){
 switch(key){
  case 'cap':return <><span title={s.marketCapSource||'Verified consolidated Screener market cap unavailable'}>{s.marketCapCr==null?'—':`${s.marketCapCr.toLocaleString('en-IN',{maximumFractionDigits:0})} Cr`}</span><small>{s.marketCapAsOf ? formatDisplayDate(s.marketCapAsOf) : 'Unavailable'}</small></>;
  case 'price':return <>{format(s.price)}<small>{formatDisplayDate(s.asOf)}</small></>;
  case 'stage':return <span className={`td-stage ${s.stage==='Pre-Stage 2'?'pre':s.stage==='Early Stage 2'?'early':'neutral'}`}>{s.stage}</span>;
  case 'resistance':return <><span>₹{format(s.resistance)}</span><small className={tone(s.distance)}>{format(s.distance,'%')}</small></>;
  case 'age':return s.breakoutDate?<>{format(s.breakoutAge,s.breakoutAge===1?' week':' weeks')}<small>{formatDisplayDate(s.breakoutDate)}</small></>:s.stage==='Pre-Stage 2'?'Awaiting breakout':'—';
  case 'mrs':return <div className={tone(s.mrsChange)} title={`${s.mrsState} · 4 weeks ago: ${format(s.mrs4)} · change: ${format(s.mrsChange)} · zero crossover: ${s.zeroCross ? formatDisplayDate(s.zeroCross) : 'none'}`}>{format(s.mrs)} {s.mrsChange==null?'':s.mrsChange>0?'↑':s.mrsChange<0?'↓':'→'}<small>Δ4W {format(s.mrsChange)} · {s.mrsState}</small><Spark values={s.chart.slice(-16).map(p=>p.mrs)}/></div>;
  case 'slope':return <div className={tone(s.slope)}>{format(s.slope,'%')} · {s.slopeLabel}<small>SMA ₹{format(s.sma30)}</small></div>;
  case 'volume':return <div className={(s.relativeVolume??0)>=1.5?'td-positive':''}>{format(s.relativeVolume,'×')}{(s.relativeVolume??0)>=2?' ★':''}<small>Breakout {format(s.breakoutVolume,'×')} · {s.volumeDirection}</small></div>;
  case 'base':return <>{format(s.baseWeeks,' weeks')}<small>{s.baseStart ? formatDisplayDate(s.baseStart) : 'No reliable base'}</small></>;
  case 'dist30':return <span className={tone(s.dist30)}>{format(s.dist30,'%')}</span>;
  case 'high':return <>{format(s.distHigh,'%')}<small>Closing high ₹{format(s.historyHigh)}</small><small>{s.distHigh==null?'Unavailable':s.distHigh>=-0.000001?'At available-history closing high':'Below available-history closing high'}</small></>;
  case 'dma':return <span className={tone(s.dist200)}>{format(s.dist200,'%')}<small>{s.dist200==null?'Unavailable':s.dist200>0?'Above':'Below / at'} · SMA ₹{format(s.sma200)}</small></span>;
  default:return '—';
 }
}

function DvmgSummary({scores}:{scores:unknown}){
 const factors=[['D','Durability'],['V','Valuation'],['M','Momentum'],['G','Growth']];
 const values=scores&&typeof scores==='object'?scores as Record<string,{value?:number|null;classification?:string}>:null;
 return values?(
  <div className="td-dvmg-grid">
   {factors.map(([key,label])=>(
    <div key={key} className="td-dvmg-card">
     <small>{label} ({key})</small>
     <strong>{format(values[key]?.value)}</strong>
     <small>{values[key]?.classification||'Unavailable'}</small>
    </div>
   ))}
  </div>
 ):<p className="td-muted">Unavailable in the current saved snapshot.</p>;
}
