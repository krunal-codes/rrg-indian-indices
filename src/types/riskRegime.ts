import type { Quadrant, RrgPoint, Timeframe } from './rrg';

export type MarketRiskRegimeLabel =
  | 'Risk-On'
  | 'Mild Risk-On'
  | 'Neutral / Mixed'
  | 'Mild Risk-Off'
  | 'Risk-Off';

export interface RiskRegimeThresholds {
  riskOnMin: number;
  mildRiskOnMin: number;
  neutralMin: number;
  mildRiskOffMin: number;
}

export interface RiskRegimeConstituentDef {
  id: string;
  name: string;
  weight: number;
}

export interface RiskRegimeBasketDef {
  id: string;
  name: string;
  shortCode: string;
  color: string;
  role: 'risk_on_asset' | 'defensive_asset';
  purpose: string;
  constituents: RiskRegimeConstituentDef[];
}

export interface RiskRegimePoint extends RrgPoint {
  isoDate: string;
  quadrant: Quadrant;
  prevQuadrant: Quadrant;
  scoreContribution: number;
  ret1pPct: number | null;
  ret3pPct: number | null;
  ret6pPct: number | null;
  ret12pPct: number | null;
  rel1pPct: number | null;
  rel3pPct: number | null;
  rel6pPct: number | null;
  rel12pPct: number | null;
}

export interface RiskRegimeConstituentRow {
  id: string;
  name: string;
  weightPct: number;
  rsRatio: number;
  rsMomentum: number;
  quadrant: Quadrant;
  prevQuadrant: Quadrant;
  ret1pPct: number | null;
  ret3pPct: number | null;
  ret6pPct: number | null;
  ret12pPct: number | null;
  relVsBenchmark3pPct: number | null;
  contributionToComposite1pPct: number | null;
}

export interface RiskRegimeInstrument {
  id: string;
  name: string;
  shortCode: string;
  color: string;
  role: 'risk_on_asset' | 'defensive_asset';
  purpose: string;
  series: RiskRegimePoint[];
  constituents: RiskRegimeConstituentRow[];
}

export interface RiskRegimeTimelineRow {
  date: string;
  isoDate: string;
  isPartial: boolean;
  totalScore: number;
  regime: MarketRiskRegimeLabel;
  interpretation: string;
  explanation: string;
  nifty50TriPrice: number;
  instruments: Record<
    string,
    {
      price: number;
      rsRatio: number;
      rsMomentum: number;
      quadrant: Quadrant;
      prevQuadrant: Quadrant;
      scoreContribution: number;
      ret1pPct: number | null;
      ret3pPct: number | null;
      ret6pPct: number | null;
      ret12pPct: number | null;
      rel1pPct: number | null;
      rel3pPct: number | null;
      rel6pPct: number | null;
      rel12pPct: number | null;
    }
  >;
}

export interface RiskRegimeConfirmations {
  absoluteTrend: {
    benchmark: string;
    close: number;
    sma10M: number | null;
    distancePct: number | null;
    aboveSma10M: boolean;
    smaDirection: string;
    asOfDate: string;
  };
  marketBreadth: {
    universe: string;
    pctAbove200Dma: number | null;
    prior4wPct: number | null;
    delta4wPct: number | null;
    trend: string;
    asOfDate: string;
  };
  marketVolatility: {
    indicator: string;
    latestValue: number | null;
    delta20d: number | null;
    state: string;
    trend: string;
    asOfDate: string;
  };
  divergenceWarning: string | null;
  divergenceReasons: string[];
}

export interface BacktestRegimeRow {
  regime: MarketRiskRegimeLabel;
  months: number;
  sharePct: number;
  spells: number;
  avgDurationMonths: number | null;
  worstIntraSpellDrawdownPct: number | null;
  forwardReturnsPct: Record<
    'nifty50Tri' | 'midcap150Tri' | 'smallcap250Tri' | 'goldBeEs',
    Record<'1m' | '3m' | '6m' | '12m', number | null>
  >;
}

export interface BacktestSpell {
  regime: MarketRiskRegimeLabel;
  startDate: string;
  startIso: string;
  endDate: string;
  endIso: string;
  durationMonths: number;
  startScore: number;
  endScore: number;
  nifty50ReturnPct: number | null;
  goldReturnPct: number | null;
  maxNiftyDrawdownPct: number | null;
}

export interface BacktestWindowSummary {
  monthsAnalyzed: number;
  transitionCount: number;
  avgRegimeDurationMonths: number | null;
  falseRiskOn3mNegativePct: number | null;
  falseRiskOnSampleCount: number;
  falseRiskOff3mAbove3Pct: number | null;
  falseRiskOffSampleCount: number;
  byRegime: BacktestRegimeRow[];
  spells: BacktestSpell[];
}

export interface NamedCycleSummary {
  name: string;
  window: string;
  status: string;
  months?: number;
  entryRegime?: MarketRiskRegimeLabel;
  entryScore?: number;
  exitRegime?: MarketRiskRegimeLabel;
  exitScore?: number;
  dominantRegime?: MarketRiskRegimeLabel;
  nifty50TriReturnPct?: number | null;
  midcap150TriReturnPct?: number | null;
  smallcap250TriReturnPct?: number | null;
  goldReturnPct?: number | null;
  niftyMaxDrawdownPct?: number | null;
  note: string;
}

export interface OverlapSensitivitySummary {
  description: string;
  monthsCompared: number;
  regimeAgreementPct: number | null;
  exactScoreAgreementPct: number | null;
  within1PointPct: number | null;
  meanAbsScoreDiff: number | null;
  latestBaselineRegime: MarketRiskRegimeLabel;
  latestBaselineScore: number;
  latestDedupRegime: MarketRiskRegimeLabel;
  latestDedupScore: number;
}

export interface RiskRegimeTimeframePayload {
  timeframe: Timeframe;
  lookbackLabels: [string, string, string, string];
  benchmark: {
    id: string;
    name: string;
    basis: string;
    series: RrgPoint[];
  };
  latestDailyDataDate: string;
  commonHistoryStart: string;
  confirmedRrgStart: string;
  isShortWindow: boolean;
  coverageNotes: string[];
  summary: {
    confirmedDate: string;
    confirmedIsoDate: string;
    regime: MarketRiskRegimeLabel;
    totalScore: number;
    previousDate: string;
    previousRegime: MarketRiskRegimeLabel;
    previousScore: number;
    scoreDelta: number;
    consecutivePeriods: number;
    lastRegimeChangeDate: string;
    interpretation: string;
    explanation: string;
    provisional: RiskRegimeTimelineRow | null;
  };
  instruments: RiskRegimeInstrument[];
  timeline: RiskRegimeTimelineRow[];
  confirmations: RiskRegimeConfirmations;
  backtest?: {
    fullSample: BacktestWindowSummary;
    inSamplePre2020: BacktestWindowSummary;
    outOfSamplePost2020: BacktestWindowSummary;
    namedCycles: NamedCycleSummary[];
    overlapSensitivity: OverlapSensitivitySummary;
    methodologyNotes: string[];
  };
}

export interface RiskRegimeDatasetPayload {
  moduleName: string;
  benchmark: string;
  silverExcludedNote: string;
  methodology: string;
  asOfDate: string;
  warnings: string[];
  defaultBaskets: RiskRegimeBasketDef[];
  defaultThresholds: RiskRegimeThresholds;
  monthly: RiskRegimeTimeframePayload;
  weekly: RiskRegimeTimeframePayload;
}
