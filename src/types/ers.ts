export type ErsCategory =
  | 'Emerging Leader'
  | 'Early Recovery'
  | 'Losing Momentum'
  | 'Underperformer'
  | 'Neutral';

export interface ErsTrailPoint {
  date: string;
  rawRs12w: number;
  weightedAccel: number;
  ersScore: number;
  category: ErsCategory;
}

export interface ErsStockRow {
  rank: number;
  symbol: string;
  name: string;
  marketCapCr: number | null;
  liquidityCr: number | null;
  sector: string;
  industry: string;
  subIndustry: string;
  classificationAvailable: boolean;
  price: number | null;
  dist200DmaPct: number | null;
  above200Dma: boolean | null;
  stockRet12w: number;
  benchRet12w: number;
  rawRs12w: number;
  rsP1: number;
  rsP2: number;
  rsP3: number;
  prevAccel: number;
  latestAccel: number;
  weightedAccel: number;
  rsScore: number;
  accelScore: number;
  ersScore: number;
  ersChange1w: number | null;
  ersChange4w: number | null;
  ersChange12w: number | null;
  consecutiveImprovementWeeks: number;
  opportunityCategory: ErsCategory;
  prevOpportunityCategory: ErsCategory | null;
  isNewEmergingLeader: boolean;
  stage: string;
  trail: ErsTrailPoint[];
}

export interface ErsConfig {
  benchmark: string;
  universe_id: string;
  min_market_cap_cr: number | null;
  max_market_cap_cr: number | null;
  min_liquidity_cr: number;
  exclude_non_equity: boolean;
  rs_weight: number;
  accel_weight: number;
  latest_accel_weight: number;
  prev_accel_weight: number;
  config_version: string;
  ers_high_threshold: number;
  max_stale_sessions: number;
}

export interface ErsSummary {
  totalEligible: number;
  emergingLeaders: number;
  earlyRecovery: number;
  losingMomentum: number;
  underperformers: number;
  ersAbove80: number;
  preStage2: number;
  earlyStage2: number;
  unclassified: number;
  newlyEmergingThisWeek: number;
}

export interface ErsSnapshotPayload {
  asOfDate: string;
  timeframe: string;
  benchmark: string;
  benchmarkLabel: string;
  universeId: string;
  config: ErsConfig;
  configVersion: string;
  availableDatesCount: number;
  historyStartDate: string;
  summary: ErsSummary;
  refreshStatus: {
    status: string;
    started_at?: string;
    finished_at?: string;
    duration_ms?: number;
    error_message?: string | null;
    lastSuccess?: { finished_at?: string; calc_date?: string } | null;
  } | null;
  disclosure: string;
  stocks: ErsStockRow[];
}

export interface ErsStockDetailPayload {
  symbol: string;
  name: string;
  marketCapCr: number | null;
  sector: string;
  industry: string;
  subIndustry: string;
  classificationAvailable: boolean;
  stage: string;
  latest: Record<string, unknown> | null;
  ersChange1w: number | null;
  ersChange4w: number | null;
  ersChange12w: number | null;
  consecutiveImprovementWeeks: number;
  transitions: Array<{ date: string; from: string; to: string }>;
  history: Array<{
    date: string;
    ersScore: number;
    rsScore: number;
    accelScore: number;
    rawRs12w: number;
    weightedAccel: number;
    rsP1: number;
    rsP2: number;
    rsP3: number;
    category: ErsCategory;
  }>;
  normalizedPerformance: Array<{
    date: string;
    stockNorm: number;
    benchNorm: number;
  }>;
}

export interface ErsBacktestConfigRow {
  code: string;
  name: string;
  rsWeight: number;
  accelWeight: number;
  overall: { fwd_3m: number | null; fwd_6m: number | null; fwd_12m: number | null; fwd_24m: number | null; mdd_12m: number | null };
  development: { fwd_12m: number | null; mdd_12m: number | null };
  outOfSample: { fwd_12m: number | null; mdd_12m: number | null };
  multibaggerCaptureRatePct: number | null;
  missedMultibaggersPct: number | null;
  falsePositiveRatePct: number | null;
  weeklyTurnoverPct: number | null;
  breakdowns: Record<string, { count: number; fwd_12m: number | null }>;
}

export interface ErsBacktestReport {
  generatedAt: string;
  benchmark: string;
  evalWeeksCount: number;
  historyStart: string | null;
  historyEnd: string | null;
  splitDate: string | null;
  methodologyNotes: string[];
  configurations: ErsBacktestConfigRow[];
}

export type ErsQuickScreener =
  | 'all'
  | 'emerging-leaders'
  | 'early-recovery'
  | 'pre-stage2'
  | 'early-stage2'
  | 'unclassified'
  | 'fastest-improving'
  | 'new-emerging';

export interface ErsFilterState {
  search: string;
  screener: ErsQuickScreener;
  category: ErsCategory | 'ALL';
  stage: string;
  sector: string;
  industry: string;
  subIndustry: string;
  classificationAvailability: 'all' | 'classified' | 'unclassified';
  minMcapCr: string;
  maxMcapCr: string;
  minErs: string;
  maxErs: string;
  minRsScore: string;
  maxRsScore: string;
  minAccelScore: string;
  maxAccelScore: string;
  minRawRs: string;
  maxRawRs: string;
  minWeightedAccel: string;
  maxWeightedAccel: string;
  minErsChg1w: string;
  minErsChg4w: string;
  minLiquidityCr: string;
  above200DmaOnly: boolean;
  minDist200Dma: string;
  maxDist200Dma: string;
  highErsThreshold: number;
}
