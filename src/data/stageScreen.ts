import type { Stage2StockRow, WeinsteinStage } from '../types/terminal';

export type StockScreen = WeinsteinStage | 'Above 200-day SMA';

export const matchesStockScreen = (stock: Stage2StockRow, screen: StockScreen) =>
  screen === 'Above 200-day SMA' ? stock.above200Sma === true : stock.stage === screen;

export const stockScreenDays = (stock: Stage2StockRow, screen: StockScreen) =>
  screen === 'Above 200-day SMA' ? stock.daysAbove200Sma ?? null : stock.daysInStage2;

export type VolumeFilter = 'all' | 'recent';
export const matchesVolumeFilter = (stock: Stage2StockRow, filter: VolumeFilter) =>
  filter === 'all' || (stock.volumeSignal?.recentSpike != null && stock.volumeSignal.recentSpike.sessionsAgo < 5);
