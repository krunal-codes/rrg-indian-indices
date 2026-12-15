import React, {useLayoutEffect,useRef,useState} from 'react';
import type { StockTrend1y, VolumeSignal } from '../types/terminal';

export const StockMiniTrend: React.FC<{ trend?: StockTrend1y | null; symbol: string; volumeSignal?: VolumeSignal | null; expanded?: boolean }> = ({ trend, symbol, volumeSignal, expanded=false }) => {
  const chartRef=useRef<SVGSVGElement>(null);
  const [size,setSize]=useState({width:900,height:340});
  const points = trend?.points ?? [];
  useLayoutEffect(()=>{
    const chart=chartRef.current;
    if(!expanded||!chart)return;
    const measure=()=>{const box=chart.getBoundingClientRect();if(box.width&&box.height)setSize(previous=>previous.width===box.width&&previous.height===box.height?previous:{width:box.width,height:box.height});};
    const observer=new ResizeObserver(measure);observer.observe(chart);measure();
    return()=>observer.disconnect();
  },[expanded,points.length]);
  if (points.length < 2) return <span className="terminal-subtitle">Chart unavailable</span>;
  const w = expanded ? size.width : 220, h = expanded ? size.height : 74, pad = expanded ? 22 : 6, plotBottom = expanded ? h-82 : 46;
  const volumeTop = expanded ? h-60 : 52, volumeBottom = expanded ? h-25 : 71, volumeHeight = expanded ? 36 : 21;
  const values = points.flatMap(p => p.sma200 === null ? [p.close] : [p.close, p.sma200]);
  const low = Math.min(...values), span = Math.max(Math.max(...values) - low, .01);
  const first = Date.parse(points[0].date), period = Math.max(1, Date.parse(points.at(-1)!.date) - first);
  const x = (date: string) => pad + (Date.parse(date) - first) / period * (w - pad * 2);
  const y = (value: number) => plotBottom - (value - low) / span * (plotBottom - pad);
  let smaPath = '', penDown = false;
  points.forEach(p => { if (p.sma200 === null) { penDown = false; return; } smaPath += `${penDown ? ' L' : ' M'}${x(p.date)},${y(p.sma200)}`; penDown = true; });
  const last = points.at(-1)!;
  const pricePath = points.map((p, i) => `${i ? 'L' : 'M'}${x(p.date)},${y(p.close)}`).join(' ');
  const spikes = (volumeSignal?.spikes1y ?? []).filter(p => p.date >= points[0].date && p.date <= last.date);
  const maxSpikeVolume = Math.max(1, ...spikes.map(p => p.volume));
  return <svg ref={chartRef} className={`stage-mini-trend${expanded ? ' stage-expanded-trend' : ''}`} preserveAspectRatio={expanded ? "none" : undefined} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${symbol}: ${trend?.years ?? 1}-year price, 200-day SMA and recent one-year volume spikes`}>
    <title>{`${symbol} · ${points[0].date} to ${last.date} · ${trend!.priceBasis} close ₹${last.close} · 200-day SMA ${last.sma200 === null ? 'unavailable' : `₹${last.sma200}`} · Price window ${trend?.years ?? 1}Y · Volume spikes: recent 1Y only, ≥2× previous 20 sessions; source through ${volumeSignal?.sourceAsOf ?? 'unavailable'}`}</title>
    {expanded && [0,.5,1].map(fraction => <g key={fraction}><line x1={pad} x2={w-pad} y1={pad+fraction*(plotBottom-pad)} y2={pad+fraction*(plotBottom-pad)} stroke="var(--border-subtle)" strokeDasharray="3 5" /><text x={pad+4} y={pad+fraction*(plotBottom-pad)-5} fontSize="11" fill="var(--text-secondary)">{(low+(1-fraction)*span).toLocaleString('en-IN',{maximumFractionDigits:0})}</text></g>)}
    <path d={smaPath} className="stage-sma-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2" strokeLinecap="round" />
    <path d={pricePath} className="stage-price-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
    <circle cx={x(last.date)} cy={y(last.close)} r="2.5" fill="var(--mini-price)" stroke="var(--bg-card)" strokeWidth="1.2" />
    <rect x="3" y={volumeTop} width={w - 6} height={volumeHeight} rx="4" className="stage-volume-lane" />
    {spikes.map(event => {
      const height = Math.max(5, event.volume / maxSpikeVolume * (expanded ? 30 : 16));
      const recent = event.sessionsAgo < 5;
      return <g key={event.date} className={`stage-volume-event${recent ? ' recent' : ''}`}>
        <title>{`${event.date} · ${event.ratio.toFixed(2)}× prior 20-session average · ${event.volume.toLocaleString('en-IN')} shares · Price ${event.direction.toLowerCase()}${event.priceChangePct === null ? '' : ` ${event.priceChangePct > 0 ? '+' : ''}${event.priceChangePct.toFixed(2)}%`} · ${event.sessionsAgo} trading sessions ago`}</title>
        <rect x={x(event.date) - 3} y={volumeTop} width="6" height={volumeHeight} fill="transparent" />
        <rect x={x(event.date) - 1.1} y={volumeBottom - height} width="2.2" height={height} rx="1.1" vectorEffect="non-scaling-stroke" className="stage-volume-bar" />
        {recent && <circle cx={x(event.date)} cy={volumeBottom - height} r="1.4" className="stage-volume-tip" />}
      </g>;
    })}
    {!volumeSignal?.windowComplete && <text x="6" y={volumeBottom} fontSize="8" fill="var(--text-muted)">{volumeSignal?.sourceAsOf ? 'Volume incomplete' : 'Volume unavailable'}</text>}
    {expanded && [points[0],points[Math.floor(points.length/2)],last].map((point,index)=><text key={point.date} x={x(point.date)} y={h-4} textAnchor={index===0?'start':index===2?'end':'middle'} fontSize="12" fill="var(--text-secondary)">{new Date(point.date+'T00:00:00').toLocaleDateString('en-IN',{month:'short',year:'numeric'})}</text>)}
  </svg>;
};

