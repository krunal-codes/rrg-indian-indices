import type { Stage2StockRow, WeinsteinStage } from '../types/terminal';

export type StockScreen =
  | WeinsteinStage
  | 'Pre & Early Stage 2'
  | 'Pre-Stage 2'
  | 'Early Stage 2'
  | 'Established Stage 2'
  | 'Above 200-day SMA'
  | 'Below 200-day SMA (Exit watch)'
  | 'Recent Stage 1 → 2';

const STAGE2_GROUPS = new Set(['Pre-Stage 2', 'Early Stage 2', 'Established Stage 2']);

export const matchesStockScreen = (stock: Stage2StockRow, screen: StockScreen, asOf?: string, tdStage?: string | null) =>
  screen === 'Pre & Early Stage 2' ? tdStage === 'Pre-Stage 2' || tdStage === 'Early Stage 2' :
  screen === 'Pre-Stage 2' || screen === 'Early Stage 2' || screen === 'Established Stage 2' ? tdStage === screen :
  screen === 'Below 200-day SMA (Exit watch)' ? stock.above200Sma === false :
  screen === 'Recent Stage 1 → 2' ? stock.stage==='Stage 2' && stock.stage2EntryKnown===true && stock.stage2EntryFrom==='Stage 1' && Boolean(stock.stage2EntryDate) && Boolean(stock.stage2EntryAsOf) && (!asOf || stock.stage2EntryAsOf===asOf) && stock.daysInStage2>=1 && stock.daysInStage2<=5 && Number.isInteger(stock.stage2EntrySessionsAgo) && stock.stage2EntrySessionsAgo!>=0 && stock.stage2EntrySessionsAgo!<5 :
  screen === 'Above 200-day SMA' ? stock.above200Sma === true && !STAGE2_GROUPS.has(tdStage ?? '') : stock.stage === screen;

export const stockScreenDays = (stock: Stage2StockRow, screen: StockScreen) =>
  screen === 'Above 200-day SMA' || screen === 'Below 200-day SMA (Exit watch)' ? stock.daysAbove200Sma ?? null : stock.daysInStage2;

export type VolumeFilter = 'all' | 'recent';
export const matchesVolumeFilter = (stock: Stage2StockRow, filter: VolumeFilter) =>
  filter === 'all' || (stock.volumeSignal?.recentSpike != null && stock.volumeSignal.recentSpike.sessionsAgo < 5);
