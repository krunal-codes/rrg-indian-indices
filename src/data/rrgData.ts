import type {
  BenchmarkInfo,
  RrgBootstrapPayload,
  RrgInstrument,
  RrgPoint,
  Timeframe,
} from '../types/rrg';
import indianIndicesBootstrap from './indianIndicesBootstrap.json';
import worldIndicesBootstrap from './worldIndicesBootstrap.json';

const MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

function ordinal(n: number): string {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

export function formatSharpelyDate(date: Date): string {
  return `${ordinal(date.getDate())} ${MONTHS[date.getMonth()]} ${date.getFullYear()}`;
}

function generateDates(count: number, timeframe: Timeframe): string[] {
  const end = new Date(2026, 10, 27); // 27th Nov 2026
  const dates: string[] = [];
  for (let i = count - 1; i >= 0; i--) {
    const d = new Date(end);
    if (timeframe === 'weekly') {
      d.setDate(d.getDate() - i * 7);
    } else {
      d.setMonth(d.getMonth() - i);
    }
    dates.push(formatSharpelyDate(d));
  }
  return dates;
}

/**
 * Generates a smooth 100-period clockwise RRG trajectory that ends
 * at the exact anchors (or last 7 points for weekly) so the chart
 * matches Sharpely's live state and supports historic scrubbing.
 */
function buildSeries(
  count: number,
  timeframe: Timeframe,
  tailAnchors: Array<[number, number]>,
  endPrice: number,
  seed: number,
): RrgPoint[] {
  const dates = generateDates(count, timeframe);
  const points: RrgPoint[] = [];
  const anchorStart = count - tailAnchors.length;
  const firstAnchor = tailAnchors[0];

  // Deterministic pseudo-random helper
  const wave = (t: number, freq: number, phase: number) =>
    Math.sin(t * freq + phase + seed * 1.7);

  for (let i = 0; i < count; i++) {
    let rsRatio: number;
    let rsMomentum: number;

    if (i >= anchorStart) {
      const idx = i - anchorStart;
      // Scale slight variations for monthly while keeping weekly exact
      const tfScale = timeframe === 'weekly' ? 1 : 1.25;
      if (timeframe === 'weekly') {
        rsRatio = tailAnchors[idx][0];
        rsMomentum = tailAnchors[idx][1];
      } else {
        const last = tailAnchors[tailAnchors.length - 1];
        rsRatio = last[0] + (tailAnchors[idx][0] - last[0]) * tfScale;
        rsMomentum = last[1] + (tailAnchors[idx][1] - last[1]) * tfScale;
      }
    } else {
      // Smooth clockwise orbital rotation leading into firstAnchor
      const stepsBack = anchorStart - i;
      const angle = stepsBack * 0.24;
      const radiusX = 2.4 + 0.6 * wave(i, 0.11, 0.5);
      const radiusY = 1.6 + 0.4 * wave(i, 0.13, 1.2);
      const blend = Math.min(1, stepsBack / 12);
      const orbitX = 100 + Math.cos(angle + seed) * radiusX;
      const orbitY = 100 - Math.sin(angle + seed) * radiusY;
      rsRatio = firstAnchor[0] * (1 - blend) + orbitX * blend;
      rsMomentum = firstAnchor[1] * (1 - blend) + orbitY * blend;
    }

    const drift = 1 - ((count - 1 - i) / count) * 0.12 + 0.02 * wave(i, 0.2, 0.3);
    points.push({
      date: dates[i],
      rsRatio: Number(rsRatio.toFixed(2)),
      rsMomentum: Number(rsMomentum.toFixed(2)),
      price: Number((endPrice * drift).toFixed(2)),
    });
  }

  return points;
}

function makeInstrument(
  id: string,
  shortCode: string,
  name: string,
  yfTicker: string,
  assetType: 'Index' | 'Stock' | 'ETF',
  watchlist: string | undefined,
  color: string,
  endPrice: number,
  changePct: number,
  weeklyTail: Array<[number, number]>,
  seed: number,
): RrgInstrument {
  return {
    id,
    shortCode,
    name,
    yfTicker,
    assetType,
    watchlist,
    color,
    changePct,
    series: {
      weekly: buildSeries(100, 'weekly', weeklyTail, endPrice, seed),
      monthly: buildSeries(100, 'monthly', weeklyTail, endPrice, seed + 0.8),
    },
  };
}

export const DEFAULT_SELECTED_IDS = [
  'NIFTY_FINANCIAL_SERVICES',
  'NIFTY_IT',
  'NIFTY_FMCG',
  'NIFTY_BANK',
  'NIFTY_PHARMA',
  'NIFTY_REALTY',
  'NIFTY_AUTO',
  'NIFTY_CPSE',
];

export const DEFAULT_IDS_BY_TYPE: Record<'Index' | 'Stock' | 'ETF', string[]> = {
  Index: DEFAULT_SELECTED_IDS,
  Stock: ['HDFCBANK', 'BHARTIARTL', 'ICICIBANK', 'RELIANCE'],
  ETF: ['GOLD_BEES'],
};

export const WORLD_DEFAULT_IDS_BY_TYPE: Record<'Index' | 'Stock' | 'ETF', string[]> = {
  Index: [
    'GSPC',
    'GDAXI',
    'FTSE',
    'NSEI',
    'N225',
    'HSI',
    'KS11',
    'TWII',
    'AXJO',
    'BVSP',
  ],
  Stock: [],
  ETF: ['GLD'],
};

export const STOCK_QUICK_GROUPS: Array<{ label: string; ids: string[] }> = [
  { label: 'Nifty 50 Core', ids: ['HDFCBANK', 'BHARTIARTL', 'ICICIBANK', 'RELIANCE'] },
  { label: 'IT Leaders', ids: ['TCS', 'INFY'] },
  { label: 'Banking & Finance', ids: ['HDFCBANK', 'ICICIBANK'] },
];

export const BENCHMARKS: BenchmarkInfo[] = [
  { id: 'NIFTY50', name: 'Nifty 50', yfTicker: '^NSEI', price: 25607.20, changePct: 10.63 },
  { id: 'NIFTY100', name: 'Nifty 100', yfTicker: '^CNX100', price: 26410.55, changePct: 11.12 },
  { id: 'NIFTY500', name: 'Nifty 500', yfTicker: '^CRSLDX', price: 24389.80, changePct: 11.84 },
  { id: 'NIFTYBANK', name: 'Nifty Bank', yfTicker: '^NSEBANK', price: 63040.90, changePct: 12.89 },
  { id: 'INDIAVIX', name: 'India VIX', yfTicker: '^INDIAVIX', price: 13.42, changePct: -4.15 },
];

export const SNAPSHOT_INSTRUMENTS: RrgInstrument[] = [
  // Default 8 Nifty Sectors (matching Sharpely's live screenshot)
  makeInstrument(
    'NIFTYFINANCIALSERVICES',
    'NIFTYFINANCIALSERVICES',
    'Nifty Financial Services',
    'NIFTY_FIN_SERVICE.NS',
    'Index',
    'Nifty Sectors',
    '#1d4ed8',
    28337.15,
    11.62,
    [
      [100.08, 99.96],
      [100.16, 100.03],
      [100.24, 100.08],
      [100.19, 99.99],
      [100.28, 100.11],
      [100.35, 100.15],
      [100.42, 100.20],
    ],
    1.1,
  ),
  makeInstrument(
    'NIFTYIT',
    'NIFTYIT',
    'Nifty IT',
    '^CNXIT',
    'Index',
    'Nifty Sectors',
    '#f59e0b',
    32758.10,
    2.61,
    [
      [102.75, 101.85],
      [103.32, 101.82],
      [104.48, 102.21],
      [104.58, 101.91],
      [104.55, 101.48],
      [104.46, 101.02],
      [104.54, 100.81],
    ],
    2.2,
  ),
  makeInstrument(
    'NIFTYFMCG',
    'NIFTYFMCG',
    'Nifty FMCG',
    '^CNXFMCG',
    'Index',
    'Nifty Sectors',
    '#9333ea',
    49212.45,
    10.30,
    [
      [96.32, 99.01],
      [96.08, 99.02],
      [95.88, 99.22],
      [95.75, 99.45],
      [95.89, 99.64],
      [96.04, 99.85],
      [96.19, 100.04],
    ],
    3.3,
  ),
  makeInstrument(
    'NIFTYBANK',
    'NIFTYBANK',
    'Nifty Bank',
    '^NSEBANK',
    'Index',
    'Nifty Sectors',
    '#84cc16',
    63040.90,
    12.89,
    [
      [101.46, 99.92],
      [101.51, 99.96],
      [101.55, 100.01],
      [101.60, 100.04],
      [101.58, 99.98],
      [101.54, 99.94],
      [101.57, 99.95],
    ],
    4.4,
  ),
  makeInstrument(
    'NIFTYPHARMA',
    'NIFTYPHARMA',
    'Nifty Pharma',
    '^CNXPHARMA',
    'Index',
    'Nifty Sectors',
    '#ef4444',
    28973.55,
    12.38,
    [
      [106.98, 100.04],
      [106.82, 99.92],
      [106.31, 99.55],
      [105.88, 99.21],
      [105.24, 98.76],
      [104.81, 98.48],
      [104.42, 98.24],
    ],
    5.5,
  ),
  makeInstrument(
    'NIFTYREALTY',
    'NIFTYREALTY',
    'Nifty Realty',
    '^CNXREALTY',
    'Index',
    'Nifty Sectors',
    '#111827',
    958.95,
    16.10,
    [
      [105.68, 97.48],
      [104.54, 96.93],
      [103.38, 96.48],
      [102.45, 96.44],
      [101.66, 96.51],
      [101.34, 96.95],
      [101.28, 97.59],
    ],
    6.6,
  ),
  makeInstrument(
    'NIFTYAUTO',
    'NIFTYAUTO',
    'Nifty Auto',
    '^CNXAUTO',
    'Index',
    'Nifty Sectors',
    '#007AFF',
    28199.90,
    9.44,
    [
      [102.78, 98.84],
      [101.84, 98.08],
      [100.88, 97.42],
      [100.09, 97.12],
      [99.58, 97.12],
      [99.02, 97.14],
      [98.41, 97.23],
    ],
    7.7,
  ),
  makeInstrument(
    'NIFTYCPSE',
    'NIFTYCPSE',
    'Nifty CPSE',
    'NIFTY_CPSE.NS',
    'Index',
    'Nifty Sectors',
    '#ec4899',
    6260.95,
    3.22,
    [
      [94.82, 100.56],
      [95.15, 100.88],
      [95.48, 101.12],
      [95.52, 100.96],
      [95.28, 100.52],
      [94.98, 100.12],
      [94.76, 99.78],
    ],
    8.8,
  ),

  // Nifty Cap watchlist (exact 3: Nifty 100, Nifty Midcap 150, Nifty Smallcap 250)
  makeInstrument(
    'NIFTY100',
    'NIFTY100',
    'Nifty 100',
    '^CNX100',
    'Index',
    'Nifty Cap',
    '#0ea5e9',
    26410.55,
    11.12,
    [
      [99.6, 100.1],
      [99.8, 100.2],
      [100.0, 100.3],
      [100.1, 100.3],
      [100.2, 100.2],
      [100.3, 100.1],
      [100.4, 100.1],
    ],
    9.1,
  ),
  makeInstrument(
    'NIFTYMIDCAP150',
    'NIFTYMIDCAP150',
    'Nifty Midcap 150',
    'NIFTY_MIDCAP_150.NS',
    'Index',
    'Nifty Cap',
    '#14b8a6',
    23037.70,
    13.45,
    [
      [99.1, 100.2],
      [99.5, 100.5],
      [99.9, 100.7],
      [100.3, 100.8],
      [100.7, 100.7],
      [101.0, 100.5],
      [101.2, 100.3],
    ],
    9.5,
  ),
  makeInstrument(
    'NIFTYSMALLCAP250',
    'NIFTYSMALLCAP250',
    'Nifty Smallcap 250',
    'NIFTY_SMLCAP_250.NS',
    'Index',
    'Nifty Cap',
    '#f97316',
    17840.30,
    8.90,
    [
      [101.5, 99.2],
      [101.0, 98.9],
      [100.5, 98.7],
      [100.0, 98.6],
      [99.6, 98.8],
      [99.3, 99.1],
      [99.1, 99.5],
    ],
    10.2,
  ),
  makeInstrument(
    'NIFTYNEXT50',
    'NIFTYNEXT50',
    'Nifty Next 50',
    '^NSMIDCP',
    'Index',
    undefined,
    '#6366f1',
    71420.15,
    11.05,
    [
      [98.2, 99.4],
      [98.6, 99.8],
      [99.1, 100.2],
      [99.5, 100.4],
      [99.9, 100.5],
      [100.2, 100.4],
      [100.5, 100.2],
    ],
    10.9,
  ),

  // SHI index watchlist
  makeInstrument(
    'SHIAEROSPACE',
    'SHI:AEROSPACE',
    'SHI: Aerospace & Defense',
    'HAL.NS',
    'Index',
    'SHI index',
    '#0284c7',
    4580.20,
    18.40,
    [
      [100.5, 101.2],
      [101.2, 101.5],
      [101.9, 101.6],
      [102.5, 101.4],
      [103.0, 101.1],
      [103.4, 100.7],
      [103.7, 100.3],
    ],
    11.4,
  ),
  makeInstrument(
    'SHIAUTOCOMP',
    'SHI:AUTOCOMP',
    'SHI: Auto Components',
    'MOTHERSON.NS',
    'Index',
    'SHI index',
    '#dc2626',
    1942.60,
    6.75,
    [
      [102.0, 98.8],
      [101.4, 98.4],
      [100.7, 98.1],
      [100.1, 97.9],
      [99.5, 97.8],
      [99.0, 97.9],
      [98.6, 98.1],
    ],
    12.1,
  ),

  // Stocks
  makeInstrument(
    'HDFCBANK',
    'HDFCBANK',
    'HDFC Bank Ltd.',
    'HDFCBANK.NS',
    'Stock',
    undefined,
    '#16a34a',
    1785.25,
    13.20,
    [
      [100.2, 100.1],
      [100.6, 100.4],
      [101.0, 100.7],
      [101.4, 100.9],
      [101.7, 100.8],
      [101.9, 100.6],
      [102.1, 100.4],
    ],
    14.8,
  ),
  makeInstrument(
    'BHARTIARTL',
    'BHARTIARTL',
    'Bharti Airtel Ltd.',
    'BHARTIARTL.NS',
    'Stock',
    undefined,
    '#0284c7',
    1642.10,
    15.40,
    [
      [101.1, 100.8],
      [101.5, 101.1],
      [101.9, 101.3],
      [102.2, 101.2],
      [102.5, 101.0],
      [102.7, 100.8],
      [102.9, 100.6],
    ],
    14.9,
  ),
  makeInstrument(
    'ICICIBANK',
    'ICICIBANK',
    'ICICI Bank Ltd.',
    'ICICIBANK.NS',
    'Stock',
    undefined,
    '#f59e0b',
    1318.75,
    11.85,
    [
      [100.4, 100.2],
      [100.7, 100.5],
      [101.0, 100.6],
      [101.2, 100.7],
      [101.3, 100.5],
      [101.4, 100.3],
      [101.5, 100.2],
    ],
    15.1,
  ),
  makeInstrument(
    'RELIANCE',
    'RELIANCE',
    'Reliance Industries Ltd.',
    'RELIANCE.NS',
    'Stock',
    undefined,
    '#9333ea',
    1345.50,
    7.80,
    [
      [97.8, 99.2],
      [98.1, 99.5],
      [98.4, 99.9],
      [98.7, 100.2],
      [99.0, 100.4],
      [99.2, 100.5],
      [99.4, 100.4],
    ],
    13.2,
  ),
  makeInstrument(
    'TCS',
    'TCS',
    'Tata Consultancy Services',
    'TCS.NS',
    'Stock',
    undefined,
    '#d97706',
    4120.80,
    4.15,
    [
      [101.8, 101.4],
      [102.3, 101.5],
      [102.8, 101.3],
      [103.1, 101.0],
      [103.3, 100.6],
      [103.4, 100.2],
      [103.5, 99.9],
    ],
    14.0,
  ),
  makeInstrument(
    'INFY',
    'INFY',
    'Infosys Ltd',
    'INFY.NS',
    'Stock',
    undefined,
    '#7c3aed',
    1890.40,
    5.60,
    [
      [102.2, 101.6],
      [102.7, 101.8],
      [103.2, 101.6],
      [103.5, 101.3],
      [103.6, 100.9],
      [103.7, 100.6],
      [103.8, 100.3],
    ],
    15.5,
  ),

  // ETFs
  makeInstrument(
    'PSUBNKBEES',
    'PSUBNKBEES',
    'Nippon India ETF Nifty PSU Bank BeES',
    'PSUBNKBEES.NS',
    'ETF',
    undefined,
    '#1d4ed8',
    82.40,
    9.10,
    [
      [98.4, 99.2],
      [98.9, 99.6],
      [99.4, 100.0],
      [99.9, 100.3],
      [100.3, 100.5],
      [100.6, 100.4],
      [100.9, 100.2],
    ],
    15.8,
  ),
  makeInstrument(
    'ITBEES',
    'ITBEES',
    'Nippon India ETF Nifty IT-Growth',
    'ITBEES.NS',
    'ETF',
    undefined,
    '#f59e0b',
    42.15,
    2.55,
    [
      [102.6, 101.7],
      [103.2, 101.8],
      [104.1, 102.0],
      [104.4, 101.8],
      [104.5, 101.4],
      [104.4, 101.0],
      [104.5, 100.8],
    ],
    17.4,
  ),
  makeInstrument(
    'NIFTYBEES',
    'NIFTYBEES',
    'Nippon India ETF Nifty 50 BeES',
    'NIFTYBEES.NS',
    'ETF',
    undefined,
    '#0284c7',
    284.60,
    10.55,
    [
      [99.9, 100.0],
      [100.0, 100.1],
      [100.1, 100.1],
      [100.0, 100.0],
      [100.0, 99.9],
      [100.1, 100.0],
      [100.1, 100.1],
    ],
    16.1,
  ),
  makeInstrument(
    'BANKBEES',
    'BANKBEES',
    'Nippon India ETF Nifty Bank BeES',
    'BANKBEES.NS',
    'ETF',
    undefined,
    '#84cc16',
    638.90,
    12.70,
    [
      [101.2, 99.8],
      [101.4, 99.9],
      [101.5, 100.0],
      [101.6, 100.1],
      [101.6, 100.0],
      [101.5, 99.9],
      [101.6, 99.95],
    ],
    16.8,
  ),
  makeInstrument(
    'PHARMABEES',
    'PHARMABEES',
    'Nippon India Nifty Pharma ETF-Growth',
    'PHARMABEES.NS',
    'ETF',
    undefined,
    '#ef4444',
    26.85,
    12.10,
    [
      [106.8, 100.0],
      [106.4, 99.7],
      [106.0, 99.4],
      [105.5, 99.0],
      [105.0, 98.7],
      [104.6, 98.4],
      [104.3, 98.2],
    ],
    17.9,
  ),
  makeInstrument(
    'GOLDBEES',
    'GOLDBEES',
    'Nippon India ETF Gold BeES',
    'GOLDBEES.NS',
    'ETF',
    'gold',
    '#eab308',
    103.77,
    -13.67,
    [
      [98.8, 97.6],
      [98.3, 97.1],
      [97.8, 96.6],
      [97.3, 96.2],
      [96.8, 95.8],
      [96.4, 95.5],
      [96.01, 95.26],
    ],
    18.3,
  ),
  makeInstrument(
    'SILVERBEES',
    'SILVERBEES',
    'Nippon India Silver ETF-Growth',
    'SILVERBEES.NS',
    'ETF',
    undefined,
    '#64748b',
    92.15,
    21.40,
    [
      [101.9, 101.4],
      [102.4, 101.8],
      [103.0, 102.0],
      [103.4, 101.7],
      [103.6, 101.3],
      [103.7, 100.9],
      [103.8, 100.6],
    ],
    18.9,
  ),
  makeInstrument(
    'AUTOBEES',
    'AUTOBEES',
    'Nippon India Nifty Auto ETF-Growth',
    'AUTOBEES.NS',
    'ETF',
    undefined,
    '#007AFF',
    274.30,
    9.25,
    [
      [102.6, 98.7],
      [101.7, 98.0],
      [100.8, 97.4],
      [100.0, 97.1],
      [99.5, 97.1],
      [99.0, 97.1],
      [98.4, 97.2],
    ],
    19.4,
  ),
  makeInstrument(
    'CONSUMBEES',
    'CONSUMBEES',
    'Nippon India ETF Nifty India Consumption-Growth',
    'CONSUMBEES.NS',
    'ETF',
    undefined,
    '#9333ea',
    118.60,
    8.40,
    [
      [97.2, 99.1],
      [97.0, 99.2],
      [96.8, 99.4],
      [96.7, 99.6],
      [96.9, 99.8],
      [97.1, 100.0],
      [97.3, 100.1],
    ],
    19.9,
  ),
  makeInstrument(
    'INFRABEES',
    'INFRABEES',
    'Nippon India ETF Nifty Infrastructure BeES-Growth',
    'INFRABEES.NS',
    'ETF',
    undefined,
    '#ec4899',
    915.20,
    7.95,
    [
      [96.1, 100.2],
      [96.3, 100.4],
      [96.5, 100.5],
      [96.4, 100.3],
      [96.2, 100.0],
      [95.9, 99.8],
      [95.7, 99.6],
    ],
    20.4,
  ),
];

export function getBootstrapData(): RrgBootstrapPayload {
  if (typeof window !== 'undefined' && window.__RRG_BOOTSTRAP_DATA__) {
    return window.__RRG_BOOTSTRAP_DATA__;
  }
  const indiaPayload = indianIndicesBootstrap as RrgBootstrapPayload;
  const stockSnapshot = SNAPSHOT_INSTRUMENTS.filter(
    (inst) => inst.assetType === 'Stock',
  );
  return {
    source: indiaPayload.source,
    asOfDate: indiaPayload.asOfDate,
    benchmarks: indiaPayload.benchmarks,
    instruments: [...indiaPayload.instruments, ...stockSnapshot],
  };
}

export function getWorldBootstrapData(): RrgBootstrapPayload {
  return worldIndicesBootstrap as RrgBootstrapPayload;
}
