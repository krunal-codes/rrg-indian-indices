export interface DvmScore {
  symbol: string;
  durability: number | null;
  valuation: number | null;
  momentum: number | null;
  sourceUrl: string;
  fetchedAt: string;
  scoreAsOf: null;
  status: 'available' | 'partial' | 'unavailable' | 'blocked';
  lastAttemptStatus: string;
  lastAttemptAt: string;
  error: string | null;
}

export function dvmStatus(row?: DvmScore, now = Date.now()): string {
  if (!row || row.status === 'unavailable') return 'Unavailable';
  if (row.status === 'blocked') return 'Blocked';
  const fetched = Date.parse(row.fetchedAt);
  if (!Number.isFinite(fetched) || fetched > now + 300000 || now - fetched > 36 * 3600000
      || row.lastAttemptStatus !== row.status) return 'Stale';
  return row.status === 'partial' ? 'Partial' : 'Retrieved';
}

export function dvmDate(row?: DvmScore): string {
  if (!row || !Number.isFinite(Date.parse(row.fetchedAt))) return '';
  return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', timeZone: 'Asia/Kolkata' }).format(new Date(row.fetchedAt));
}

export type DvmMetric = 'durability' | 'valuation' | 'momentum';
// Trendlyne /score-details/: the upper cutoff itself stays neutral.
export function dvmGrade(metric:DvmMetric, value:number|null|undefined): 'good'|'neutral'|'low'|'unavailable' {
  if(value==null || !Number.isFinite(value) || value<0 || value>100)return 'unavailable';
  const lower=metric==='durability'?35:30;
  const upper=metric==='durability'?55:metric==='valuation'?50:59;
  return value<lower?'low':value>upper?'good':'neutral';
}
