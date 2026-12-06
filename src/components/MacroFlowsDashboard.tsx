import React, { useMemo, useState } from 'react';
import { RefreshCw, X } from 'lucide-react';
import { getBootstrapData } from '../data/rrgData';
import { getTerminalIntelligence } from '../data/terminalData';
import { getQuadrant } from '../types/rrg';
import type { Quadrant } from '../types/rrg';
import type {
  IndiaFiiDiiRow,
  MacroIndicator,
  MacroSeriesPoint,
  MonthlyCashComparisonRow,
  NsdlDailyMtdRow,
  NsdlMonthlyRow,
  NsdlSectorFpiRow,
  TerminalIntelligencePayload,
} from '../types/terminal';

const CORE_FII_DRIVER_IDS = [
  'US_NET_LIQUIDITY',
  'DFII10',
  'DX-Y.NYB',
  'INR=X',
];

const QUADRANT_BADGE_CLASS: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

function fmtInrCr(v: number): string {
  const absStr = Math.abs(Math.round(v)).toLocaleString('en-IN');
  return v > 0 ? `+₹${absStr}` : v < 0 ? `-₹${absStr}` : '₹0';
}

function fmtCompactCr(v: number): string {
  const abs = Math.abs(v);
  const sign = v > 0 ? '+' : v < 0 ? '-' : '';
  if (abs >= 1000) return `${sign}₹${(abs / 1000).toFixed(1)}k`;
  return `${sign}₹${Math.round(abs)}`;
}

