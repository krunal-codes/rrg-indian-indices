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
    'Priority', 'RRG Grouping', 'RRG Group', 'Stage', 'Price', 'SMA200',
    'Dist SMA200 %', 'Market Cap Cr', 'Med Val Cr', 'RS12', 'Accel',
    'Last Signal Date', 'Latest Q', 'Trigger', 'Trigger Date', 'Confirmations', 'Failed Checks', 'Missing Fields',
  ];
  const lines = [headers.join(',')];
  for (const r of rows) {
    lines.push(
      [
        r.symbol, r.name, r.sector, r.status, r.score ?? '', r.vScore ?? '',
        r.lScore ?? '', r.rScore ?? '', r.tScore ?? '', r.priority,
        r.rrgGrouping, r.rrgGroupName, r.stageLabel, r.price, r.sma200 ?? '',
        r.distSma200Pct ?? '', r.marketCapCr ?? '', r.medTradedValCr ?? '',
        r.rs12 ?? '', r.acceleration ?? '', r.lastSignalDate,
        r.latestQuarterPeriod ?? '', r.liveSignal?.trigger?.text ?? '',
        r.liveSignal?.trigger?.asOf ?? '',
        r.liveSignal?.confirmations.map((item) => `${item.text} (${item.asOf})`).join(' · ') ?? '',
        r.failedChecks.join('; '),
        r.missingFields.join('; '),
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
        r.lastSignalDate, r.failedChecks.join('; '), r.missingFields.join('; '),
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
  if (Math.abs(cr) >= 1.0) return `₹${cr.toFixed(2)} Cr`;
  const lakhs = amountInr / 1e5;
  return `₹${lakhs.toFixed(2)} L`;
}
