import crossAssetRatiosRaw from './crossAssetRatios.json';
import terminalIntelligenceRaw from './terminalIntelligence.json';
import crisisReplayRaw from './crisisReplay.json';
import type { RrgInstrument, Timeframe } from '../types/rrg';
import { getQuadrant, resolveSeriesWindow } from '../types/rrg';
import type {
  CrisisReplayPayload,
  CrossAssetRatiosPayload,
  TerminalIntelligencePayload,
} from '../types/terminal';

export function getCrossAssetRatios(): CrossAssetRatiosPayload {
  return crossAssetRatiosRaw as unknown as CrossAssetRatiosPayload;
}

export function getTerminalIntelligence(): TerminalIntelligencePayload {
  return terminalIntelligenceRaw as unknown as TerminalIntelligencePayload;
}

export function getCrisisReplay(): CrisisReplayPayload {
  return crisisReplayRaw as unknown as CrisisReplayPayload;
}

export function formatOrdinal(n: number): string {
  const v = Math.round(n);
  const mod100 = v % 100;
  if (mod100 >= 11 && mod100 <= 13) return `${v}th`;
  switch (v % 10) {
    case 1:
      return `${v}st`;
    case 2:
      return `${v}nd`;
    case 3:
      return `${v}rd`;
    default:
      return `${v}th`;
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
