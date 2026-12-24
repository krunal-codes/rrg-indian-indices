export type StrategyStatus =
  | 'ENTRY_SIGNAL'
  | 'WATCH'
  | 'HOLD'
  | 'EXIT_PENDING'
  | 'AWAITING_VALUATION'
  | 'DATA_INCOMPLETE'
  | 'NOT_ELIGIBLE';

export interface PortfolioHolding {
  symbol: string;
  sector: string;
  shares: number;
  entry_signal_date: string;
  entry_exec_date: string;
  entry_price: number;
  cost_basis_inr: number;
  current_price: number;
  peak_price: number;
  sma200: number | null;
  status: string;
  reentry_count: number;
  market_value_inr: number;
  open_pnl_inr: number;
  open_return_pct: number;
  peak_return_pct: number;
}

export interface PortfolioTrade {
  symbol: string;
  action: 'BUY' | 'SELL';
  signal_date: string;
  exec_date: string;
  price: number;
  shares: number;
  notional_inr: number;
  realized_pnl_inr: number | null;
  realized_return_pct: number | null;
  peak_return_pct: number | null;
  exit_reason: string | null;
}

export interface StrategyPortfolioSummary {
  strategy: string;
  ruleVersion: string;
  initialCashInr: number;
  cashInr: number;
  navInr: number;
  totalReturnPct: number;
  unrealizedPnlInr: number;
  realizedPnlInr: number;
  positionsCount: number;
  maxPositions: number;
  pendingExitCount: number;
  holdings: PortfolioHolding[];
  recentTrades: PortfolioTrade[];
}

export interface VlrtEvidence {
  text: string;
  asOf: string;
  source: string;
  direction: 'supportive' | 'opposing' | 'mixed' | 'context';
}

export interface VlrtLiveSignal {
  trigger: VlrtEvidence | null;
  confirmations: VlrtEvidence[];
  pending: string[];
}

export type VlrtFactor = 'V' | 'L' | 'R' | 'T';

export interface VlrtScorePart {
  weightPct: number;
  points: number | null;
  minimum: number | null;
  passes: boolean | null;
  inputs: (number | null)[];
}

export interface VlrtStockRow {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  subIndustry: string;
  sectorType: string;
  marketCapCr: number | null;
  price: number;
  sma200: number | null;
  distSma200Pct: number | null;
  stageLabel: string;
  earlyStage2: boolean;
  preStage2: boolean;
  belowSma200: boolean;
  status: StrategyStatus;
  score: number | null;
  vScore: number | null;
  lScore: number | null;
  rScore: number | null;
  tScore: number | null;
  valMetric: string;
  valMultiple: number | null;
  valPeerScope: string;
  valPeerCount?: number;
  ownValObs: number;
  fiveYearPe?: {
    count: number;
    minimum: number;
    latestOn: string | null;
    latestPe: number | null;
    cheapness: number | null;
    sourceUrl: string | null;
  };
  rvol: number | null;
  valTrend: number | null;
  medTradedValCr: number | null;
  rs12: number | null;
  rs6: number | null;
  acceleration: number | null;
  rrgGrouping: string;
  rrgGroupName: string;
  monthlyQuadrant: string | null;
  weeklyQuadrant: string | null;
  priority: string;
  whyNow: string | null;
  liveSignal?: VlrtLiveSignal;
  scoreBreakdown?: Record<VlrtFactor, VlrtScorePart>;
  valuationReview?: { checkedOn: string | null; financialPeriod: string | null; sourceUrl: string | null };
  lastSignalDate: string;
  latestQuarterPeriod: string | null;
  latestQuarterPubDate: string | null;
  latestFyPeriod: string | null;
  qSalesYoyPct: number | null;
  qPatYoyPct: number | null;
  qTurnaroundFlag: boolean;
  interestCoverage: number | null;
  missingFields: string[];
  failedChecks: string[];
  ruleVersion: string;
}

export interface VlrtSnapshotPayload {
  strategy: 'vlrt';
  ruleVersion: string;
  stage2Variant: string;
  asOfDate: string;
  regime: string;
  rawRegimeLabel: string;
  benchmark: string;
  benchmarkBasis: string;
  universe?: { asOfDate: string; sourceUrl: string; publishedCount: number; matchedNseEquities: number };
  totalEvaluated: number;
  counts: Partial<Record<StrategyStatus, number>>;
  stocks: VlrtStockRow[];
  portfolio?: StrategyPortfolioSummary;
  liveContext?: {
    asOf: string;
    stockCoverage?: {
      asOf: string;
      benchmarkAsOf: string;
      matchedStocks: number;
      latestSessionMatchedStocks: number;
      bestRecentMatchedStocks: number;
    };
    market: {
      state: 'confirmed' | 'pending' | 'opposing';
      trigger: VlrtEvidence | null;
      confirmation: VlrtEvidence | null;
      evidence: VlrtEvidence[];
      missing: string[];
      pending: string | null;
    };
    sectors: Record<string, {
      trigger: VlrtEvidence | null;
      confirmation: VlrtEvidence | null;
      evidence: VlrtEvidence[];
      hasSectorFlow: boolean;
    }>;
  };
  allocation?: {
    regime: string;
    reason: string;
    targetEquityPct: number;
    targetCashPct: number;
    equityTargetsPct: Record<string, number>;
    actualEquityPct: number | null;
    actualCashPct: number | null;
    availableForEntriesInr: number;
    marketRegime: string | null;
    marketAsOfDate: string | null;
    smallcapRotation: {
      asOfDate: string;
      quadrant: string | null;
      previousQuadrant: string | null;
      laggingToImprovingDate: string | null;
    };
    sectorBreadth: { supportiveCount: number; coveredCount: number; minimumCount: number };
  };
  institutionalFlows?: Array<{
    date: string;
    category: string;
    buyValueCr: number;
    sellValueCr: number;
    netValueCr: number;
  }>;
}

