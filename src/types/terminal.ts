import type { Quadrant } from './rrg';

export type TerminalModule =
  | 'market-overview'
  | 'india'
  | 'world'
  | 'dvmg'
  | 'top-down'
  | 'ers'
  | 'vlrt'
  | 'bandhan'
  | 'stage2'
  | 'saved-stocks'
  | 'ath-breakout'
  | 'macro-flows'
  | 'data-health';

export type AthBreakoutBucket = 'latest_breakout' | 'recent_breakout' | 'near_ath_coil';

export interface AthBreakoutStockRow {
  symbol: string;
  name: string;
  sector: string;
  industry?: string;
  subIndustry: string;
  bucket: AthBreakoutBucket;
  breakoutMonth: string | null;
  breakoutClose: number | null;
  priorAth: number;
  priorAthMonth: string;
  consolidationMonths: number;
  currentPrice: number;
  pctAbovePriorAth: number;
  marketCapCr?: number | null;
  marketCapAsOf?: string | null;
  marketCapSource?: string | null;
  volumeRatio12m?: number;
  isHighVolume?: boolean;
  weeklyRrgQuadrant: Quadrant;
  monthlyRrgQuadrant: Quadrant;
  isWeeklyCurlUp: boolean;
  rsRatio: number;
  rsMomentum: number;
  sparklineMonthly: number[];
  athTrend?: { points: Array<{ date: string; close: number; sma40?: number | null }>; source: string } | null;
}

export interface AthBreakoutsPayload {
  asOfDate: string;
  latestCompletedMonth: string;
  historyStartMonth: string;
  universe: string;
  minConsolidationMonths: number;
  counts: Record<AthBreakoutBucket, number>;
  stocks: AthBreakoutStockRow[];
}

export type WeinsteinStage = 'Stage 1' | 'Stage 2' | 'Stage 3' | 'Stage 4';

export interface StockTrend1y {
  years?: number;
  priceBasis: 'adjusted' | 'unadjusted';
  source: string;
  points: Array<{ date: string; close: number; sma200: number | null }>;
}

export interface Stage2StockRow {
  stage2EntrySessionsAgo?: number | null;
  stage2EntryDate?: string | null;
  stage2EntryFrom?: WeinsteinStage | null;
  stage2EntryKnown?: boolean;
  stage2EntryAsOf?: string | null;
  savedDataAsOf?: string;
  savedAt?: string;
  volumeSignal?: VolumeSignal | null;
  above200Sma?: boolean | null;
  daysAbove200Sma?: number | null;
  above200SmaSince?: string | null;
  above200SmaStartKnown?: boolean;
  above200SmaAsOf?: string | null;
  marketCapCr?: number | null;
  marketCapAsOf?: string | null;
  marketCapSource?: string | null;
  marketCapSourceUrl?: string | null;
  trend1y?: StockTrend1y | null;
  symbol: string;
  name: string;
  sector: string;
  industry?: string;
  subIndustry: string;
  stage: WeinsteinStage | 'Unavailable';
  daysInStage2: number;
  price: number;
  change1dPct: number;
  ret1mPct: number;
  dist200Pct: number;
  slope200Pct: number;
  slope200_60dPct?: number;
  crosses200_120d?: number;
  smoothnessR2?: number;
  isCleanStage2?: boolean;
  cleanStage2Type?: 'Smooth Trend' | 'Base Breakout' | null;
  dd52Pct: number;
  rrgQuadrant: Quadrant;
  prevRrgQuadrant: Quadrant;
  isCurlUp: boolean;
  rsRatio: number;
  rsMomentum: number;
  convictionRadius: number;
}

export interface VolumeSpike {
  date: string;
  ratio: number;
  volume: number;
  sessionsAgo: number;
  direction: 'Up' | 'Down' | 'Flat' | 'Unavailable';
  priceChangePct: number | null;
}

export interface VolumeSignal {
  asOfDate: string;
  source: string;
  sourceAsOf: string | null;
  latestRatio: number | null;
  windowComplete: boolean;
  recentSpike: VolumeSpike | null;
  spikes1y: VolumeSpike[];
}

export interface Stage2StocksPayload {
  listSource?: string;
  listSourceUrl?: string;
  listTitle?: string;
  listImportedAt?: string;
  listImportedCount?: number;
  listDvmCount?: number;
  missingSymbols?: string[];
  asOfDate: string;
  universe: string;
  benchmark: string;
  totalStocks: number;
  stageCounts: Record<WeinsteinStage, number>;
  stocks: Stage2StockRow[];
}

export type MarketPhaseName =
  | 'Trending Market'
  | 'Sideways Market'
  | 'Distribution Phase'
  | 'Downtrend';

export interface Nifty500PhasePoint {
  date: string;
  close: number;
  sma200: number;
  sma50: number;
  dist200Pct: number;
  slope200Pct: number;
  slope200_60dPct?: number;
  crosses200_120d?: number;
  smoothnessR2?: number;
  isCleanStage2?: boolean;
  cleanStage2Type?: 'Smooth Trend' | 'Base Breakout' | null;
  dd52Pct: number;
  ret63Pct: number;
  phase: MarketPhaseName;
}

export interface Nifty500PhasePayload {
  index: string;
  source: string;
  currentPhase: MarketPhaseName;
  phaseStreakDays: number;
  latestDate: string;
  latestClose: number;
  latestSma200: number;
  latestSma50: number;
  latestDist200Pct: number;
  latestSlope200Pct: number;
  latestDd52Pct: number;
  latestRet63Pct: number;
  series: Nifty500PhasePoint[];
}

