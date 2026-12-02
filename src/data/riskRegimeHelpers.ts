import type { Quadrant } from '../types/rrg';
import type {
  MarketRiskRegimeLabel,
  RiskRegimeThresholds,
  RiskRegimeTimelineRow,
} from '../types/riskRegime';

const RISK_ON_MAP: Record<Quadrant, number> = {
  Leading: 2,
  Improving: 1,
  Weakening: -1,
  Lagging: -2,
};

const DEFENSIVE_MAP: Record<Quadrant, number> = {
  Leading: -2,
  Improving: -1,
  Weakening: 1,
  Lagging: 2,
};

export function scoreSimulatedBasket(
  quadrant: Quadrant,
  role: 'risk_on_asset' | 'defensive_asset',
): number {
  return role === 'risk_on_asset' ? RISK_ON_MAP[quadrant] : DEFENSIVE_MAP[quadrant];
}

export function classifyScoreWithThresholds(
  totalScore: number,
  thresholds: RiskRegimeThresholds,
): { regime: MarketRiskRegimeLabel; interpretation: string } {
  if (totalScore >= thresholds.riskOnMin) {
    return {
      regime: 'Risk-On',
      interpretation: 'Research mid-caps, small-caps and cyclical sectors',
    };
  }
  if (totalScore >= thresholds.mildRiskOnMin) {
    return {
      regime: 'Mild Risk-On',
      interpretation: 'Focus on quality large-caps and mid-caps',
    };
  }
  if (totalScore >= thresholds.neutralMin) {
    return {
      regime: 'Neutral / Mixed',
      interpretation: 'Focus on selective sector leaders',
    };
  }
  if (totalScore >= thresholds.mildRiskOffMin) {
    return {
      regime: 'Mild Risk-Off',
      interpretation: 'Reduce aggressive equity exposure',
    };
  }
  return {
    regime: 'Risk-Off',
    interpretation: 'Prioritise capital protection, gold and defensive sectors',
  };
}

export function computeSimulatedRegime(
  quads: {
    RISK_APPETITE: Quadrant;
    CYCLICALS: Quadrant;
    DEFENSIVES: Quadrant;
    GOLD_ETF: Quadrant;
  },
  thresholds: RiskRegimeThresholds,
): {
  totalScore: number;
  contributions: Record<'RISK_APPETITE' | 'CYCLICALS' | 'DEFENSIVES' | 'GOLD_ETF', number>;
  regime: MarketRiskRegimeLabel;
  interpretation: string;
  explanation: string;
} {
  const cRa = scoreSimulatedBasket(quads.RISK_APPETITE, 'risk_on_asset');
  const cCyc = scoreSimulatedBasket(quads.CYCLICALS, 'risk_on_asset');
  const cDef = scoreSimulatedBasket(quads.DEFENSIVES, 'defensive_asset');
  const cGld = scoreSimulatedBasket(quads.GOLD_ETF, 'defensive_asset');
  const totalScore = cRa + cCyc + cDef + cGld;
  const { regime, interpretation } = classifyScoreWithThresholds(totalScore, thresholds);
  const sign = totalScore > 0 ? `+${totalScore}` : `${totalScore}`;
  const tail =
    regime === 'Risk-On'
      ? 'Broad relative equity risk appetite dominates vs Nifty 50 TRI.'
      : regime === 'Mild Risk-On'
        ? 'Constructive cyclical/equity appetite, though leadership is narrower than full Risk-On.'
        : regime === 'Neutral / Mixed'
          ? 'Push-pull between growth assets and hedges leaves no clear regime edge.'
          : regime === 'Mild Risk-Off'
            ? 'Defensive assets or Gold are gaining relative traction while cyclical beta cools.'
            : 'Capital preservation dominates across defensives and Gold relative to Nifty 50 TRI.';
  return {
    totalScore,
    contributions: {
      RISK_APPETITE: cRa,
      CYCLICALS: cCyc,
      DEFENSIVES: cDef,
      GOLD_ETF: cGld,
    },
    regime,
    interpretation,
    explanation: `Simulated ${regime} — Score ${sign}/8: Risk Appetite is ${quads.RISK_APPETITE} and Cyclicals are ${quads.CYCLICALS}; Defensives are ${quads.DEFENSIVES} while Gold ETF is ${quads.GOLD_ETF}. ${tail}`,
  };
}

export function applyThresholdsToTimeline(
  timeline: RiskRegimeTimelineRow[],
  thresholds: RiskRegimeThresholds,
): RiskRegimeTimelineRow[] {
  return timeline.map((row) => {
    const { regime, interpretation } = classifyScoreWithThresholds(row.totalScore, thresholds);
    return { ...row, regime, interpretation };
  });
}
