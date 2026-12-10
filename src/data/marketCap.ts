export type MarketCapFilter = 'all' | 'under5000' | '5000to20000' | '20000to100000' | 'over100000' | 'unavailable';
export const marketCapOptions: Array<{ value: MarketCapFilter; label: string }> = [
  { value: 'all', label: 'All sizes' },
  { value: 'under5000', label: 'Under ₹5,000 Cr' },
  { value: '5000to20000', label: '₹5,000–20,000 Cr' },
  { value: '20000to100000', label: '₹20,000–1,00,000 Cr' },
  { value: 'over100000', label: '₹1,00,000 Cr and above' },
  { value: 'unavailable', label: 'Unavailable' },
];
export function matchesMarketCap(value: number | null | undefined, filter: MarketCapFilter): boolean {
  if (filter === 'all') return true;
  const valid = typeof value === 'number' && Number.isFinite(value) && value > 0;
  if (filter === 'unavailable') return !valid;
  if (!valid) return false;
  switch (filter) {
    case 'under5000': return value < 5000;
    case '5000to20000': return value >= 5000 && value < 20000;
    case '20000to100000': return value >= 20000 && value < 100000;
    case 'over100000': return value >= 100000;
  }
}
