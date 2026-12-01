import React, { useEffect, useMemo, useState } from 'react';
import { Bot, Download, Plus, RotateCcw, Send, Trash2, Upload } from 'lucide-react';
import { getBootstrapData, getWorldBootstrapData } from '../data/rrgData';
import {
  computePortfolioAnalytics,
  DEFAULT_PORTFOLIO_HOLDINGS,
  formatOrdinal,
  getCrossAssetRatios,
  getMultiAssetBootstrap,
  getTerminalIntelligence,
} from '../data/terminalData';
import type { RrgInstrument } from '../types/rrg';
import { getQuadrant } from '../types/rrg';
import type { HoldingAssetClass, PortfolioHolding } from '../types/terminal';

const STORAGE_KEY = 'rrg.terminal.portfolio.v1';

const ASSET_CLASSES: HoldingAssetClass[] = [
  'Large Cap Equity',
  'Mid Cap Equity',
  'Small Cap Equity',
  'Gold',
  'Silver',
  'Debt / Bonds',
  'REIT / InvIT',
  'Cash / Liquid',
];

function fmtInr(v: number): string {
  return `₹${Math.round(v).toLocaleString('en-IN')}`;
}

export const PortfolioAiPanel: React.FC = () => {
  const [subTab, setSubTab] = useState<'portfolio' | 'ai'>('portfolio');
  const [holdings, setHoldings] = useState<PortfolioHolding[]>(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved) as PortfolioHolding[];
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch {
      // ignore storage failure
    }
    return DEFAULT_PORTFOLIO_HOLDINGS;
  });

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(holdings));
    } catch {
      // ignore
    }
  }, [holdings]);

  const indiaBoot = useMemo(() => getBootstrapData(), []);
  const worldBoot = useMemo(() => getWorldBootstrapData(), []);
  const multiBoot = useMemo(() => getMultiAssetBootstrap(), []);
  const ratiosData = useMemo(() => getCrossAssetRatios(), []);
  const intel = useMemo(() => getTerminalIntelligence(), []);

  // Unified lookup map for Indian + Multi-Asset India + Gold/Silver instruments
  const instrumentMap = useMemo(() => {
    const map: Record<string, RrgInstrument> = {};
    for (const inst of indiaBoot.instruments) map[inst.id] = inst;
    for (const inst of multiBoot.india.instruments) {
      if (!map[inst.id]) map[inst.id] = inst;
    }
    return map;
  }, [indiaBoot.instruments, multiBoot.india.instruments]);

  const instrumentOptions = useMemo(
    () =>
      Object.values(instrumentMap).sort((a, b) => a.name.localeCompare(b.name)),
    [instrumentMap],
  );

  const analytics = useMemo(
    () => computePortfolioAnalytics(holdings, instrumentMap),
    [holdings, instrumentMap],
  );

  // New holding form
  const [newLabel, setNewLabel] = useState<string>('');
  const [newInstId, setNewInstId] = useState<string>('NIFTY_50');
  const [newClass, setNewClass] = useState<HoldingAssetClass>('Large Cap Equity');
  const [newSector, setNewSector] = useState<string>('Broad Equity');
  const [newAmount, setNewAmount] = useState<string>('100000');
  const [newTarget, setNewTarget] = useState<string>('10');
  const [csvError, setCsvError] = useState<string | null>(null);

  // AI Analyst state
  const [aiQuestion, setAiQuestion] = useState<string>(
    'Given the current macro regime, NSE FII/DII flows, and Nifty Midcap/Smallcap RRG rotation, what are the top cross-currents for an India-focused portfolio?',
  );
  const [apiKey, setApiKey] = useState<string>('');
  const [provider, setProvider] = useState<'openai' | 'gemini'>('openai');
  const [aiResponse, setAiResponse] = useState<string | null>(null);
  const [aiLoading, setAiLoading] = useState<boolean>(false);
  const [aiError, setAiError] = useState<string | null>(null);

  const handleAddHolding = (e: React.FormEvent) => {
    e.preventDefault();
    const amt = Number(newAmount);
    const tgt = Number(newTarget);
    if (!Number.isFinite(amt) || amt <= 0) return;
    const mapped = instrumentMap[newInstId];
    setHoldings((prev) => [
      ...prev,
      {
        id: `h_${Date.now()}`,
        instrumentId: newInstId,
        label: newLabel.trim() || mapped?.name || newInstId,
        assetClass: newClass,
        sector: newSector.trim() || 'Core',
        amountInr: amt,
        targetPct: Number.isFinite(tgt) && tgt >= 0 ? tgt : 0,
      },
    ]);
    setNewLabel('');
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    setCsvError(null);
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    if (lines.length < 2) {
      setCsvError('CSV must have a header row and at least one holding row.');
      return;
    }
    const parsed: PortfolioHolding[] = [];
    for (let i = 1; i < lines.length; i++) {
      const cols = lines[i].split(',').map((c) => c.trim().replace(/^"|"$/g, ''));
      if (cols.length < 5) continue;
      const [label, instrumentId, assetClassRaw, sector, amtRaw, tgtRaw] = cols;
      const amountInr = Number(amtRaw);
      const targetPct = Number(tgtRaw ?? 0);
      if (!Number.isFinite(amountInr) || amountInr <= 0) continue;
      const assetClass = (ASSET_CLASSES.includes(assetClassRaw as HoldingAssetClass)
        ? assetClassRaw
        : 'Large Cap Equity') as HoldingAssetClass;
      parsed.push({
        id: `csv_${i}_${Date.now()}`,
        label: label || instrumentId,
        instrumentId: instrumentId || 'NIFTY_50',
        assetClass,
        sector: sector || 'Custom',
        amountInr,
        targetPct: Number.isFinite(targetPct) ? targetPct : 0,
      });
    }
    if (parsed.length === 0) {
      setCsvError('No valid holding rows found. Expected columns: label,instrumentId,assetClass,sector,amountInr,targetPct');
      return;
    }
    setHoldings(parsed);
  };

  const handleExportPortfolioCsv = () => {
    const header = 'label,instrumentId,assetClass,sector,amountInr,targetPct';
    const rows = holdings.map(
      (h) => `"${h.label.replace(/"/g, '""')}",${h.instrumentId},${h.assetClass},"${h.sector}",${h.amountInr},${h.targetPct}`,
    );
    const blob = new Blob([[header, ...rows].join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `india-portfolio-${indiaBoot.asOfDate}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Deterministic Weekly CIO Brief (strictly from observed JSON data)
  const cioBrief = useMemo(() => {
    const qOf = (inst: RrgInstrument | undefined, tf: 'weekly' | 'monthly' = 'weekly') => {
      if (!inst) return null;
      const arr = inst.series[tf] ?? [];
      const pt = arr[arr.length - 1];
      if (!pt) return null;
      return {
        name: inst.name,
        rsRatio: pt.rsRatio,
        rsMomentum: pt.rsMomentum,
        quadrant: getQuadrant(pt.rsRatio, pt.rsMomentum),
        date: pt.date,
      };
    };

    const indiaSectors = indiaBoot.instruments
      .filter((i) => i.assetType === 'Index' && i.watchlist === 'Sectoral')
      .map((i) => qOf(i, 'weekly'))
      .filter((x): x is NonNullable<typeof x> => Boolean(x));

    const leadingSectors = indiaSectors
      .filter((s) => s.quadrant === 'Leading' || s.quadrant === 'Improving')
      .slice(0, 5);
    const laggingSectors = indiaSectors
      .filter((s) => s.quadrant === 'Lagging' || s.quadrant === 'Weakening')
      .slice(0, 5);

    const capLadder = ['NIFTY_50', 'NIFTY_NEXT_50', 'NIFTY_MIDCAP_150', 'NIFTY_SMALLCAP_250', 'NIFTY_MICROCAP_250']
      .map((id) => qOf(instrumentMap[id], 'weekly'))
      .filter((x): x is NonNullable<typeof x> => Boolean(x));

    const worldIndia = qOf(worldBoot.instruments.find((i) => i.id === 'NSEI'), 'monthly');
    const upRatios = ratiosData.ratios.filter((r) => r.trend === 'Uptrend').slice(0, 4);
    const stressAlerts = intel.stressMonitor.filter((s) => s.status !== 'Normal');
    const latestFii = intel.capitalFlows.indiaFiiDii.find((r) => r.category.includes('FII'));
    const latestDii = intel.capitalFlows.indiaFiiDii.find((r) => r.category.includes('DII'));
    const maxDrift = [...analytics.byAssetClass].sort(
      (a, b) => Math.abs(b.driftPct) - Math.abs(a.driftPct),
    )[0];

    return {
      leadingSectors,
      laggingSectors,
      capLadder,
      worldIndia,
      upRatios,
      stressAlerts,
      latestFii,
      latestDii,
      maxDrift,
    };
  }, [indiaBoot.instruments, worldBoot.instruments, instrumentMap, ratiosData.ratios, intel, analytics.byAssetClass]);

  const compactDigest = useMemo(() => {
    const digest = {
      asOf: intel.asOfDate,
      regime: intel.regime.currentRegime,
      evidence: intel.regime.supportingEvidence.slice(0, 4),
      stressAlerts: cioBrief.stressAlerts.map((s) => `${s.name}: ${s.value} (${s.status})`),
      capLadder: cioBrief.capLadder.map((c) => `${c.name}: ${c.quadrant} (R=${c.rsRatio.toFixed(1)}, M=${c.rsMomentum.toFixed(1)})`),
      leadingSectors: cioBrief.leadingSectors.map((s) => `${s.name} (${s.quadrant})`),
      laggingSectors: cioBrief.laggingSectors.map((s) => `${s.name} (${s.quadrant})`),
      fiiNetCr: cioBrief.latestFii?.netValueCr ?? null,
      diiNetCr: cioBrief.latestDii?.netValueCr ?? null,
      portfolioSummary: analytics.byAssetClass.map((a) => `${a.assetClass}: ${a.actualPct.toFixed(1)}% (target ${a.targetPct.toFixed(1)}%)`),
    };
    return JSON.stringify(digest, null, 2);
  }, [intel, cioBrief, analytics.byAssetClass]);

  const handleAskAi = async (e: React.FormEvent) => {
    e.preventDefault();
    setAiLoading(true);
    setAiError(null);
    setAiResponse(null);
    try {
      const res = await fetch('/api/ai/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider,
          apiKey: apiKey.trim(),
          question: aiQuestion,
          digest: compactDigest,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
      setAiResponse(body.answer || JSON.stringify(body));
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Request failed');
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div className="terminal-page">
      <div className="terminal-card">
        <div className="terminal-section-header">
          <div>
            <h1 className="rrg-title">Portfolio Intelligence &amp; CIO AI Analyst</h1>
            <p className="terminal-subtitle">
              Track INR portfolio allocation, historical correlations, hypothetical stress tests, and evidence-grounded CIO briefs.
            </p>
          </div>
          <div className="currency-toggle">
            <button
              type="button"
              className={`currency-btn ${subTab === 'portfolio' ? 'active' : ''}`}
              onClick={() => setSubTab('portfolio')}
            >
              Portfolio Intelligence
            </button>
            <button
              type="button"
              className={`currency-btn ${subTab === 'ai' ? 'active' : ''}`}
              onClick={() => setSubTab('ai')}
            >
              AI CIO Analyst
            </button>
          </div>
        </div>

        {subTab === 'portfolio' ? (
          <div className="portfolio-stack">
            {/* KPI Summary */}
            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="stat-k">Total Portfolio</span>
                <strong className="kpi-v">{fmtInr(analytics.totalInr)}</strong>
                <span className="kpi-sub">{holdings.length} positions</span>
              </div>
              <div className="kpi-card">
                <span className="stat-k">Concentration (HHI)</span>
                <strong className="kpi-v">{analytics.hhi.toFixed(3)}</strong>
                <span className="kpi-sub">Effective N: {analytics.effectivePositions.toFixed(1)}</span>
              </div>
              <div className="kpi-card">
                <span className="stat-k">CAGR · Ann. Vol</span>
                <strong className="kpi-v">
                  {analytics.annualizedReturnPct != null ? `${analytics.annualizedReturnPct.toFixed(1)}%` : 'N/A'} ·{' '}
                  {analytics.annualizedVolPct != null ? `${analytics.annualizedVolPct.toFixed(1)}%` : 'N/A'}
                </strong>
                <span className="kpi-sub">Weekly aligned ({analytics.historyPoints}w)</span>
              </div>
              <div className="kpi-card">
                <span className="stat-k">Max DD · Sharpe · Sortino</span>
                <strong className="kpi-v">
                  {analytics.maxDrawdownPct != null ? `${analytics.maxDrawdownPct.toFixed(1)}%` : 'N/A'} ·{' '}
                  {analytics.sharpeRatio != null ? analytics.sharpeRatio.toFixed(2) : 'N/A'} ·{' '}
                  {analytics.sortinoRatio != null ? analytics.sortinoRatio.toFixed(2) : 'N/A'}
                </strong>
                <span className="kpi-sub">Rf = 6.5% p.a.</span>
              </div>
            </div>

            {/* Holdings Input & CSV Toolbar */}
            <div className="flows-panel">
              <div className="portfolio-bar">
                <h3>Holdings Ledger (Local Browser Storage)</h3>
                <div className="portfolio-actions">
                  <label className="refresh-btn" style={{ cursor: 'pointer' }}>
                    <Upload size={14} />
                    <span>Import CSV</span>
                    <input type="file" accept=".csv" onChange={handleCsvUpload} style={{ display: 'none' }} />
                  </label>
                  <button type="button" className="refresh-btn" onClick={handleExportPortfolioCsv}>
                    <Download size={14} />
                    <span>Export CSV</span>
                  </button>
                  <button
                    type="button"
                    className="refresh-btn"
                    onClick={() => setHoldings(DEFAULT_PORTFOLIO_HOLDINGS)}
                  >
                    <RotateCcw size={14} />
                    <span>Reset Sample</span>
                  </button>
                </div>
              </div>
              {csvError && <div className="refresh-banner err">{csvError}</div>}

              <form className="holding-form" onSubmit={handleAddHolding}>
                <input
                  type="text"
                  placeholder="Holding label (e.g. Parag Parikh Flexi)"
                  value={newLabel}
                  onChange={(e) => setNewLabel(e.target.value)}
                  className="sidebar-search-input"
                />
                <select
                  value={newInstId}
                  onChange={(e) => setNewInstId(e.target.value)}
                  className="sharp-select"
                >
                  {instrumentOptions.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name} ({o.id})
                    </option>
                  ))}
                </select>
                <select
                  value={newClass}
                  onChange={(e) => setNewClass(e.target.value as HoldingAssetClass)}
                  className="sharp-select"
                >
                  {ASSET_CLASSES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  placeholder="Sector"
                  value={newSector}
                  onChange={(e) => setNewSector(e.target.value)}
                  className="sidebar-search-input"
                />
                <input
                  type="number"
                  min={100}
                  step={1000}
                  placeholder="INR Amount"
                  value={newAmount}
                  onChange={(e) => setNewAmount(e.target.value)}
                  className="sidebar-search-input"
                />
                <input
                  type="number"
                  min={0}
                  max={100}
                  step={1}
                  placeholder="Target %"
                  value={newTarget}
                  onChange={(e) => setNewTarget(e.target.value)}
                  className="sidebar-search-input"
                />
                <button type="submit" className="animate-btn">
                  <Plus size={14} />
                  <span>Add</span>
                </button>
              </form>

              <table className="rrg-table" style={{ marginTop: 12 }}>
                <thead>
                  <tr>
                    <th>Holding</th>
                    <th>Proxy Series</th>
                    <th>Asset Class</th>
                    <th className="num-col">Value (INR)</th>
                    <th className="num-col">Actual %</th>
                    <th className="num-col">Target %</th>
                    <th className="num-col">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {holdings.map((h) => {
                    const pct = analytics.totalInr > 0 ? (h.amountInr / analytics.totalInr) * 100 : 0;
                    return (
                      <tr key={h.id}>
                        <td><strong>{h.label}</strong></td>
                        <td>{instrumentMap[h.instrumentId]?.name ?? h.instrumentId}</td>
                        <td>{h.assetClass}</td>
                        <td className="num-col">{fmtInr(h.amountInr)}</td>
                        <td className="num-col">{pct.toFixed(1)}%</td>
                        <td className="num-col">{h.targetPct.toFixed(1)}%</td>
                        <td className="num-col">
                          <button
                            type="button"
                            className="icon-action-btn"
                            title="Remove holding"
                            onClick={() => setHoldings((prev) => prev.filter((x) => x.id !== h.id))}
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Drift + Correlation Side by Side */}
            <div className="crisis-grid">
              <div className="flows-panel">
                <h3>Asset-Class Allocation &amp; Rebalance Drift</h3>
                <table className="rrg-table">
                  <thead>
                    <tr>
                      <th>Asset Class</th>
                      <th className="num-col">Actual %</th>
                      <th className="num-col">Target %</th>
                      <th className="num-col">Drift %</th>
                      <th>Rebalance Hint</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analytics.byAssetClass.map((a) => (
                      <tr key={a.assetClass}>
                        <td><strong>{a.assetClass}</strong></td>
                        <td className="num-col">{a.actualPct.toFixed(1)}%</td>
                        <td className="num-col">{a.targetPct.toFixed(1)}%</td>
                        <td className={`num-col ${Math.abs(a.driftPct) >= 3 ? 'neg-text' : ''}`}>
                          {a.driftPct >= 0 ? '+' : ''}
                          {a.driftPct.toFixed(1)}%
                        </td>
                        <td>
                          {Math.abs(a.driftPct) < 2
                            ? 'On Target'
                            : a.driftPct > 0
                              ? 'Trim / Redirect inflows'
                              : 'Underweight / Add on dips'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="flows-panel">
                <h3>Historical Weekly Correlation Matrix</h3>
                {analytics.correlationMatrix.labels.length >= 2 ? (
                  <table className="rrg-table">
                    <thead>
                      <tr>
                        <th>Proxy</th>
                        {analytics.correlationMatrix.labels.map((lbl, idx) => (
                          <th key={idx} className="num-col">{lbl.slice(0, 12)}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {analytics.correlationMatrix.labels.map((lbl, rIdx) => (
                        <tr key={rIdx}>
                          <td><strong>{lbl.slice(0, 14)}</strong></td>
                          {analytics.correlationMatrix.values[rIdx].map((val, cIdx) => (
                            <td key={cIdx} className="num-col">
                              {val.toFixed(2)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="empty-state">Map at least 2 holdings with price history to compute correlations.</div>
                )}
              </div>
            </div>

            {/* 9 Stress Scenarios */}
            <div className="flows-panel">
              <h3>Hypothetical Macro &amp; Market Stress Tests (9 Scenarios)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Scenario shocks are deterministic stress assumptions applied by asset class; not predictions.
              </p>
              <table className="rrg-table">
                <thead>
                  <tr>
                    <th>Scenario</th>
                    <th>Transmission Assumption</th>
                    <th className="num-col">Portfolio Impact %</th>
                    <th className="num-col">Estimated INR Impact</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.stressResults.map((s) => (
                    <tr key={s.id}>
                      <td><strong>{s.name}</strong></td>
                      <td>{s.description}</td>
                      <td className={`num-col ${s.impactPct >= 0 ? 'pos-text' : 'neg-text'}`}>
                        <strong>
                          {s.impactPct >= 0 ? '+' : ''}
                          {s.impactPct.toFixed(2)}%
                        </strong>
                      </td>
                      <td className={`num-col ${s.impactInr >= 0 ? 'pos-text' : 'neg-text'}`}>
                        {s.impactInr >= 0 ? '+' : '-'}
                        {fmtInr(Math.abs(s.impactInr))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="ai-stack">
            <div className="flows-panel">
              <div className="portfolio-bar">
                <h3>
                  <Bot size={16} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                  Deterministic Weekly CIO Brief (As of {intel.asOfDate})
                </h3>
                <span className="basis-pill">Zero API Token Cost · 100% Observed Data</span>
              </div>

              <div className="cio-grid">
                <div className="cio-item">
                  <h4>1. Global Cycle &amp; Liquidity Stance</h4>
                  <p>
                    Detected regime: <strong>{intel.regime.currentRegime}</strong>. {intel.regime.supportingEvidence[0] ?? ''}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>2. India vs World Equities (USD Basis)</h4>
                  <p>
                    {cioBrief.worldIndia
                      ? `MSCI/Nifty India (USD monthly) sits in ${cioBrief.worldIndia.quadrant} (RS-Ratio ${cioBrief.worldIndia.rsRatio.toFixed(2)}, Momentum ${cioBrief.worldIndia.rsMomentum.toFixed(2)} as of ${cioBrief.worldIndia.date}).`
                      : 'India USD comparison currently unavailable.'}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>3. Indian Market-Cap Ladder</h4>
                  <p>
                    {cioBrief.capLadder.map((c) => `${c.name}: ${c.quadrant} (${c.rsRatio.toFixed(1)}/${c.rsMomentum.toFixed(1)})`).join(' · ')}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>4. Leading &amp; Improving Indian Sectors</h4>
                  <p>
                    {cioBrief.leadingSectors.length > 0
                      ? cioBrief.leadingSectors.map((s) => `${s.name} (${s.quadrant})`).join(', ')
                      : 'None currently in Leading/Improving quadrants.'}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>5. Weakening / Lagging Areas</h4>
                  <p>
                    {cioBrief.laggingSectors.length > 0
                      ? cioBrief.laggingSectors.map((s) => `${s.name} (${s.quadrant})`).join(', ')
                      : 'None currently lagging.'}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>6. Commodities &amp; Cross-Asset Ratios</h4>
                  <p>
                    Uptrending ratios:{' '}
                    {cioBrief.upRatios.map((r) => `${r.title} (${formatOrdinal(r.percentile)} pct)`).join(' · ') || 'None'}.
                  </p>
                </div>
                <div className="cio-item">
                  <h4>7. Institutional Flows (NSE Cash)</h4>
                  <p>
                    {cioBrief.latestFii
                      ? `FII net: ${cioBrief.latestFii.netValueCr >= 0 ? '+' : ''}₹${cioBrief.latestFii.netValueCr.toFixed(0)} Cr (${cioBrief.latestFii.date})`
                      : 'FII latest unavailable'}
                    {' · '}
                    {cioBrief.latestDii
                      ? `DII net: ${cioBrief.latestDii.netValueCr >= 0 ? '+' : ''}₹${cioBrief.latestDii.netValueCr.toFixed(0)} Cr (${cioBrief.latestDii.date})`
                      : 'DII latest unavailable'}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>8. Financial Stress Alerts</h4>
                  <p>
                    {cioBrief.stressAlerts.length > 0
                      ? cioBrief.stressAlerts.map((s) => `${s.name}: ${s.value} ${s.units} (${s.status})`).join(' · ')
                      : 'All 8 tracked financial stress gauges currently read Normal.'}
                  </p>
                </div>
                <div className="cio-item">
                  <h4>9. Portfolio Alignment &amp; Drift</h4>
                  <p>
                    Total tracked: {fmtInr(analytics.totalInr)} (HHI {analytics.hhi.toFixed(3)}). Largest drift:{' '}
                    {cioBrief.maxDrift
                      ? `${cioBrief.maxDrift.assetClass} (${cioBrief.maxDrift.actualPct.toFixed(1)}% vs ${cioBrief.maxDrift.targetPct.toFixed(1)}% target, ${cioBrief.maxDrift.driftPct >= 0 ? '+' : ''}${cioBrief.maxDrift.driftPct.toFixed(1)}%)`
                      : 'N/A'}.
                  </p>
                </div>
                <div className="cio-item">
                  <h4>10. Contradictions &amp; Data Caveats</h4>
                  <p>{intel.regime.dataLimitations.join(' ')}</p>
                </div>
              </div>
            </div>

            <div className="flows-panel">
              <h3>Optional Live LLM Synthesis (Provider-Independent · Token-Budgeted Digest &lt;3 KB)</h3>
              <p className="terminal-subtitle" style={{ marginBottom: 10 }}>
                Only a compact grounded summary of dates and values is transmitted. Leave API key blank to use server environment variable if configured.
              </p>
              <form onSubmit={handleAskAi} className="ai-form">
                <div className="ai-row">
                  <select
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as 'openai' | 'gemini')}
                    className="sharp-select"
                  >
                    <option value="openai">OpenAI-Compatible Chat API</option>
                    <option value="gemini">Google Gemini GenerateContent</option>
                  </select>
                  <input
                    type="password"
                    placeholder="Optional API Key (used only for this request, never stored)"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    className="sidebar-search-input"
                  />
                </div>
                <textarea
                  rows={3}
                  className="ai-textarea"
                  value={aiQuestion}
                  onChange={(e) => setAiQuestion(e.target.value)}
                />
                <div className="ai-actions">
                  <button type="submit" className="animate-btn" disabled={aiLoading}>
                    <Send size={14} />
                    <span>{aiLoading ? 'Synthesizing…' : 'Analyze Grounded Digest'}</span>
                  </button>
                  <span className="kpi-sub">Digest size: {compactDigest.length} bytes</span>
                </div>
              </form>

              {aiError && <div className="refresh-banner err" style={{ marginTop: 12 }}>{aiError}</div>}
              {aiResponse && (
                <div className="ai-answer-box">
                  <pre>{aiResponse}</pre>
                </div>
              )}

              <details style={{ marginTop: 12 }}>
                <summary className="kpi-sub" style={{ cursor: 'pointer' }}>
                  Inspect compact JSON digest sent to AI
                </summary>
                <pre className="digest-pre">{compactDigest}</pre>
              </details>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
