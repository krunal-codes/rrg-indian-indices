import React, { useMemo, useState } from 'react';
import { formatOrdinal, getCrossAssetRatios } from '../data/terminalData';
import type { CrossAssetRatio } from '../types/terminal';

function fmtPct(v: number | null): string {
  if (v === null || Number.isNaN(v)) return 'Unavailable';
  const sign = v > 0 ? '+' : '';
  return `${sign}${v.toFixed(2)}%`;
}

const RatioDetailChart: React.FC<{ ratio: CrossAssetRatio }> = ({ ratio }) => {
  const pts = ratio.series;
  if (pts.length < 2) return <div className="empty-state">Insufficient historical ratio points.</div>;

  const width = 760;
  const height = 250;
  const pad = { top: 18, right: 20, bottom: 30, left: 54 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const vals: number[] = [];
  for (const p of pts) {
    vals.push(p.value);
    if (p.sma10 !== null) vals.push(p.sma10);
    if (p.sma40 !== null) vals.push(p.sma40);
  }
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(1e-6, maxV - minV);
  const lo = minV - span * 0.08;
  const hi = maxV + span * 0.08;

  const toX = (i: number) => pad.left + (i / (pts.length - 1)) * plotW;
  const toY = (v: number) => pad.top + ((hi - v) / (hi - lo)) * plotH;

  const linePath = (getter: (p: (typeof pts)[number]) => number | null) => {
    let d = '';
    for (let i = 0; i < pts.length; i++) {
      const yVal = getter(pts[i]);
      if (yVal === null) continue;
      d += `${d ? ' L ' : 'M '}${toX(i).toFixed(1)} ${toY(yVal).toFixed(1)}`;
    }
    return d;
  };

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => lo + t * (hi - lo));

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="ratio-svg" role="img" aria-label={ratio.title}>
      {yTicks.map((t, idx) => {
        const y = toY(t);
        return (
          <g key={idx}>
            <line x1={pad.left} x2={width - pad.right} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
            <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
              {t >= 100 ? t.toFixed(0) : t.toFixed(3)}
            </text>
          </g>
        );
      })}
      <path d={linePath((p) => p.sma40)} fill="none" stroke="#94a3b8" strokeWidth={1.4} strokeDasharray="5 4" />
      <path d={linePath((p) => p.sma10)} fill="none" stroke="#f59e0b" strokeWidth={1.6} />
      <path d={linePath((p) => p.value)} fill="none" stroke="#1677ff" strokeWidth={2.2} />
      <text x={pad.left} y={height - 8} fontSize="11" fill="#64748b">
        {pts[0].date}
      </text>
      <text x={width / 2} y={height - 8} textAnchor="middle" fontSize="11" fill="#64748b">
        Blue: Ratio · Amber: 10W SMA · Dashed Gray: 40W SMA
      </text>
      <text x={width - pad.right} y={height - 8} textAnchor="end" fontSize="11" fill="#64748b">
        {pts[pts.length - 1].date}
      </text>
    </svg>
  );
};

export const RatiosDashboard: React.FC = () => {
  const { ratios } = useMemo(() => getCrossAssetRatios(), []);
  const [ccyFilter, setCcyFilter] = useState<'ALL' | 'USD' | 'INR'>('ALL');
  const [selectedId, setSelectedId] = useState<string>(ratios[0]?.id ?? '');

  const visibleRatios = useMemo(
    () => (ccyFilter === 'ALL' ? ratios : ratios.filter((r) => r.currency === ccyFilter)),
    [ratios, ccyFilter],
  );

  const selected =
    visibleRatios.find((r) => r.id === selectedId) ?? visibleRatios[0] ?? ratios[0];

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Cross-Asset Ratio Monitor</h1>
            <p className="terminal-subtitle">
              Market-cycle, inflation, risk-appetite, and India relative-value spreads with 10W / 40W moving averages.
            </p>
          </div>
          <div className="currency-toggle" role="group" aria-label="Currency filter">
            {(['ALL', 'USD', 'INR'] as const).map((f) => (
              <button
                key={f}
                type="button"
                className={`currency-btn ${ccyFilter === f ? 'active' : ''}`}
                onClick={() => setCcyFilter(f)}
              >
                {f === 'ALL' ? 'All Ratios' : f}
              </button>
            ))}
          </div>
        </div>

        {selected && (
          <div className="ratio-spotlight">
            <div className="ratio-spotlight-head">
              <div>
                <div className="ratio-spotlight-title">
                  {selected.title} <span className="basis-pill">{selected.currency}</span>
                  <span
                    className={`trend-pill ${
                      selected.trend === 'Uptrend'
                        ? 'up'
                        : selected.trend === 'Downtrend'
                          ? 'down'
                          : 'neutral'
                    }`}
                  >
                    {selected.trend}
                  </span>
                </div>
                <p className="ratio-purpose">
                  <strong>Purpose:</strong> {selected.purpose}
                </p>
                <p className="ratio-purpose">
                  <strong>Signal Reading:</strong> {selected.interpretation}
                </p>
              </div>
              <div className="ratio-stats-box">
                <div>
                  <span className="stat-k">Latest</span>
                  <strong className="stat-v">
                    {selected.currentValue >= 100 ? selected.currentValue.toFixed(2) : selected.currentValue.toFixed(4)}
                  </strong>
                </div>
                <div>
                  <span className="stat-k">10W / 40W SMA</span>
                  <strong className="stat-v">
                    {selected.sma10.toFixed(2)} / {selected.sma40.toFixed(2)}
                  </strong>
                </div>
                <div>
                  <span className="stat-k">Percentile</span>
                  <strong className="stat-v">{selected.percentile.toFixed(1)}%</strong>
                </div>
                <div>
                  <span className="stat-k">Source · Date</span>
                  <strong className="stat-v">
                    {selected.source} · {selected.lastUpdated}
                  </strong>
                </div>
              </div>
            </div>
            <RatioDetailChart ratio={selected} />
          </div>
        )}

        <div className="ratio-grid">
          {visibleRatios.map((r) => (
            <button
              key={r.id}
              type="button"
              className={`ratio-card ${selected?.id === r.id ? 'selected' : ''}`}
              onClick={() => setSelectedId(r.id)}
            >
              <div className="ratio-card-top">
                <span className="ratio-card-title">{r.title}</span>
                <span className="basis-pill">{r.currency}</span>
              </div>
              <div className="ratio-card-val-row">
                <span className="ratio-card-val">
                  {r.currentValue >= 100 ? r.currentValue.toFixed(2) : r.currentValue.toFixed(4)}
                </span>
                <span
                  className={`trend-pill ${
                    r.trend === 'Uptrend' ? 'up' : r.trend === 'Downtrend' ? 'down' : 'neutral'
                  }`}
                >
                  {r.trend}
                </span>
              </div>
              <div className="ratio-card-returns">
                <span>1M: <b className={r.change1M && r.change1M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change1M)}</b></span>
                <span>3M: <b className={r.change3M && r.change3M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change3M)}</b></span>
                <span>6M: <b className={r.change6M && r.change6M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change6M)}</b></span>
                <span>12M: <b className={r.change12M && r.change12M >= 0 ? 'pos-text' : 'neg-text'}>{fmtPct(r.change12M)}</b></span>
              </div>
              <div className="percentile-bar-wrap">
                <div className="percentile-bar-label">
                  <span>Historical Percentile</span>
                  <span>{formatOrdinal(r.percentile)}</span>
                </div>
                <div className="percentile-track">
                  <div className="percentile-fill" style={{ width: `${Math.min(100, Math.max(2, r.percentile))}%` }} />
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
