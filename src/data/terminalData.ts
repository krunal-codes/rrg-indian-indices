import multiAssetRaw from './multiAssetBootstrap.json';
import crossAssetRatiosRaw from './crossAssetRatios.json';
import terminalIntelligenceRaw from './terminalIntelligence.json';
import crisisReplayRaw from './crisisReplay.json';
import type { RrgInstrument, Timeframe } from '../types/rrg';
import { getQuadrant, resolveSeriesWindow } from '../types/rrg';
import type {
  CrisisReplayPayload,
  CrossAssetRatiosPayload,
  HoldingAssetClass,
  MultiAssetBootstrap,
  PortfolioHolding,
  StressScenarioDef,
  TerminalIntelligencePayload,
} from '../types/terminal';

export function getMultiAssetBootstrap(): MultiAssetBootstrap {
  return multiAssetRaw as unknown as MultiAssetBootstrap;
}

export function getCrossAssetRatios(): CrossAssetRatiosPayload {
  return crossAssetRatiosRaw as unknown as CrossAssetRatiosPayload;
}

export function getTerminalIntelligence(): TerminalIntelligencePayload {
  return terminalIntelligenceRaw as unknown as TerminalIntelligencePayload;
}

export function getCrisisReplay(): CrisisReplayPayload {
  return crisisReplayRaw as unknown as CrisisReplayPayload;
}

export const MULTI_ASSET_CATEGORIES: Record<'global' | 'india', Array<{ id: string; label: string; ids: string[] }>> = {
  global: [
    { id: 'all', label: 'All Multi-Asset', ids: [] },
    {
      id: 'equities',
      label: 'Global Equities',
      ids: ['ACWI', 'SPY', 'QQQ', 'IWM', 'EEM', 'NIFTY_USD'],
    },
    {
      id: 'commodities',
      label: 'Metals & Energy',
      ids: ['GLD', 'SLV', 'HG_F', 'BZ_F'],
    },
    {
      id: 'fixed-income-alts',
      label: 'Bonds, FX, Real Estate & Cash',
      ids: ['TLT', 'HYG', 'DXY', 'VNQ', 'BTC', 'SGOV'],
    },
  ],
  india: [
    { id: 'all', label: 'All Multi-Asset', ids: [] },
    {
      id: 'equity-cap',
      label: 'Market Cap Ladder',
      ids: ['NIFTY_50', 'NIFTY_NEXT_50', 'NIFTY_MIDCAP_150', 'NIFTY_SMALLCAP_250', 'NIFTY_MICROCAP_250', 'NIFTY_500'],
    },
    {
      id: 'defensive-real',
      label: 'Gold, Silver, Debt, REITs & Liquid',
      ids: ['GOLD_BEES', 'SILVER_BEES', 'GSEC_10Y', 'GSEC_5Y', 'AMFI_CORP_118987', 'NIFTY_REITS_REALTY', 'AMFI_LIQUID_143269'],
    },
  ],
};

export const MULTI_ASSET_DEFAULTS: Record<'global' | 'india', string[]> = {
  global: ['ACWI', 'SPY', 'EEM', 'NIFTY_USD', 'GLD', 'SLV', 'HG_F', 'BZ_F', 'TLT', 'HYG', 'DXY', 'VNQ', 'BTC', 'SGOV'],
  india: [
    'NIFTY_50',
    'NIFTY_NEXT_50',
    'NIFTY_MIDCAP_150',
    'NIFTY_SMALLCAP_250',
    'NIFTY_MICROCAP_250',
    'NIFTY_500',
    'GOLD_BEES',
    'SILVER_BEES',
    'GSEC_10Y',
    'AMFI_CORP_118987',
    'NIFTY_REITS_REALTY',
    'AMFI_LIQUID_143269',
  ],
};

