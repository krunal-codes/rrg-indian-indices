import { useEffect, useRef, useState } from 'react';
import { formatDisplayDate, formatDatesInText } from '../data/displayDate';
import { readApiJson } from '../data/apiResponse';
import { VlrtScoreBreakdown } from './VlrtScoreBreakdown';
import type { StrategyDetailPayload } from '../types/strategy';
import { STATUS_META, vlrtMissingLabel } from '../utils/strategyHelpers';

interface Props {
  symbol: string;
  onClose: () => void;
  onEvidenceSaved?: () => void;
}

export function StrategyDetailModal({ symbol, onClose, onEvidenceSaved }: Props) {
  const closeButton = useRef<HTMLButtonElement>(null);
  const [detail, setDetail] = useState<StrategyDetailPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [execScore, setExecScore] = useState('5');
  const [execEvidence, setExecEvidence] = useState('');
  const [govScore, setGovScore] = useState('5');
  const [govEvidence, setGovEvidence] = useState('');
  const [catEvidence, setCatEvidence] = useState('');
  const [severeGov, setSevereGov] = useState(false);
  const [savingEv, setSavingEv] = useState(false);
  const [evMsg, setEvMsg] = useState<string | null>(null);

  useEffect(() => {
    const previous = document.activeElement;
    closeButton.current?.focus();
    return () => { if (previous instanceof HTMLElement) previous.focus(); };
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetch(`/api/strategies/stock?symbol=${encodeURIComponent(symbol)}`)
      .then((res) => readApiJson<StrategyDetailPayload>(res))
      .then((data) => {
        if (!active) return;
        setDetail(data);
        if (data.analystEvidence) {
          setExecScore(String(data.analystEvidence.executionScore ?? 5));
          setExecEvidence(data.analystEvidence.executionEvidence || '');
          setGovScore(String(data.analystEvidence.governanceScore ?? 5));
          setGovEvidence(data.analystEvidence.governanceEvidence || '');
          setCatEvidence(data.analystEvidence.catalystEvidence || '');
          setSevereGov(Boolean(data.analystEvidence.severeGovernanceIssue));
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load stock details');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [symbol]);

  const handleSaveEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingEv(true);
    setEvMsg(null);
    try {
      const res = await fetch('/api/strategies/evidence', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symbol,
          executionScore: Number(execScore),
          executionEvidence: execEvidence,
          governanceScore: Number(govScore),
          governanceEvidence: govEvidence,
          catalystEvidence: catEvidence,
          severeGovernanceIssue: severeGov,
          reviewDate: new Date().toISOString().slice(0, 10),
        }),
      });
      await readApiJson(res);
      setEvMsg('Saved analyst evidence & refreshed signals.');
      onEvidenceSaved?.();
    } catch (err) {
      setEvMsg(err instanceof Error ? err.message : 'Save failed');
    } finally {
      setSavingEv(false);
    }
  };

  const renderChart = () => {
    if (!detail?.chart.length) return <div className="strategy-card-sub">No price history available.</div>;
    const pts = detail.chart;
    const vals = pts.flatMap((p) => [p.close, p.sma50, p.sma150, p.sma200].filter((v): v is number => v !== null));
    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const span = maxV - minV || 1;
    const w = 680;
    const h = 190;
    const toPath = (getter: (p: typeof pts[number]) => number | null) =>
      pts
        .map((p, i) => {
          const v = getter(p);
          if (v === null) return null;
          const x = (i / Math.max(1, pts.length - 1)) * w;
          const y = h - ((v - minV) / span) * (h - 16) - 8;
          return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .filter(Boolean)
        .join(' ');

    return (
      <div>
        <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 190, background: '#090d16', borderRadius: 6 }}>
          <polyline fill="none" stroke="#e2e8f0" strokeWidth="1.6" points={toPath((p) => p.close)} />
          <polyline fill="none" stroke="#38bdf8" strokeWidth="1.2" points={toPath((p) => p.sma50)} />
          <polyline fill="none" stroke="#f59e0b" strokeWidth="1.2" points={toPath((p) => p.sma150)} />
          <polyline fill="none" stroke="#ef4444" strokeWidth="1.4" points={toPath((p) => p.sma200)} />
        </svg>
        <div className="strategy-card-sub" style={{ display: 'flex', gap: 14, marginTop: 4 }}>
          <span>— Close</span>
          <span style={{ color: '#38bdf8' }}>— 50 SMA</span>
          <span style={{ color: '#f59e0b' }}>— 150 SMA</span>
          <span style={{ color: '#ef4444' }}>— 200 SMA</span>
        </div>
      </div>
    );
  };

  return (
    <div className="strategy-modal-backdrop" onClick={onClose}>
      <div className="strategy-modal" role="dialog" aria-modal="true" aria-labelledby="strategy-stock-title"
        onClick={(e) => e.stopPropagation()} onKeyDown={(event) => {
          if (event.key === 'Escape') {
            event.stopPropagation();
            onClose();
          } else if (event.key === 'Tab') {
            const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(
              'button:not(:disabled), a[href], input:not(:disabled), textarea:not(:disabled), select:not(:disabled), summary',
            )).filter((element) => element.getClientRects().length > 0);
            const first = controls[0];
            const last = controls.at(-1);
            if (event.shiftKey && event.target === first) {
              event.preventDefault();
              last?.focus();
            } else if (!event.shiftKey && event.target === last) {
              event.preventDefault();
              first?.focus();
            }
          }
        }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h3 id="strategy-stock-title" style={{ margin: 0 }}>{symbol}{(detail?.vlrt?.name || detail?.bandhan?.name) && ` · ${detail?.vlrt?.name || detail?.bandhan?.name}`}</h3>
            <div className="strategy-card-sub">
              {detail?.vlrt?.sector} · {detail?.vlrt?.industry} · {detail?.vlrt?.subIndustry}
            </div>
          </div>
          <button ref={closeButton} type="button" className="strategy-btn" onClick={onClose}>Close</button>
        </div>

        {loading && <p>Loading stock details…</p>}
        {error && <p style={{ color: '#f87171' }}>{error}</p>}

        {detail && !loading && (
          <>
            <div style={{ marginTop: 12 }}>{renderChart()}</div>

            <div className="strategy-modal-grid">
              {detail.vlrt && (
                <div className="strategy-panel">
                  <h4>
                    VLRT Strategy{' '}
                    <span className={`strategy-badge ${STATUS_META[detail.vlrt.status].className}`}>
                      {STATUS_META[detail.vlrt.status].shortIcon} {STATUS_META[detail.vlrt.status].label}
                    </span>
                  </h4>
                  <VlrtScoreBreakdown row={detail.vlrt} />
                  <div className="strategy-card-sub">
                    Group trend ({detail.vlrt.rrgGrouping}): {detail.vlrt.rrgGroupName} · Priority: <strong>{detail.vlrt.priority}</strong>
                  </div>
                  <div className="strategy-card-sub">
                    12-week return vs index: {detail.vlrt.rs12 ?? '—'}% · Change in relative momentum: {detail.vlrt.acceleration ?? '—'} · Stage: {detail.vlrt.stageLabel}
                  </div>
                  {detail.vlrt.liveSignal && (
                    <div>
                      <h5>Why this status?</h5>
                      {detail.vlrt.liveSignal.trigger ? (
                        <p>{formatDatesInText(detail.vlrt.liveSignal.trigger.text)} · {formatDisplayDate(detail.vlrt.liveSignal.trigger.asOf)} · {formatDatesInText(detail.vlrt.liveSignal.trigger.source)}</p>
                      ) : <p>No trigger yet</p>}
                      {detail.vlrt.liveSignal.confirmations.length > 0 && (
                        <ul>{detail.vlrt.liveSignal.confirmations.map((item) => (
                          <li key={formatDatesInText(item.text)}>{formatDatesInText(item.text)} · {formatDisplayDate(item.asOf)} · {formatDatesInText(item.source)}</li>
                        ))}</ul>
                      )}
                    </div>
                  )}
                  {detail.vlrt.failedChecks.length > 0 && (
                    <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: '0.76rem', color: '#f87171' }}>
                      {detail.vlrt.failedChecks.map((f, idx) => <li key={idx}>{f}</li>)}
                    </ul>
                  )}
                  {detail.vlrt.missingFields.length > 0 && (
                    <div className="strategy-card-sub" style={{ color: '#fbbf24', marginTop: 6 }}>
                      Missing: {detail.vlrt.missingFields.map(vlrtMissingLabel).join(', ')}
                    </div>
                  )}
                </div>
              )}

              {detail.bandhan && (
                <div className="strategy-panel">
                  <h4>
                    Bandhan GARP{' '}
                    <span className={`strategy-badge ${STATUS_META[detail.bandhan.status].className}`}>
                      {STATUS_META[detail.bandhan.status].shortIcon} {STATUS_META[detail.bandhan.status].label}
                    </span>
                  </h4>
                  <div className="strategy-card-sub">
                    Routes: {detail.bandhan.routes.length ? detail.bandhan.routes.join(', ') : 'None'}
                  </div>
                  <div className="strategy-card-sub">
                    Quality: <strong>{detail.bandhan.qualityScore ?? 'Incomplete'}/50</strong> ({detail.bandhan.qualityTier})
                  </div>
                  {detail.bandhan.scenarios4y.valid ? (
                    <div className="strategy-card-sub" style={{ marginTop: 6 }}>
                      4Y Scenarios ({detail.bandhan.scenarios4y.multipleMetric}): Bear {detail.bandhan.scenarios4y.bear?.priceMultiple4y}x · Base {detail.bandhan.scenarios4y.base?.priceMultiple4y}x ({detail.bandhan.scenarios4y.base?.expectedCagrPct}% CAGR) · Bull {detail.bandhan.scenarios4y.bull?.priceMultiple4y}x
                    </div>
                  ) : (
                    <div className="strategy-card-sub" style={{ color: '#fbbf24', marginTop: 6 }}>
                      4Y Scenarios: {detail.bandhan.scenarios4y.reason}
                    </div>
                  )}
                  {detail.bandhan.failedChecks.length > 0 && (
                    <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: '0.76rem', color: '#f87171' }}>
                      {detail.bandhan.failedChecks.map((f, idx) => <li key={idx}>{f}</li>)}
                    </ul>
                  )}
                </div>
              )}
            </div>

            <div className="strategy-modal-grid">
              <div className="strategy-panel">
                <h4>Analyst Qualitative Evidence (Bandhan L1/L2/L3)</h4>
                <form onSubmit={handleSaveEvidence} style={{ display: 'grid', gap: 6, fontSize: '0.78rem' }}>
                  <label>
                    Execution Score (0-10):
                    <input type="number" min={0} max={10} step={0.5} value={execScore} onChange={(e) => setExecScore(e.target.value)} style={{ marginLeft: 8, width: 64 }} />
                  </label>
                  <input placeholder="Execution dated evidence..." value={execEvidence} onChange={(e) => setExecEvidence(e.target.value)} />
                  <label>
                    Governance / Cap Alloc Score (0-10):
                    <input type="number" min={0} max={10} step={0.5} value={govScore} onChange={(e) => setGovScore(e.target.value)} style={{ marginLeft: 8, width: 64 }} />
                  </label>
                  <input placeholder="Governance dated evidence..." value={govEvidence} onChange={(e) => setGovEvidence(e.target.value)} />
                  <input placeholder="Transformation catalyst evidence (optional)..." value={catEvidence} onChange={(e) => setCatEvidence(e.target.value)} />
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <input type="checkbox" checked={severeGov} onChange={(e) => setSevereGov(e.target.checked)} />
                    Severe unresolved governance issue (blocks entry)
                  </label>
                  <button type="submit" className="strategy-btn primary" disabled={savingEv}>
                    {savingEv ? 'Saving…' : 'Save Evidence & Re-score'}
                  </button>
                  {evMsg && <div className="strategy-card-sub">{evMsg}</div>}
                </form>
              </div>

              <div className="strategy-panel">
                <h4>Recent Signal History</h4>
                {detail.decisionHistory.length === 0 ? (
                  <div className="strategy-card-sub">No recorded daily signal history yet.</div>
                ) : (
                  <div style={{ maxHeight: 200, overflowY: 'auto', fontSize: '0.76rem' }}>
                    {detail.decisionHistory.slice(0, 15).map((h, i) => (
                      <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '3px 0', borderBottom: '1px solid #1e293b' }}>
                        <span>{formatDisplayDate(h.signalDate)} · {h.strategy.toUpperCase()}</span>
                        <span>{h.status} ({h.score ?? '-'})</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
