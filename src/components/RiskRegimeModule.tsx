import React, { useMemo, useRef, useState } from 'react';
import { SlidersHorizontal, RotateCcw, ChevronDown, ChevronRight, RefreshCw, AlertTriangle } from 'lucide-react';
import { RrgChart } from './RrgChart';
import { getTerminalIntelligence } from '../data/terminalData';
import riskRegimeRaw from '../data/riskRegimeData.json';
import {
  applyThresholdsToTimeline,
  computeSimulatedRegime,
} from '../data/riskRegimeHelpers';
import type { Quadrant, RrgInstrument, Timeframe } from '../types/rrg';
import type {
  MarketRiskRegimeLabel,
  RiskRegimeDatasetPayload,
  RiskRegimeInstrument,
  RiskRegimePoint,
  RiskRegimeThresholds,
  RiskRegimeTimelineRow,
} from '../types/riskRegime';

type HistoryPeriodKey = 'all' | '10y' | '5y' | 'post2020';

const REGIME_TONE: Record<MarketRiskRegimeLabel, string> = {
  'Risk-On': 'rrg-reg-on',
  'Mild Risk-On': 'rrg-reg-mild-on',
  'Neutral / Mixed': 'rrg-reg-neutral',
  'Mild Risk-Off': 'rrg-reg-mild-off',
  'Risk-Off': 'rrg-reg-off',
};

const QUADRANT_BADGE: Record<Quadrant, string> = {
  Leading: 'badge-leading',
  Improving: 'badge-improving',
  Weakening: 'badge-weakening',
  Lagging: 'badge-lagging',
};

const QUADRANTS: Quadrant[] = ['Leading', 'Improving', 'Weakening', 'Lagging'];
const TRAIL_OPTIONS = [3, 6, 9, 12, 18] as const;

function fmtPct(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return `${v > 0 ? '+' : ''}${v.toFixed(digits)}%`;
}

function fmtSignedInt(v: number): string {
  return v > 0 ? `+${v}` : `${v}`;
}

/** Convert RiskRegimeInstrument list into standard RrgInstrument[] for reusing RrgChart cleanly. */
function toRrgInstruments(
  items: RiskRegimeInstrument[],
  activeTimeframe: Timeframe,
): RrgInstrument[] {
  return items.map((item) => {
    const pts = item.series.map((p) => ({
      date: p.date,
      rsRatio: p.rsRatio,
      rsMomentum: p.rsMomentum,
      price: p.price,
      ...(p.isPartial ? { isPartial: true } : {}),
    }));
    return {
      id: item.id,
      shortCode: item.shortCode,
      name: item.name,
      yfTicker: item.id,
      assetType: item.id === 'GOLD_ETF' ? 'ETF' : 'Index',
      returnBasis: 'TR',
      color: item.color,
      changePct: item.series.at(-1)?.ret1pPct ?? 0,
      series: {
        weekly: activeTimeframe === 'weekly' ? pts : [],
        monthly: activeTimeframe === 'monthly' ? pts : [],
      },
    };
  });
}

function sliceTimelineByPeriod(
  rows: RiskRegimeTimelineRow[],
  period: HistoryPeriodKey,
): RiskRegimeTimelineRow[] {
  if (period === 'all' || rows.length === 0) return rows;
  if (period === 'post2020') return rows.filter((r) => r.isoDate >= '2020-01-01');
  const latestIso = rows[rows.length - 1].isoDate;
  const latestYear = Number(latestIso.slice(0, 4));
  const yearsBack = period === '10y' ? 10 : 5;
  const cutoffIso = `${latestYear - yearsBack}${latestIso.slice(4)}`;
  return rows.filter((r) => r.isoDate >= cutoffIso);
}

/** Section B: Horizontal −8 to +8 Risk Regime Gauge */
const RiskRegimeGauge: React.FC<{
  score: number;
  regime: MarketRiskRegimeLabel;
  thresholds: RiskRegimeThresholds;
}> = ({ score, regime, thresholds }) => {
  // Position on [-8, +8] scale => 0%..100%
  const pct = Math.max(0, Math.min(100, ((score + 8) / 16) * 100));
  const toZonePct = (val: number) => Math.max(0, Math.min(100, ((val + 8) / 16) * 100));

  const zOffEnd = toZonePct(thresholds.mildRiskOffMin - 0.5);
  const zMildOffEnd = toZonePct(thresholds.neutralMin - 0.5);
  const zNeutralEnd = toZonePct(thresholds.mildRiskOnMin - 0.5);
  const zMildOnEnd = toZonePct(thresholds.riskOnMin - 0.5);

  const zones = [
    { label: 'Risk-Off', start: 0, end: zOffEnd, bg: '#991b1b' },
    { label: 'Mild Risk-Off', start: zOffEnd, end: zMildOffEnd, bg: '#ef4444' },
    { label: 'Neutral', start: zMildOffEnd, end: zNeutralEnd, bg: '#d97706' },
    { label: 'Mild Risk-On', start: zNeutralEnd, end: zMildOnEnd, bg: '#22c55e' },
    { label: 'Risk-On', start: zMildOnEnd, end: 100, bg: '#15803d' },
  ];

  const ticks = [-8, -6, -4, -2, 0, 2, 4, 6, 8];

  return (
    <div className="risk-gauge-card">
      <div className="risk-gauge-head">
        <span className="regime-kicker">Risk Score Gauge (−8 to +8)</span>
        <span className={`rrg-regime-pill ${REGIME_TONE[regime]}`}>
          {regime} ({fmtSignedInt(score)} / 8)
        </span>
      </div>

      <div className="risk-gauge-track-wrap">
        <div className="risk-gauge-track" aria-label={`Risk score gauge ${score} of 8`}>
          {zones.map((z) => (
            <div
              key={z.label}
              className="risk-gauge-zone"
              style={{
                left: `${z.start}%`,
                width: `${Math.max(0, z.end - z.start)}%`,
                backgroundColor: z.bg,
              }}
              title={z.label}
            />
          ))}
        </div>
        <div
          className="risk-gauge-marker"
          style={{ left: `${pct}%` }}
          title={`Score ${fmtSignedInt(score)}/8 (${regime})`}
        >
          <div className="risk-gauge-pin">{fmtSignedInt(score)}</div>
          <div className="risk-gauge-needle" />
        </div>
      </div>

      <div className="risk-gauge-ticks">
        {ticks.map((t) => (
          <span key={t} style={{ left: `${toZonePct(t)}%` }}>
            {fmtSignedInt(t)}
          </span>
        ))}
      </div>

      <div className="risk-gauge-legend">
        <span>Risk-Off ({`−8..${thresholds.mildRiskOffMin - 1}`})</span>
        <span>Mild Risk-Off ({`${thresholds.mildRiskOffMin}..${thresholds.neutralMin - 1}`})</span>
        <span>Neutral ({`${thresholds.neutralMin}..${thresholds.mildRiskOnMin - 1}`})</span>
        <span>Mild Risk-On ({`+${thresholds.mildRiskOnMin}..+${thresholds.riskOnMin - 1}`})</span>
        <span>Risk-On ({`+${thresholds.riskOnMin}..+8`})</span>
      </div>
    </div>
  );
};

