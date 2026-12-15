import type { Stage2StockRow, WeinsteinStage } from '../types/terminal';

export type StockScreen = WeinsteinStage | 'Above 200-day SMA' | 'Recent Stage 1 → 2';

export const matchesStockScreen = (stock: Stage2StockRow, screen: StockScreen, asOf?:string) =>
  screen === 'Recent Stage 1 → 2' ? stock.stage==='Stage 2' && stock.stage2EntryKnown===true && stock.stage2EntryFrom==='Stage 1' && Boolean(stock.stage2EntryDate) && Boolean(stock.stage2EntryAsOf) && (!asOf || stock.stage2EntryAsOf===asOf) && stock.daysInStage2>=1 && stock.daysInStage2<=5 && Number.isInteger(stock.stage2EntrySessionsAgo) && stock.stage2EntrySessionsAgo!>=0 && stock.stage2EntrySessionsAgo!<5 :
  screen === 'Above 200-day SMA' ? stock.above200Sma === true : stock.stage === screen;

export const stockScreenDays = (stock: Stage2StockRow, screen: StockScreen) =>
  screen === 'Above 200-day SMA' ? stock.daysAbove200Sma ?? null : stock.daysInStage2;

export type VolumeFilter = 'all' | 'recent';
export const matchesVolumeFilter = (stock: Stage2StockRow, filter: VolumeFilter) =>
  filter === 'all' || (stock.volumeSignal?.recentSpike != null && stock.volumeSignal.recentSpike.sessionsAgo < 5);
