import type { AssetType, RrgBootstrapPayload } from '../types/rrg';
import indianIndicesBootstrap from './indianIndicesBootstrap.json';
import worldIndicesBootstrap from './worldIndicesBootstrap.json';

export const DEFAULT_SELECTED_IDS = [
  'NIFTY_FINANCIAL_SERVICES',
  'NIFTY_IT',
  'NIFTY_FMCG',
  'NIFTY_BANK',
  'NIFTY_PHARMA',
  'NIFTY_REALTY',
  'NIFTY_AUTO',
  'NIFTY_CPSE',
];

export const DEFAULT_IDS_BY_TYPE: Record<AssetType, string[]> = {
  Index: DEFAULT_SELECTED_IDS,
  Stock: ['HDFCBANK_NS', 'BHARTIARTL_NS', 'ICICIBANK_NS', 'RELIANCE_NS'],
  ETF: ['GOLD_BEES', 'SILVER_BEES'],
};

export const WORLD_DEFAULT_IDS_BY_TYPE: Record<AssetType, string[]> = {
  Index: [
    'GSPC',
    'GDAXI',
    'FTSE',
    'NSEI',
    'N225',
    'HSI',
    'KS11',
    'TWII',
    'AXJO',
    'BVSP',
  ],
  Stock: [],
  ETF: ['GLD'],
};

export const STOCK_QUICK_GROUPS: Array<{ label: string; ids: string[] }> = [
  {
    label: 'Nifty 50 Core',
    ids: ['HDFCBANK_NS', 'BHARTIARTL_NS', 'ICICIBANK_NS', 'RELIANCE_NS'],
  },
  { label: 'IT Leaders', ids: ['TCS_NS', 'INFY_NS'] },
  {
    label: 'Banking & Finance',
    ids: ['HDFCBANK_NS', 'ICICIBANK_NS', 'SBIN_NS', 'AXISBANK_NS'],
  },
  {
    label: 'Infrastructure & FMCG',
    ids: ['LT_NS', 'ITC_NS', 'BHARTIARTL_NS'],
  },
];

export function getBootstrapData(): RrgBootstrapPayload {
  if (typeof window !== 'undefined' && window.__RRG_BOOTSTRAP_DATA__) {
    return window.__RRG_BOOTSTRAP_DATA__;
  }
  return indianIndicesBootstrap as RrgBootstrapPayload;
}

export function getWorldBootstrapData(): RrgBootstrapPayload {
  return worldIndicesBootstrap as RrgBootstrapPayload;
}
