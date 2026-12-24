const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];

function numericDate(year: string, month: string, day: string): string {
  return `${day.padStart(2, '0')}-${month.padStart(2, '0')}-${year}`;
}

/** Format complete calendar dates for display. Leave month and quarter labels as supplied. */
export function formatDisplayDate(value: string | number | Date | null | undefined): string {
  if (value == null || value === '') return '—';
  if (typeof value !== 'string') {
    const date = typeof value === 'number' ? new Date(value) : value;
    return Number.isFinite(date.getTime()) ? formatDisplayDate(date.toISOString()) : '—';
  }
  const iso = /^(\d{4})-(\d{2})-(\d{2})(?:$|T| )/.exec(value);
  if (iso) return numericDate(iso[1], iso[2], iso[3]);
  const named = /^(\d{1,2})(?:st|nd|rd|th)?[ -]+([a-z]{3,9})[ -]+(\d{4})$/i.exec(value);
  const month = named ? MONTHS.indexOf(named[2].slice(0, 3).toLowerCase()) : -1;
  return named && month >= 0 ? numericDate(named[3], String(month + 1), named[1]) : value;
}

export function formatDatesInText(text: string): string {
  return text.replace(/\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}(?:st|nd|rd|th)?[ -]+[A-Za-z]{3,9}[ -]+\d{4})\b/g,
    (value) => formatDisplayDate(value));
}

/** Convert a timestamp to the calendar day in the display timezone. */
export function formatDateInTimeZone(value: string, timeZone: string): string {
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDisplayDate(value);
  const timestamp = new Date(value);
  if (!Number.isFinite(timestamp.getTime())) return '—';
  return new Intl.DateTimeFormat('en-GB', {
    day: '2-digit', month: '2-digit', year: 'numeric', timeZone,
  }).format(timestamp).replaceAll('/', '-');
}
