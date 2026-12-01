export type RrgUniverse = 'india' | 'world';

export type CurrencyMode = 'usd' | 'local';

export type ReturnBasis = 'PR' | 'TR' | 'ETF' | 'FX' | 'FUT';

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

/**
 * Aligns any series slice to a common reference end date so mixed-length
 * histories never display mismatched dates across chart, table, and sidebar.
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
  const matchedIdx = refEndDate
    ? series.findIndex((p) => p.date === refEndDate)
    : -1;
  const endIdx =
    matchedIdx >= 0 ? matchedIdx : Math.min(windowEndIndex, series.length - 1);
  const startIdx = Math.max(0, endIdx - tailLength);
  const slice = series.slice(startIdx, endIdx + 1);
  return {
    slice,
    endPoint: slice[slice.length - 1],
    startPoint: slice[0],
  };
}
