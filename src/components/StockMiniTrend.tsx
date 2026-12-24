import { formatDisplayDate } from '../data/displayDate';
import React, {useLayoutEffect,useRef,useState} from 'react';
import type { StockTrend1y, VolumeSignal, VolumeSpike } from '../types/terminal';

function spikeStyle(event: VolumeSpike): { color: string; opacity: number; fraction: number } {
  const recent = event.sessionsAgo < 5;
  const fraction = Math.min(1, 0.38 + Math.max(0, event.ratio - 2) * 0.28);
  if (event.direction === 'Down') {
    return { color: 'var(--sem-lagging, #f87171)', opacity: recent ? 0.95 : 0.62, fraction };
  }
  if (event.ratio >= 4) {
    return { color: 'var(--sem-weakening, #fbbf24)', opacity: 1, fraction };
  }
  if (event.ratio >= 3) {
    return { color: 'var(--sem-leading, #22c55e)', opacity: recent ? 1 : 0.85, fraction };
  }
  return { color: '#2dd4bf', opacity: recent ? 0.95 : 0.65, fraction };
}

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
  return <svg ref={chartRef} className={`stage-mini-trend${expanded ? ' stage-expanded-trend' : ''}`} preserveAspectRatio={expanded ? "none" : undefined} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${symbol}: ${trend?.years ?? 1}-year price, 200-day SMA and recent one-year volume spikes`}>
    <title>{`${symbol} · ${formatDisplayDate(points[0].date)} to ${formatDisplayDate(last.date)} · ${trend!.priceBasis} close ₹${last.close} · 200-day SMA ${last.sma200 === null ? 'unavailable' : `₹${last.sma200}`} · Price window ${trend?.years ?? 1}Y · Volume surges: ≥2× prior 20-session average; source through ${volumeSignal?.sourceAsOf ?? 'unavailable'}`}</title>
    {expanded && [0,.5,1].map(fraction => <g key={fraction}><line x1={pad} x2={w-pad} y1={pad+fraction*(plotBottom-pad)} y2={pad+fraction*(plotBottom-pad)} stroke="var(--border-subtle)" strokeDasharray="3 5" /><text x={pad+4} y={pad+fraction*(plotBottom-pad)-5} fontSize="11" fill="var(--text-secondary)">{(low+(1-fraction)*span).toLocaleString('en-IN',{maximumFractionDigits:0})}</text></g>)}
    <path d={smaPath} className="stage-sma-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2" strokeLinecap="round" />
    <path d={pricePath} className="stage-price-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
    <circle cx={x(last.date)} cy={y(last.close)} r="2.5" fill="var(--mini-price)" stroke="var(--bg-card)" strokeWidth="1.2" />
    <rect x="3" y={volumeTop} width={w - 6} height={volumeHeight} rx="4" className="stage-volume-lane" />
    {spikes.map(event => {
      const { color, opacity, fraction } = spikeStyle(event);
      const height = Math.max(5, fraction * (expanded ? 32 : 17));
      const recent = event.sessionsAgo < 5;
      const barWidth = expanded ? (event.ratio >= 4 ? 3.2 : 2.5) : 2.2;
      return <g key={event.date} className={`stage-volume-event${recent ? ' recent' : ''}`}>
        <title>{`${formatDisplayDate(event.date)} · ${event.ratio.toFixed(2)}× prior 20-session average · ${event.volume.toLocaleString('en-IN')} shares · Price ${event.direction.toLowerCase()}${event.priceChangePct === null ? '' : ` ${event.priceChangePct > 0 ? '+' : ''}${event.priceChangePct.toFixed(2)}%`} · ${event.sessionsAgo} trading sessions ago`}</title>
        <rect x={x(event.date) - 3} y={volumeTop} width="6" height={volumeHeight} fill="transparent" />
        <rect x={x(event.date) - barWidth / 2} y={volumeBottom - height} width={barWidth} height={height} rx="1.1" vectorEffect="non-scaling-stroke" fill={color} opacity={opacity} />
        {(recent || (event.direction !== 'Down' && event.ratio >= 4)) && (
          <circle cx={x(event.date)} cy={volumeBottom - height} r={expanded ? 2 : 1.4} fill={color} />
        )}
      </g>;
    })}
    {!volumeSignal?.windowComplete && <text x="6" y={volumeBottom} fontSize="8" fill="var(--text-muted)">{volumeSignal?.sourceAsOf ? 'Volume incomplete' : 'Volume unavailable'}</text>}
    {expanded && [points[0],points[Math.floor(points.length/2)],last].map((point,index)=><text key={point.date} x={x(point.date)} y={h-4} textAnchor={index===0?'start':index===2?'end':'middle'} fontSize="12" fill="var(--text-secondary)">{new Date(point.date+'T00:00:00').toLocaleDateString('en-IN',{month:'short',year:'numeric'})}</text>)}
  </svg>;
};
