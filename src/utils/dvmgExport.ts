import { formatDisplayDate } from '../data/displayDate.ts';

export interface ExportStock {
  symbol: string; name: string; model: string; market_cap_cr: number | null;
  annual_revenue_cr: number | null; queue: string; patterns: string[];
  scores: Record<string, { value: number | null; coverage: number; status: string }>;
  selection?: { status: string; candidate: boolean; exclusions: { explanation: string }[]; review_reasons: { explanation: string }[] };
}

function cell(value: string | number | null | undefined): string {
  let text = value == null ? '' : String(value);
  // A company name or source note must never become a spreadsheet formula.
  if (typeof value === 'string' && /^[\s]*[=+\-@]/.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"', '""') + '"';
}

export function dvmgCsv(stocks: ExportStock[], asOf: string): string {
  const headers = ['Evaluation date', 'Symbol', 'Company', 'Accounting model', 'Market cap INR cr', 'Annual revenue/income INR cr', 'Risk decision', 'Upside candidate', ...['D', 'V', 'M', 'G'].flatMap(f => [f, f + ' coverage', f + ' status']), 'Discovery routes', 'Exclusion reasons', 'Review reasons'];
  const rows = stocks.map(s => [formatDisplayDate(asOf), s.symbol, s.name, s.model, s.market_cap_cr, s.annual_revenue_cr,
    s.selection?.status ?? 'unreviewed', s.selection?.candidate ? 'Yes' : 'No',
    ...['D', 'V', 'M', 'G'].flatMap(f => [s.scores[f].value, s.scores[f].coverage, s.scores[f].status]),
    s.patterns.join('; '), s.selection?.exclusions.map(r => r.explanation).join('; '), s.selection?.review_reasons.map(r => r.explanation).join('; ')]);
  return '\uFEFF' + [headers, ...rows].map(row => row.map(cell).join(',')).join('\r\n');
}
