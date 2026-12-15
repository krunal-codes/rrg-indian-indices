export type RrgUniverse = 'india' | 'world';

export type CurrencyMode = 'usd' | 'local';

export type ReturnBasis = 'PR' | 'TR' | 'ADJ' | 'ETF' | 'FX' | 'FUT';

export type AssetType = 'Index' | 'Stock' | 'ETF';

export type Timeframe = 'weekly' | 'monthly';

export type Quadrant = 'Leading' | 'Weakening' | 'Lagging' | 'Improving';

export type ZoneFilter = 'All' | Quadrant;

export interface RrgPoint {
  date: string;
  rsRatio: number;
  rsMomentum: number;
  price: number;
  isPartial?: boolean;
}

export interface RrgInstrument {
  id: string;
  shortCode: string;
  name: string;
  yfTicker: string;
  assetType: AssetType;
  watchlist?: string;
  categories?: string[];
  flag?: string;
  currency?: string;
  returnBasis?: ReturnBasis;
  provider?: string;
  dataStatus?: 'ok' | 'short_window' | 'stale';
  observationAsOf?: string;
  coverageNote?: string | null;
  color: string;
  changePct: number;
  localChangePct?: number;
  series: Record<Timeframe, RrgPoint[]>;
  seriesByBenchmark?: Record<string, Record<Timeframe, RrgPoint[]>>;
  localSeries?: Record<Timeframe, RrgPoint[]>;
  localSeriesByBenchmark?: Record<string, Record<Timeframe, RrgPoint[]>>;
}

export interface BenchmarkPricePoint {
  date: string;
  price: number;
  isPartial?: boolean;
}

export interface BenchmarkInfo {
  id: string;
  name: string;
  yfTicker: string;
  flag?: string;
  currency?: string;
  returnBasis?: ReturnBasis;
  provider?: string;
  price: number;
  changePct: number;
  series?: Record<Timeframe, BenchmarkPricePoint[]>;
}

export interface RrgBootstrapPayload {
  source: 'yfinance' | 'snapshot';
  asOfDate: string;
  benchmarks: BenchmarkInfo[];
  benchmarksLocal?: BenchmarkInfo[];
  instruments: RrgInstrument[];
}

declare global {
  interface Window {
    __RRG_BOOTSTRAP_DATA__?: RrgBootstrapPayload;
  }
}

export function getQuadrant(rsRatio: number, rsMomentum: number): Quadrant {
  if (rsRatio >= 100 && rsMomentum >= 100) return 'Leading';
  if (rsRatio >= 100 && rsMomentum < 100) return 'Weakening';
  if (rsRatio < 100 && rsMomentum < 100) return 'Lagging';
  return 'Improving';
}

const MONTH_INDEX: Record<string, number> = {
  Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5,
  Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11,
};

export function parseRrgDateMs(label: string): number | null {
  const m = /^(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]{3})\s+(\d{4})$/.exec(label.trim());
  if (!m) return null;
  const mon = MONTH_INDEX[m[2]];
  if (mon === undefined) return null;
  return Date.UTC(Number(m[3]), mon, Number(m[1]));
}

export function pickReferenceEndDate(
  instruments: RrgInstrument[],
  timeframe: Timeframe,
  windowEndIndex: number,
): string | undefined {
  let longest: RrgPoint[] = [];
  for (const inst of instruments) {
    const s = inst.series[timeframe] ?? [];
    if (s.length > longest.length) longest = s;
  }
  if (longest.length === 0) return undefined;
  return longest[Math.min(windowEndIndex, longest.length - 1)]?.date;
}

/**
 * Aligns any series slice to a common reference end date chronologically so
 * shorter-history series never teleport to future dates before they begin.
 */
export function resolveSeriesWindow<T extends { date: string }>(
  series: T[],
  windowEndIndex: number,
  tailLength: number,
  refEndDate?: string,
): { slice: T[]; endPoint: T | undefined; startPoint: T | undefined } {
  if (series.length === 0) {
    return { slice: [], endPoint: undefined, startPoint: undefined };
  }
  let endIdx = -1;
  if (refEndDate) {
    endIdx = series.findIndex((p) => p.date === refEndDate);
    if (endIdx < 0) {
      const refMs = parseRrgDateMs(refEndDate);
      if (refMs !== null) {
        for (let i = series.length - 1; i >= 0; i--) {
          const pMs = parseRrgDateMs(series[i].date);
          if (pMs !== null && pMs <= refMs) {
            endIdx = i;
            break;
          }
        }
        if (endIdx < 0) {
          return { slice: [], endPoint: undefined, startPoint: undefined };
        }
      } else {
        endIdx = Math.min(windowEndIndex, series.length - 1);
      }
    }
  } else {
    endIdx = Math.min(windowEndIndex, series.length - 1);
  }
  const startIdx = Math.max(0, endIdx - tailLength);
  const slice = series.slice(startIdx, endIdx + 1);
  return {
    slice,
    endPoint: slice[slice.length - 1],
    startPoint: slice[0],
  };
}