export const STRESS_SCENARIOS: StressScenarioDef[] = [
  {
    id: 'gfc_liquidity',
    name: 'Global Liquidity Crisis (-35% Eq / +12% Gold)',
    description: 'Hypothetical 2008-style USD liquidity crunch with steep equity drawdowns and flight to sovereign/gold.',
    shocks: {
      'Large Cap Equity': -0.32,
      'Mid Cap Equity': -0.40,
      'Small Cap Equity': -0.48,
      Gold: 0.12,
      Silver: -0.08,
      'Debt / Bonds': 0.06,
      'REIT / InvIT': -0.25,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'oil_120',
    name: 'Oil Spike to USD 120/bbl',
    description: 'India CAD pressure, INR depreciation, and margin compression across import-heavy sectors.',
    shocks: {
      'Large Cap Equity': -0.14,
      'Mid Cap Equity': -0.18,
      'Small Cap Equity': -0.22,
      Gold: 0.09,
      Silver: 0.05,
      'Debt / Bonds': -0.05,
      'REIT / InvIT': -0.10,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'inr_deprec_10',
    name: '10% INR Depreciation vs USD',
    description: 'Foreign outflow pressure with domestic gold repricing higher in INR terms.',
    shocks: {
      'Large Cap Equity': -0.10,
      'Mid Cap Equity': -0.14,
      'Small Cap Equity': -0.16,
      Gold: 0.10,
      Silver: 0.08,
      'Debt / Bonds': -0.03,
      'REIT / InvIT': -0.08,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'us_yield_shock',
    name: 'Global Bond Yield Shock (+150 bps)',
    description: 'Long-duration multiples contract; high-beta mid/small caps face tighter global financial conditions.',
    shocks: {
      'Large Cap Equity': -0.12,
      'Mid Cap Equity': -0.17,
      'Small Cap Equity': -0.21,
      Gold: -0.04,
      Silver: -0.07,
      'Debt / Bonds': -0.08,
      'REIT / InvIT': -0.14,
      'Cash / Liquid': 0.02,
    },
  },
  {
    id: 'china_slowdown',
    name: 'China Slowdown & Industrial Demand Shock',
    description: 'Industrial commodities and cyclical beta weaken while defensive domestic cash/gold hold up.',
    shocks: {
      'Large Cap Equity': -0.11,
      'Mid Cap Equity': -0.14,
      'Small Cap Equity': -0.16,
      Gold: 0.04,
      Silver: -0.10,
      'Debt / Bonds': 0.03,
      'REIT / InvIT': -0.05,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'india_mid_small_drawdown',
    name: '30% Indian Mid & Small-Cap Drawdown',
    description: 'Domestic valuation compression and retail redemption cycle in broader equities.',
    shocks: {
      'Large Cap Equity': -0.16,
      'Mid Cap Equity': -0.30,
      'Small Cap Equity': -0.36,
      Gold: 0.05,
      Silver: 0.02,
      'Debt / Bonds': 0.04,
      'REIT / InvIT': -0.12,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'fii_outflow',
    name: 'Severe FII Outflow Shock (INR 1L Cr+)',
    description: 'Heavy foreign selling hits benchmark large-cap liquidity and banks first, spilling over into broader beta.',
    shocks: {
      'Large Cap Equity': -0.18,
      'Mid Cap Equity': -0.20,
      'Small Cap Equity': -0.24,
      Gold: 0.06,
      Silver: 0.03,
      'Debt / Bonds': -0.02,
      'REIT / InvIT': -0.10,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'gold_pullback',
    name: '20% Gold & Silver Correction',
    description: 'Real yields rise or safe-haven premium unwinds rapidly.',
    shocks: {
      'Large Cap Equity': 0.04,
      'Mid Cap Equity': 0.05,
      'Small Cap Equity': 0.05,
      Gold: -0.20,
      Silver: -0.26,
      'Debt / Bonds': -0.02,
      'REIT / InvIT': 0.02,
      'Cash / Liquid': 0.015,
    },
  },
  {
    id: 'stagflation',
    name: 'Global Stagflation Regime',
    description: 'Slowing growth combined with sticky inflation compresses real equity & bond returns simultaneously.',
    shocks: {
      'Large Cap Equity': -0.18,
      'Mid Cap Equity': -0.24,
      'Small Cap Equity': -0.28,
      Gold: 0.14,
      Silver: 0.08,
      'Debt / Bonds': -0.07,
      'REIT / InvIT': -0.11,
      'Cash / Liquid': 0.02,
    },
  },
];

export const DEFAULT_PORTFOLIO_HOLDINGS: PortfolioHolding[] = [
  { id: 'h1', instrumentId: 'NIFTY_50', label: 'Nifty 50 Core', assetClass: 'Large Cap Equity', sector: 'Broad India Large Cap', amountInr: 400000, targetPct: 35 },
  { id: 'h2', instrumentId: 'NIFTY_MIDCAP_150', label: 'Nifty Midcap 150', assetClass: 'Mid Cap Equity', sector: 'Broad India Mid Cap', amountInr: 250000, targetPct: 25 },
  { id: 'h3', instrumentId: 'NIFTY_SMALLCAP_250', label: 'Nifty Smallcap 250', assetClass: 'Small Cap Equity', sector: 'Broad India Small Cap', amountInr: 150000, targetPct: 15 },
  { id: 'h4', instrumentId: 'GOLD_BEES', label: 'Nippon India Gold BeES', assetClass: 'Gold', sector: 'Precious Metals', amountInr: 120000, targetPct: 10 },
  { id: 'h5', instrumentId: 'AMFI_CORP_118987', label: 'HDFC Corporate Bond Direct', assetClass: 'Debt / Bonds', sector: 'Indian Fixed Income', amountInr: 100000, targetPct: 10 },
  { id: 'h6', instrumentId: 'AMFI_LIQUID_143269', label: 'PPFAS Liquid Direct', assetClass: 'Cash / Liquid', sector: 'Cash / T-Bill', amountInr: 80000, targetPct: 5 },
];

export interface PortfolioAnalytics {
  totalInr: number;
  hhi: number;
  effectivePositions: number;
  byAssetClass: Array<{ assetClass: HoldingAssetClass; amountInr: number; actualPct: number; targetPct: number; driftPct: number }>;
  annualizedReturnPct: number | null;
  annualizedVolPct: number | null;
  maxDrawdownPct: number | null;
  sharpeRatio: number | null;
  sortinoRatio: number | null;
  historyPoints: number;
  correlationMatrix: { labels: string[]; values: number[][] };
  stressResults: Array<{ id: string; name: string; description: string; impactPct: number; impactInr: number }>;
}

export function computePortfolioAnalytics(
  holdings: PortfolioHolding[],
  instrumentMap: Record<string, RrgInstrument>,
  riskFreeAnnual = 0.065,
): PortfolioAnalytics {
  const totalInr = holdings.reduce((acc, h) => acc + Math.max(0, h.amountInr), 0);
  const weights = holdings.map((h) => (totalInr > 0 ? Math.max(0, h.amountInr) / totalInr : 0));
  const hhi = weights.reduce((acc, w) => acc + w * w, 0);
  const effectivePositions = hhi > 0 ? 1 / hhi : 0;

  // Asset class allocation & drift
  const classTotals = new Map<HoldingAssetClass, { amount: number; target: number }>();
  for (const h of holdings) {
    const cur = classTotals.get(h.assetClass) ?? { amount: 0, target: 0 };
    cur.amount += Math.max(0, h.amountInr);
    cur.target += Math.max(0, h.targetPct);
    classTotals.set(h.assetClass, cur);
  }
  const byAssetClass = Array.from(classTotals.entries())
    .map(([assetClass, v]) => {
      const actualPct = totalInr > 0 ? (v.amount / totalInr) * 100 : 0;
      return {
        assetClass,
        amountInr: v.amount,
        actualPct,
        targetPct: v.target,
        driftPct: actualPct - v.target,
      };
    })
    .sort((a, b) => b.amountInr - a.amountInr);

  // Align weekly close prices for matched instruments
  const alignedSeries: Array<{ holding: PortfolioHolding; weight: number; dateMap: Map<string, number> }> = [];
  for (let i = 0; i < holdings.length; i++) {
    const inst = instrumentMap[holdings[i].instrumentId];
    const pts = inst?.series?.weekly ?? [];
    if (pts.length >= 20 && weights[i] > 0) {
      const m = new Map<string, number>();
      for (const p of pts) {
        if (typeof p.price === 'number' && p.price > 0) m.set(p.date, p.price);
      }
      if (m.size >= 20) alignedSeries.push({ holding: holdings[i], weight: weights[i], dateMap: m });
    }
  }

  let annualizedReturnPct: number | null = null;
  let annualizedVolPct: number | null = null;
  let maxDrawdownPct: number | null = null;
  let sharpeRatio: number | null = null;
  let sortinoRatio: number | null = null;
  let historyPoints = 0;

  if (alignedSeries.length > 0) {
    // Intersect dates across available mapped holdings, preserving chronological order
    const commonDates = Array.from(alignedSeries[0].dateMap.keys())
      .filter((d) => alignedSeries.every((s) => s.dateMap.has(d)));

    if (commonDates.length >= 12) {
      const totalMatchedWeight = alignedSeries.reduce((a, s) => a + s.weight, 0) || 1;
      const weeklyRets: number[] = [];
      for (let t = 1; t < commonDates.length; t++) {
        let portRet = 0;
        for (const s of alignedSeries) {
          const p0 = s.dateMap.get(commonDates[t - 1])!;
          const p1 = s.dateMap.get(commonDates[t])!;
          portRet += (s.weight / totalMatchedWeight) * ((p1 / p0) - 1);
        }
        weeklyRets.push(portRet);
      }
      historyPoints = weeklyRets.length;
      const n = weeklyRets.length;
      const meanW = weeklyRets.reduce((a, b) => a + b, 0) / n;
      const varW = weeklyRets.reduce((a, b) => a + (b - meanW) ** 2, 0) / Math.max(1, n - 1);
      const volW = Math.sqrt(varW);
      const rfW = riskFreeAnnual / 52;
      const downsideSquares = weeklyRets.map((r) => Math.min(0, r - rfW) ** 2);
      const downsideDevW = Math.sqrt(downsideSquares.reduce((a, b) => a + b, 0) / Math.max(1, n - 1));

      let nav = 1;
      let peak = 1;
      let maxDd = 0;
      for (const r of weeklyRets) {
        nav *= 1 + r;
        if (nav > peak) peak = nav;
        const dd = (nav / peak) - 1;
        if (dd < maxDd) maxDd = dd;
      }

      const cagr = Math.pow(nav, 52 / n) - 1;
      const annVol = volW * Math.sqrt(52);
      const annDownside = downsideDevW * Math.sqrt(52);

      annualizedReturnPct = cagr * 100;
      annualizedVolPct = annVol * 100;
      maxDrawdownPct = maxDd * 100;
      sharpeRatio = annVol > 0 ? (cagr - riskFreeAnnual) / annVol : null;
      sortinoRatio = annDownside > 0 ? (cagr - riskFreeAnnual) / annDownside : null;
    }
  }

  // Pairwise correlation matrix (top 6 mapped holdings)
  const corrItems = alignedSeries.slice(0, 6);
  const corrLabels = corrItems.map((s) => s.holding.label);
  const corrValues: number[][] = corrItems.map(() => new Array(corrItems.length).fill(1));
  for (let i = 0; i < corrItems.length; i++) {
    for (let j = i + 1; j < corrItems.length; j++) {
      const dates = Array.from(corrItems[i].dateMap.keys())
        .filter((d) => corrItems[j].dateMap.has(d));
      let corr = 0;
      if (dates.length >= 15) {
        const rx: number[] = [];
        const ry: number[] = [];
        for (let t = 1; t < dates.length; t++) {
          rx.push(corrItems[i].dateMap.get(dates[t])! / corrItems[i].dateMap.get(dates[t - 1])! - 1);
          ry.push(corrItems[j].dateMap.get(dates[t])! / corrItems[j].dateMap.get(dates[t - 1])! - 1);
        }
        const mx = rx.reduce((a, b) => a + b, 0) / rx.length;
        const my = ry.reduce((a, b) => a + b, 0) / ry.length;
        let num = 0;
        let dx = 0;
        let dy = 0;
        for (let t = 0; t < rx.length; t++) {
          num += (rx[t] - mx) * (ry[t] - my);
          dx += (rx[t] - mx) ** 2;
          dy += (ry[t] - my) ** 2;
        }
        corr = dx > 0 && dy > 0 ? num / Math.sqrt(dx * dy) : 0;
      }
      corrValues[i][j] = Number(corr.toFixed(2));
      corrValues[j][i] = Number(corr.toFixed(2));
    }
  }

  const stressResults = STRESS_SCENARIOS.map((sc) => {
    let impactInr = 0;
    for (const h of holdings) {
      impactInr += Math.max(0, h.amountInr) * (sc.shocks[h.assetClass] ?? 0);
    }
    const impactPct = totalInr > 0 ? (impactInr / totalInr) * 100 : 0;
    return {
      id: sc.id,
      name: sc.name,
      description: sc.description,
      impactPct,
      impactInr,
    };
  });

  return {
    totalInr,
    hhi,
    effectivePositions,
    byAssetClass,
    annualizedReturnPct,
    annualizedVolPct,
    maxDrawdownPct,
    sharpeRatio,
    sortinoRatio,
    historyPoints,
    correlationMatrix: { labels: corrLabels, values: corrValues },
    stressResults,
  };
}

export function exportRrgTableCsv(
  filename: string,
  instruments: RrgInstrument[],
  benchmarkId: string,
  timeframe: Timeframe,
  tailLength: number,
  windowEndIndex: number,
  currencyMode: 'usd' | 'local',
  isUsdNormalizedView: boolean,
  refEndDate?: string,
): void {
  const header = [
    'ID',
    'Name',
    'AssetType',
    'Quadrant',
    'RS_Ratio',
    'RS_Momentum',
    'Period_Change_Pct',
    'Price',
    'Currency',
    'Return_Basis',
    'Data_Status',
    'Candle_Date',
  ];
  const rows: string[][] = [header];
  for (const inst of instruments) {
    const raw =
      !isUsdNormalizedView || currencyMode === 'usd'
        ? (inst.seriesByBenchmark?.[benchmarkId]?.[timeframe] ?? inst.series?.[timeframe] ?? [])
        : (inst.localSeriesByBenchmark?.[benchmarkId]?.[timeframe] ??
          inst.localSeries?.[timeframe] ??
          inst.seriesByBenchmark?.[benchmarkId]?.[timeframe] ??
          inst.series?.[timeframe] ??
          []);
    const { endPoint: cur } = resolveSeriesWindow(raw, windowEndIndex, tailLength, refEndDate);
    if (!cur) continue;
    const q = getQuadrant(cur.rsRatio, cur.rsMomentum);
    const ccy = isUsdNormalizedView && currencyMode === 'usd' ? 'USD' : (inst.currency ?? 'INR');
    const chg =
      isUsdNormalizedView && currencyMode === 'local' && inst.localChangePct != null
        ? inst.localChangePct
        : inst.changePct;
    rows.push([
      inst.id,
      `"${(inst.name || '').replace(/"/g, '""')}"`,
      inst.assetType,
      q,
      cur.rsRatio.toFixed(2),
      cur.rsMomentum.toFixed(2),
      chg.toFixed(2),
      cur.price != null ? cur.price.toFixed(2) : '',
      ccy,
      inst.returnBasis ?? 'PR',
      inst.dataStatus ?? 'ok',
      cur.date,
    ]);
  }
  const csv = rows.map((r) => r.join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function formatOrdinal(n: number): string {
  const v = Math.round(n);
  const mod100 = v % 100;
  if (mod100 >= 11 && mod100 <= 13) return `${v}th`;
  switch (v % 10) {
    case 1:
      return `${v}st`;
    case 2:
      return `${v}nd`;
    case 3:
      return `${v}rd`;
    default:
      return `${v}th`;
  }
}

export function exportSvgSnapshotPng(svgEl: SVGSVGElement | null, filename: string): void {
  if (!svgEl) return;
  const serializer = new XMLSerializer();
  const svgStr = serializer.serializeToString(svgEl);
  const blob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {
    const canvas = document.createElement('canvas');
    canvas.width = svgEl.viewBox.baseVal.width * 2 || 1720;
    canvas.height = svgEl.viewBox.baseVal.height * 2 || 1120;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      const a = document.createElement('a');
      a.download = filename;
      a.href = canvas.toDataURL('image/png');
      a.click();
    }
    URL.revokeObjectURL(url);
  };
  img.src = url;
}
