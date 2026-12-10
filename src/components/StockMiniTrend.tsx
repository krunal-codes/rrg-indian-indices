import React from 'react';
import type { StockTrend1y, VolumeSignal } from '../types/terminal';

export const StockMiniTrend: React.FC<{ trend?: StockTrend1y | null; symbol: string; volumeSignal?: VolumeSignal | null }> = ({ trend, symbol, volumeSignal }) => {
  const points = trend?.points ?? [];
  if (points.length < 2) return <span className="terminal-subtitle">Chart unavailable</span>;
  const w = 220, h = 74, pad = 6, plotBottom = 46;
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
  return <svg className="stage-mini-trend" viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${symbol}: one-year price, 200-day SMA and volume spikes`}>
    <title>{`${symbol} · ${points[0].date} to ${last.date} · ${trend!.priceBasis} close ₹${last.close} · 200-day SMA ${last.sma200 === null ? 'unavailable' : `₹${last.sma200}`} · Volume spikes ≥2× previous 20 sessions; source through ${volumeSignal?.sourceAsOf ?? 'unavailable'}`}</title>
    <path d={smaPath} className="stage-sma-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2" strokeLinecap="round" />
    <path d={pricePath} className="stage-price-line" vectorEffect="non-scaling-stroke" fill="none" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
    <circle cx={x(last.date)} cy={y(last.close)} r="2.5" fill="var(--mini-price)" stroke="var(--bg-card)" strokeWidth="1.2" />
    <rect x="3" y="52" width={w - 6} height="21" rx="4" className="stage-volume-lane" />
    {spikes.map(event => {
      const height = Math.max(5, event.volume / maxSpikeVolume * 16);
      const recent = event.sessionsAgo < 5;
      return <g key={event.date} className={`stage-volume-event${recent ? ' recent' : ''}`}>
        <title>{`${event.date} · ${event.ratio.toFixed(2)}× prior 20-session average · ${event.volume.toLocaleString('en-IN')} shares · Price ${event.direction.toLowerCase()}${event.priceChangePct === null ? '' : ` ${event.priceChangePct > 0 ? '+' : ''}${event.priceChangePct.toFixed(2)}%`} · ${event.sessionsAgo} trading sessions ago`}</title>
        <rect x={x(event.date) - 3} y="52" width="6" height="21" fill="transparent" />
        <rect x={x(event.date) - 1.1} y={71 - height} width="2.2" height={height} rx="1.1" vectorEffect="non-scaling-stroke" className="stage-volume-bar" />
        {recent && <circle cx={x(event.date)} cy={71 - height} r="1.4" className="stage-volume-tip" />}
      </g>;
    })}
    {!volumeSignal?.windowComplete && <text x="6" y="71" fontSize="8" fill="var(--text-muted)">{volumeSignal?.sourceAsOf ? 'Volume incomplete' : 'Volume unavailable'}</text>}
  </svg>;
};

