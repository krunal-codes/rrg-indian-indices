import type { Quadrant } from './rrg';

export type TerminalModule =
  | 'india'
  | 'world'
  | 'macro-flows'
  | 'market-risk';

export interface RatioPoint {
  date: string;
  value: number;
  sma10: number | null;
  sma40: number | null;
}

export interface CrossAssetRatio {
  id: string;
  title: string;
  purpose: string;
  interpretation: string;
  currency: string;
  source: string;
  lastUpdated: string;
  currentValue: number;
  change1M: number | null;
  change3M: number | null;
  change6M: number | null;
  change12M: number | null;
  percentile: number;
  sma10: number;
  sma40: number;
  trend: string;
  series: RatioPoint[];
}

export interface CrossAssetRatiosPayload {
  ratios: CrossAssetRatio[];
}

export interface MacroSeriesPoint {
  date: string;
  value: number;
}

export interface MacroIndicator {
  id: string;
  name: string;
  section: 'liquidity' | 'cycle' | 'stress';
  freq: string;
  units: string;
  source: string;
  reportingPeriod: string;
  publicationDate: string;
  observationDate: string;
  delay: string;
  freshness: string;
  limitations: string;
  latestValue: number;
  priorValue: number;
  delta: number;
  series: MacroSeriesPoint[];
}

export interface UnavailableItem {
  name: string;
  status: string;
  note: string;
}

export interface IndiaFiiDiiRow {
  date: string;
  category: string;
  buyValueCr: number;
  sellValueCr: number;
  netValueCr: number;
}

export interface FlowHorizon {
  horizon: string;
  expectedDays: number;
  daysCollected: number;
  fiiNetCr: number | null;
  diiNetCr: number | null;
  isPartial: boolean;
}

export interface StockDealRow {
  date: string;
  symbol: string;
  name: string;
  clientName: string;
  buySell: string;
  qty: string | number;
  watp: string | number;
  isStarter: boolean;
}

export interface InsiderPitRow {
  symbol: string;
  acqName: string;
  category: string;
  mode: string;
  qty: string | number;
  date: string;
}

export interface ShareholdingRow {
  symbol: string;
  latestQuarter: string;
  promoterPct: number | null;
  promoterChangeQoq: number | null;
  publicPct: number | null;
  source: string;
  note: string;
}

export interface RelVolRow {
  symbol: string;
  relVol20v60: number;
  asOfDate: string;
  note: string;
}

export interface StressItem {
  id: string;
  name: string;
  value: number;
  units: string;
  status: 'Normal' | 'Monitor' | 'Elevated Stress' | 'Severe Stress';
  observationDate: string;
  thresholds: string;
  source: string;
}

export interface ValuationRow {
  index: string;
  last: number | null;
  pe: number | null;
  pb: number | null;
  dy: number | null;
  pctFrom52WHigh: number | null;
  source: string;
  percentileNote: string;
}

export interface LiveAdRow {
  index: string;
  advances: number;
  declines: number;
  unchanged: number;
  adRatio: number;
}

export interface SectorIndexBreadth {
  asOfDate: string;
  indicesEvaluated50: number;
  pctAbove50Dma: number | null;
  indicesEvaluated200: number;
  pctAbove200Dma: number | null;
  near52WHighCount: number;
  near52WLowCount: number;
  disclosure: string;
}

export interface PillarAssessment {
  pillar: string;
  status: string;
  detail: string;
}

export interface TerminalIntelligencePayload {
  asOfDate: string;
  liquidityNote: string;
  indicators: MacroIndicator[];
  unavailableEconomicCycle: UnavailableItem[];
  institutionalFlows: {
    fiiDiiDaily: IndiaFiiDiiRow[];
    fiiDiiHistory: IndiaFiiDiiRow[];
    cumulativeHorizons: FlowHorizon[];
    stockDisclosures: {
      asOfDate: string | null;
      bulkDeals: StockDealRow[];
      blockDeals: StockDealRow[];
      insiderPit: InsiderPitRow[];
      shareholdingSummary: ShareholdingRow[];
      relativeVolume: RelVolRow[];
    };
    unavailable: UnavailableItem[];
  };
  marketRisk: {
    globalStress: StressItem[];
    indianStress: StressItem[];
    breadth: {
      liveIndicesAd: LiveAdRow[];
      sectorIndexBreadth: SectorIndexBreadth;
    };
    valuations: ValuationRow[];
    earningsRiskNote: string;
    regimeLabel: string;
    pillarAssessments: PillarAssessment[];
    contradictions: string[];
    uncertainties: string[];
  };
}

export interface CrisisRrgTailPoint {
  date: string;
  rsRatio: number;
  rsMomentum: number;
}

export interface CrisisRrgSnapshot {
  id: string;
  label: string;
  rsRatio: number;
  rsMomentum: number;
  quadrant: Quadrant;
  shortWindow: boolean;
  tail: CrisisRrgTailPoint[];
}

export interface CrisisOutcome {
  m3: number | null;
  m6: number | null;
  m12: number | null;
}

export interface CrisisEvent {
  id: string;
  title: string;
  date: string;
  summary: string;
  pitMacro: Record<string, number | null>;
  rrgSnapshot: CrisisRrgSnapshot[];
  subsequentOutcomes: Record<string, CrisisOutcome>;
}

export interface CrisisReplayPayload {
  crises: CrisisEvent[];
}