export interface ScenarioCase {
  growthPct: number;
  exitMultiple: number;
  priceMultiple4y: number;
  expectedCagrPct: number;
}

export interface Scenarios4y {
  valid: boolean;
  reason?: string;
  multipleMetric?: string;
  currentMultiple?: number;
  own3yMedianMultiple?: number | null;
  industryMedianMultiple?: number | null;
  industryP75Multiple?: number | null;
  bear?: ScenarioCase;
  base?: ScenarioCase;
  bull?: ScenarioCase;
}

export interface BandhanStockRow {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  subIndustry: string;
  sectorType: string;
  marketCapCr: number | null;
  price: number;
  sma200: number | null;
  distSma200Pct: number | null;
  stageLabel: string;
  earlyStage2: boolean;
  preStage2: boolean;
  belowSma200: boolean;
  status: StrategyStatus;
  routes: string[];
  qualityScore: number | null;
  qualityTier: 'L1' | 'L2' | 'L3' | 'Incomplete';
  score: number | null;
  qualityBreakdown: {
    returnsOnCapital: number | null;
    growth: number | null;
    earningsReliability: number | null;
    execution: number | null;
    governance: number | null;
    reviewDate?: string | null;
  };
  scenarios4y: Scenarios4y;
  medTradedValCr: number | null;
  roceLatestPct: number | null;
  roeLatestPct: number | null;
  debtEquity: number | null;
  cfoPat3yRatio: number | null;
  salesCagr3yPct: number | null;
  epsCagr3yPct: number | null;
  turnaroundQueue: boolean;
  specialistQueue: boolean;
  lastSignalDate: string;
  latestQuarterPeriod: string | null;
  latestFyPeriod: string | null;
  missingFields: string[];
  failedChecks: string[];
  ruleVersion: string;
}

export interface BandhanSnapshotPayload {
  strategy: 'bandhan';
  ruleVersion: string;
  stage2Variant: string;
  asOfDate: string;
  regime: string;
  rawRegimeLabel: string;
  totalEvaluated: number;
  counts: Record<Exclude<StrategyStatus, 'AWAITING_VALUATION'>, number>;
  stocks: BandhanStockRow[];
  portfolio?: StrategyPortfolioSummary;
}

export interface StrategyDetailPayload {
  ok: boolean;
  symbol: string;
  vlrt: VlrtStockRow | null;
  bandhan: BandhanStockRow | null;
  fundamentals: Record<string, unknown> | null;
  analystEvidence: {
    executionScore: number | null;
    executionEvidence: string;
    governanceScore: number | null;
    governanceEvidence: string;
    catalystEvidence: string;
    severeGovernanceIssue: boolean;
    reviewDate: string;
  } | null;
  chart: Array<{
    date: string;
    close: number;
    sma50: number | null;
    sma150: number | null;
    sma200: number | null;
  }>;
  decisionHistory: Array<{
    strategy: string;
    signalDate: string;
    status: StrategyStatus;
    score: number | null;
    stageLabel: string;
    regime: string;
    ruleVersion: string;
  }>;
}

export interface ComparisonPayload {
  asOfDate: string;
  regime: string;
  vlrtCounts: VlrtSnapshotPayload['counts'];
  bandhanCounts: BandhanSnapshotPayload['counts'];
  vlrtPortfolio: StrategyPortfolioSummary;
  bandhanPortfolio: StrategyPortfolioSummary;
  overlapCount: number;
  overlap: Array<{
    symbol: string;
    name: string;
    sector: string;
    price: number;
    vlrtStatus: StrategyStatus;
    vlrtScore: number | null;
    vlrtPriority: string;
    bandhanStatus: StrategyStatus;
    bandhanScore: number | null;
    bandhanQualityTier: string;
    bandhanRoutes: string[];
    bothActive: boolean;
  }>;
  backtest?: {
    generatedAt: string;
    window: { start: string; end: string; devEnd: string; evalStart: string };
    strategies: Array<{
      strategy: string;
      slippageBps: number;
      executionBasis: string;
      fullPeriod: Record<string, unknown>;
      devPeriod_2021_2023: Record<string, unknown>;
      evalPeriod_2024_plus: Record<string, unknown>;
      regimePerformance: Record<string, { days: number; annReturnPct: number }>;
    }>;
    benchmarks: Record<string, Record<string, unknown>>;
    unavailableHistoricalInputs: string[];
  };
}