export interface SectorRotationRow {
  id: string;
  shortCode: string;
  name: string;
  category: 'Sector' | 'Market Cap' | 'Asset Class ETF';
  asOfCompletedDate: string;
  quadrant: Quadrant;
  prevQuadrant: Quadrant;
  transition: string;
  quadrantStreakWeeks: number;
  rsRatio: number;
  rsMomentum: number;
  headingDeg: number;
  compass: 'NE' | 'SE' | 'SW' | 'NW' | 'Flat';
  speed: number;
  speedAccel: number;
  tailDistance6w: number;
  neStreakWeeks: number;
  neShare6wPct: number;
  momentumStreakWeeks: number;
  patterns: string[];
  constituentCount: number | null;
  pctAbove50Dma: number | null;
  pctAbove200Dma: number | null;
  pctAbove200Dma4w?: { date: string; pct: number }[];
  pctAbove200DmaDelta4w?: number | null;
  pctAbove200DmaMonthly?: number | null;
  pctAbove200Dma4m?: { date: string; pct: number }[];
  pctAbove200DmaDelta4m?: number | null;
  equalWeight4wPct: number | null;
  capWeight4wPct: number | null;
  equalVsCap4wPct: number | null;
  nsdlSector: string | null;
  nsdlLatest1FCr: number | null;
  nsdlM3Cr: number | null;
  nsdlLatestPeriod: string | null;
}

export interface RotationIntelligencePayload {
  benchmark: string;
  methodology: string;
  asOfCompletedDate: string;
  externalChecks: string[];
  macroConfirmation: {
    regimeLabel: string;
    marketPhase: string;
    indiaVix: number | null;
    usVix: number | null;
    usdInr: number | null;
    brentCrude: number | null;
    nseFiiNetCr: number | null;
    nseDiiNetCr: number | null;
  };
  rotationCharacter?: {
    label: string;
    meaning?: string;
    timeframe?: string;
    asOfCompletedDate?: string;
    cyclicalSummary: string;
    defensiveSummary: string;
    note: string;
  };
  sectors: SectorRotationRow[];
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

export interface NsdlFortnightPoint {
  date: string;
  label: string;
  netCr: number;
  aucCr: number;
}

export interface NsdlSectorFpiRow {
  sector: string;
  matchedRrgIds: string[];
  latestPeriod: string;
  latestFortnightEnd: string;
  latestFortnightCr: number;
  prevFortnightCr: number;
  m1Cr: number;
  m3Cr: number;
  m6Cr: number;
  y1Cr: number;
  latestAucCr: number;
  flowPctAuc1M: number | null;
  flowPctAuc3M: number | null;
  series: NsdlFortnightPoint[];
}

export interface NsdlSectorFpiSummary {
  source: string;
  fortnightsCount: number;
  latestPeriod: string;
  periods: Array<{ fortnightEnd: string; periodLabel: string }>;
  sectors: NsdlSectorFpiRow[];
}

export interface NsdlMonthlyRow {
  month: string;
  netEquityCr: number;
}

export interface NsdlDailyMtdRow {
  date: string;
  buyCr: number;
  sellCr: number;
  netEquityCr: number;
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

export interface StockBreadthPoint {
  date: string;
  aboveCount: number;
  evaluatedCount: number;
}

export interface Nifty500Breadth200Dma {
  universe: string;
  dmaWindow: number;
  constituentCount: number;
  latestDate: string;
  latestAboveCount: number;
  latestEvaluatedCount: number;
  source: string;
  disclosure: string;
  series: StockBreadthPoint[];
}

export interface PillarAssessment {
  pillar: string;
  status: string;
  detail: string;
}

export interface MonthlyCashComparisonRow {
  monthIso?: string;
  sourceUrl?: string;
  observedThrough?: string;
  month: string;
  shortLabel: string;
  fiiNetCr: number;
  diiNetCr: number;
  combinedNetCr: number;
  isPartial?: boolean;
}

export interface TerminalIntelligencePayload {
  asOfDate: string;
  indicators: MacroIndicator[];
  unavailableEconomicCycle: UnavailableItem[];
  institutionalFlows: {
    fiiDiiDaily: IndiaFiiDiiRow[];
    cumulativeHorizons: FlowHorizon[];
    monthlyCashComparison?: MonthlyCashComparisonRow[];
    nsdlSectorFpi: NsdlSectorFpiSummary;
    nsdlMonthly2026: NsdlMonthlyRow[];
    nsdlDailyMtd: NsdlDailyMtdRow[];
    unavailable: UnavailableItem[];
  };
  marketRisk: {
    globalStress: StressItem[];
    indianStress: StressItem[];
    breadth: {
      liveIndicesAd: LiveAdRow[];
      sectorIndexBreadth: SectorIndexBreadth;
      nifty500Above200Dma?: Nifty500Breadth200Dma;
      byIndex?: Partial<
        Record<
          'NIFTY_500' | 'NIFTY_50' | 'NIFTY_MIDCAP_150' | 'NIFTY_SMALLCAP_250',
          Nifty500Breadth200Dma
        >
      >;
    };
    valuations: ValuationRow[];
    earningsRiskNote: string;
    regimeLabel: string;
    pillarAssessments: PillarAssessment[];
    contradictions: string[];
    uncertainties: string[];
  };
  nifty500Phase?: Nifty500PhasePayload | null;
  rotationIntelligence?: RotationIntelligencePayload | null;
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
