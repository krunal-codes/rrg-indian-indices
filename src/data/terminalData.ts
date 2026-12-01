import terminalIntelligenceRaw from './terminalIntelligence.json';
import crisisReplayRaw from './crisisReplay.json';
import type { RrgInstrument, Timeframe } from '../types/rrg';
import { getQuadrant, resolveSeriesWindow } from '../types/rrg';
import type {
  CrisisReplayPayload,
  SectorFpiFlowRow,
  TerminalIntelligencePayload,
} from '../types/terminal';

export const NSDL_SECTOR_FPI_STORAGE_KEY = 'rrg.terminal.nsdlSectorFpi.v1';

export function getTerminalIntelligence(): TerminalIntelligencePayload {
  return terminalIntelligenceRaw as unknown as TerminalIntelligencePayload;
}

export function getCrisisReplay(): CrisisReplayPayload {
  return crisisReplayRaw as unknown as CrisisReplayPayload;
}

const NSDL_SECTOR_MAP: Array<[RegExp, string[]]> = [
  [/financial|bank/i, ['NIFTY_FINANCIAL_SERVICES', 'NIFTY_BANK', 'NIFTY_PSU_BANK', 'NIFTY_PRIVATE_BANK']],
  [/information technology|\bit\b/i, ['NIFTY_IT']],
  [/auto/i, ['NIFTY_AUTO']],
  [/oil.*gas|energy|power|utilities/i, ['NIFTY_OIL_GAS', 'NIFTY_ENERGY', 'NIFTY_POWER']],
  [/healthcare|pharma/i, ['NIFTY_PHARMA', 'NIFTY_HEALTHCARE']],
  [/fast moving|fmcg|consumer/i, ['NIFTY_FMCG', 'NIFTY_CONSUMER_DURABLES', 'NIFTY_INDIA_CONSUMPTION']],
  [/metal|mining/i, ['NIFTY_METAL']],
  [/realty|real estate|construction/i, ['NIFTY_REALTY', 'NIFTY_INFRASTRUCTURE']],
  [/capital goods|infra/i, ['NIFTY_CAPITAL_GOODS', 'NIFTY_INFRASTRUCTURE']],
  [/telecom/i, ['NIFTY_TELECOMMUNICATIONS']],
  [/media/i, ['NIFTY_MEDIA']],
  [/chemical/i, ['NIFTY_CHEMICALS']],
];

export function matchNsdlSectorToRrgIds(sectorName: string): string[] {
  const matched = new Set<string>();
  for (const [rx, ids] of NSDL_SECTOR_MAP) {
    if (rx.test(sectorName)) {
      ids.forEach((id) => matched.add(id));
    }
  }
  return Array.from(matched);
}

/**
 * Parse pasted or CSV/TSV NSDL Fortnightly FPI Sectoral rows (`Sector, Net_Inflow_Cr[, Period]`).
 * Supports comma- or tab-separated lines with optional headers.
 */
export function parseNsdlSectorFpiText(
  rawText: string,
  defaultPeriod = 'Latest NSDL Fortnight',
): SectorFpiFlowRow[] {
  const lines = rawText
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  const rows: SectorFpiFlowRow[] = [];
  for (const line of lines) {
    const parts = line.includes('\t')
      ? line.split('\t').map((s) => s.trim().replace(/^"|"$/g, ''))
      : line.split(',').map((s) => s.trim().replace(/^"|"$/g, ''));
    if (parts.length < 2) continue;
    const sector = parts[0];
    if (!sector || /^sector$/i.test(sector)) continue;
    const cleanedNum = parts[1].replace(/,/g, '');
    const netInvestmentCr = Number(cleanedNum);
    if (!Number.isFinite(netInvestmentCr)) continue;
    const period = parts[2] || defaultPeriod;
    rows.push({
      sector,
      netInvestmentCr,
      period,
      matchedRrgIds: matchNsdlSectorToRrgIds(sector),
    });
  }
  return rows;
}

export function loadSavedNsdlSectorFpi(): SectorFpiFlowRow[] {
  try {
    const raw = window.localStorage.getItem(NSDL_SECTOR_FPI_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as SectorFpiFlowRow[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function exportRrgTableCsv(
  filename: string,
  instruments: RrgInstrument[],
  benchmarkId: string,
  timeframe: Timeframe,
  tailLength: number,
  windowEndIndex: number,
  currencyMode: 'usd' | 'local',
  isUsdNormalizedView: boolean,
  refEndDate?: string,
): void {
  const header = [
    'ID',
    'Name',
    'AssetType',
    'Quadrant',
    'RS_Ratio',
    'RS_Momentum',
    'Period_Change_Pct',
    'Price',
    'Currency',
    'Return_Basis',
    'Data_Status',
    'Candle_Date',
  ];
  const rows: string[][] = [header];
  for (const inst of instruments) {
    const raw =
      !isUsdNormalizedView || currencyMode === 'usd'
        ? (inst.seriesByBenchmark?.[benchmarkId]?.[timeframe] ?? inst.series?.[timeframe] ?? [])
        : (inst.localSeriesByBenchmark?.[benchmarkId]?.[timeframe] ??
          inst.localSeries?.[timeframe] ??
          inst.seriesByBenchmark?.[benchmarkId]?.[timeframe] ??
          inst.series?.[timeframe] ??
          []);
    const { endPoint: cur } = resolveSeriesWindow(raw, windowEndIndex, tailLength, refEndDate);
    if (!cur) continue;
    const q = getQuadrant(cur.rsRatio, cur.rsMomentum);
    const ccy = isUsdNormalizedView && currencyMode === 'usd' ? 'USD' : (inst.currency ?? 'INR');
    const chg =
      isUsdNormalizedView && currencyMode === 'local' && inst.localChangePct != null
        ? inst.localChangePct
        : inst.changePct;
    rows.push([
      inst.id,
      `"${(inst.name || '').replace(/"/g, '""')}"`,
      inst.assetType,
      q,
      cur.rsRatio.toFixed(2),
      cur.rsMomentum.toFixed(2),
      chg.toFixed(2),
      cur.price != null ? cur.price.toFixed(2) : '',
      ccy,
      inst.returnBasis ?? 'PR',
      inst.dataStatus ?? 'ok',
      cur.date,
    ]);
  }
  const csv = rows.map((r) => r.join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
