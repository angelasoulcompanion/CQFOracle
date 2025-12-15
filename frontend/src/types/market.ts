// Market Data Types

export interface StockQuote {
  symbol: string;
  company_name?: string;
  current_price: number;
  previous_close?: number;
  open_price?: number;
  day_high?: number;
  day_low?: number;
  volume?: number;
  avg_volume?: number;
  change_amount?: number;
  change_percent?: number;
  fifty_two_week_high?: number;
  fifty_two_week_low?: number;
  market_cap?: number;
  pe_ratio?: number;
  eps?: number;
  dividend_yield?: number;
  exchange?: string;
  currency?: string;
  quote_time?: string;
}

export interface HistoricalBar {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  adj_close?: number;
}

export interface OptionsContract {
  contract_symbol: string;
  option_type: 'call' | 'put';
  strike: number;
  expiration: string;
  last_price?: number;
  bid?: number;
  ask?: number;
  volume?: number;
  open_interest?: number;
  implied_volatility?: number;
  delta?: number;
  gamma?: number;
  theta?: number;
  vega?: number;
  in_the_money: boolean;
}

export interface OptionsChainResponse {
  underlying_symbol: string;
  underlying_price: number;
  expiration_dates: string[];
  calls: OptionsContract[];
  puts: OptionsContract[];
}

export interface TechnicalIndicators {
  symbol: string;
  timeframe: string;

  // Moving Averages
  sma_20?: number;
  sma_50?: number;
  sma_200?: number;
  ema_12?: number;
  ema_26?: number;

  // RSI
  rsi_14?: number;

  // MACD
  macd_line?: number;
  macd_signal?: number;
  macd_histogram?: number;

  // Bollinger Bands
  bb_upper?: number;
  bb_middle?: number;
  bb_lower?: number;

  // Stochastic
  stoch_k?: number;
  stoch_d?: number;

  // Other
  adx?: number;
  atr_14?: number;
  support_1?: number;
  resistance_1?: number;
  pivot_point?: number;
  trend_signal?: 'bullish' | 'bearish' | 'neutral';

  calculated_at?: string;
}

export interface CompanyInfo {
  symbol: string;
  name: string;
  sector?: string;
  industry?: string;
  description?: string;
  website?: string;
  employees?: number;
  country?: string;
  exchange?: string;
}

// Watchlist Types

export interface Watchlist {
  watchlist_id: string;
  name: string;
  description?: string;
  is_default: boolean;
  sort_order: number;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface WatchlistItem {
  item_id: string;
  watchlist_id: string;
  symbol: string;
  asset_type: string;
  display_name?: string;
  notes?: string;
  alert_price_above?: number;
  alert_price_below?: number;
  sort_order: number;
  added_at: string;

  // Real-time data
  current_price?: number;
  change_percent?: number;
  company_name?: string;
}

export interface WatchlistWithItems extends Watchlist {
  items: WatchlistItem[];
}

export interface WatchlistCreate {
  name: string;
  description?: string;
}

export interface WatchlistItemCreate {
  symbol: string;
  asset_type?: string;
  display_name?: string;
  notes?: string;
  alert_price_above?: number;
  alert_price_below?: number;
}

// Financial Statement Types

export interface FinancialMetric {
  label: string;
  value: number | null;
  formatted: string;
  change_percent?: number;
  period: string;
}

export interface FinancialStatements {
  symbol: string;
  company_name?: string;
  currency: string;
  fiscal_year_end?: string;

  // Income Statement Highlights
  income_statement: {
    revenue: FinancialMetric[];
    cost_of_revenue: FinancialMetric[];
    gross_profit: FinancialMetric[];
    research_development: FinancialMetric[];
    sga: FinancialMetric[];
    depreciation: FinancialMetric[];
    operating_income: FinancialMetric[];
    interest_expense: FinancialMetric[];
    ebitda: FinancialMetric[];
    pretax_income: FinancialMetric[];
    tax_provision: FinancialMetric[];
    net_income: FinancialMetric[];
    eps: FinancialMetric[];
  };

  // Balance Sheet Highlights
  balance_sheet: {
    total_assets: FinancialMetric[];
    cash_and_equivalents: FinancialMetric[];
    accounts_receivable: FinancialMetric[];
    inventory: FinancialMetric[];
    fixed_assets: FinancialMetric[];
    total_liabilities: FinancialMetric[];
    accounts_payable: FinancialMetric[];
    total_debt: FinancialMetric[];
    total_equity: FinancialMetric[];
  };

  // Cash Flow Highlights
  cash_flow: {
    operating_cash_flow: FinancialMetric[];
    investing_cash_flow: FinancialMetric[];
    financing_cash_flow: FinancialMetric[];
    free_cash_flow: FinancialMetric[];
  };

  // Key Ratios
  ratios: {
    gross_margin?: number;
    operating_margin?: number;
    net_margin?: number;
    roe?: number;
    roa?: number;
    current_ratio?: number;
    debt_to_equity?: number;
    interest_coverage?: number;
  };

  // Insights
  insights: string[];

  fetched_at: string;
}
