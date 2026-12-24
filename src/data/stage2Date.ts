import { formatDisplayDate } from './displayDate.ts';

export function formatStage2Date(value: string | number): string {
  const formatted = formatDisplayDate(value);
  return /^\d{2}-\d{2}-\d{4}$/.test(formatted) ? formatted : '—';
}
