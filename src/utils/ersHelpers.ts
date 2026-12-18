import type { ErsFilterState, ErsStockRow } from '../types/ers';

export const DEFAULT_ERS_FILTERS: ErsFilterState = {
  search: '',
  screener: 'all',
  category: 'ALL',
  stage: 'ALL',
  sector: 'ALL',
  industry: 'ALL',
  subIndustry: 'ALL',
  classificationAvailability: 'all',
  minMcapCr: '',
  maxMcapCr: '',
  minErs: '',
  maxErs: '',
  minRsScore: '',
  maxRsScore: '',
  minAccelScore: '',
  maxAccelScore: '',
  minRawRs: '',
  maxRawRs: '',
  minWeightedAccel: '',
  maxWeightedAccel: '',
  minErsChg1w: '',
  minErsChg4w: '',
  minLiquidityCr: '',
  above200DmaOnly: false,
  minDist200Dma: '',
  maxDist200Dma: '',
  highErsThreshold: 80,
};

function numOrNull(raw: string): number | null {
  const t = raw.trim();
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

export function filterErsStocks(rows: ErsStockRow[], f: ErsFilterState): ErsStockRow[] {
  const q = f.search.trim().toLowerCase();
  const minMcap = numOrNull(f.minMcapCr);
  const maxMcap = numOrNull(f.maxMcapCr);
  const minErs = numOrNull(f.minErs);
  const maxErs = numOrNull(f.maxErs);
  const minRs = numOrNull(f.minRsScore);
  const maxRs = numOrNull(f.maxRsScore);
  const minAc = numOrNull(f.minAccelScore);
  const maxAc = numOrNull(f.maxAccelScore);
  const minRawRs = numOrNull(f.minRawRs);
  const maxRawRs = numOrNull(f.maxRawRs);
  const minWa = numOrNull(f.minWeightedAccel);
  const maxWa = numOrNull(f.maxWeightedAccel);
  const min1w = numOrNull(f.minErsChg1w);
  const min4w = numOrNull(f.minErsChg4w);
  const minLiq = numOrNull(f.minLiquidityCr);
  const minDist = numOrNull(f.minDist200Dma);
  const maxDist = numOrNull(f.maxDist200Dma);

  const filtered = rows.filter((r) => {
    if (q) {
      const hay = `${r.symbol} ${r.name} ${r.sector} ${r.industry} ${r.subIndustry}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }

    // Quick screener gates
    if (f.screener === 'emerging-leaders') {
      if (!(r.rawRs12w > 0 && r.weightedAccel > 0 && r.ersScore >= f.highErsThreshold)) return false;
    } else if (f.screener === 'early-recovery') {
      if (!(r.rawRs12w < 0 && r.weightedAccel > 0)) return false;
    } else if (f.screener === 'pre-stage2') {
      if (r.stage !== 'Pre-Stage 2') return false;
    } else if (f.screener === 'early-stage2') {
      if (r.stage !== 'Early Stage 2') return false;
    } else if (f.screener === 'unclassified') {
      if (r.classificationAvailable) return false;
    } else if (f.screener === 'fastest-improving') {
      if (r.ersChange4w == null || r.ersChange4w <= 0) return false;
    } else if (f.screener === 'new-emerging') {
      if (!r.isNewEmergingLeader) return false;
    }

    if (f.category !== 'ALL' && r.opportunityCategory !== f.category) return false;
    if (f.stage !== 'ALL' && r.stage !== f.stage) return false;
    if (f.sector !== 'ALL' && r.sector !== f.sector) return false;
    if (f.industry !== 'ALL' && r.industry !== f.industry) return false;
    if (f.subIndustry !== 'ALL' && r.subIndustry !== f.subIndustry) return false;

    if (f.classificationAvailability === 'classified' && !r.classificationAvailable) return false;
    if (f.classificationAvailability === 'unclassified' && r.classificationAvailable) return false;

    if (minMcap !== null && (r.marketCapCr == null || r.marketCapCr < minMcap)) return false;
    if (maxMcap !== null && (r.marketCapCr == null || r.marketCapCr > maxMcap)) return false;

    if (minErs !== null && r.ersScore < minErs) return false;
    if (maxErs !== null && r.ersScore > maxErs) return false;
    if (minRs !== null && r.rsScore < minRs) return false;
    if (maxRs !== null && r.rsScore > maxRs) return false;
    if (minAc !== null && r.accelScore < minAc) return false;
    if (maxAc !== null && r.accelScore > maxAc) return false;

    if (minRawRs !== null && r.rawRs12w < minRawRs) return false;
    if (maxRawRs !== null && r.rawRs12w > maxRawRs) return false;
    if (minWa !== null && r.weightedAccel < minWa) return false;
    if (maxWa !== null && r.weightedAccel > maxWa) return false;

    if (min1w !== null && (r.ersChange1w == null || r.ersChange1w < min1w)) return false;
    if (min4w !== null && (r.ersChange4w == null || r.ersChange4w < min4w)) return false;
    if (minLiq !== null && (r.liquidityCr == null || r.liquidityCr < minLiq)) return false;

    if (f.above200DmaOnly && r.above200Dma !== true) return false;
    if (minDist !== null && (r.dist200DmaPct == null || r.dist200DmaPct < minDist)) return false;
    if (maxDist !== null && (r.dist200DmaPct == null || r.dist200DmaPct > maxDist)) return false;

    return true;
  });

  if (f.screener === 'fastest-improving') {
    return [...filtered].sort((a, b) => (b.ersChange4w ?? -999) - (a.ersChange4w ?? -999));
  }
  return filtered;
}

export type ErsSortKey =
  | 'rank'
  | 'symbol'
  | 'marketCapCr'
  | 'rawRs12w'
  | 'rsScore'
  | 'weightedAccel'
  | 'accelScore'
  | 'ersScore'
  | 'ersChange1w'
  | 'ersChange4w'
  | 'dist200DmaPct';

export function sortErsStocks(rows: ErsStockRow[], key: ErsSortKey, asc: boolean): ErsStockRow[] {
  const dir = asc ? 1 : -1;
  return [...rows].sort((a, b) => {
    if (key === 'symbol') return a.symbol.localeCompare(b.symbol) * dir;
    const va = a[key];
    const vb = b[key];
    if (va == null && vb == null) return 0;
    if (va == null) return 1;
    if (vb == null) return -1;
    return (Number(va) - Number(vb)) * dir;
  });
}

function escapeCsvCell(value: unknown): string {
  const raw = value == null ? '' : String(value);
  const safe = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
  return /[",\n\r]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
}

export function buildErsCsv(rows: ErsStockRow[]): string {
  const headers = [
    'Rank',
    'Symbol',
    'Company Name',
    'Market Cap (Cr)',
    'Sector',
    'Industry',
    'Basic Industry',
    'Raw 12W RS (%)',
    'RS Score',
    'Raw Acceleration (pp)',
    'Acceleration Score',
    'ERS Score',
    'ERS Change 1W',
    'ERS Change 4W',
    'Opportunity Category',
    'Stage Classification',
    'Distance from 200-DMA (%)',
  ];
  const lines = [headers.join(',')];
  for (const r of rows) {
    lines.push(
      [
        r.rank,
        r.symbol,
        r.name,
        r.marketCapCr ?? '',
        r.sector,
        r.industry,
        r.subIndustry,
        r.rawRs12w.toFixed(2),
        r.rsScore.toFixed(2),
        r.weightedAccel.toFixed(2),
        r.accelScore.toFixed(2),
        r.ersScore.toFixed(2),
        r.ersChange1w != null ? r.ersChange1w.toFixed(2) : '',
        r.ersChange4w != null ? r.ersChange4w.toFixed(2) : '',
        r.opportunityCategory,
        r.stage,
        r.dist200DmaPct != null ? r.dist200DmaPct.toFixed(2) : '',
      ]
        .map(escapeCsvCell)
        .join(','),
    );
  }
  return lines.join('\n');
}
