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

export const TOP_DOWN_PRESETS: Array<{ label: string; ids: string[]; note: string }> = [
  {
    label: '1. Asset Class (Eq vs Gold/Silver)',
    ids: ['NIFTY_500', 'NIFTY_50', 'GOLD_BEES', 'SILVER_BEES'],
    note: 'Compare Indian equities against Gold & Silver ETFs',
  },
  {
    label: '2. Market Cap (L/M/S)',
    ids: ['NIFTY_50', 'NIFTY_NEXT_50', 'NIFTY_MIDCAP_150', 'NIFTY_SMALLCAP_250', 'NIFTY_500'],
    note: 'Compare Large-cap vs Mid-cap vs Small-cap rotation',
  },
  {
    label: '3. Core Sectors',
    ids: [
      'NIFTY_FMCG',
      'NIFTY_BANK',
      'NIFTY_FINANCIAL_SERVICES',
      'NIFTY_IT',
      'NIFTY_PHARMA',
      'NIFTY_INDIA_MANUFACTURING',
      'NIFTY_AUTO',
      'NIFTY_METAL',
    ],
    note: 'Core Indian sector rotation',
  },
];

export const SUB_INDUSTRY_PRESETS = [
  {
    label: 'Financials Sub-Indices',
    ids: [
      'NIFTY_BANK',
      'NIFTY_PSU_BANK',
      'NIFTY_PRIVATE_BANK',
      'NIFTY_FINANCIAL_SERVICES_EX_BANK',
      'NIFTY_NBFC',
      'NIFTY_HOUSING_FINANCE',
      'NIFTY_INSURANCE',
      'NIFTY_CAPITAL_MARKETS',
    ],
    note: 'Banks, NBFCs, insurance, capital markets',
  },
  {
    label: 'Capex & Mfg Sub-Indices',
    ids: [
      'NIFTY_INDIA_MANUFACTURING',
      'NIFTY_CAPITAL_GOODS',
      'NIFTY_INDIA_DEFENCE',
      'NIFTY_INDIA_RAILWAYS_PSU',
      'NIFTY_POWER',
      'NIFTY_INFRASTRUCTURE',
      'NIFTY_CONSTRUCTION',
      'NIFTY_CEMENT',
    ],
    note: 'Manufacturing, defence, railways, power, infra',
  },
  {
    label: 'Healthcare & Consumption',
    ids: [
      'NIFTY_PHARMA',
      'NIFTY_HEALTHCARE',
      'NIFTY_HOSPITALS',
      'NIFTY_FMCG',
      'NIFTY_CONSUMER_DURABLES',
      'NIFTY_RETAIL',
      'NIFTY_INDIA_TOURISM',
      'NIFTY_INDIA_NEW_AGE_CONSUMPTION',
    ],
    note: 'Pharma, hospitals, FMCG, retail, tourism',
  },
  {
    label: 'Tech & New Age',
    ids: [
      'NIFTY_IT',
      'NIFTY_INDIA_DIGITAL',
      'NIFTY_INDIA_INTERNET',
      'NIFTY_AI_CATALYSTS',
      'NIFTY_TELECOMMUNICATIONS',
      'NIFTY_EV_NEW_AGE_AUTOMOTIVE',
      'NIFTY_CHEMICALS',
      'NIFTY_MEDIA',
    ],
    note: 'IT, digital, AI, telecom, EV, chemicals',
  },
];

export const STOCK_QUICK_GROUPS: Array<{ label: string; ids: string[] }> = [
  {
    label: 'FMCG Leaders',
    ids: ['ITC_NS', 'HINDUNILVR_NS', 'NESTLEIND_NS', 'BRITANNIA_NS', 'TATACONSUM_NS', 'VBL_NS'],
  },
  {
    label: 'Banking & Finance',
    ids: ['HDFCBANK_NS', 'ICICIBANK_NS', 'SBIN_NS', 'AXISBANK_NS', 'KOTAKBANK_NS', 'BAJFINANCE_NS'],
  },
  {
    label: 'IT Leaders',
    ids: ['TCS_NS', 'INFY_NS', 'HCLTECH_NS', 'WIPRO_NS', 'TECHM_NS'],
  },
  {
    label: 'Pharma & Healthcare',
    ids: ['SUNPHARMA_NS', 'CIPLA_NS', 'DRREDDY_NS', 'DIVISLAB_NS', 'APOLLOHOSP_NS'],
  },
  {
    label: 'Manufacturing & Auto',
    ids: ['LT_NS', 'SIEMENS_NS', 'HAL_NS', 'BEL_NS', 'M_M_NS', 'MARUTI_NS'],
  },
  {
    label: 'Energy, Telecom & Metals',
    ids: ['RELIANCE_NS', 'BHARTIARTL_NS', 'ONGC_NS', 'TATASTEEL_NS', 'HINDALCO_NS'],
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
