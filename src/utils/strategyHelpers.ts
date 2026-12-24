import { formatDisplayDate, formatDatesInText } from '../data/displayDate.ts';
import type { BandhanStockRow, StrategyStatus, VlrtStockRow } from '../types/strategy';

export const STATUS_META: Record<
  StrategyStatus,
  { label: string; shortIcon: string; className: string }
> = {
  ENTRY_SIGNAL: { label: 'Entry Signal', shortIcon: '▲', className: 'st-entry' },
  WATCH: { label: 'Watchlist', shortIcon: '◎', className: 'st-watch' },
  HOLD: { label: 'Hold', shortIcon: '●', className: 'st-hold' },
  EXIT_PENDING: { label: 'Exit Pending', shortIcon: '▼', className: 'st-exit' },
  AWAITING_VALUATION: { label: 'Awaiting Valuation', shortIcon: '◷', className: 'st-incomplete' },
  DATA_INCOMPLETE: { label: 'Incomplete', shortIcon: '?', className: 'st-incomplete' },
  NOT_ELIGIBLE: { label: 'Not Eligible', shortIcon: '—', className: 'st-ineligible' },
};

export function sanitizeCsvCell(value: unknown): string {
  const s = value === null || value === undefined ? '' : String(value);
  const needsQuote = /[",\n\r]/.test(s);
  const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
  return needsQuote || safe !== s ? `"${safe.replace(/"/g, '""')}"` : safe;
}

export function buildVlrtCsv(rows: VlrtStockRow[]): string {
  const headers = [
    'Symbol', 'Name', 'Sector', 'Status', 'Score', 'V', 'L', 'R', 'T',
    'Valuation Multiple Type', 'Valuation Multiple', 'Valuation Peer Group', 'Valuation Peer Count',
    'Own 5Y PE Cheapness Rank', 'Own 5Y PE Valid Months', 'Latest Chart PE', 'Latest Chart PE Date',
    'Priority', 'RRG Grouping', 'RRG Group', 'Stage', 'Price (INR)', 'SMA200 (INR)',
    'Dist SMA200 %', 'Market Cap (INR crore)', 'Median Trading Value (INR crore)', 'RS12', 'Accel',
    'Last Signal Date', 'Latest Q', 'Trigger', 'Trigger Date', 'Confirmations', 'Failed Checks', 'Missing Fields', 'Valuation Checked On', 'Valuation Financial Period',
  ];
  const lines = [headers.join(',')];
  for (const r of rows) {
    lines.push(
      [
        r.symbol, r.name, r.sector, r.status, r.score ?? '', r.vScore ?? '',
        r.lScore ?? '', r.rScore ?? '', r.tScore ?? '',
        r.valMetric, r.valMultiple ?? '', r.valPeerScope, r.valPeerCount ?? '',
        r.fiveYearPe?.cheapness ?? '', r.fiveYearPe?.count ?? '', r.fiveYearPe?.latestPe ?? '',
        r.fiveYearPe?.latestOn ? formatDisplayDate(r.fiveYearPe.latestOn) : '', r.priority,
        r.rrgGrouping, r.rrgGroupName, r.stageLabel, r.price, r.sma200 ?? '',
        r.distSma200Pct ?? '', r.marketCapCr ?? '', r.medTradedValCr ?? '',
        r.rs12 ?? '', r.acceleration ?? '', r.lastSignalDate ? formatDisplayDate(r.lastSignalDate) : '',
        r.latestQuarterPeriod ?? '', formatDatesInText(r.liveSignal?.trigger?.text ?? ''),
        r.liveSignal?.trigger?.asOf ? formatDisplayDate(r.liveSignal.trigger.asOf) : '',
        r.liveSignal?.confirmations.map((item) => `${formatDatesInText(item.text)} (${formatDisplayDate(item.asOf)})`).join(' · ') ?? '',
        r.failedChecks.join('; '),
        r.missingFields.join('; '),
        r.valuationReview?.checkedOn ? formatDisplayDate(r.valuationReview.checkedOn) : '',
        r.valuationReview?.financialPeriod ? formatDisplayDate(r.valuationReview.financialPeriod) : '',
      ]
        .map(sanitizeCsvCell)
        .join(','),
    );
  }
  return lines.join('\n');
}

export function buildBandhanCsv(rows: BandhanStockRow[]): string {
  const headers = [
    'Symbol', 'Name', 'Sector', 'Status', 'Routes', 'Quality Score',
    'Quality Tier', 'Rank Score', 'Stage', 'Price', 'SMA200', 'Dist SMA200 %',
    'Market Cap Cr', 'Base 4Y Multiple', 'Base CAGR %', 'Bear 4Y Multiple',
    'Bull 4Y Multiple', 'Last Signal Date', 'Failed Checks', 'Missing Fields',
  ];
  const lines = [headers.join(',')];
  for (const r of rows) {
    lines.push(
      [
        r.symbol, r.name, r.sector, r.status, r.routes.join(' | '),
        r.qualityScore ?? '', r.qualityTier, r.score ?? '', r.stageLabel,
        r.price, r.sma200 ?? '', r.distSma200Pct ?? '', r.marketCapCr ?? '',
        r.scenarios4y.base?.priceMultiple4y ?? '',
        r.scenarios4y.base?.expectedCagrPct ?? '',
        r.scenarios4y.bear?.priceMultiple4y ?? '',
        r.scenarios4y.bull?.priceMultiple4y ?? '',
        r.lastSignalDate ? formatDisplayDate(r.lastSignalDate) : '', r.failedChecks.join('; '), r.missingFields.join('; '),
      ]
        .map(sanitizeCsvCell)
        .join(','),
    );
  }
  return lines.join('\n');
}

export function downloadCsv(filename: string, content: string): void {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function formatInrCr(amountInr: number): string {
  const cr = amountInr / 1e7;
  if (Math.abs(cr) >= 1.0) return `INR ${cr.toLocaleString('en-IN', { maximumFractionDigits: 2 })} crore`;
  const lakhs = amountInr / 1e5;
  if (Math.abs(lakhs) >= 1.0) return `INR ${lakhs.toLocaleString('en-IN', { maximumFractionDigits: 2 })} lakh`;
  return formatInr(amountInr);
}

export function formatInr(amount: number): string {
  return `INR ${amount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

const VLRT_MISSING_LABELS: Record<string, string> = {
  screener_snapshot_unavailable: 'Consolidated Screener.in data',
  'consolidated_statements_unavailable (found standalone)': 'Consolidated financial statements',
  median60dTradedValCr: 'Median daily trading value',
  qSalesYoyPct: 'Quarterly sales growth',
  qPatYoyPct: 'Quarterly profit growth',
  interestCoverage: 'Interest coverage',
  'L (RVOL/ValueTrend)': 'Trading volume or trading value history',
  'T (RS12/Acceleration)': 'Weekly stock performance versus the index',
};

export function vlrtMissingLabel(field: string): string {
  const limitedHistory = /^V \(Only (\d+) valid multiple obs \(<(\d+)\)\)$/.exec(field);
  if (limitedHistory) return `Valuation history has ${limitedHistory[1]} months. Needs ${limitedHistory[2]}.`;
  if (field === 'V (Missing consolidated Screener history)') return 'Consolidated valuation history from Screener.in';
  if (field === 'V (Current multiple or valuation peers unavailable)') return 'Current valuation or comparable stocks';
  if (field.startsWith('V (')) return `Valuation data · ${field.slice(3, -1)}`;
  return VLRT_MISSING_LABELS[field] ?? field;
}
