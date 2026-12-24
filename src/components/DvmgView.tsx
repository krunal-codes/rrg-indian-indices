import { formatDisplayDate } from '../data/displayDate';
import { useEffect, useMemo, useRef, useState } from 'react';
import { readApiJson } from '../data/apiResponse';
import './DvmgView.css';
import { SaveStockButton } from './SaveStockButton';
import { dvmgCsv } from '../utils/dvmgExport';

type Factor = 'D' | 'V' | 'M' | 'G';
const factors: Factor[] = ['D', 'V', 'M', 'G'];
const names = { D: 'Durability', V: 'Valuation', M: 'Momentum', G: 'Growth' };
interface Feature {
  previous_value?: number | null; current_value?: number | null; previous_period_end?: string | null;
  comparability_source_url?: string; comparability_observed_date?: string; reporting_basis?: string; scope_note?: string; measurement_basis?: string; extraction_method?: string;
  key: string; value: number | null; reported_value?: number | null; unit: string; family: string; formula: string;
  benchmark?: string; benchmark_basis?: string; direction: string; weight: number; percentile: number | null;
  weighted_contribution: number | null; reference_universe: string; reference_size: number;
  eligible_reference_size: number; source?: string; source_url?: string;
  period_end?: string; announcement_date?: string | null; status?: string; reason?: string;
  historical_median?: number | null; historical_basis?: string; industry_median?: number | null;
}
interface Score { reference_warning?: string | null; classification?: string | null; value: number | null; partial_value: number | null; status: string; coverage: number; reasons: string[]; features: Feature[]; family_contributions: Record<string, number> }
interface Stock {
  ownership_context?: {source: string; source_url: string; observed_at?: string; flagged_pledge_pct: number | null; flagged_promoter_change_pp: number | null; source_notes: string[]; interpretation: string};
  selection?: {status: 'retain' | 'review' | 'exclude'; candidate: boolean; upside_routes: string[]; interpretation: string; exclusions: RiskReason[]; review_reasons: RiskReason[]; timing_notes: RiskReason[]};
  business_industry?: string;
  lender_input_coverage?: {status: string; reason?: string | null; statement_basis: string; annual_endpoints: string[]; source_history_clipped: boolean; missing_fields: string[]; source_stale?: boolean; regulatory_scope_notes?: string[]; note: string};
  discovery_signals?: Record<string, {status: string; value: boolean | null; note: string}>;
  symbol: string; name: string; model: string; industry: string;
  market_cap_cr: number | null; market_cap_cr_as_of: string; annual_revenue_cr: number | null;
  annual_revenue_cr_as_of: string; annual_definition: string; statement_basis: string;
  technical_context?: {stage: string | null; stock_rrg: string | null; stage_as_of: string; stage_freshness: string; above_sma200: boolean | null; ath_bucket: string | null; ath_as_of: string; ath_freshness: string; ath_status: string; sector_rrg_status: string; source: string};
  features: Record<string, {previous_value?: number | null; current_value?: number | null; previous_period_end?: string | null; value?: number | null; status?: string; source?: string; period_end?: string; source_formula?: string}>;
  queue: string; patterns: string[]; borderline_patterns: string[]; warnings: string[];
  eligibility: { status: string; reasons: string[] }; scores: Record<Factor, Score>;
  qualification_requirements: { pattern: string; signals?: {key: string; status: string}[]; requirements: { score: string; required: number; actual: number | null; gap: number | null }[] }[];
}
interface Payload {
  selection_counts?: Record<string, number>; risk_policy?: Record<string, number | string>;
  source_policy?: {allowed: string[]; universe_metadata: string; acquisition_complete: boolean};
  methodology_config?: {features: Record<string, {formula: string; weight: number; family: string}>};
  universe: string; as_of: string; source_as_of: string; model_version: string;
  freshness_policy?: {max_snapshot_age_days:number}; reference_note: string; population_complete: boolean; counts: { total: number; eligibility: Record<string, number>; queues: Record<string, number>; standard_scores: Record<Factor, number> };
  limitations: string[]; active_patterns: string[]; deferred_patterns: string[]; stocks: Stock[];
}
interface RiskReason {rule: string; explanation: string; evidence: Record<string, number>}
const label = (s: string) => s.replaceAll('_', ' ');
const numeric = (n: number | null | undefined, digits = 1) => n == null ? 'Unavailable' : n.toLocaleString('en-IN', { maximumFractionDigits: digits });
const grade = (n: number | null) => n == null ? 'missing' : n >= 70 ? 'strong' : n >= 60 ? 'above-average' : n >= 40 ? 'average' : 'weak';
const decisionName = (status: string) => status === 'retain' ? 'Retained for research' : status === 'exclude' ? 'Excluded by rules' : 'Needs review';

