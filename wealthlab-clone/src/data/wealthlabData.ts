import userFixture from './fixtures/user.json';
import subscriptionFixture from './fixtures/subscription.json';
import dashboardConfigFixture from './fixtures/dashboardConfig.json';
import marketOverviewFixture from './fixtures/marketOverview.json';
import mahabankFixture from './fixtures/mahabank.json';
import mahabankFundamentalsFixture from './fixtures/mahabankFundamentals.json';
import announcementsFeedFixture from './fixtures/announcementsFeed.json';
import sectorsAllFixture from './fixtures/sectorsAll.json';
import industriesAllFixture from './fixtures/industriesAll.json';
import niftyIndicesAllFixture from './fixtures/niftyIndicesAll.json';
import stage2StocksFixture from './fixtures/stage2Stocks.json';
import rsScreenStocksFixture from './fixtures/rsScreenStocks.json';
import setupsFixture from './fixtures/setups.json';
import setupsSummaryFixture from './fixtures/setupsSummary.json';
import weeklyRecapFixture from './fixtures/weeklyRecap.json';
import indiaMacrosFixture from './fixtures/indiaMacros.json';
import coursesFixture from './fixtures/courses.json';

import type {
  UserProfile,
  SubscriptionStatus,
  DashboardTab,
  DashboardWidget,
  MarketOverview,
  StockDetail,
  ExtendedFundamentals,
  Stage2Stock,
  AnnouncementItem,
  SectorGroup,
} from '../types/wealthlab';

export const userProfile = userFixture as UserProfile;
export const subscriptionStatus = subscriptionFixture as SubscriptionStatus;
export const marketOverview = marketOverviewFixture as MarketOverview;
export const mahabankDetail = mahabankFixture as StockDetail;
export const mahabankFundamentals = mahabankFundamentalsFixture as ExtendedFundamentals;
export const announcementsFeed = announcementsFeedFixture as {
  events: AnnouncementItem[];
  earnings: AnnouncementItem[];
};
export const sectorsAll = sectorsAllFixture as SectorGroup[];
export const industriesAll = industriesAllFixture as SectorGroup[];
export const niftyIndicesAll = niftyIndicesAllFixture as unknown as Array<{
  tv_symbol: string;
  name: string;
  category: string;
  rs_percentile: number;
  rs_change_wow: number | null;
  current_stage: number;
}>;
export const stage2StocksData = stage2StocksFixture as {
  stocks: Stage2Stock[];
  total_count: number;
  latest_date: string;
};
export const rsScreenStocks = (rsScreenStocksFixture as { stocks?: Stage2Stock[] }).stocks ?? (rsScreenStocksFixture as unknown as Stage2Stock[]);
export const setupsData = setupsFixture as { setups?: Record<string, unknown>[]; total?: number };
export const setupsSummary = setupsSummaryFixture as {
  setup_type: string;
  latest_date: string;
  total: number;
  counts_by_phase: Record<string, number>;
  avg_rs: number;
  median_base_weeks: number;
  median_depth_pct: number;
};
export const weeklyRecap = weeklyRecapFixture as Record<string, unknown>;
export const indiaMacros = indiaMacrosFixture as Record<string, unknown>;
export const coursesData = (coursesFixture as unknown as { courses: Array<Record<string, unknown>> }).courses ?? [];

export const dashboardTabs: DashboardTab[] = (dashboardConfigFixture as { dashboards: DashboardTab[] }).dashboards;

/**
 * Exact widget layouts for each of the 4 user dashboard tabs.
 * CANSLIM matches the live screenshot layout; PEAD matches the captured active_widgets;
 * RS Screen and S2 Screen reflect their respective screeners.
 */
export const tabWidgetsMap: Record<number, DashboardWidget[]> = {
  16262: [
    { id: 'w_canslim_chart', type: 'stock-candle-chart', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 0, y: 0, w: 11, h: 8 } },
    { id: 'w_canslim_fund', type: 'fundamentals-card', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 11, y: 0, w: 6, h: 12 } },
    { id: 'w_canslim_table', type: 'stocks-table', config: { title: '49 / 2,265 stocks', filter: 'CANSLIM' }, grid: { x: 17, y: 0, w: 7, h: 8 } },
    { id: 'w_canslim_share', type: 'shareholding-card', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 0, y: 8, w: 5, h: 5 } },
    { id: 'w_canslim_earn', type: 'earnings-updates-feed', config: {}, grid: { x: 5, y: 8, w: 6, h: 5 } },
    { id: 'w_canslim_filings', type: 'announcements-feed', config: {}, grid: { x: 17, y: 8, w: 7, h: 5 } },
  ],
  16263: (dashboardConfigFixture as { active_widgets: DashboardWidget[] }).active_widgets,
  16264: [
    { id: 'w_rs_chart', type: 'stock-candle-chart', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 0, y: 0, w: 12, h: 8 } },
    { id: 'w_rs_table', type: 'stocks-table', config: { title: 'RS Leaders', filter: 'RS' }, grid: { x: 12, y: 0, w: 12, h: 8 } },
    { id: 'w_rs_ind', type: 'industry-explorer', config: { rsDelta: '1w', rsPeriod: '3m' }, grid: { x: 0, y: 8, w: 12, h: 7 } },
    { id: 'w_rs_movers', type: 'rs-movers', config: {}, grid: { x: 12, y: 8, w: 12, h: 7 } },
  ],
  16265: [
    { id: 'w_s2_chart', type: 'stock-candle-chart', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 0, y: 0, w: 12, h: 8 } },
    { id: 'w_s2_table', type: 'stocks-table', config: { title: 'Stage 2 Stocks', filter: 'S2' }, grid: { x: 12, y: 0, w: 12, h: 8 } },
    { id: 'w_s2_trans', type: 'stage-transitions', config: {}, grid: { x: 0, y: 8, w: 12, h: 7 } },
    { id: 'w_s2_fund', type: 'fundamentals-card', config: { symbol: 'NSE:MAHABANK' }, grid: { x: 12, y: 8, w: 12, h: 7 } },
  ],
};

export function formatMarketCapCr(cr: number | null | undefined): string {
  if (cr == null) return '—';
  if (cr >= 1000) return `₹${(cr / 1000).toFixed(2)}k Cr`;
  return `₹${cr.toFixed(0)} Cr`;
}

export function formatPrice(val: number | null | undefined): string {
  if (val == null) return '—';
  return `₹${val.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
}
