import { formatDisplayDate } from '../data/displayDate';
import { useEffect, useRef, useState } from 'react';
import type { AthBreakoutStockRow } from '../types/terminal';

const money = (value: number) => `₹${value.toLocaleString('en-IN', {maximumFractionDigits: 2})}`;
const dateLabel = formatDisplayDate;

export function AthHistoryChart({stock}: {stock: AthBreakoutStockRow}) {
  const container = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({width:1000, height:400});
  const [hover, setHover] = useState<number|null>(null);
  useEffect(() => {
    const element=container.current;
    if(!element)return;
    const observer=new ResizeObserver(([entry]) => setSize({width:Math.max(300,entry.contentRect.width), height:Math.max(180,entry.contentRect.height)}));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  useEffect(()=>setHover(null),[stock.symbol]);
  const points=stock.athTrend?.points ?? [];
  if(points.length<2)return <div className="ath-history-chart terminal-subtitle">Chart history unavailable</div>;
  const {width:w,height:h}=size;
  const left=14, right=w-88, top=24, bottom=h-62;
  const first=points[0], last=points.at(-1)!;
  const endMs=Date.parse(last.date);
  const endDt=new Date(endMs);
  const start=Date.UTC(endDt.getUTCFullYear()-10, endDt.getUTCMonth(), endDt.getUTCDate());
  const duration=Math.max(1, endMs-start);
  const x=(date:string)=>left+Math.max(0,Math.min(1,(Date.parse(date)-start)/duration))*(right-left);
  const prices=[stock.priorAth,...points.flatMap(point=>point.sma40!=null?[point.close,point.sma40]:[point.close])];
  const min=Math.min(...prices), max=Math.max(...prices);
  const pad=Math.max((max-min)*.09,max*.015,.01), low=Math.max(0,min-pad), high=max+pad;
  const y=(value:number)=>bottom-(value-low)/(high-low)*(bottom-top);
  const peakMatches=points.filter(point=>point.date.startsWith(stock.priorAthMonth));
  const peak=peakMatches.length?peakMatches.reduce((best,p)=>p.close>best.close?p:best,peakMatches[0]):undefined;
  const boMonth=stock.breakoutMonth;
  const boMatches=boMonth?points.filter(point=>point.date.startsWith(boMonth)):[];
  const baseEnd=boMatches.length?boMatches.at(-1)!:last;
  const selected=hover==null?null:points[Math.min(hover,points.length-1)];
  const tickCount=Math.max(2,Math.min(6,Math.floor(w/160)));
  const years=Array.from({length:tickCount},(_,i)=>start+duration*i/(tickCount-1));
  const smaSegments: string[] = [];
  let seg = '';
  for (const point of points) {
    if (point.sma40 == null) {
      if (seg) { smaSegments.push(seg); seg = ''; }
    } else {
      seg += `${x(point.date)},${y(point.sma40)} `;
    }
  }
  if (seg) smaSegments.push(seg);

  return <div className="ath-history-chart" ref={container}>
    <svg viewBox={`0 0 ${w} ${h}`} role="img" tabIndex={0}
      aria-label={`${stock.symbol}: constant 10-year weekly price history with 40W SMA, ${formatDisplayDate(first.date)} to ${formatDisplayDate(last.date)}; prior ATH ${money(stock.priorAth)}`}
      onMouseMove={event=>{
        const rect=event.currentTarget.getBoundingClientRect();
        const target=(event.clientX-rect.left)*w/rect.width;
        setHover(points.reduce((best,point,i)=>Math.abs(x(point.date)-target)<Math.abs(x(points[best].date)-target)?i:best,0));
      }} onMouseLeave={()=>setHover(null)} onBlur={()=>setHover(null)}
      onKeyDown={event=>{if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();setHover(Math.max(0,Math.min(points.length-1,(hover??points.length-1)+(event.key==='ArrowLeft'?-1:1))));}}}>
      <title>{`${stock.symbol} · Weekly closes & 40W SMA · 10Y fixed window · ${formatDisplayDate(first.date)} to ${formatDisplayDate(last.date)}`}</title>
      <text x={left} y={13} fontSize="11" fill="var(--text-secondary)">Weekly close · 40W SMA (teal) · Prior ATH (gold) · 10Y constant window</text>
      {Array.from({length:5},(_,i)=>low+(high-low)*i/4).map(value=><g key={value}>
        <line x1={left} x2={right} y1={y(value)} y2={y(value)} stroke="var(--border-subtle)" strokeDasharray="3 5"/>
        <text x={right+12} y={y(value)+4} fontSize="11" fill="var(--text-secondary)">{money(value)}</text>
      </g>)}
      {years.map((time,i)=><text key={time} x={left+(right-left)*i/(years.length-1)} y={bottom+20} textAnchor={i===0?'start':i===years.length-1?'end':'middle'} fontSize="11" fill="var(--text-secondary)">{new Date(time).getUTCFullYear()}</text>)}
      <line x1={left} x2={right} y1={y(stock.priorAth)} y2={y(stock.priorAth)} stroke="var(--mini-reference)" strokeWidth="2" />
      {smaSegments.map((pts,i)=><polyline key={`sma-${i}`} points={pts} fill="none" stroke="var(--mini-sma, #0d9488)" strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round"/>)}
      <polyline points={points.map(point=>`${x(point.date)},${y(point.close)}`).join(' ')} fill="none" stroke="var(--mini-price)" strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round"/>
      {peak&&<circle cx={x(peak.date)} cy={y(peak.close)} r="4" fill="var(--mini-reference)"/>}
      <circle cx={x(last.date)} cy={y(last.close)} r="4" fill="var(--mini-price)"/>
      {peak ? <g><path d={`M${x(peak.date)},${bottom+34} v5 H${x(baseEnd.date)} v-5`} stroke="var(--chart-axis)" fill="none"/>
        <text x={(x(peak.date)+x(baseEnd.date))/2} y={bottom+55} textAnchor="middle" fontSize="11" fill="var(--text-secondary)">{Number((stock.consolidationMonths/12).toFixed(1))} years base</text></g> : <text x={left} y={bottom+50} fontSize="11" fill="var(--text-secondary)">Prior ATH: {dateLabel(stock.priorAthMonth+'-01')} · outside available chart window</text>}
      {selected&&<g pointerEvents="none">
        <line x1={x(selected.date)} x2={x(selected.date)} y1={top} y2={bottom} stroke="var(--text-muted)" strokeDasharray="4 4"/>
        <circle cx={x(selected.date)} cy={y(selected.close)} r="4.5" fill="var(--mini-price)" stroke="var(--bg-card)" strokeWidth="2"/>
        <rect x={Math.max(left,Math.min(right-250,x(selected.date)-125))} y={top} width="250" height="30" rx="5" fill="var(--bg-card)" stroke="var(--border-subtle)"/>
        <text x={Math.max(left,Math.min(right-250,x(selected.date)-125))+125} y={top+20} textAnchor="middle" fontSize="11.5" fill="var(--text-primary)">{dateLabel(selected.date)} · {money(selected.close)}{selected.sma40!=null?` · 40W ${money(selected.sma40)}`:''}</text>
      </g>}
    </svg>
  </div>;
}