export function DvmgView() {
  const [revision, setRevision] = useState(0);
  const [payload, setPayload] = useState<Payload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const pageSize = 50;
  const [search, setSearch] = useState('');
  const [queue, setQueue] = useState('all');
  const [pattern, setPattern] = useState('all');
  const [model, setModel] = useState('all');
  const [decision, setDecision] = useState('all');
  const [cap, setCap] = useState('');
  const [minimum, setMinimum] = useState<Record<Factor, string>>({ D: '', V: '', M: '', G: '' });
  const [sort, setSort] = useState<Factor | 'symbol' | 'market_cap_cr'>('market_cap_cr');
  const [ascending, setAscending] = useState(false);
  const [selected, setSelected] = useState<{ stock: Stock; factor: Factor } | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    void fetch('/api/india/dvmg', { signal: controller.signal }).then(async response => {
      const body = await readApiJson(response);
      if (!response.ok || !body.ok || !body.payload?.stocks) throw new Error(body.error || 'DVMG snapshot unavailable');
      setPayload(body.payload);
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); });
    return () => controller.abort();
  }, [revision]);
  useEffect(() => { if (selected) dialog.current?.showModal(); }, [selected]);
  const rows = useMemo(() => {
    return (payload?.stocks ?? []).filter(stock => {
      return `${stock.symbol} ${stock.name}`.toLowerCase().includes(search.toLowerCase())
        && (queue === 'all' || stock.queue === queue)
        && (pattern === 'all' || stock.patterns.includes(pattern))
        && (model === 'all' || stock.model === model)
        && (decision === 'all' || (decision === 'candidates' ? stock.selection?.candidate : stock.selection?.status === decision))
        && (!cap || (stock.market_cap_cr != null && stock.market_cap_cr >= Number(cap)))
        && factors.every(factor => minimum[factor] === '' || (stock.scores[factor].value != null && stock.scores[factor].value! >= Number(minimum[factor])));
    }).sort((a, b) => {
      const av = sort === 'symbol' ? a.symbol : sort === 'market_cap_cr' ? a.market_cap_cr : a.scores[sort].value;
      const bv = sort === 'symbol' ? b.symbol : sort === 'market_cap_cr' ? b.market_cap_cr : b.scores[sort].value;
      if (av == null) return bv == null ? a.symbol.localeCompare(b.symbol) : 1;
      if (bv == null) return -1;
      return (typeof av === 'string' ? av.localeCompare(String(bv)) : av - Number(bv)) * (ascending ? 1 : -1);
    });
  }, [payload, search, queue, pattern, model, decision, cap, minimum, sort, ascending]);
  useEffect(() => setPage(0), [search, queue, pattern, model, decision, cap, minimum, sort, ascending]);
  const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
  const activePage = Math.min(page, pageCount - 1);
  const visibleRows = rows.slice(activePage * pageSize, (activePage + 1) * pageSize);
  if (error) return <main className="dvmg-view"><h1>DVMG Research</h1><p role="alert">{error}</p><p>Financial scores require a saved source snapshot. No substitute values are displayed.</p></main>;
  if (!payload) return <main className="dvmg-view" aria-busy="true">Loading current DVMG research…</main>;
  const staleSnapshot = Date.now() - Date.parse(payload.as_of + 'T00:00:00Z') > (payload.freshness_policy?.max_snapshot_age_days ?? 7) * 86400000;
  const selectedScore = selected && selected.stock.scores[selected.factor];
  const exportCsv = () => {
    const url = URL.createObjectURL(new Blob([dvmgCsv(rows, payload.as_of)], {type:'text/csv;charset=utf-8'}));
    const link = document.createElement('a'); link.href = url; link.download = `dvmg-${formatDisplayDate(payload.as_of)}-${decision}.csv`; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const resetFilters = () => { setSearch(''); setQueue('all'); setPattern('all'); setModel('all'); setDecision('all'); setCap(''); setMinimum({D:'',V:'',M:'',G:''}); };
  return <main className="dvmg-view">
    <header className="dvmg-heading"><div><div className="dvmg-eyebrow">DVMG · DOWNSIDE-FIRST RESEARCH · {payload.model_version}</div><h1>Filter financial risk. Keep the upside.</h1><p>Four independent scores. Explicit risk decisions. Evidence behind every result.</p></div><div className="dvmg-stamp">{payload.universe}<br />Quote ratios: {formatDisplayDate(payload.source_as_of)}<br />Evaluation: {formatDisplayDate(payload.as_of)}<br /><button onClick={() => setRevision(r => r + 1)}>Reload saved snapshot</button></div></header>
    <div className="dvmg-notice"><strong>Provisional methodology.</strong> Scores describe relative factor strength, not the probability of becoming a multibagger. This bounded universe is not an all-India ranking. Price and financial reporting dates are shown in each explanation.</div>
    {staleSnapshot && <div className="dvmg-notice"><strong>Stale saved snapshot.</strong> Scores are dated {formatDisplayDate(payload.as_of)}; fresh source acquisition and a verified rebuild are required.</div>}
    {!payload.population_complete && <div className="dvmg-notice"><strong>Provisional reference population.</strong> {payload.reference_note}</div>}
    {payload.source_policy && <p className="dvmg-source-line">Data: {payload.source_policy.allowed.join(' + ')} · Current snapshots · No backtesting · Price and financial periods can differ</p>}
    {payload.selection_counts && <><section className="dvmg-decisions" aria-label="Risk decisions">{[
      ['candidates','Upside candidates',payload.selection_counts.candidates,'Retained by risk checks and matched a discovery route'],
      ['retain','Retained for research',payload.selection_counts.retain,'No configured financial exclusion or review trigger detected'],
      ['review','Needs review',payload.selection_counts.review,'Risk flags, incomplete evidence or unsupported accounting inputs'],
      ['exclude','Excluded by rules',payload.selection_counts.exclude,'Failed eligibility or explicit severe financial-risk combinations']
    ].map(([key,title,count,description]) => <button key={key} className={`dvmg-decision-card ${decision === key ? 'active' : ''}`} aria-pressed={decision === key} onClick={() => setDecision(decision === key ? 'all' : String(key))}><strong>{count}</strong><span>{title}</span><small>{description}</small></button>)}</section><p className="dvmg-risk-note">Retained does not mean safe or a buy recommendation. Weak momentum alone does not exclude a business. Unknown evidence stays in review.</p></>}
    <section className="dvmg-stats" aria-label="Universe coverage"><div><strong>{payload.counts.total}</strong><span>Universe records inspected</span></div><div><strong>{payload.counts.eligibility.eligible ?? 0}</strong><span>Meet ₹500 cr / ₹100 cr gates</span></div><div><strong>{payload.counts.queues.primary ?? 0}</strong><span>Discovery routes before risk review</span></div><div><strong>{payload.counts.queues.insufficient_data ?? 0}</strong><span>Missing score inputs</span></div></section>
    <section className="dvmg-filters" aria-label="Research filters">
      <label>Company<input aria-label="Search DVMG companies" placeholder="Name or symbol" value={search} onChange={e => setSearch(e.target.value)} /></label>
      <label>Research queue<select value={queue} onChange={e => setQueue(e.target.value)}><option value="all">All companies</option>{['primary', 'borderline', 'insufficient_data', 'not_shortlisted', 'not_eligible'].map(q => <option key={q} value={q}>{label(q)} ({payload.counts.queues[q] ?? 0})</option>)}</select></label>
      <label>Discovery pattern<select value={pattern} onChange={e => setPattern(e.target.value)}><option value="all">All patterns</option>{payload.active_patterns.map(p => <option key={p} value={p}>{label(p)}</option>)}</select></label>
      <label>Accounting model<select value={model} onChange={e => setModel(e.target.value)}><option value="all">All models</option>{[...new Set(payload.stocks.map(s => s.model))].sort().map(m => <option key={m} value={m}>{label(m)}</option>)}</select></label>
      {payload.selection_counts && <label>Risk decision<select value={decision} onChange={e => setDecision(e.target.value)}><option value="all">All decisions</option><option value="candidates">Upside candidates</option><option value="retain">Retained for research</option><option value="review">Needs review</option><option value="exclude">Excluded by rules</option></select></label>}
      <label>Minimum market cap · ₹ cr<input type="number" min="500" value={cap} placeholder="500" onChange={e => setCap(e.target.value)} /></label>
      {factors.map(f => <label key={f}>{names[f]} ≥<input type="number" min="0" max="100" aria-label={`Minimum ${names[f]}`} value={minimum[f]} placeholder="Any" onChange={e => setMinimum(previous => ({ ...previous, [f]: e.target.value }))} /></label>)}
    </section>
    <div className="dvmg-table-heading"><p>{rows.length} companies shown · filters preserve the saved reference percentiles</p><button onClick={resetFilters}>Reset filters</button><button onClick={exportCsv} disabled={!rows.length}>Export filtered CSV</button><label>Sort by <select aria-label="Sort DVMG companies" value={sort} onChange={e => setSort(e.target.value as typeof sort)}><option value="symbol">Company</option><option value="market_cap_cr">Market cap</option>{factors.map(f => <option key={f} value={f}>{names[f]}</option>)}</select></label><button onClick={() => setAscending(a => !a)}>{ascending ? 'Ascending ↑' : 'Descending ↓'}</button></div>
    <div className="dvmg-table-wrap"><table><thead><tr><th>Company / model</th><th>Market cap<br />₹ crore</th><th>Annual revenue / income<br />₹ crore</th><th>Data confidence</th>{factors.map(f => <th key={f}>{names[f]}<small>{payload.counts.standard_scores[f]} published scores</small></th>)}<th>Research route</th></tr></thead><tbody>{visibleRows.map(stock => <tr key={stock.symbol}><td><button className="dvmg-company" onClick={() => setSelected({ stock, factor: 'D' })}>{stock.symbol}</button> <SaveStockButton symbol={stock.symbol} /><span>{stock.name}</span><small>{label(stock.model)} · {stock.industry || 'Industry unavailable'}</small>{stock.selection && <><button className={`dvmg-risk-badge ${stock.selection.status}`} onClick={() => setSelected({stock, factor:'D'})} aria-label={`Explain ${stock.symbol} risk decision`}>{decisionName(stock.selection.status)}</button><small>{stock.selection.exclusions[0]?.explanation || stock.selection.review_reasons[0]?.explanation || (stock.selection.candidate ? 'Matched an upside discovery route' : 'No configured risk trigger detected')}</small></>}</td><td>{numeric(stock.market_cap_cr, 0)}<small>{formatDisplayDate(stock.market_cap_cr_as_of)}</small></td><td>{numeric(stock.annual_revenue_cr, 0)}<small>{formatDisplayDate(stock.annual_revenue_cr_as_of)}</small></td><td>Partial source verification<small>Feature coverage shown for each score</small></td>{factors.map(f => { const score = stock.scores[f]; return <td key={f}><button className={`dvmg-factor ${grade(score.value)}`} onClick={() => setSelected({ stock, factor: f })} aria-label={`Explain ${stock.symbol} ${names[f]}`}><strong>{score.value == null ? '—' : numeric(score.value)}</strong><small>{score.value == null && score.partial_value != null ? `Partial ${numeric(score.partial_value)}` : score.classification || label(score.status)}</small></button><small>{Math.round(score.coverage * 100)}% coverage</small></td>; })}<td><span className="dvmg-queue">{label(stock.queue)}</span><small>{stock.patterns.map(label).join(' · ') || stock.eligibility.reasons.join('; ') || 'Open explanation for missing inputs and qualification requirements'}</small></td></tr>)}</tbody></table>{rows.length === 0 && <p className="dvmg-empty">No companies match these filters. Unavailable scores are excluded only when you set a minimum for that factor.</p>}</div>
    {pageCount > 1 && <nav className="dvmg-pagination" aria-label="DVMG table pages"><button disabled={activePage === 0} onClick={() => setPage(p => Math.max(0, p - 1))}>Previous</button><span>Page {activePage + 1} of {pageCount} · {pageSize} rows per page</span><button disabled={activePage + 1 >= pageCount} onClick={() => setPage(p => p + 1)}>Next</button></nav>}
    <details className="dvmg-limitations"><summary>Data limitations and unavailable discovery routes</summary>{payload.limitations.map(text => <p key={text}>{text}</p>)}<p>Pending routes: {payload.deferred_patterns.map(label).join(', ')}. Reliable business signals and specialized accounting inputs are still required. Score changes are unavailable until comparable dated snapshots exist.</p></details>
    {payload.risk_policy && <details className="dvmg-limitations"><summary>Risk rules and methodology</summary><p>Exclude only on a failed eligibility gate, nonpositive industrial equity, high leverage with interest-cover stress, or persistent losses/cash-profit mismatch combined with leverage. Other concerns go to review. These thresholds are research hypotheses and have not been backtested.</p><table><thead><tr><th>Rule parameter</th><th>Configured value</th></tr></thead><tbody>{Object.entries(payload.risk_policy).filter(([,v]) => typeof v === 'number').map(([key,value]) => <tr key={key}><td>{label(key)}</td><td>{value}</td></tr>)}</tbody></table><p>Each score explanation shows its formula, weight, available reference size and dated source. Three-year and five-year valuation comparisons use fiscal-year-end observations. Financial risk gaps do not receive industrial substitutes. Position sizing, diversification and exits remain necessary outside this stock-selection screen.</p></details>}
    <dialog ref={dialog} className="dvmg-dialog" onClose={() => setSelected(null)}>
      {selected && selectedScore && <><header><div><h2>{selected.stock.symbol} · {names[selected.factor]}</h2><p>{selectedScore.value == null ? `Standard score unavailable${selectedScore.partial_value != null ? ` · partial ${numeric(selectedScore.partial_value)}` : ''}` : `${numeric(selectedScore.value)} / 100`} · {Math.round(selectedScore.coverage * 100)}% applicable-weight coverage</p></div><button aria-label="Close score explanation" onClick={() => dialog.current?.close()}>Close ×</button></header>
      <p>{selected.stock.statement_basis}. {selected.stock.annual_definition}.</p>
      {selected.stock.selection && <section className="dvmg-selection-detail" aria-label="Company risk decision"><h3>{decisionName(selected.stock.selection.status)}{selected.stock.selection.candidate ? ' · Upside candidate' : ''}</h3>{selected.stock.selection.exclusions.map(r => <p key={r.rule}><strong>Exclusion:</strong> {r.explanation} {Object.entries(r.evidence).map(([k,v]) => `${label(k)}: ${numeric(v, 3)}`).join(' · ')}</p>)}{selected.stock.selection.review_reasons.map(r => <p key={r.rule}><strong>Review:</strong> {r.explanation} {Object.entries(r.evidence).map(([k,v]) => `${label(k)}: ${numeric(v, 3)}`).join(' · ')}</p>)}{selected.stock.selection.timing_notes.map(r => <p key={r.rule}><strong>Timing:</strong> {r.explanation}</p>)}<p>{selected.stock.selection.interpretation}</p></section>}
      {selectedScore.reference_warning && <div className="dvmg-notice">{selectedScore.reference_warning}</div>}
      <div className="dvmg-notice">{selectedScore.reasons.length ? selectedScore.reasons.join(' · ') : 'Percentile features weighted within their configured families. No combined DVMG score is calculated.'}</div>
      <div className="dvmg-table-wrap"><table><thead><tr><th>Feature / formula</th><th>Raw value</th><th>Direction / weight</th><th>Reference / size</th><th>Percentile / contribution</th><th>Source / reporting date</th></tr></thead><tbody>{selectedScore.features.map(feature => <tr key={feature.key}><td><strong>{label(feature.key)}</strong><small>{feature.family}</small><p>{feature.formula}</p></td><td>{numeric(feature.value, 4)}{feature.reported_value != null && feature.reported_value !== feature.value && <small>Reported {numeric(feature.reported_value, 4)} · {feature.value == null ? 'withheld' : 'scoring transform applied'}</small>}<small>{feature.unit}</small><small>{feature.reason}</small>{feature.historical_median != null && <small>Historical median {numeric(feature.historical_median)} · {feature.historical_basis}</small>}{feature.industry_median != null && <small>Industry median {numeric(feature.industry_median)}</small>}</td><td>{feature.direction} is better<small>{feature.weight}% configured weight</small></td><td>{feature.reference_universe}<small>{feature.reference_size} valid / {feature.eligible_reference_size} eligible</small></td><td>{numeric(feature.percentile)}<small>Contribution {numeric(feature.weighted_contribution, 2)} points</small></td><td>{feature.source_url ? <a href={feature.source_url} target="_blank" rel="noreferrer">{feature.source || 'Source'}</a> : feature.source || 'Unavailable'}<small>Period {feature.period_end ? formatDisplayDate(feature.period_end) : 'unavailable'}</small><small>Announcement {feature.announcement_date || 'unavailable'}</small><small>Basis {feature.reporting_basis || 'unavailable'}</small>{feature.measurement_basis && <small>{label(feature.measurement_basis)}</small>}{feature.extraction_method === 'reviewed_page_ocr' && <small>Scanned source · visually reviewed OCR</small>}{feature.scope_note && <small>{feature.scope_note}</small>}{feature.comparability_source_url && <small><a href={feature.comparability_source_url} target="_blank" rel="noreferrer">Issuer comparability disclosure</a> · reviewed {feature.comparability_observed_date}</small>}<small>{feature.status || 'missing'}</small>{feature.benchmark && <small>{feature.benchmark} · {feature.benchmark_basis}</small>}</td></tr>)}</tbody></table></div>
      {Object.keys(selectedScore.family_contributions).length > 0 && <p>Family contributions: {Object.entries(selectedScore.family_contributions).map(([family, contribution]) => `${label(family)} ${numeric(contribution, 2)}`).join(' · ')}.</p>}
      {selected.stock.ownership_context && <details><summary>Promoter and pledge review</summary><p>Explicitly flagged pledge: {selected.stock.ownership_context.flagged_pledge_pct == null ? 'Not established from this overview' : `${numeric(selected.stock.ownership_context.flagged_pledge_pct)}% of promoter holding`}. Flagged quarterly holding change: {selected.stock.ownership_context.flagged_promoter_change_pp == null ? 'Not established' : `${numeric(selected.stock.ownership_context.flagged_promoter_change_pp)} percentage points`}.</p>{selected.stock.ownership_context.source_notes.map(note => <p key={note}>{note}</p>)}<p>{selected.stock.ownership_context.interpretation}</p><p><a href={selected.stock.ownership_context.source_url} target="_blank" rel="noreferrer">{selected.stock.ownership_context.source}</a> · Observed {selected.stock.ownership_context.observed_at || 'Unavailable'}. Underlying filing date unavailable in this overview.</p></details>}
      {selected.stock.lender_input_coverage && <details><summary>Lender input coverage and accounting scope</summary><p>{label(selected.stock.lender_input_coverage.status)} · {selected.stock.lender_input_coverage.statement_basis} · {selected.stock.business_industry || label(selected.stock.model)}.</p><p>Annual endpoints: {selected.stock.lender_input_coverage.annual_endpoints.join(', ') || 'Unavailable'}. {selected.stock.lender_input_coverage.source_history_clipped ? 'Source history is clipped by the free plan. Three annual endpoints do not establish a three-year CAGR.' : ''}</p><p>Missing inputs: {selected.stock.lender_input_coverage.missing_fields.map(label).join(', ') || 'None in adapter coverage'}.</p><p>{selected.stock.lender_input_coverage.reason} {selected.stock.lender_input_coverage.note}</p>{selected.stock.lender_input_coverage.regulatory_scope_notes?.map((note, index) => <p key={index}>{note}</p>)}</details>}
      {selected.stock.technical_context && <details><summary>Independent technical context</summary><p>Stage: {selected.stock.technical_context.stage || 'Unavailable'} · Weekly stock RRG-style: {selected.stock.technical_context.stock_rrg || 'Unavailable'} · Above SMA200: {selected.stock.technical_context.above_sma200 == null ? 'Unavailable' : selected.stock.technical_context.above_sma200 ? 'Yes' : 'No'} · As of {formatDisplayDate(selected.stock.technical_context.stage_as_of)} · {selected.stock.technical_context.stage_freshness}.</p><p>ATH: {selected.stock.technical_context.ath_bucket ? label(selected.stock.technical_context.ath_bucket) : selected.stock.technical_context.ath_status} · As of {formatDisplayDate(selected.stock.technical_context.ath_as_of)} · {selected.stock.technical_context.ath_freshness}.</p><p>{selected.stock.technical_context.sector_rrg_status}. {selected.stock.technical_context.source}. These indicators do not alter D/V/M/G.</p></details>}
      <details><summary>Available raw metrics, including unscored inputs</summary><div className="dvmg-table-wrap"><table><thead><tr><th>Metric / status</th><th>Value</th><th>Period</th><th>Source / interpretation</th></tr></thead><tbody>{Object.entries(selected.stock.features).filter(([, feature]) => feature.value != null).map(([key, feature]) => <tr key={key}><td>{label(key)}<small>{feature.status}</small></td><td>{numeric(feature.value, 4)}{feature.previous_period_end && <small>{feature.previous_period_end}: {numeric(feature.previous_value, 4)} → {formatDisplayDate(feature.period_end)}: {numeric(feature.current_value, 4)}</small>}</td><td>{feature.period_end ? formatDisplayDate(feature.period_end) : 'Unavailable'}</td><td>{feature.source}<small>{feature.source_formula}</small></td></tr>)}</tbody></table></div></details>
      {selected.stock.discovery_signals && <details><summary>Source-backed discovery signals</summary>{Object.entries(selected.stock.discovery_signals).map(([key, signal]) => <p key={key}><strong>{label(key)}:</strong> {label(signal.status)}. {signal.note}</p>)}<p>Annual evidence uses adjacent comparable source periods. Emerging quality treats cash conversion as a separate observation. Stale Stage2 evidence cannot confirm a current route.</p></details>}
      <h3>Financial and data warnings</h3><ul>{selected.stock.warnings.map(w => <li key={w}>{w}</li>)}</ul>
      <details><summary>What would qualify this company for research?</summary>{selected.stock.eligibility.reasons.map(r => <p key={r}>{r}</p>)}{selected.stock.qualification_requirements.map(p => <p key={p.pattern}><strong>{label(p.pattern)}:</strong> {p.requirements.map(r => `${r.score} ≥ ${r.required} (current ${numeric(r.actual)}${r.gap != null && r.gap > 0 ? `, needs +${numeric(r.gap)}` : ''})`).join(' · ')}{p.signals?.map(signal => ` · ${label(signal.key)}: ${label(signal.status)}`).join('')}</p>)}</details>
      </>}
    </dialog>
  </main>;
}