const Sparkline: React.FC<{ series: MacroSeriesPoint[]; color?: string }> = ({
  series,
  color = '#1677ff',
}) => {
  if (series.length < 2) return null;
  const w = 180;
  const h = 36;
  const vals = series.map((s) => s.value);
  const lo = Math.min(...vals);
  const hi = Math.max(...vals);
  const span = Math.max(1e-6, hi - lo);
  const d = series
    .map((p, idx) => {
      const x = (idx / (series.length - 1)) * w;
      const y = h - 4 - ((p.value - lo) / span) * (h - 8);
      return `${idx === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="macro-spark" aria-hidden="true">
      <path d={d} fill="none" stroke={color} strokeWidth="1.8" />
    </svg>
  );
};

const DriverCard: React.FC<{ item: MacroIndicator }> = ({ item }) => {
  const fLower = item.freshness.toLowerCase();
  const arrow = item.delta > 0 ? '↗' : item.delta < 0 ? '↘' : '→';
  return (
    <div className="macro-card">
      <div className="macro-card-head">
        <span className="macro-group">{item.freq} · {item.delay}</span>
        <span
          className={`status-pill ${
            fLower.includes('delay') ? 'delayed' : fLower.includes('deriv') ? 'derived' : 'live'
          }`}
        >
          {item.freshness}
        </span>
      </div>
      <div className="macro-name">{item.name}</div>
      <div className="macro-value-row">
        <div>
          <span className="macro-val">
            {item.latestValue.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
          </span>
          <span className="macro-units"> {item.units}</span>
        </div>
        <span className={`macro-delta ${item.delta >= 0 ? 'pos-text' : 'neg-text'}`}>
          {arrow} {item.delta >= 0 ? '+' : ''}
          {item.delta.toFixed(2)}
        </span>
      </div>
      <Sparkline series={item.series} />
      <div className="macro-foot">
        <span>{item.source}</span>
        <span>Obs: {item.observationDate}</span>
      </div>
    </div>
  );
};

/** Diverging bar column chart reusable for Monthly 2026 & Daily MTD NSDL FPI flows */
const DivergingColumnSvg: React.FC<{
  points: Array<{ label: string; value: number; tooltip: string }>;
  ariaLabel: string;
}> = ({ points, ariaLabel }) => {
  if (points.length === 0) return <div className="empty-state">No flow series available.</div>;
  const w = 360;
  const h = 156;
  const pad = { top: 18, right: 8, bottom: 26, left: 42 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxAbs = Math.max(100, ...points.map((p) => Math.abs(p.value)));
  const zeroY = pad.top + ph / 2;
  const slot = pw / points.length;
  const barW = Math.max(5, Math.min(22, slot * 0.64));
  const toY = (v: number) => zeroY - (v / maxAbs) * (ph / 2);
  const labelEvery = points.length > 10 ? 3 : 1;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="ratio-svg" role="img" aria-label={ariaLabel}>
      <line x1={pad.left} x2={w - pad.right} y1={pad.top} y2={pad.top} stroke="#f1f5f9" />
      <line x1={pad.left} x2={w - pad.right} y1={zeroY} y2={zeroY} stroke="#64748b" strokeWidth={1.1} />
      <line x1={pad.left} x2={w - pad.right} y1={pad.top + ph} y2={pad.top + ph} stroke="#f1f5f9" />
      <text x={pad.left - 5} y={pad.top + 4} textAnchor="end" fontSize="9" fill="#059669">
        {fmtCompactCr(maxAbs)}
      </text>
      <text x={pad.left - 5} y={zeroY + 3} textAnchor="end" fontSize="9" fill="#64748b">
        0
      </text>
      <text x={pad.left - 5} y={pad.top + ph + 3} textAnchor="end" fontSize="9" fill="#dc2626">
        {fmtCompactCr(-maxAbs)}
      </text>
      {points.map((p, idx) => {
        const cx = pad.left + idx * slot + slot / 2;
        const yVal = toY(p.value);
        const y = Math.min(zeroY, yVal);
        const bh = Math.max(1.5, Math.abs(yVal - zeroY));
        return (
          <g key={`${p.label}-${idx}`}>
            <rect
              x={cx - barW / 2}
              y={y}
              width={barW}
              height={bh}
              rx={2}
              fill={p.value >= 0 ? '#10b981' : '#ef4444'}
            >
              <title>{p.tooltip}</title>
            </rect>
            {(idx % labelEvery === 0 || idx === points.length - 1) && (
              <text x={cx} y={h - 6} textAnchor="middle" fontSize="8.5" fill="#64748b">
                {p.label}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
};

/** Side-by-side 30-session / 24-month Cash Equity Net FPI vs Net DII paired column chart (or Combined Net FPI + DII) */
const CashEquityComparisonChart: React.FC<{
  rows: IndiaFiiDiiRow[];
  monthlyRows?: MonthlyCashComparisonRow[];
  granularity: 'daily' | 'monthly';
  mode: 'paired' | 'combined';
}> = ({ rows, monthlyRows = [], granularity, mode }) => {
  const dailyEntries = useMemo(() => {
    const map = new Map<
      string,
      { label: string; fullLabel: string; fiiNet: number; diiNet: number; detailFii: string; detailDii: string }
    >();
    for (const r of rows) {
      const entry = map.get(r.date) ?? {
        label: r.date.slice(0, 6),
        fullLabel: r.date,
        fiiNet: 0,
        diiNet: 0,
        detailFii: '',
        detailDii: '',
      };
      if (r.category.includes('FII')) {
        entry.fiiNet = r.netValueCr;
        entry.detailFii = ` (Buy ${r.buyValueCr.toLocaleString('en-IN')} / Sell ${r.sellValueCr.toLocaleString('en-IN')})`;
      } else if (r.category.includes('DII')) {
        entry.diiNet = r.netValueCr;
        entry.detailDii = ` (Buy ${r.buyValueCr.toLocaleString('en-IN')} / Sell ${r.sellValueCr.toLocaleString('en-IN')})`;
      }
      map.set(r.date, entry);
    }
    return Array.from(map.values()).slice(-30);
  }, [rows]);

  const byPeriod = useMemo(() => {
    if (granularity === 'monthly') {
      return monthlyRows.map((m) => ({
        label: m.shortLabel,
        fullLabel: m.isPartial ? `${m.month} (MTD)` : m.month,
        fiiNet: m.fiiNetCr,
        diiNet: m.diiNetCr,
        detailFii: '',
        detailDii: '',
      }));
    }
    return dailyEntries;
  }, [granularity, monthlyRows, dailyEntries]);

  if (byPeriod.length === 0) return <div className="empty-state">Cash Equity FPI vs DII data unavailable.</div>;

  const w = 940;
  const h = 210;
  const pad = { top: 18, right: 16, bottom: 28, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxAbs =
    mode === 'combined'
      ? Math.max(100, ...byPeriod.map((d) => Math.abs(d.fiiNet + d.diiNet)))
      : Math.max(100, ...byPeriod.flatMap((d) => [Math.abs(d.fiiNet), Math.abs(d.diiNet)]));
  const zeroY = pad.top + ph / 2;
  const slot = pw / byPeriod.length;
  const subW = Math.max(3, Math.min(13, slot * 0.36));
  const singleW = Math.max(6, Math.min(24, slot * 0.64));
  const toY = (v: number) => zeroY - (v / maxAbs) * (ph / 2);
  const labelEvery = byPeriod.length > 16 ? 4 : 2;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="breadth-svg" style={{ maxHeight: 215 }} role="img" aria-label={mode === 'combined' ? 'Combined Net Institutional Cash Equity (FPI + DII)' : 'Side-by-side Net FPI vs Net DII cash equity flows'}>
      <line x1={pad.left} x2={w - pad.right} y1={pad.top} y2={pad.top} stroke="var(--border-subtle)" strokeDasharray="3 3" />
      <line x1={pad.left} x2={w - pad.right} y1={zeroY} y2={zeroY} stroke="var(--chart-axis)" strokeWidth={1.1} />
      <line x1={pad.left} x2={w - pad.right} y1={pad.top + ph} y2={pad.top + ph} stroke="var(--border-subtle)" strokeDasharray="3 3" />
      <text x={pad.left - 6} y={pad.top + 4} textAnchor="end" fontSize="10" fill="#059669">{fmtCompactCr(maxAbs)}</text>
      <text x={pad.left - 6} y={zeroY + 3.5} textAnchor="end" fontSize="10" fill="var(--text-muted)">0</text>
      <text x={pad.left - 6} y={pad.top + ph + 3} textAnchor="end" fontSize="10" fill="#dc2626">{fmtCompactCr(-maxAbs)}</text>
      {byPeriod.map((d, idx) => {
        const cx = pad.left + idx * slot + slot / 2;
        const yFii = toY(d.fiiNet);
        const yDii = toY(d.diiNet);
        const combined = d.fiiNet + d.diiNet;
        const yComb = toY(combined);
        const status =
          d.fiiNet >= 0 && d.diiNet >= 0
            ? 'Both Buying'
            : d.fiiNet < 0 && d.diiNet < 0
              ? 'Both Selling'
              : d.fiiNet < 0 && d.diiNet >= 0
                ? combined >= 0
                  ? 'DII Absorbed FPI Selling'
                  : 'Partial DII Absorption'
                : combined >= 0
                  ? 'FPI Absorbed DII Selling'
                  : 'Partial FPI Absorption';
        const tip = `${d.fullLabel} (Cash Equity Only · ${status})\nFPI Net: ${fmtInrCr(d.fiiNet)} Cr${d.detailFii}\nDII Net: ${fmtInrCr(d.diiNet)} Cr${d.detailDii}\nCombined Net (FPI + DII): ${fmtInrCr(combined)} Cr`;
        return (
          <g key={`${d.fullLabel}-${idx}`}>
            {mode === 'combined' ? (
              <rect
                x={cx - singleW / 2}
                y={Math.min(zeroY, yComb)}
                width={singleW}
                height={Math.max(1.5, Math.abs(yComb - zeroY))}
                rx={2}
                fill={combined >= 0 ? '#10b981' : '#ef4444'}
              >
                <title>{tip}</title>
              </rect>
            ) : (
              <>
                <rect
                  x={cx - subW - 0.8}
                  y={Math.min(zeroY, yFii)}
                  width={subW}
                  height={Math.max(1.5, Math.abs(yFii - zeroY))}
                  rx={1.5}
                  fill={d.fiiNet >= 0 ? '#1677ff' : '#ef4444'}
                >
                  <title>{tip}</title>
                </rect>
                <rect
                  x={cx + 0.8}
                  y={Math.min(zeroY, yDii)}
                  width={subW}
                  height={Math.max(1.5, Math.abs(yDii - zeroY))}
                  rx={1.5}
                  fill={d.diiNet >= 0 ? '#10b981' : '#f59e0b'}
                >
                  <title>{tip}</title>
                </rect>
              </>
            )}
            {((idx % labelEvery === 0 && idx <= byPeriod.length - 3) || idx === byPeriod.length - 1) && (
              <text x={cx} y={h - 8} textAnchor="middle" fontSize="9.5" fill="var(--text-muted)">
                {d.label}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
};

/** Recent NSE FII vs DII Net Cash paired column chart */
const NseFiiDiiChart: React.FC<{ rows: IndiaFiiDiiRow[] }> = ({ rows }) => {
  const byDate = useMemo(() => {
    const map = new Map<string, { date: string; fii: number; dii: number }>();
    for (const r of rows) {
      const entry = map.get(r.date) ?? { date: r.date, fii: 0, dii: 0 };
      if (r.category.includes('FII')) entry.fii = r.netValueCr;
      else if (r.category.includes('DII')) entry.dii = r.netValueCr;
      map.set(r.date, entry);
    }
    return Array.from(map.values()).slice(-6);
  }, [rows]);

  if (byDate.length === 0) return <div className="empty-state">NSE FII/DII data unavailable.</div>;

  const w = 360;
  const h = 156;
  const pad = { top: 18, right: 8, bottom: 26, left: 42 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxAbs = Math.max(100, ...byDate.flatMap((d) => [Math.abs(d.fii), Math.abs(d.dii)]));
  const zeroY = pad.top + ph / 2;
  const slot = pw / byDate.length;
  const subW = Math.max(6, Math.min(16, slot * 0.34));
  const toY = (v: number) => zeroY - (v / maxAbs) * (ph / 2);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="ratio-svg" role="img" aria-label="Recent NSE FII vs DII net cash flows">
      <line x1={pad.left} x2={w - pad.right} y1={pad.top} y2={pad.top} stroke="#f1f5f9" />
      <line x1={pad.left} x2={w - pad.right} y1={zeroY} y2={zeroY} stroke="#64748b" strokeWidth={1.1} />
      <line x1={pad.left} x2={w - pad.right} y1={pad.top + ph} y2={pad.top + ph} stroke="#f1f5f9" />
      <text x={pad.left - 5} y={pad.top + 4} textAnchor="end" fontSize="9" fill="#059669">
        {fmtCompactCr(maxAbs)}
      </text>
      <text x={pad.left - 5} y={zeroY + 3} textAnchor="end" fontSize="9" fill="#64748b">
        0
      </text>
      <text x={pad.left - 5} y={pad.top + ph + 3} textAnchor="end" fontSize="9" fill="#dc2626">
        {fmtCompactCr(-maxAbs)}
      </text>
      {byDate.map((d, idx) => {
        const cx = pad.left + idx * slot + slot / 2;
        const yFii = toY(d.fii);
        const yDii = toY(d.dii);
        return (
          <g key={d.date}>
            <rect
              x={cx - subW - 1}
              y={Math.min(zeroY, yFii)}
              width={subW}
              height={Math.max(1.5, Math.abs(yFii - zeroY))}
              rx={2}
              fill={d.fii >= 0 ? '#1677ff' : '#ef4444'}
            >
              <title>{`${d.date} FII/FPI: ${fmtInrCr(d.fii)} Cr`}</title>
            </rect>
            <rect
              x={cx + 1}
              y={Math.min(zeroY, yDii)}
              width={subW}
              height={Math.max(1.5, Math.abs(yDii - zeroY))}
              rx={2}
              fill={d.dii >= 0 ? '#10b981' : '#f59e0b'}
            >
              <title>{`${d.date} DII: ${fmtInrCr(d.dii)} Cr`}</title>
            </rect>
            <text x={cx} y={h - 6} textAnchor="middle" fontSize="8.5" fill="#64748b">
              {d.date.slice(0, 6)}
            </text>
          </g>
        );
      })}
    </svg>
  );
};

const SectorFortnightChart: React.FC<{ row: NsdlSectorFpiRow }> = ({ row }) => {
  const pts = row.series;
  if (pts.length === 0) return null;
  const w = 520;
  const h = 215;
  const pad = { top: 18, right: 12, bottom: 34, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxAbs = Math.max(100, ...pts.map((p) => Math.abs(p.netCr)));
  const zeroY = pad.top + ph / 2;
  const barSlot = pw / pts.length;
  const barW = Math.max(5, barSlot * 0.66);
  const toY = (v: number) => zeroY - (v / maxAbs) * (ph / 2);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="ratio-svg" role="img" aria-label={`${row.sector} 1Y fortnightly FPI flows`}>
      <line x1={pad.left} x2={w - pad.right} y1={pad.top} y2={pad.top} stroke="#f1f5f9" />
      <line x1={pad.left} x2={w - pad.right} y1={zeroY} y2={zeroY} stroke="#64748b" strokeWidth={1.2} />
      <line x1={pad.left} x2={w - pad.right} y1={pad.top + ph} y2={pad.top + ph} stroke="#f1f5f9" />
      <text x={pad.left - 6} y={pad.top + 4} textAnchor="end" fontSize="10" fill="#059669">
        {fmtCompactCr(maxAbs)}
      </text>
      <text x={pad.left - 6} y={zeroY + 4} textAnchor="end" fontSize="10" fill="#64748b">
        0
      </text>
      <text x={pad.left - 6} y={pad.top + ph + 4} textAnchor="end" fontSize="10" fill="#dc2626">
        {fmtCompactCr(-maxAbs)}
      </text>
      {pts.map((p, idx) => {
        const cx = pad.left + idx * barSlot + barSlot / 2;
        const yVal = toY(p.netCr);
        const y = Math.min(zeroY, yVal);
        const bh = Math.max(1.5, Math.abs(yVal - zeroY));
        return (
          <g key={p.date}>
            <rect
              x={cx - barW / 2}
              y={y}
              width={barW}
              height={bh}
              rx={2}
              fill={p.netCr >= 0 ? '#10b981' : '#ef4444'}
            >
              <title>{`${p.label}: ${fmtInrCr(p.netCr)} Cr`}</title>
            </rect>
            {idx % 4 === 0 && (
              <text x={cx} y={h - 10} textAnchor="middle" fontSize="9.5" fill="#64748b">
                {p.date.slice(2, 7)}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
};

export const MacroFlowsDashboard: React.FC<{
  onJumpToIndiaSector?: (id: string) => void;
}> = ({ onJumpToIndiaSector }) => {
  const [data, setData] = useState<TerminalIntelligencePayload>(() => getTerminalIntelligence());
  const indiaBoot = useMemo(() => getBootstrapData(), []);

  const [sortCol, setSortCol] = useState<'latestFortnightCr' | 'm1Cr' | 'm3Cr' | 'm6Cr' | 'y1Cr'>('latestFortnightCr');
  const [cashGranularity, setCashGranularity] = useState<'daily' | 'monthly'>('monthly');
  const [cashViewMode, setCashViewMode] = useState<'paired' | 'combined'>('combined');
  const [selectedSector, setSelectedSector] = useState<string>(
    () => data.institutionalFlows.nsdlSectorFpi.sectors[0]?.sector ?? '',
  );
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  // Lookup current weekly RRG quadrant for each India index ID
  const rrgById = useMemo(() => {
    const map = new Map<string, { name: string; quadrant: Quadrant; rsRatio: number; rsMomentum: number }>();
    for (const inst of indiaBoot.instruments) {
      const pt = inst.series.weekly[inst.series.weekly.length - 1];
      if (!pt) continue;
      map.set(inst.id, {
        name: inst.name,
        quadrant: getQuadrant(pt.rsRatio, pt.rsMomentum),
        rsRatio: pt.rsRatio,
        rsMomentum: pt.rsMomentum,
      });
    }
    return map;
  }, [indiaBoot.instruments]);

  const coreDrivers = useMemo(
    () =>
      CORE_FII_DRIVER_IDS.map((id) => data.indicators.find((i) => i.id === id)).filter(
        (x): x is MacroIndicator => Boolean(x),
      ),
    [data.indicators],
  );

  const flows = data.institutionalFlows;
  const nsdlSectors = useMemo(
    () => [...flows.nsdlSectorFpi.sectors].sort((a, b) => b[sortCol] - a[sortCol]),
    [flows.nsdlSectorFpi.sectors, sortCol],
  );

  const maxAbsSector = useMemo(
    () => Math.max(100, ...nsdlSectors.map((s) => Math.abs(s[sortCol]))),
    [nsdlSectors, sortCol],
  );

  const activeSectorRow =
    nsdlSectors.find((s) => s.sector === selectedSector) ?? nsdlSectors[0];

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setRefreshMsg(null);
    try {
      const res = await fetch('/api/terminal/refresh', { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || `HTTP ${res.status}`);
      }
      const body = (await res.json()) as { terminal?: TerminalIntelligencePayload };
      if (body.terminal) setData(body.terminal);
      setRefreshMsg({
        kind: 'ok',
        text: `Refreshed FII Drivers, NSE FII/DII & Automated NSDL 1-Year Sector FPI data through ${body.terminal?.asOfDate ?? data.asOfDate}.`,
      });
    } catch (e) {
      setRefreshMsg({
        kind: 'err',
        text: `Refresh failed (${e instanceof Error ? e.message : 'network error'}). Showing cached snapshot.`,
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  // Summary metrics for visual cards
  const latestFii = [...flows.fiiDiiDaily].reverse().find((r) => r.category.includes('FII'));
  const latestDii = [...flows.fiiDiiDaily].reverse().find((r) => r.category.includes('DII'));
  const mtdSum = flows.nsdlDailyMtd.reduce((acc, d) => acc + d.netEquityCr, 0);
  const ytdSum = flows.nsdlMonthly2026.reduce((acc, m) => acc + m.netEquityCr, 0);

  const monthlyChartPts = flows.nsdlMonthly2026.map((m: NsdlMonthlyRow) => ({
    label: m.month.slice(0, 3),
    value: m.netEquityCr,
    tooltip: `${m.month}: ${fmtInrCr(m.netEquityCr)} Cr`,
  }));

  const dailyChartPts = flows.nsdlDailyMtd.slice(-15).map((d: NsdlDailyMtdRow) => ({
    label: d.date.slice(0, 6),
    value: d.netEquityCr,
    tooltip: `${d.date}: ${fmtInrCr(d.netEquityCr)} Cr`,
  }));

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Net FPI Cash Flow Confirmation &amp; Macro Drivers</h1>
            <p className="terminal-subtitle">
              Tracks Net FPI / FII Cash Equity Flows only (Inflows minus Outflows; excludes Futures, Options &amp; Debt) as visual double-confirmation for India RRG.
            </p>
          </div>
          <button type="button" className="refresh-btn" onClick={handleRefresh} disabled={isRefreshing}>
            <RefreshCw size={14} className={isRefreshing ? 'spin' : undefined} />
            <span>{isRefreshing ? 'Refreshing…' : 'Refresh Live Feeds'}</span>
          </button>
        </div>

        {refreshMsg && (
          <div className={`refresh-banner ${refreshMsg.kind}`} role="status">
            <span>{refreshMsg.text}</span>
            <button type="button" className="refresh-banner-close" onClick={() => setRefreshMsg(null)}>
              <X size={13} />
            </button>
          </div>
        )}

        {/* 1. Market-Wide FPI Pulse (3 Visual Charts — Cash Equity Net Only) */}
        <div className="fpi-pulse-grid">
          <div className="flows-panel">
            <div className="fpi-pulse-head">
              <div>
                <h3>Latest NSE FII vs DII Net Cash</h3>
                <span className="macro-group">{latestFii?.date ?? 'Recent sessions'} · Cash Market only</span>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div className={`bar-val ${latestFii && latestFii.netValueCr >= 0 ? 'pos-text' : 'neg-text'}`} style={{ fontSize: 13.5, fontWeight: 700 }}>
                  FII: {latestFii ? `${fmtInrCr(latestFii.netValueCr)} Cr` : '—'}
                </div>
                <div style={{ fontSize: 11, color: '#64748b' }}>
                  DII: {latestDii ? `${fmtInrCr(latestDii.netValueCr)} Cr` : '—'}
                </div>
              </div>
            </div>
            <NseFiiDiiChart rows={flows.fiiDiiDaily} />
          </div>

          <div className="flows-panel">
            <div className="fpi-pulse-head">
              <div>
                <h3>NSDL Daily Net FPI Equity (MTD)</h3>
                <span className="macro-group">Last {dailyChartPts.length} days · Excludes F&amp;O &amp; Debt</span>
              </div>
              <strong className={mtdSum >= 0 ? 'pos-text' : 'neg-text'} style={{ fontSize: 13.5 }}>
                {fmtInrCr(mtdSum)} Cr
              </strong>
            </div>
            <DivergingColumnSvg points={dailyChartPts} ariaLabel="NSDL daily net FPI cash equity trend" />
          </div>

          <div className="flows-panel">
            <div className="fpi-pulse-head">
              <div>
                <h3>2026 Monthly Net FPI Equity</h3>
                <span className="macro-group">Jan–{flows.nsdlMonthly2026.at(-1)?.month.slice(0, 3) ?? 'Now'} 2026 · Cash Equity Net</span>
              </div>
              <strong className={ytdSum >= 0 ? 'pos-text' : 'neg-text'} style={{ fontSize: 13.5 }}>
                {fmtInrCr(ytdSum)} Cr
              </strong>
            </div>
            <DivergingColumnSvg points={monthlyChartPts} ariaLabel="2026 monthly net FPI cash equity trend" />
          </div>
        </div>

        {/* 1B. Side-by-Side Net FPI vs Net DII Cash Equity Comparison (Excludes F&O & Debt) */}
        {(() => {
          const monthlyRows = flows.monthlyCashComparison ?? [];
          const hasMonthly = monthlyRows.length > 0;
          const activeGran = cashGranularity === 'monthly' && hasMonthly ? 'monthly' : 'daily';

          const h1w = flows.cumulativeHorizons.find((h) => h.horizon === '1W');
          const h1m = flows.cumulativeHorizons.find((h) => h.horizon === '1M');
          const fiiRows = flows.fiiDiiDaily.filter((r) => r.category.includes('FII'));
          const diiRows = flows.fiiDiiDaily.filter((r) => r.category.includes('DII'));
          const totFii = fiiRows.reduce((a, r) => a + r.netValueCr, 0);
          const totDii = diiRows.reduce((a, r) => a + r.netValueCr, 0);
          const sessCount = Math.max(fiiRows.length, diiRows.length);

          const m2026 = monthlyRows.filter((m) => m.month.endsWith('2026'));
          const m2025 = monthlyRows.filter((m) => m.month.endsWith('2025'));
          const lastFullMonth = [...monthlyRows].reverse().find((m) => !m.isPartial) ?? monthlyRows.at(-1);
          const sumM = (arr: MonthlyCashComparisonRow[]) => ({
            fii: arr.reduce((a, x) => a + x.fiiNetCr, 0),
            dii: arr.reduce((a, x) => a + x.diiNetCr, 0),
          });

          const buckets =
            activeGran === 'monthly'
              ? [
                  {
                    label: lastFullMonth ? `${lastFullMonth.month} (Latest Full)` : 'Latest Month',
                    fii: lastFullMonth?.fiiNetCr ?? null,
                    dii: lastFullMonth?.diiNetCr ?? null,
                  },
                  {
                    label: `2026 YTD (${m2026.length}M)`,
                    fii: m2026.length ? sumM(m2026).fii : null,
                    dii: m2026.length ? sumM(m2026).dii : null,
                  },
                  {
                    label: `2025 Full Year (${m2025.length}M)`,
                    fii: m2025.length ? sumM(m2025).fii : null,
                    dii: m2025.length ? sumM(m2025).dii : null,
                  },
                ]
              : [
                  {
                    label: '1W (5 Sessions)',
                    fii: h1w?.fiiNetCr ?? null,
                    dii: h1w?.diiNetCr ?? null,
                  },
                  {
                    label: '1M (21 Sessions)',
                    fii: h1m?.fiiNetCr ?? null,
                    dii: h1m?.diiNetCr ?? null,
                  },
                  {
                    label: `${sessCount}-Session Total`,
                    fii: sessCount > 0 ? totFii : null,
                    dii: sessCount > 0 ? totDii : null,
                  },
                ];

          return (
            <div className="flows-panel" style={{ marginBottom: 16 }}>
              <div className="portfolio-bar" style={{ marginBottom: 10 }}>
                <div>
                  <h3>Side-by-Side Cash Equity Flows: Net FPI vs Net DII</h3>
                  <p className="terminal-subtitle">
                    Equity Cash Market only (Buy minus Sell; strictly excludes F&amp;O and Debt) across{' '}
                    {activeGran === 'monthly' ? `${monthlyRows.length} months (Jan 2025–Dec 2026)` : `the last ${sessCount} trading sessions`}.
                  </p>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                  {hasMonthly && (
                    <div className="currency-toggle" role="group" aria-label="Cash equity timeframe">
                      <button
                        type="button"
                        className={`currency-btn ${activeGran === 'monthly' ? 'active' : ''}`}
                        onClick={() => setCashGranularity('monthly')}
                      >
                        Monthly (24M)
                      </button>
                      <button
                        type="button"
                        className={`currency-btn ${activeGran === 'daily' ? 'active' : ''}`}
                        onClick={() => setCashGranularity('daily')}
                      >
                        Daily (30D)
                      </button>
                    </div>
                  )}
                  <div className="currency-toggle" role="group" aria-label="Cash equity chart view">
                    <button
                      type="button"
                      className={`currency-btn ${cashViewMode === 'paired' ? 'active' : ''}`}
                      onClick={() => setCashViewMode('paired')}
                    >
                      Side-by-Side
                    </button>
                    <button
                      type="button"
                      className={`currency-btn ${cashViewMode === 'combined' ? 'active' : ''}`}
                      onClick={() => setCashViewMode('combined')}
                    >
                      Combined Net (FPI + DII)
                    </button>
                  </div>
                  <div className="breadth-legend" style={{ margin: 0 }}>
                    {cashViewMode === 'combined' ? (
                      <>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#10b981' }} />
                          Net Inflow / Absorbed (+)
                        </span>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#ef4444' }} />
                          Net Outflow (−)
                        </span>
                      </>
                    ) : (
                      <>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#1677ff' }} />
                          FPI Net Buy
                        </span>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#ef4444' }} />
                          FPI Net Sell
                        </span>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#10b981' }} />
                          DII Net Buy
                        </span>
                        <span className="breadth-legend-item">
                          <span className="breadth-legend-swatch" style={{ background: '#f59e0b' }} />
                          DII Net Sell
                        </span>
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 10, marginBottom: 12 }}>
                {buckets.map((b) => {
                  const combined = b.fii !== null && b.dii !== null ? b.fii + b.dii : null;
                  return (
                    <div
                      key={b.label}
                      style={{
                        background: 'var(--bg-subtle)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: 10,
                        padding: '10px 12px',
                      }}
                    >
                      <span className="macro-group">{b.label}</span>
                      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 4, fontSize: 12.5 }}>
                        <span>
                          Net FPI:{' '}
                          <strong className={b.fii !== null && b.fii >= 0 ? 'pos-text' : 'neg-text'}>
                            {b.fii !== null ? `${fmtInrCr(b.fii)} Cr` : '—'}
                          </strong>
                        </span>
                        <span>
                          Net DII:{' '}
                          <strong className={b.dii !== null && b.dii >= 0 ? 'pos-text' : 'neg-text'}>
                            {b.dii !== null ? `${fmtInrCr(b.dii)} Cr` : '—'}
                          </strong>
                        </span>
                      </div>
                      <span className="macro-units" style={{ marginTop: 3 }}>
                        Combined Net:{' '}
                        <strong className={combined !== null && combined >= 0 ? 'pos-text' : 'neg-text'}>
                          {combined !== null ? `${fmtInrCr(combined)} Cr` : '—'}
                        </strong>
                      </span>
                    </div>
                  );
                })}
              </div>

              <CashEquityComparisonChart
                rows={flows.fiiDiiDaily}
                monthlyRows={monthlyRows}
                granularity={activeGran}
                mode={cashViewMode}
              />
            </div>
          );
        })()}

        {/* 2. Visual Sector-Wise FPI Flow Radar + Selected Sector Drilldown */}
        <div className="flows-panel" style={{ marginBottom: 16 }}>
          <div className="portfolio-bar">
            <div>
              <h3>
                Where Foreign Whales Are Net Buying vs Selling ({flows.nsdlSectorFpi.fortnightsCount}-Fortnight Cash Equity FPI Radar)
              </h3>
              <p className="terminal-subtitle">
                Latest NSDL report: <strong>{flows.nsdlSectorFpi.latestPeriod || 'Unavailable'}</strong>. Reflects Net Equity Cash flows (Inflows minus Outflows; excludes F&amp;O &amp; Debt). Click any sector to inspect its 1-year rhythm &amp; India RRG match.
              </p>
            </div>
            <div className="currency-toggle" role="group" aria-label="Sort NSDL sectors by horizon">
              {[
                { id: 'latestFortnightCr', lbl: 'Latest 1F' },
                { id: 'm1Cr', lbl: '1M (2F)' },
                { id: 'm3Cr', lbl: '3M (6F)' },
                { id: 'm6Cr', lbl: '6M (12F)' },
                { id: 'y1Cr', lbl: '1Y (24F)' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className={`currency-btn ${sortCol === opt.id ? 'active' : ''}`}
                  onClick={() => setSortCol(opt.id as typeof sortCol)}
                >
                  {opt.lbl}
                </button>
              ))}
            </div>
          </div>

          <div className="fpi-radar-grid">
            {/* Left: Clean Diverging Sector Flow Bars */}
            <div className="fpi-bar-list" role="listbox" aria-label="NSDL sectors by net FPI flow">
              {nsdlSectors.map((row) => {
                const val = row[sortCol];
                const pctHalf = Math.max(2, (Math.abs(val) / maxAbsSector) * 50);
                const firstRrg = row.matchedRrgIds.map((id) => rrgById.get(id)).find(Boolean);
                const isSelected = activeSectorRow?.sector === row.sector;

                return (
                  <button
                    key={row.sector}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    className={`fpi-bar-row ${isSelected ? 'selected' : ''}`}
                    onClick={() => setSelectedSector(row.sector)}
                  >
                    <span className="fpi-bar-label">
                      <span className="fpi-bar-label-text" title={row.sector}>{row.sector}</span>
                      {firstRrg && (
                        <span className={`quadrant-badge small-badge ${QUADRANT_BADGE_CLASS[firstRrg.quadrant]}`}>
                          {firstRrg.quadrant}
                        </span>
                      )}
                    </span>
                    <div className="fpi-diverge-track" aria-hidden="true">
                      <div className="fpi-diverge-zero" />
                      <div
                        className={`fpi-diverge-fill ${val >= 0 ? 'pos' : 'neg'}`}
                        style={{ width: `${pctHalf}%` }}
                      />
                    </div>
                    <span className={`fpi-bar-val ${val >= 0 ? 'pos-text' : 'neg-text'}`}>
                      {fmtInrCr(val)}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Right: Selected Sector 1-Year Fortnightly Histogram & India RRG Confirmation */}
            {activeSectorRow && (
              <div className="fpi-spotlight-card">
                <div className="ratio-spotlight-title" style={{ marginBottom: 4 }}>
                  <span>{activeSectorRow.sector}</span>
                  <span className="basis-pill">AUC: ₹{activeSectorRow.latestAucCr.toLocaleString('en-IN')} Cr</span>
                </div>

                <div className="fpi-mini-kpis">
                  <div className="fpi-mini-kpi">
                    <span>Latest 1F</span>
                    <strong className={activeSectorRow.latestFortnightCr >= 0 ? 'pos-text' : 'neg-text'}>
                      {fmtInrCr(activeSectorRow.latestFortnightCr)}
                    </strong>
                  </div>
                  <div className="fpi-mini-kpi">
                    <span>1M (2F)</span>
                    <strong className={activeSectorRow.m1Cr >= 0 ? 'pos-text' : 'neg-text'}>
                      {fmtInrCr(activeSectorRow.m1Cr)}
                    </strong>
                  </div>
                  <div className="fpi-mini-kpi">
                    <span>3M (% AUC)</span>
                    <strong className={activeSectorRow.m3Cr >= 0 ? 'pos-text' : 'neg-text'}>
                      {fmtInrCr(activeSectorRow.m3Cr)}
                      {activeSectorRow.flowPctAuc3M != null ? ` (${activeSectorRow.flowPctAuc3M > 0 ? '+' : ''}${activeSectorRow.flowPctAuc3M}%)` : ''}
                    </strong>
                  </div>
                  <div className="fpi-mini-kpi">
                    <span>1Y (24F)</span>
                    <strong className={activeSectorRow.y1Cr >= 0 ? 'pos-text' : 'neg-text'}>
                      {fmtInrCr(activeSectorRow.y1Cr)}
                    </strong>
                  </div>
                </div>

                <SectorFortnightChart row={activeSectorRow} />

                <div className="fpi-rrg-matches">
                  <span className="macro-group">Matched India RRG Indices (Weekly Quadrant vs Nifty 50)</span>
                  {activeSectorRow.matchedRrgIds.length > 0 ? (
                    <div className="fpi-rrg-chip-list">
                      {activeSectorRow.matchedRrgIds.map((id) => {
                        const r = rrgById.get(id);
                        if (!r) return null;
                        return (
                          <button
                            key={id}
                            type="button"
                            className={`quadrant-badge ${QUADRANT_BADGE_CLASS[r.quadrant]}`}
                            style={{ cursor: 'pointer', border: 'none' }}
                            title={`Plot ${r.name} in India RRG`}
                            onClick={() => onJumpToIndiaSector?.(id)}
                          >
                            {r.name} · {r.quadrant} ({r.rsRatio.toFixed(1)}/{r.rsMomentum.toFixed(1)}) ↗
                          </button>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="terminal-subtitle" style={{ marginTop: 4 }}>
                      No direct Nifty Sector index mapping for this NSDL category.
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* 3. Global Liquidity & FX Tide (6 Core FII Drivers) */}
        <div className="macro-grid">
          {coreDrivers.map((m) => (
            <DriverCard key={m.id} item={m} />
          ))}
        </div>

        {/* 4. Collapsed Raw Numbers & Secondary Macro Context (Optional Drilldown) */}
        <div className="flows-stack">
          <details className="flows-panel">
            <summary style={{ cursor: 'pointer', fontWeight: 700, fontSize: 13.5 }}>
              Detailed Numbers Table (All 24 Sectors &amp; Daily FII/DII Ledger — Expand if Needed)
            </summary>
            <div style={{ marginTop: 14 }}>
              <table className="rrg-table" style={{ marginBottom: 18 }}>
                <thead>
                  <tr>
                    <th>NSDL Sector</th>
                    <th className="num-col">Latest 1F (Cr)</th>
                    <th className="num-col">Prev 1F (Cr)</th>
                    <th className="num-col">1M (Cr)</th>
                    <th className="num-col">3M (Cr)</th>
                    <th className="num-col">6M (Cr)</th>
                    <th className="num-col">1Y (Cr)</th>
                    <th className="num-col">3M % AUC</th>
                  </tr>
                </thead>
                <tbody>
                  {nsdlSectors.map((row) => (
                    <tr key={row.sector}>
                      <td><strong>{row.sector}</strong></td>
                      <td className={`num-col ${row.latestFortnightCr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.latestFortnightCr)}</td>
                      <td className={`num-col ${row.prevFortnightCr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.prevFortnightCr)}</td>
                      <td className={`num-col ${row.m1Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m1Cr)}</td>
                      <td className={`num-col ${row.m3Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m3Cr)}</td>
                      <td className={`num-col ${row.m6Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.m6Cr)}</td>
                      <td className={`num-col ${row.y1Cr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.y1Cr)}</td>
                      <td className="num-col">{row.flowPctAuc3M != null ? `${row.flowPctAuc3M > 0 ? '+' : ''}${row.flowPctAuc3M.toFixed(2)}%` : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="crisis-grid">
                <div>
                  <h4 style={{ margin: '0 0 8px', fontSize: 13 }}>NSE FII / DII Daily Cash</h4>
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Category</th>
                        <th className="num-col">Net (Cr)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {flows.fiiDiiDaily.map((row, i) => (
                        <tr key={i}>
                          <td>{row.date}</td>
                          <td><strong>{row.category}</strong></td>
                          <td className={`num-col ${row.netValueCr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(row.netValueCr)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div>
                  <h4 style={{ margin: '0 0 8px', fontSize: 13 }}>NSDL Confirmed Daily Net FPI Cash Equity (MTD)</h4>
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th className="num-col">Net FPI Cash (Cr)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...flows.nsdlDailyMtd].reverse().slice(0, 10).map((d) => (
                        <tr key={d.date}>
                          <td>{d.date}</td>
                          <td className={`num-col ${d.netEquityCr >= 0 ? 'pos-text' : 'neg-text'}`}>{fmtInrCr(d.netEquityCr)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </details>
        </div>
      </div>
    </div>
  );
};
