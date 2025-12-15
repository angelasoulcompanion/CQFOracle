// ========================================
// Core Types for CqfOracle
// ========================================

// Asset Types
export type AssetType = 'thai_stock' | 'us_stock' | 'crypto' | 'etf' | 'bond' | 'mutual_fund' | 'index' | 'commodity' | 'forex' | 'other';

export interface Asset {
  asset_id: string;
  symbol: string;
  name: string;
  asset_type: AssetType;
  exchange?: string;
  currency: string;
  sector?: string;
  industry?: string;
  country?: string;
  is_active: boolean;
  metadata?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface AssetCreate {
  symbol: string;
  name: string;
  asset_type: AssetType;
  exchange?: string;
  currency?: string;
  sector?: string;
  industry?: string;
  country?: string;
  metadata?: Record<string, unknown>;
}

// Price Types
export interface PriceData {
  date: string;
  open_price: number;
  high_price: number;
  low_price: number;
  close_price: number;
  adj_close?: number;
  volume: number;
}

export interface PriceSeries {
  asset_id: string;
  symbol: string;
  prices: PriceData[];
  start_date: string;
  end_date: string;
  count: number;
}

// Portfolio Types
export interface Portfolio {
  portfolio_id: string;
  name: string;
  description?: string;
  base_currency: string;
  benchmark_symbol: string;
  risk_free_rate: number;
  initial_capital?: number;
  inception_date?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PortfolioCreate {
  name: string;
  description?: string;
  base_currency?: string;
  benchmark_symbol?: string;
  risk_free_rate?: number;
  initial_capital?: number;
  inception_date?: string;
}

export interface PortfolioHolding {
  holding_id: string;
  portfolio_id: string;
  asset_id: string;
  symbol?: string;
  asset_name?: string;
  asset_type?: AssetType;
  weight: number;
  quantity?: number;
  average_cost?: number;
  market_value?: number;
  target_weight?: number;
  min_weight?: number;
  max_weight?: number;
  updated_at: string;
}

export interface PortfolioHoldingCreate {
  asset_id: string;
  weight: number;
  quantity?: number;
  average_cost?: number;
  target_weight?: number;
  min_weight?: number;
  max_weight?: number;
}

export interface PortfolioWithHoldings extends Portfolio {
  holdings: PortfolioHolding[];
  num_holdings: number;
  total_value?: number;
}

// Transaction Types
export type TransactionType = 'buy' | 'sell' | 'dividend' | 'transfer_in' | 'transfer_out' | 'fee' | 'split';

export interface Transaction {
  transaction_id: string;
  portfolio_id: string;
  asset_id: string;
  symbol?: string;
  asset_name?: string;
  transaction_type: TransactionType;
  quantity: number;
  price: number;
  fees: number;
  taxes: number;
  total_amount: number;
  transaction_date: string;
  settlement_date?: string;
  notes?: string;
  created_at: string;
}

export interface TransactionCreate {
  asset_id: string;
  transaction_type: TransactionType;
  quantity: number;
  price: number;
  fees?: number;
  taxes?: number;
  transaction_date: string;
  settlement_date?: string;
  notes?: string;
}

// MPT Types
export interface OptimizationRequest {
  optimization_type: 'max_sharpe' | 'min_variance' | 'target_return' | 'target_risk';
  target_return?: number;
  target_risk?: number;
  risk_free_rate_key?: string;
  constraints?: Record<string, unknown>;
  lookback_days?: number;
}

export interface OptimizationResult {
  optimization_type: string;
  expected_return: number;
  expected_volatility: number;
  sharpe_ratio: number;
  optimal_weights: Record<string, number>;
  risk_free_rate: number;
  risk_free_rate_source: string;
}

export interface EfficientFrontierPoint {
  return_value: number;
  risk_value: number;
  sharpe_ratio: number;
  weights: Record<string, number>;
  point_type: 'frontier' | 'gmvp' | 'tangency';
}

export interface EfficientFrontierResponse {
  portfolio_id: string;
  frontier_points: EfficientFrontierPoint[];
  gmvp: EfficientFrontierPoint;
  tangency_portfolio: EfficientFrontierPoint;
  cml_slope: number;
  risk_free_rate: number;
  asset_symbols: string[];
}

export interface CorrelationMatrixResponse {
  portfolio_id: string;
  asset_symbols: string[];
  correlation_matrix: number[][];
  covariance_matrix: number[][];
  period_start: string;
  period_end: string;
}

export interface CurrentMetricsResponse {
  portfolio_id: string;
  portfolio_name: string;
  expected_return: number;
  expected_volatility: number;
  sharpe_ratio: number;
  current_weights: Record<string, number>;
  risk_free_rate: number;
  risk_free_rate_source: string;
  data_period_days: number;
  assets_with_data: number;
  total_assets: number;
}

// Metrics Types
export interface PerformanceMetrics {
  portfolio_id: string;
  period_start: string;
  period_end: string;
  total_return: number;
  annualized_return: number;
  benchmark_return?: number;
  active_return?: number;
  volatility: number;
  downside_deviation?: number;
  max_drawdown?: number;
  sharpe_ratio: number;
  sortino_ratio?: number;
  treynor_ratio?: number;
  calmar_ratio?: number;
  information_ratio?: number;
  jensens_alpha?: number;
  beta?: number;
  correlation_to_benchmark?: number;
  tracking_error?: number;
  systematic_risk?: number;
  idiosyncratic_risk?: number;
  r_squared?: number;
}

export interface SharpeRatioResponse {
  portfolio_id: string;
  sharpe_ratio: number;
  excess_return: number;
  volatility: number;
  risk_free_rate: number;
  period_days: number;
}

export interface BetaResponse {
  portfolio_id: string;
  beta: number;
  alpha: number;
  r_squared: number;
  benchmark_symbol: string;
  period_days: number;
}

// Risk Types
export interface VaRResponse {
  portfolio_id: string;
  var_value: number;
  var_percent: number;
  cvar_value?: number;
  cvar_percent?: number;
  confidence_level: number;
  holding_period: number;
  method: string;
  portfolio_value?: number;
}

export interface RiskDecompositionResponse {
  portfolio_id: string;
  total_risk: number;
  systematic_risk: number;
  idiosyncratic_risk: number;
  r_squared: number;
  beta: number;
  benchmark_volatility: number;
}

export interface ComponentVaRResponse {
  portfolio_id: string;
  total_var: number;
  component_var: Record<string, number>;
  marginal_var: Record<string, number>;
  percent_contribution: Record<string, number>;
}