export const RiskRegimeModule: React.FC<{
  onOpenNifty500Phase?: () => void;
  onOpenStressBreadth?: () => void;
}> = ({ onOpenNifty500Phase, onOpenStressBreadth }) => {
  const defaultDataset = useMemo(
    () => riskRegimeRaw as unknown as RiskRegimeDatasetPayload,
    [],
  );
  const [dataset, setDataset] = useState<RiskRegimeDatasetPayload>(defaultDataset);
  const [timeframe, setTimeframe] = useState<Timeframe>('monthly');
  const [trailLength, setTrailLength] = useState<number>(12);
  const [historyPeriod, setHistoryPeriod] = useState<HistoryPeriodKey>('all');
  const [showConfig, setShowConfig] = useState(false);
  const [thresholds, setThresholds] = useState<RiskRegimeThresholds>(defaultDataset.defaultThresholds);
  const [isCustomWeights, setIsCustomWeights] = useState(false);
  const [draftWeightsPct, setDraftWeightsPct] = useState<Record<string, Record<string, number>>>(() => {
    const init: Record<string, Record<string, number>> = {};
    for (const b of defaultDataset.defaultBaskets) {
      init[b.id] = {};
      for (const c of b.constituents) {
        init[b.id][c.id] = Math.round(c.weight * 100);
      }
    }
    return init;
  });
  const [apiBusy, setApiBusy] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const [expandedBasketIds, setExpandedBasketIds] = useState<Set<string>>(new Set(['CYCLICALS']));
  const [replayIsoDate, setReplayIsoDate] = useState<string | null>(null);
  const [validationTab, setValidationTab] = useState<'full' | 'in' | 'out' | 'cycles'>('full');

  // Section E: Simulation state initialized to current market confirmed quadrants
  const activePayload = timeframe === 'monthly' ? dataset.monthly : dataset.weekly;
  const reEvaluatedTimeline = useMemo(
    () => applyThresholdsToTimeline(activePayload.timeline, thresholds),
    [activePayload.timeline, thresholds],
  );
  const confirmedRows = useMemo(
    () => reEvaluatedTimeline.filter((r) => !r.isPartial),
    [reEvaluatedTimeline],
  );
  const latestConfirmed = confirmedRows[confirmedRows.length - 1];
  const prevConfirmed = confirmedRows[Math.max(0, confirmedRows.length - 2)];
  const provisionalRow = reEvaluatedTimeline.find((r) => r.isPartial) ?? null;

  // Dynamic streak & last change date when user tweaks thresholds
  const regimeSummaryMeta = useMemo(() => {
    if (!latestConfirmed) return { streak: 0, changeDate: '—' };
    let streak = 0;
    for (let i = confirmedRows.length - 1; i >= 0; i--) {
      if (confirmedRows[i].regime === latestConfirmed.regime) streak++;
      else break;
    }
    const startIdx = Math.max(0, confirmedRows.length - streak);
    return {
      streak,
      changeDate: confirmedRows[startIdx]?.date ?? latestConfirmed.date,
    };
  }, [confirmedRows, latestConfirmed]);

  // Replay index into timeline (defaults to latest confirmed bar so chart starts clean without partial distortion, or let user pick any date including provisional)
  const replayIdx = useMemo(() => {
    if (!replayIsoDate) {
      return Math.max(0, reEvaluatedTimeline.findIndex((r) => r.isoDate === latestConfirmed?.isoDate));
    }
    const found = reEvaluatedTimeline.findIndex((r) => r.isoDate === replayIsoDate);
    return found >= 0 ? found : Math.max(0, confirmedRows.length - 1);
  }, [reEvaluatedTimeline, replayIsoDate, latestConfirmed, confirmedRows.length]);

  const activeReplayRow = reEvaluatedTimeline[replayIdx] ?? latestConfirmed;

  const svgRef = useRef<SVGSVGElement | null>(null);
  const rrgInstruments = useMemo(
    () => toRrgInstruments(activePayload.instruments, timeframe),
    [activePayload.instruments, timeframe],
  );
  const allVisibleIds = useMemo(
    () => new Set(activePayload.instruments.map((i) => i.id)),
    [activePayload.instruments],
  );

  // Fast lookup map for rich hover tooltip inside RrgChart
  const pointMetaByInstDate = useMemo(() => {
    const m = new Map<string, RiskRegimePoint>();
    for (const inst of activePayload.instruments) {
      for (const p of inst.series) {
        m.set(`${inst.id}::${p.date}`, p);
      }
    }
    return m;
  }, [activePayload.instruments]);

  // Interactive Simulation Mode state (Section E)
  const actualQuads = useMemo(
    () => ({
      RISK_APPETITE: latestConfirmed?.instruments.RISK_APPETITE?.quadrant ?? 'Leading',
      CYCLICALS: latestConfirmed?.instruments.CYCLICALS?.quadrant ?? 'Leading',
      DEFENSIVES: latestConfirmed?.instruments.DEFENSIVES?.quadrant ?? 'Leading',
      GOLD_ETF: latestConfirmed?.instruments.GOLD_ETF?.quadrant ?? 'Weakening',
    }),
    [latestConfirmed],
  );
  const [simQuads, setSimQuads] = useState(actualQuads);
  const isSimModified =
    simQuads.RISK_APPETITE !== actualQuads.RISK_APPETITE ||
    simQuads.CYCLICALS !== actualQuads.CYCLICALS ||
    simQuads.DEFENSIVES !== actualQuads.DEFENSIVES ||
    simQuads.GOLD_ETF !== actualQuads.GOLD_ETF;

  const simResult = useMemo(
    () => computeSimulatedRegime(simQuads, thresholds),
    [simQuads, thresholds],
  );

  const slicedConfirmedHistory = useMemo(
    () => sliceTimelineByPeriod(confirmedRows, historyPeriod),
    [confirmedRows, historyPeriod],
  );

  const toggleExpandBasket = (bid: string) => {
    setExpandedBasketIds((prev) => {
      const next = new Set(prev);
      if (next.has(bid)) next.delete(bid);
      else next.add(bid);
      return next;
    });
  };

  const handleApplyCustomWeights = async () => {
    setApiError(null);
    const weightPayload: Record<string, Record<string, number>> = {};
    for (const b of dataset.defaultBaskets) {
      const wMap = draftWeightsPct[b.id] || {};
      const sumPct = Object.values(wMap).reduce((acc, v) => acc + Number(v || 0), 0);
      if (Math.abs(sumPct - 100) > 0.1) {
        setApiError(`${b.name} weights sum to ${sumPct.toFixed(1)}% (must equal 100%).`);
        return;
      }
      weightPayload[b.id] = {};
      for (const c of b.constituents) {
        weightPayload[b.id][c.id] = Number(wMap[c.id] || 0) / 100;
      }
    }
    setApiBusy(true);
    try {
      const res = await fetch('/api/risk-regime/recalculate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ weights: weightPayload, thresholds }),
      });
      const json = await res.json();
      if (!res.ok || !json.ok) throw new Error(json.error || `HTTP ${res.status}`);
      setDataset(json.payload);
      setIsCustomWeights(true);
    } catch (e) {
      setApiError(e instanceof Error ? e.message : 'Failed to recalculate weights');
    } finally {
      setApiBusy(false);
    }
  };

  const handleRefreshLiveData = async () => {
    setApiBusy(true);
    setApiError(null);
    try {
      const res = await fetch('/api/risk-regime/refresh', { method: 'POST' });
      const json = await res.json();
      if (!res.ok || !json.ok) throw new Error(json.error || `HTTP ${res.status}`);
      setDataset(json.payload);
      setIsCustomWeights(false);
    } catch (e) {
      setApiError(e instanceof Error ? e.message : 'Failed to refresh TRI data');
    } finally {
      setApiBusy(false);
    }
  };

  const handleResetConfig = () => {
    setDataset(defaultDataset);
    setThresholds(defaultDataset.defaultThresholds);
    setIsCustomWeights(false);
    setApiError(null);
    const resetW: Record<string, Record<string, number>> = {};
    for (const b of defaultDataset.defaultBaskets) {
      resetW[b.id] = {};
      for (const c of b.constituents) {
        resetW[b.id][c.id] = Math.round(c.weight * 100);
      }
    }
    setDraftWeightsPct(resetW);
  };

  const backtest = dataset.monthly.backtest;
  const activeBtWindow =
    validationTab === 'full'
      ? backtest?.fullSample
      : validationTab === 'in'
        ? backtest?.inSamplePre2020
        : backtest?.outOfSamplePost2020;

  const scoreDelta = latestConfirmed && prevConfirmed ? latestConfirmed.totalScore - prevConfirmed.totalScore : 0;
  const conf = activePayload.confirmations;
  const divergence =
    (latestConfirmed?.regime === 'Risk-On' || latestConfirmed?.regime === 'Mild Risk-On') &&
    conf.divergenceReasons.length > 0;

  return (
    <div className="risk-regime-shell">
      {/* Module Header + Controls */}
      <div className="terminal-card" style={{ padding: '16px 20px' }}>
        <div className="risk-regime-topbar">
          <div>
            <div className="rot-title-row">
              <h2 className="rrg-title" style={{ fontSize: 20 }}>
                Indian Market Risk Regime
              </h2>
              <span className="basis-pill">Benchmark: Nifty 50 TRI</span>
              <span className="basis-pill">4 Instruments · Silver Excluded</span>
              {isCustomWeights && <span className="basis-pill warn">Custom Weights Active</span>}
            </div>
            <p className="terminal-subtitle" style={{ marginTop: 4 }}>
              Independent RRG-style regime tracker (10/30 SMA RS-Ratio, 9 SMA RS-Momentum vs Nifty 50 TRI).{' '}
              Confirmed {activePayload.summary.confirmedDate} · Latest market tick {dataset.asOfDate}.
            </p>
          </div>

          <div className="risk-regime-controls">
            <div className="currency-toggle" role="group" aria-label="Timeframe view">
              <button
                type="button"
                className={`currency-btn ${timeframe === 'monthly' ? 'active' : ''}`}
                onClick={() => {
                  setTimeframe('monthly');
                  setReplayIsoDate(null);
                }}
              >
                Monthly (Strategic)
              </button>
              <button
                type="button"
                className={`currency-btn ${timeframe === 'weekly' ? 'active' : ''}`}
                onClick={() => {
                  setTimeframe('weekly');
                  setReplayIsoDate(null);
                }}
              >
                Weekly (Tactical)
              </button>
            </div>

            <div className="currency-toggle" role="group" aria-label="Trail length">
              {TRAIL_OPTIONS.map((t) => (
                <button
                  key={t}
                  type="button"
                  className={`currency-btn ${trailLength === t ? 'active' : ''}`}
                  onClick={() => setTrailLength(t)}
                  title={`${t} ${timeframe === 'monthly' ? 'months' : 'weeks'} trail`}
                >
                  {t}{timeframe === 'monthly' ? 'm' : 'w'}
                </button>
              ))}
            </div>

            <button
              type="button"
              className={`watchlist-chip ${showConfig ? 'active' : ''}`}
              onClick={() => setShowConfig((v) => !v)}
            >
              <SlidersHorizontal size={13} />
              <span>Configure</span>
            </button>

            <button
              type="button"
              className="watchlist-chip"
              onClick={handleRefreshLiveData}
              disabled={apiBusy}
              title="Fetch latest NSE TRI & AMFI/Yahoo Gold updates"
            >
              <RefreshCw size={13} className={apiBusy ? 'spin-icon' : ''} />
              <span>{apiBusy ? 'Updating…' : 'Refresh TRI'}</span>
            </button>
          </div>
        </div>

        {/* Section 10: Configuration Drawer (Thresholds + Custom Weights without overwriting defaults) */}
        {showConfig && (
          <div className="risk-config-drawer">
            <div className="risk-config-col">
              <div className="regime-kicker">Scoring Thresholds (Min Score for Regime)</div>
              <div className="risk-thresh-grid">
                <label>
                  <span>Risk-On (≥)</span>
                  <input
                    type="number"
                    min={-8}
                    max={8}
                    value={thresholds.riskOnMin}
                    onChange={(e) => setThresholds((p) => ({ ...p, riskOnMin: Number(e.target.value) }))}
                  />
                </label>
                <label>
                  <span>Mild Risk-On (≥)</span>
                  <input
                    type="number"
                    min={-8}
                    max={8}
                    value={thresholds.mildRiskOnMin}
                    onChange={(e) => setThresholds((p) => ({ ...p, mildRiskOnMin: Number(e.target.value) }))}
                  />
                </label>
                <label>
                  <span>Neutral / Mixed (≥)</span>
                  <input
                    type="number"
                    min={-8}
                    max={8}
                    value={thresholds.neutralMin}
                    onChange={(e) => setThresholds((p) => ({ ...p, neutralMin: Number(e.target.value) }))}
                  />
                </label>
                <label>
                  <span>Mild Risk-Off (≥)</span>
                  <input
                    type="number"
                    min={-8}
                    max={8}
                    value={thresholds.mildRiskOffMin}
                    onChange={(e) => setThresholds((p) => ({ ...p, mildRiskOffMin: Number(e.target.value) }))}
                  />
                </label>
              </div>
            </div>

            <div className="risk-config-col" style={{ flex: 2 }}>
              <div className="regime-kicker">Basket Constituent Weights (% · Each Basket Must Sum to 100%)</div>
              <div className="risk-weights-grid">
                {dataset.defaultBaskets
                  .filter((b) => b.constituents.length > 1)
                  .map((b) => {
                    const sum = Object.values(draftWeightsPct[b.id] || {}).reduce((acc, x) => acc + Number(x || 0), 0);
                    return (
                      <div key={b.id} className="risk-weight-box">
                        <div className="risk-weight-box-head">
                          <strong>{b.name}</strong>
                          <span className={Math.abs(sum - 100) <= 0.1 ? 'pos-text' : 'neg-text'}>
                            {sum.toFixed(0)}%
                          </span>
                        </div>
                        {b.constituents.map((c) => (
                          <label key={c.id} className="risk-weight-row">
                            <span>{c.name.replace(' TRI', '')}</span>
                            <input
                              type="number"
                              min={0}
                              max={100}
                              value={draftWeightsPct[b.id]?.[c.id] ?? Math.round(c.weight * 100)}
                              onChange={(e) =>
                                setDraftWeightsPct((prev) => ({
                                  ...prev,
                                  [b.id]: { ...prev[b.id], [c.id]: Number(e.target.value) },
                                }))
                              }
                            />
                          </label>
                        ))}
                      </div>
                    );
                  })}
              </div>
              <div className="risk-config-actions">
                {apiError && <span className="neg-text" style={{ fontSize: 12 }}>{apiError}</span>}
                <button type="button" className="watchlist-chip" onClick={handleResetConfig}>
                  <RotateCcw size={12} />
                  <span>Reset All Defaults</span>
                </button>
                <button
                  type="button"
                  className="btn-primary-sm"
                  onClick={handleApplyCustomWeights}
                  disabled={apiBusy}
                >
                  Apply Custom Weights
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Section A + Section B + Section 8 Confirmations */}
      <div className="risk-top-summary-grid">
        {/* Section A: Current Market Regime */}
        <section className="terminal-card" style={{ padding: '16px 20px' }}>
          <div className="rot-verdict-top">
            <span className="regime-kicker">
              Confirmed {timeframe === 'monthly' ? 'Monthly' : 'Weekly'} Regime ({latestConfirmed?.date})
            </span>
            <span className={`rrg-regime-pill ${REGIME_TONE[latestConfirmed.regime]}`}>
              {latestConfirmed.regime} · Score {fmtSignedInt(latestConfirmed.totalScore)}/8
            </span>
          </div>

          <p className="risk-explanation-text">{latestConfirmed.explanation}</p>
          <div className="risk-interpretation-bar">
            <strong>Action Lens:</strong> {latestConfirmed.interpretation}
          </div>

          <div className="risk-kpi-grid">
            <div className="rot-macro-cell">
              <span>Previous ({prevConfirmed.date})</span>
              <strong>
                {prevConfirmed.regime} ({fmtSignedInt(prevConfirmed.totalScore)})
              </strong>
            </div>
            <div className="rot-macro-cell">
              <span>Score Change</span>
              <strong className={scoreDelta > 0 ? 'pos-text' : scoreDelta < 0 ? 'neg-text' : ''}>
                {fmtSignedInt(scoreDelta)} pts
              </strong>
            </div>
            <div className="rot-macro-cell">
              <span>Consecutive Streak</span>
              <strong>
                {regimeSummaryMeta.streak} {timeframe === 'monthly' ? 'month' : 'week'}
                {regimeSummaryMeta.streak === 1 ? '' : 's'}
              </strong>
            </div>
            <div className="rot-macro-cell">
              <span>Last Regime Shift</span>
              <strong>{regimeSummaryMeta.changeDate}</strong>
            </div>
          </div>

          {provisionalRow && (
            <div className="risk-provisional-note">
              <strong>Provisional Current {timeframe === 'monthly' ? 'Month' : 'Week'} (Partial as of {dataset.asOfDate}):</strong>{' '}
              {provisionalRow.regime} ({fmtSignedInt(provisionalRow.totalScore)}/8) — does not replace confirmed {latestConfirmed.date}.
            </div>
          )}
        </section>

        {/* Right Stack: Section B Gauge + Section 8 Supplementary Confirmation */}
        <div className="risk-right-stack">
          <div className="terminal-card" style={{ padding: '16px 20px' }}>
            <RiskRegimeGauge
              score={latestConfirmed.totalScore}
              regime={latestConfirmed.regime}
              thresholds={thresholds}
            />
          </div>

          <div className="terminal-card" style={{ padding: '16px 20px' }}>
            <div className="rot-verdict-top" style={{ marginBottom: 10 }}>
              <span className="regime-kicker">Market Risk Confirmation (Separate from −8..+8 Score)</span>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {onOpenNifty500Phase && (
                  <button type="button" className="watchlist-chip" style={{ fontSize: 11, padding: '2px 8px' }} onClick={onOpenNifty500Phase}>
                    Nifty 500 Phase →
                  </button>
                )}
                {onOpenStressBreadth && (
                  <button type="button" className="watchlist-chip" style={{ fontSize: 11, padding: '2px 8px' }} onClick={onOpenStressBreadth}>
                    Stress &amp; Breadth →
                  </button>
                )}
              </div>
            </div>

            {divergence && (
              <div className="risk-divergence-alert" role="alert">
                <AlertTriangle size={16} />
                <div>
                  <strong>{conf.divergenceWarning}</strong>
                  <div className="rot-submeta" style={{ color: '#991b1b' }}>
                    Triggers: {conf.divergenceReasons.join(' · ')}
                  </div>
                </div>
              </div>
            )}

            <div className="risk-conf-grid">
              <div
                className={`rot-macro-cell ${onOpenNifty500Phase ? 'risk-link-cell' : ''}`}
                onClick={onOpenNifty500Phase}
                title={onOpenNifty500Phase ? 'Open Nifty 500 Phase & 200-DMA chart' : undefined}
              >
                <span>Nifty 50 TRI vs 10M SMA</span>
                <strong>
                  <span className={conf.absoluteTrend.aboveSma10M ? 'pos-text' : 'neg-text'}>
                    {conf.absoluteTrend.aboveSma10M ? 'Above' : 'Below'} ({fmtPct(conf.absoluteTrend.distancePct, 1)})
                  </span>
                  {' · '}
                  {conf.absoluteTrend.smaDirection}
                </strong>
                <div className="rot-submeta">
                  {conf.absoluteTrend.close.toLocaleString('en-IN')} vs {conf.absoluteTrend.sma10M?.toLocaleString('en-IN') ?? '—'}
                </div>
              </div>

              <div
                className={`rot-macro-cell ${onOpenStressBreadth ? 'risk-link-cell' : ''}`}
                onClick={onOpenStressBreadth}
                title={onOpenStressBreadth ? 'Open 10Y 200-DMA Breadth History' : undefined}
              >
                <span>Nifty 500 Breadth (&gt;200D)</span>
                <strong>
                  {conf.marketBreadth.pctAbove200Dma !== null ? `${conf.marketBreadth.pctAbove200Dma}%` : '—'}
                  {' · '}
                  <span className={conf.marketBreadth.trend === 'Improving' ? 'pos-text' : conf.marketBreadth.trend === 'Deteriorating' ? 'neg-text' : ''}>
                    {conf.marketBreadth.trend}
                  </span>
                </strong>
                <div className="rot-submeta">
                  4W Δ: {fmtPct(conf.marketBreadth.delta4wPct, 1)} ({conf.marketBreadth.asOfDate})
                </div>
              </div>

              <div
                className={`rot-macro-cell ${onOpenStressBreadth ? 'risk-link-cell' : ''}`}
                onClick={onOpenStressBreadth}
                title={onOpenStressBreadth ? 'Open Stress Gatekeeper & VIX Details' : undefined}
              >
                <span>India VIX</span>
                <strong>
                  {conf.marketVolatility.latestValue ?? '—'} · {conf.marketVolatility.state}
                </strong>
                <div className="rot-submeta">
                  Trend: {conf.marketVolatility.trend} (20d Δ: {conf.marketVolatility.delta20d ?? '—'})
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Section C + Section D: Composite RRG Chart (Left) & Basket Breakdown + Constituent Drilldown (Right) */}
      <div className="risk-chart-breakdown-grid">
        <section className="terminal-card" style={{ padding: '16px 20px' }}>
          <div className="rot-verdict-top" style={{ marginBottom: 8 }}>
            <div>
              <h3 className="rrg-title" style={{ fontSize: 17 }}>
                4-Instrument Risk Regime RRG
              </h3>
              <p className="terminal-subtitle" style={{ marginTop: 2, display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <span>
                  Replay Date: <strong>{activeReplayRow.date}</strong>{activeReplayRow.isPartial ? ' (Provisional)' : ''} ·{' '}
                  Regime: <strong>{activeReplayRow.regime} ({fmtSignedInt(activeReplayRow.totalScore)}/8)</strong> · Click any point to inspect constituents
                </span>
                {(() => {
                  const ra = activeReplayRow.instruments.RISK_APPETITE;
                  const cyc = activeReplayRow.instruments.CYCLICALS;
                  const raImp = ra?.quadrant === 'Improving';
                  const cycImp = cyc?.quadrant === 'Improving';
                  const isCurl =
                    (raImp && ra?.prevQuadrant === 'Lagging') ||
                    (cycImp && cyc?.prevQuadrant === 'Lagging');
                  if (raImp && cycImp) {
                    return (
                      <span className="quadrant-badge badge-improving" title="Both Risk Appetite & Cyclicals are in Improving (early-stage inflection zone)">
                        {isCurl ? 'Curl-Up: Both Pro-Risk Improving' : 'Inflection: Both Pro-Risk Improving'}
                      </span>
                    );
                  }
                  if (raImp || cycImp) {
                    const who = raImp ? 'Risk Appetite' : 'Cyclicals';
                    return (
                      <span className="quadrant-badge badge-improving" title={`${who} is in Improving`}>
                        {isCurl ? `Curl-Up: ${who} Improving` : `Early Watch: ${who} Improving`}
                      </span>
                    );
                  }
                  return null;
                })()}
              </p>
            </div>
            <div className="risk-basket-legend">
              {activePayload.instruments.map((inst) => (
                <button
                  key={inst.id}
                  type="button"
                  className={`watchlist-chip ${expandedBasketIds.has(inst.id) ? 'active' : ''}`}
                  onClick={() => toggleExpandBasket(inst.id)}
                  style={{ borderColor: inst.color }}
                >
                  <span className="legend-dot" style={{ backgroundColor: inst.color }} />
                  <span>{inst.shortCode}</span>
                </button>
              ))}
            </div>
          </div>

          <RrgChart
            instruments={rrgInstruments}
            visibleIds={allVisibleIds}
            timeframe={timeframe}
            windowEndIndex={replayIdx}
            tailLength={trailLength}
            svgRef={svgRef}
            onSelectInstrument={toggleExpandBasket}
            symmetricBounds
            convictionRings={[2, 5, 8]}
            renderTooltipExtra={(inst, pt) => {
              const meta = pointMetaByInstDate.get(`${inst.id}::${pt.date}`);
              if (!meta) return null;
              return (
                <div className="risk-tooltip-extra">
                  <div className="rrg-tooltip-row">
                    <span>Quadrant:</span>
                    <strong>{meta.prevQuadrant} → {meta.quadrant}</strong>
                  </div>
                  <div className="rrg-tooltip-row">
                    <span>Score Contrib:</span>
                    <strong>{fmtSignedInt(meta.scoreContribution)}</strong>
                  </div>
                  <div className="rrg-tooltip-row">
                    <span>Returns (1/3/6/12):</span>
                    <strong>
                      {fmtPct(meta.ret1pPct, 1)} / {fmtPct(meta.ret3pPct, 1)} / {fmtPct(meta.ret6pPct, 1)} / {fmtPct(meta.ret12pPct, 1)}
                    </strong>
                  </div>
                  <div className="rrg-tooltip-row">
                    <span>Rel vs Nifty 50 TRI (3/6):</span>
                    <strong>{fmtPct(meta.rel3pPct, 1)} / {fmtPct(meta.rel6pPct, 1)}</strong>
                  </div>
                </div>
              );
            }}
          />

          {/* Historical Replay Scrubber */}
          <div className="risk-replay-bar">
            <label htmlFor="risk-replay-slider">
              <strong>Replay History:</strong> {reEvaluatedTimeline[0]?.date} → {reEvaluatedTimeline.at(-1)?.date}
            </label>
            <input
              id="risk-replay-slider"
              type="range"
              min={0}
              max={Math.max(0, reEvaluatedTimeline.length - 1)}
              value={replayIdx}
              onChange={(e) => setReplayIsoDate(reEvaluatedTimeline[Number(e.target.value)]?.isoDate ?? null)}
            />
            <button
              type="button"
              className="watchlist-chip"
              style={{ fontSize: 11 }}
              onClick={() => setReplayIsoDate(latestConfirmed.isoDate)}
            >
              Latest Confirmed
            </button>
          </div>

          {/* Synchronized Nifty 500 >200-DMA Breadth Strip */}
          {(() => {
            const rawSeries = getTerminalIntelligence().marketRisk.breadth.byIndex?.NIFTY_500?.series ?? [];
            if (rawSeries.length === 0 || reEvaluatedTimeline.length === 0) return null;
            const firstBreadthDate = rawSeries[0].date;
            let bPtr = 0;
            const aligned = reEvaluatedTimeline.map((row) => {
              if (row.isoDate < firstBreadthDate) return null;
              while (bPtr + 1 < rawSeries.length && rawSeries[bPtr + 1].date <= row.isoDate) {
                bPtr++;
              }
              const pt = rawSeries[bPtr];
              if (!pt || pt.evaluatedCount <= 0) return null;
              return {
                isoDate: row.isoDate,
                date: row.date,
                pct: (pt.aboveCount / pt.evaluatedCount) * 100,
                aboveCount: pt.aboveCount,
                evaluatedCount: pt.evaluatedCount,
              };
            });
            const activeB = aligned[replayIdx] ?? null;
            const zoneText = activeB
              ? activeB.pct < 20
                ? 'Deep Oversold'
                : activeB.pct < 40
                  ? 'Weak'
                  : activeB.pct < 60
                    ? 'Neutral'
                    : activeB.pct < 80
                      ? 'Healthy'
                      : 'Extended'
              : 'Unavailable';
            const zoneCls = activeB
              ? activeB.pct < 20
                ? 'badge-leading'
                : activeB.pct < 40
                  ? 'badge-lagging'
                  : activeB.pct < 60
                    ? 'badge-weakening'
                    : 'badge-leading'
              : '';

            const W = 960;
            const H = 168;
            const PAD = { l: 42, r: 18, t: 14, b: 22 };
            const PW = W - PAD.l - PAD.r;
            const PH = H - PAD.t - PAD.b;
            const n = reEvaluatedTimeline.length;
            const toX = (i: number) => PAD.l + (n > 1 ? (i / (n - 1)) * PW : PW / 2);
            const toY = (pct: number) => PAD.t + ((100 - Math.max(0, Math.min(100, pct))) / 100) * PH;
            const validEntries = aligned
              .map((b, idx) => (b ? { idx, x: toX(idx), y: toY(b.pct), b } : null))
              .filter((x): x is { idx: number; x: number; y: number; b: NonNullable<typeof aligned[number]> } => x !== null);
            const linePath = validEntries
              .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`)
              .join(' ');
            const areaPath =
              validEntries.length >= 2
                ? `${linePath} L ${validEntries[validEntries.length - 1].x.toFixed(1)} ${toY(0).toFixed(1)} L ${validEntries[0].x.toFixed(1)} ${toY(0).toFixed(1)} Z`
                : '';
            const cursorX = toX(replayIdx);
            const firstValidIdx = aligned.findIndex((b) => b !== null);
            const y20 = toY(20);
            const y50 = toY(50);
            const y80 = toY(80);
            const yearTicks: Array<{ idx: number; year: string }> = [];
            let lastYr = '';
            reEvaluatedTimeline.forEach((row, idx) => {
              const yr = row.isoDate.slice(0, 4);
              if (yr !== lastYr && Number(yr) % 2 === 0 && row.isoDate.slice(5, 7) === '01') {
                yearTicks.push({ idx, year: yr });
                lastYr = yr;
              }
            });

            return (
              <div className="risk-breadth-strip" aria-label="Synchronized Nifty 500 200-DMA breadth">
                <div className="risk-breadth-head">
                  <div>
                    <strong>Nifty 500 &gt;200-DMA Breadth</strong>
                    <span className="terminal-subtitle" style={{ marginLeft: 8 }}>
                      Synced to {activeReplayRow.date}
                    </span>
                  </div>
                  <div className="risk-breadth-readout">
                    {activeB ? (
                      <>
                        <strong style={{ fontSize: 13.5 }}>{activeB.pct.toFixed(1)}%</strong>
                        <span className="terminal-subtitle">
                          ({activeB.aboveCount} / {activeB.evaluatedCount} stocks &gt;200D)
                        </span>
                        <span className={`quadrant-badge ${zoneCls}`}>{zoneText}</span>
                      </>
                    ) : (
                      <span className="terminal-subtitle">Unavailable pre-Sep 2016</span>
                    )}
                  </div>
                </div>
                <svg viewBox={`0 0 ${W} ${H}`} className="risk-breadth-svg" role="img" aria-label="Nifty 500 percent above 200-DMA aligned to replay timeline">
                  <defs>
                    <linearGradient id="risk-breadth-area-grad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#0d6efd" stopOpacity="0.22" />
                      <stop offset="100%" stopColor="#0d6efd" stopOpacity="0.02" />
                    </linearGradient>
                  </defs>

                  {/* >80% Extended Zone Shading */}
                  <rect x={PAD.l} y={PAD.t} width={PW} height={Math.max(0, y80 - PAD.t)} fill="rgba(245, 158, 11, 0.10)" />
                  <line x1={PAD.l} x2={W - PAD.r} y1={y80} y2={y80} stroke="#d97706" strokeDasharray="4 4" strokeWidth={1.1} />
                  <text x={W - PAD.r - 6} y={y80 - 4} textAnchor="end" fontSize="10" fontWeight="700" fill="#d97706">
                    &gt;80% Extended
                  </text>

                  {/* <20% Deep Oversold Accumulation Zone Shading */}
                  <rect x={PAD.l} y={y20} width={PW} height={Math.max(0, toY(0) - y20)} fill="rgba(16, 185, 129, 0.13)" />
                  <line x1={PAD.l} x2={W - PAD.r} y1={y20} y2={y20} stroke="#059669" strokeDasharray="5 3" strokeWidth={1.2} />
                  <text x={W - PAD.r - 6} y={y20 + 13} textAnchor="end" fontSize="10" fontWeight="700" fill="#059669">
                    &lt;20% Deep Oversold
                  </text>

                  {/* 50% Midline & Baseline */}
                  <line x1={PAD.l} x2={W - PAD.r} y1={y50} y2={y50} stroke="var(--chart-axis)" strokeDasharray="3 4" strokeWidth={0.9} opacity={0.65} />
                  <line x1={PAD.l} x2={W - PAD.r} y1={toY(0)} y2={toY(0)} stroke="var(--border-subtle)" strokeWidth={1} />

                  {/* Y-axis Labels */}
                  <text x={PAD.l - 7} y={toY(100) + 4} textAnchor="end" fontSize="9.5" fill="var(--text-muted)">100%</text>
                  <text x={PAD.l - 7} y={y80 + 3.5} textAnchor="end" fontSize="10" fontWeight="600" fill="#d97706">80%</text>
                  <text x={PAD.l - 7} y={y50 + 3.5} textAnchor="end" fontSize="9.5" fill="var(--text-muted)">50%</text>
                  <text x={PAD.l - 7} y={y20 + 3.5} textAnchor="end" fontSize="10" fontWeight="600" fill="#059669">20%</text>
                  <text x={PAD.l - 7} y={toY(0) + 3} textAnchor="end" fontSize="9.5" fill="var(--text-muted)">0%</text>

                  {/* X-axis Year Ticks */}
                  {yearTicks.map((t) => (
                    <g key={t.year}>
                      <line x1={toX(t.idx)} x2={toX(t.idx)} y1={toY(0)} y2={toY(0) + 4} stroke="var(--chart-axis)" opacity={0.6} />
                      <text x={toX(t.idx)} y={H - 5} textAnchor="middle" fontSize="9.5" fill="var(--text-muted)">
                        {t.year}
                      </text>
                    </g>
                  ))}

                  {firstValidIdx > 0 && (
                    <text x={PAD.l + 10} y={y50 - 6} fontSize="10.5" fill="var(--text-muted)">
                      Breadth history starts Sep 2016
                    </text>
                  )}

                  {/* Area + Line */}
                  {areaPath && <path d={areaPath} fill="url(#risk-breadth-area-grad)" />}
                  {linePath && (
                    <path
                      d={linePath}
                      fill="none"
                      stroke="#0d6efd"
                      strokeWidth="2"
                      strokeLinejoin="round"
                      strokeLinecap="round"
                    />
                  )}

                  {/* Synced Replay Cursor */}
                  <line x1={cursorX} x2={cursorX} y1={PAD.t} y2={toY(0)} stroke="var(--text-primary)" strokeWidth={1.3} strokeDasharray="3 2" opacity={0.85} />
                  {activeB && (
                    <>
                      <circle cx={cursorX} cy={toY(activeB.pct)} r={7.5} fill="#0d6efd" fillOpacity={0.2} />
                      <circle
                        cx={cursorX}
                        cy={toY(activeB.pct)}
                        r={4.2}
                        fill="#0d6efd"
                        stroke="var(--bg-card)"
                        strokeWidth={1.6}
                      />
                    </>
                  )}
                </svg>
              </div>
            );
          })()}
        </section>

        {/* Section D: Basket Breakdown & Expandable Constituent Drilldown */}
        <section className="terminal-card" style={{ padding: '16px 20px' }}>
          <div className="rot-verdict-top" style={{ marginBottom: 10 }}>
            <div>
              <h3 className="rrg-title" style={{ fontSize: 17 }}>
                Basket Breakdown &amp; Constituents ({activeReplayRow.date})
              </h3>
              <p className="terminal-subtitle" style={{ marginTop: 2 }}>
                Click any basket row to expand constituents, weights, and return attribution.
              </p>
            </div>
          </div>

          <div className="table-scroll">
            <table className="rrg-table rotation-table">
              <thead>
                <tr>
                  <th style={{ textAlign: 'left' }}>Basket</th>
                  <th style={{ textAlign: 'left' }}>Quadrant (Prev → Now)</th>
                  <th>RS-Ratio</th>
                  <th>RS-Mom</th>
                  <th>{activePayload.lookbackLabels[1]} Rel</th>
                  <th>{activePayload.lookbackLabels[2]} Rel</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody>
                {activePayload.instruments.map((inst) => {
                  const snap = activeReplayRow.instruments[inst.id];
                  const isOpen = expandedBasketIds.has(inst.id);
                  if (!snap) return null;
                  return (
                    <React.Fragment key={inst.id}>
                      <tr
                        onClick={() => toggleExpandBasket(inst.id)}
                        className={isOpen ? 'risk-row-expanded' : ''}
                      >
                        <td style={{ textAlign: 'left' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                            <span className="legend-dot" style={{ backgroundColor: inst.color }} />
                            <div>
                              <div className="rot-sector-name">{inst.name}</div>
                              <div className="rot-submeta">{inst.constituents.length} constituent{inst.constituents.length > 1 ? 's' : ''}</div>
                            </div>
                          </div>
                        </td>
                        <td style={{ textAlign: 'left' }}>
                          <span className={`quadrant-badge ${QUADRANT_BADGE[snap.quadrant]}`}>
                            {snap.quadrant}
                          </span>
                          <div className="rot-submeta">was {snap.prevQuadrant}</div>
                        </td>
                        <td className="rot-num-cell">{snap.rsRatio.toFixed(2)}</td>
                        <td className="rot-num-cell">{snap.rsMomentum.toFixed(2)}</td>
                        <td className={`rot-num-cell ${snap.rel3pPct !== null && snap.rel3pPct >= 0 ? 'pos-text' : 'neg-text'}`}>
                          {fmtPct(snap.rel3pPct, 1)}
                        </td>
                        <td className={`rot-num-cell ${snap.rel6pPct !== null && snap.rel6pPct >= 0 ? 'pos-text' : 'neg-text'}`}>
                          {fmtPct(snap.rel6pPct, 1)}
                        </td>
                        <td className={`rot-num-cell ${snap.scoreContribution >= 0 ? 'pos-text' : 'neg-text'}`} style={{ fontWeight: 700 }}>
                          {fmtSignedInt(snap.scoreContribution)}
                        </td>
                      </tr>

                      {isOpen && (
                        <tr className="risk-constituents-drawer-row">
                          <td colSpan={7} style={{ padding: '8px 12px 12px', background: 'var(--bg-subtle)', textAlign: 'left' }}>
                            <div className="risk-constituents-header">
                              <strong>Constituent Attribution ({activePayload.summary.confirmedDate} confirmed):</strong> {inst.purpose}
                            </div>
                            <table className="risk-constituents-subtable">
                              <thead>
                                <tr>
                                  <th style={{ textAlign: 'left' }}>Constituent</th>
                                  <th>Wt</th>
                                  <th style={{ textAlign: 'left' }}>Quadrant</th>
                                  <th>RS-Ratio</th>
                                  <th>RS-Mom</th>
                                  <th>{activePayload.lookbackLabels[0]} Ret</th>
                                  <th>{activePayload.lookbackLabels[1]} Ret</th>
                                  <th>{activePayload.lookbackLabels[3]} Ret</th>
                                  <th>Contrib ({activePayload.lookbackLabels[0]})</th>
                                </tr>
                              </thead>
                              <tbody>
                                {inst.constituents.map((c) => (
                                  <tr key={c.id}>
                                    <td style={{ textAlign: 'left', fontWeight: 600 }}>{c.name.replace(' TRI', '')}</td>
                                    <td>{c.weightPct.toFixed(0)}%</td>
                                    <td style={{ textAlign: 'left' }}>
                                      <span className={`quadrant-badge ${QUADRANT_BADGE[c.quadrant]}`} style={{ fontSize: 10 }}>
                                        {c.quadrant}
                                      </span>
                                    </td>
                                    <td>{c.rsRatio.toFixed(1)}</td>
                                    <td>{c.rsMomentum.toFixed(1)}</td>
                                    <td className={c.ret1pPct !== null && c.ret1pPct >= 0 ? 'pos-text' : 'neg-text'}>
                                      {fmtPct(c.ret1pPct, 1)}
                                    </td>
                                    <td className={c.ret3pPct !== null && c.ret3pPct >= 0 ? 'pos-text' : 'neg-text'}>
                                      {fmtPct(c.ret3pPct, 1)}
                                    </td>
                                    <td className={c.ret12pPct !== null && c.ret12pPct >= 0 ? 'pos-text' : 'neg-text'}>
                                      {fmtPct(c.ret12pPct, 1)}
                                    </td>
                                    <td className={c.contributionToComposite1pPct !== null && c.contributionToComposite1pPct >= 0 ? 'pos-text' : 'neg-text'} style={{ fontWeight: 700 }}>
                                      {fmtPct(c.contributionToComposite1pPct, 2)}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      {/* Section E: Interactive Risk Regime Calculator (Simulation Mode) */}
      <section className="terminal-card risk-sim-card" style={{ padding: '16px 20px' }}>
        <div className="rot-verdict-top">
          <div>
            <div className="rot-title-row">
              <h3 className="rrg-title" style={{ fontSize: 17 }}>
                What-If Risk Regime Simulator
              </h3>
              <span className="basis-pill" style={{ background: '#fef3c7', color: '#92400e', borderColor: '#fde68a' }}>
                {isSimModified ? 'Simulated Scenario (Does Not Overwrite Live Data)' : 'Synced to Market Actuals'}
              </span>
            </div>
            <p className="terminal-subtitle" style={{ marginTop: 2 }}>
              Test hypothetical quadrant shifts across the 4 scoring instruments without altering historical data.
            </p>
          </div>
          <button
            type="button"
            className="watchlist-chip"
            onClick={() => setSimQuads(actualQuads)}
          >
            <RotateCcw size={12} />
            <span>Reset to Market Actuals</span>
          </button>
        </div>

        <div className="risk-sim-grid">
          <div className="risk-sim-selectors">
            {(
              [
                { id: 'RISK_APPETITE', label: 'Risk Appetite (+2/+1/−1/−2)' },
                { id: 'CYCLICALS', label: 'Cyclicals (+2/+1/−1/−2)' },
                { id: 'DEFENSIVES', label: 'Defensives (−2/−1/+1/+2)' },
                { id: 'GOLD_ETF', label: 'Gold ETF (−2/−1/+1/+2)' },
              ] as const
            ).map((item) => (
              <div key={item.id} className="risk-sim-box">
                <div className="risk-sim-label">
                  <span>{item.label}</span>
                  <strong>{fmtSignedInt(simResult.contributions[item.id])}</strong>
                </div>
                <div className="risk-sim-btns">
                  {QUADRANTS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      className={`risk-q-btn ${simQuads[item.id] === q ? `active ${QUADRANT_BADGE[q]}` : ''}`}
                      onClick={() => setSimQuads((prev) => ({ ...prev, [item.id]: q }))}
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="risk-sim-output">
            <span className="regime-kicker">Simulated Outcome</span>
            <div style={{ marginTop: 6, display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <span className={`rrg-regime-pill ${REGIME_TONE[simResult.regime]}`}>
                {simResult.regime} · {fmtSignedInt(simResult.totalScore)}/8
              </span>
            </div>
            <p style={{ marginTop: 8, fontSize: 12.5, lineHeight: 1.45, color: 'var(--text-secondary)' }}>
              {simResult.explanation}
            </p>
            <div className="rot-submeta" style={{ marginTop: 6 }}>
              <strong>Action Lens:</strong> {simResult.interpretation}
            </div>
          </div>
        </div>
      </section>

      {/* Section F + Section 9: Historical Risk Regime Timeline + Backtesting Validation */}
      <section className="terminal-card" style={{ padding: '16px 20px' }}>
        <div className="rot-verdict-top">
          <div>
            <h3 className="rrg-title" style={{ fontSize: 17 }}>
              Historical Risk Regime Timeline ({slicedConfirmedHistory[0]?.date} → {slicedConfirmedHistory.at(-1)?.date})
            </h3>
            <p className="terminal-subtitle" style={{ marginTop: 2 }}>
              Click any historical bar to replay all 4 baskets in the RRG chart above. Common TRI/AMFI base Mar 2007; 38–39M SMA warmup starts Apr 2010.
            </p>
          </div>

          <div className="currency-toggle" role="group" aria-label="Historical analysis window">
            {[
              { id: 'all', label: 'All (2010–2026)' },
              { id: '10y', label: '10Y' },
              { id: '5y', label: '5Y' },
              { id: 'post2020', label: '2020+' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={`currency-btn ${historyPeriod === opt.id ? 'active' : ''}`}
                onClick={() => setHistoryPeriod(opt.id as HistoryPeriodKey)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Interactive Score Timeline Bar Chart */}
        <div className="risk-timeline-bars" role="group" aria-label="Monthly historical risk score timeline">
          {slicedConfirmedHistory.map((row) => {
            const absH = Math.max(6, Math.round((Math.abs(row.totalScore) / 8) * 34));
            const color =
              row.regime === 'Risk-On'
                ? '#15803d'
                : row.regime === 'Mild Risk-On'
                  ? '#22c55e'
                  : row.regime === 'Neutral / Mixed'
                    ? '#d97706'
                    : row.regime === 'Mild Risk-Off'
                      ? '#ef4444'
                      : '#991b1b';
            const isSelected = activeReplayRow.isoDate === row.isoDate;
            return (
              <button
                key={row.isoDate}
                type="button"
                className={`risk-tl-col ${isSelected ? 'selected' : ''}`}
                onClick={() => setReplayIsoDate(row.isoDate)}
                title={`${row.date}: ${row.regime} (${fmtSignedInt(row.totalScore)}/8) | Nifty 50 TRI: ${row.nifty50TriPrice.toLocaleString('en-IN')}`}
              >
                <span
                  className="risk-tl-bar"
                  style={{
                    height: `${absH}px`,
                    backgroundColor: color,
                    transform: row.totalScore >= 0 ? `translateY(-${absH / 2}px)` : `translateY(${absH / 2}px)`,
                  }}
                />
              </button>
            );
          })}
        </div>

        {/* Validation & Historical Performance Summary (Monthly Backtest) */}
        {backtest && (
          <div style={{ marginTop: 18 }}>
            <div className="rot-verdict-top" style={{ marginBottom: 10 }}>
              <div>
                <h4 className="rrg-title" style={{ fontSize: 15 }}>
                  Historical Validation &amp; Sensitivity Report (Non-Optimised Fixed Heuristic Rules)
                </h4>
                <p className="terminal-subtitle" style={{ marginTop: 2 }}>
                  Manufacturing/CapGoods overlap check: removing Nifty India Manufacturing (15%) yields{' '}
                  <strong>{backtest.overlapSensitivity.regimeAgreementPct}% regime agreement</strong> across{' '}
                  {backtest.overlapSensitivity.monthsCompared} confirmed months (mean |Δscore| = {backtest.overlapSensitivity.meanAbsScoreDiff}).
                </p>
              </div>
              <div className="currency-toggle">
                <button
                  type="button"
                  className={`currency-btn ${validationTab === 'full' ? 'active' : ''}`}
                  onClick={() => setValidationTab('full')}
                >
                  Full Sample ({backtest.fullSample.monthsAnalyzed}m)
                </button>
                <button
                  type="button"
                  className={`currency-btn ${validationTab === 'in' ? 'active' : ''}`}
                  onClick={() => setValidationTab('in')}
                >
                  Pre-2020 In-Sample ({backtest.inSamplePre2020.monthsAnalyzed}m)
                </button>
                <button
                  type="button"
                  className={`currency-btn ${validationTab === 'out' ? 'active' : ''}`}
                  onClick={() => setValidationTab('out')}
                >
                  2020+ Out-of-Sample ({backtest.outOfSamplePost2020.monthsAnalyzed}m)
                </button>
                <button
                  type="button"
                  className={`currency-btn ${validationTab === 'cycles' ? 'active' : ''}`}
                  onClick={() => setValidationTab('cycles')}
                >
                  Named Market Cycles
                </button>
              </div>
            </div>

            {validationTab !== 'cycles' && activeBtWindow ? (
              <>
                <div className="risk-bt-metrics">
                  <div className="rot-macro-cell">
                    <span>Avg Regime Duration</span>
                    <strong>{activeBtWindow.avgRegimeDurationMonths ?? '—'} months</strong>
                  </div>
                  <div className="rot-macro-cell">
                    <span>Regime Transitions</span>
                    <strong>{activeBtWindow.transitionCount} shifts</strong>
                  </div>
                  <div className="rot-macro-cell">
                    <span>False Risk-On (3M N50 &lt; 0%)</span>
                    <strong>
                      {activeBtWindow.falseRiskOn3mNegativePct ?? '—'}% (n={activeBtWindow.falseRiskOnSampleCount})
                    </strong>
                  </div>
                  <div className="rot-macro-cell">
                    <span>False Risk-Off (3M N50 &gt; +3%)</span>
                    <strong>
                      {activeBtWindow.falseRiskOff3mAbove3Pct ?? '—'}% (n={activeBtWindow.falseRiskOffSampleCount})
                    </strong>
                  </div>
                </div>

                <div className="table-scroll" style={{ marginTop: 10 }}>
                  <table className="rrg-table rotation-table">
                    <thead>
                      <tr>
                        <th style={{ textAlign: 'left' }}>Regime</th>
                        <th>Months</th>
                        <th>Avg Dur</th>
                        <th>Worst DD</th>
                        <th>N50 3M Fwd</th>
                        <th>N50 12M Fwd</th>
                        <th>Mid 150 6M</th>
                        <th>Small 250 6M</th>
                        <th>Gold 6M Fwd</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activeBtWindow.byRegime.map((b) => (
                        <tr key={b.regime}>
                          <td style={{ textAlign: 'left' }}>
                            <span className={`rrg-regime-pill ${REGIME_TONE[b.regime]}`}>{b.regime}</span>
                          </td>
                          <td>{b.months} ({b.sharePct}%)</td>
                          <td>{b.avgDurationMonths ? `${b.avgDurationMonths}m` : '—'}</td>
                          <td className="neg-text">{fmtPct(b.worstIntraSpellDrawdownPct, 1)}</td>
                          <td>{fmtPct(b.forwardReturnsPct.nifty50Tri['3m'], 1)}</td>
                          <td>{fmtPct(b.forwardReturnsPct.nifty50Tri['12m'], 1)}</td>
                          <td>{fmtPct(b.forwardReturnsPct.midcap150Tri['6m'], 1)}</td>
                          <td>{fmtPct(b.forwardReturnsPct.smallcap250Tri['6m'], 1)}</td>
                          <td>{fmtPct(b.forwardReturnsPct.goldBeEs['6m'], 1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <div className="table-scroll" style={{ marginTop: 10 }}>
                <table className="rrg-table rotation-table">
                  <thead>
                    <tr>
                      <th style={{ textAlign: 'left' }}>Historical Cycle</th>
                      <th style={{ textAlign: 'left' }}>Window &amp; Status</th>
                      <th style={{ textAlign: 'left' }}>Entry → Exit (Dominant)</th>
                      <th>Nifty 50 TRI</th>
                      <th>Smallcap 250</th>
                      <th>Gold BeES</th>
                      <th>Max N50 DD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backtest.namedCycles.map((c) => (
                      <tr key={c.name}>
                        <td style={{ textAlign: 'left' }}>
                          <div className="rot-sector-name">{c.name}</div>
                          <div className="rot-submeta">{c.note}</div>
                        </td>
                        <td style={{ textAlign: 'left' }}>
                          <div>{c.window}</div>
                          <div className="rot-submeta">{c.status}</div>
                        </td>
                        <td style={{ textAlign: 'left' }}>
                          {c.entryRegime ? (
                            <>
                              <div>{c.entryRegime} → {c.exitRegime}</div>
                              <div className="rot-submeta">Dominant: {c.dominantRegime}</div>
                            </>
                          ) : (
                            <span className="rot-submeta">Excluded (no proxy)</span>
                          )}
                        </td>
                        <td>{fmtPct(c.nifty50TriReturnPct, 1)}</td>
                        <td>{fmtPct(c.smallcap250TriReturnPct, 1)}</td>
                        <td>{fmtPct(c.goldReturnPct, 1)}</td>
                        <td className="neg-text">{fmtPct(c.niftyMaxDrawdownPct, 1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="risk-methodology-notes">
              {backtest.methodologyNotes.map((n) => (
                <div key={n}>• {n}</div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
};
