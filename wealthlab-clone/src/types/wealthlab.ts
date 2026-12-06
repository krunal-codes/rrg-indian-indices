export interface UserProfile {
  id: number;
  name: string;
  email: string;
  has_access: boolean;
  expires_at: string;
  label: string;
  onboarding_completed: boolean;
  rs_period_preference: string;
}

export interface SubscriptionStatus {
  is_trial: boolean;
  is_paid: boolean;
  is_active: boolean;
  expires_at: string;
  days_remaining: number;
  show_5day_modal: boolean;
  show_3day_banner: boolean;
  subscription_plan: string | null;
}

export interface DashboardTab {
  id: number;
  name: string;
  sort_order: number;
}

export interface DashboardWidget {
  id: string;
  type:
    | 'stock-candle-chart'
    | 'fundamentals-card'
    | 'stocks-table'
    | 'shareholding-card'
    | 'earnings-updates-feed'
    | 'announcements-feed'
    | 'industry-explorer'
    | 'sector-growth-chart'
    | 'stage-transitions'
    | 'rs-movers'
    | 'rotation-signal-card';
  config: Record<string, unknown>;
  grid: { x: number; y: number; w: number; h: number };
}

export interface PriceCandle {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  sma_50?: number | null;
  sma_150?: number | null;
  sma_200?: number | null;
  volume: number;
}

export interface StockDetail {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  current_price: number;
  price_change: number;
  price_change_pct: number;
  volume: number;
  market_cap: number;
  is_stage2: boolean;
  current_stage: number;
  previous_stage: number;
  days_in_stage2: number;
  rs_percentile: number;
  rs_rank: number;
  total_stocks: number;
  sma_50: number;
  sma_150: number;
  sma_200: number;
  week_high_52: number;
  week_low_52: number;
  price_history: PriceCandle[];
}

export interface ExtendedFundamentals {
  snapshot: {
    pe_ratio: number | null;
    price_to_book: number | null;
    roe: number | null;
    roce: number | null;
    debt_to_equity: number | null;
    dividend_yield_pct: number | null;
    market_cap_cr: number | null;
    current_price: number | null;
    high_52w: number | null;
    low_52w: number | null;
    peg_ratio?: number | null;
  };
  annual_eps: Array<{
    year_label: string;
    eps: number | null;
    eps_growth_pct: number | null;
    sales: number | null;
    revenue_growth_pct: number | null;
    opm_pct: number | null;
  }>;
  quarterly: Array<{
    quarter_label: string;
    quarter_date: string;
    eps: number | null;
    eps_growth_yoy_pct: number | null;
    sales: number | null;
    revenue_growth_yoy_pct: number | null;
    opm_pct: number | null;
  }>;
  shareholding: Array<{
    quarter_label: string;
    quarter_date: string;
    promoters_pct: number | null;
    promoter_change: number | null;
    fiis_pct: number | null;
    diis_pct: number | null;
    government_pct: number | null;
    public_pct?: number | null;
  }>;
}

export interface Stage2Stock {
  symbol: string;
  name: string;
  sector: string;
  industry: string;
  current_price: number;
  price_change_pct: number;
  market_cap: number;
  market_cap_category: string;
  current_stage: number;
  previous_stage: number;
  days_in_stage2: number;
  stage2_entry_date: string;
  rs_percentile: number;
  pe_ratio: number | null;
  eps_growth_qoq: number | null;
  roe_percent: number | null;
  week_high_52: number;
  week_low_52: number;
  wma_10w: number | null;
  wma_30w: number | null;
  wma_40w: number | null;
  rs_delta_1d: number | null;
  rs_delta_7d: number | null;
  rs_delta_30d: number | null;
}

export interface AnnouncementItem {
  id: number;
  tv_symbol: string;
  symbol_name: string;
  company_name: string;
  sector: string;
  industry: string;
  event_date: string;
  quarter_label?: string | null;
  category?: string;
  headline?: string;
  title?: string;
  pdf_url?: string | null;
  has_presentation?: boolean;
  has_transcript?: boolean;
  has_ai_summary?: boolean;
  ai_summary?: string | null;
}

export interface SectorGroup {
  name: string;
  stage2_percentage: number;
  avg_rs_percentile: number;
  median_rs_percentile: number;
  total_stocks: number;
  rank: number;
  total_groups: number;
  rs_change_wow: number | null;
  rs_change_5w?: number | null;
}

export interface MarketOverview {
  total_stocks: number;
  stage2_stocks: number;
  stage2_percentage: number;
  latest_date: string;
  stage1_stocks: number;
  stage3_stocks: number;
  stage4_stocks: number;
  breadth?: Record<string, unknown>;
}
