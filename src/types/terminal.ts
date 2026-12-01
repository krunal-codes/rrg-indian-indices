import type { Quadrant, RrgBootstrapPayload } from './rrg';

export type TerminalModule =
  | 'india'
  | 'world'
  | 'multi-asset'
  | 'ratios'
  | 'macro-flows'
  | 'regime-crisis'
  | 'portfolio-ai';

export type MultiAssetMode = 'global' | 'india';

export interface MultiAssetBootstrap {
  global: RrgBootstrapPayload;
  india: RrgBootstrapPayload;
}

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
  group: string;
  freq: string;
  units: string;
  transform: string;
  source: string;
  status: string;
  latestValue: number | null;
  priorValue: number | null;
  delta?: number | null;
  observationDate: string | null;
  series: MacroSeriesPoint[];
}

export interface UnavailableItem {
  name: string;
  group?: string;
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

export interface EtfTurnoverRow {
  symbol: string;
  label: string;
  market: string;
  currency: string;
  avg20dTurnover: number;
  turnoverRatio20v60: number;
  priceReturn20d: number;
  asOfDate: string;
  note: string;
}

export interface RegimeSummary {
  currentRegime: string;
  previousRegime: string;
  asOfDate: string;
  supportingEvidence: string[];
  contradictoryEvidence: string[];
  dataLimitations: string[];
  indiaImplications: string;
}

export interface StressMonitorItem {
  id: string;
  name: string;
  value: number;
  units: string;
  status: 'Normal' | 'Monitor' | 'Elevated Stress' | 'Severe Stress';
  observationDate: string;
  thresholds: string;
  why: string;
  indiaImpact: string;
}

export interface TerminalIntelligencePayload {
  asOfDate: string;
  macro: MacroIndicator[];
  unavailableMacro: UnavailableItem[];
  capitalFlows: {
    indiaFiiDii: IndiaFiiDiiRow[];
    etfTurnover: EtfTurnoverRow[];
    unavailable: UnavailableItem[];
  };
  regime: RegimeSummary;
  stressMonitor: StressMonitorItem[];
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

export type HoldingAssetClass =
  | 'Large Cap Equity'
  | 'Mid Cap Equity'
  | 'Small Cap Equity'
  | 'Gold'
  | 'Silver'
  | 'Debt / Bonds'
  | 'REIT / InvIT'
  | 'Cash / Liquid';

export interface PortfolioHolding {
  id: string;
  instrumentId: string;
  label: string;
  assetClass: HoldingAssetClass;
  sector: string;
  amountInr: number;
  targetPct: number;
}

export interface StressScenarioDef {
  id: string;
  name: string;
  description: string;
  shocks: Record<HoldingAssetClass, number>;
}
