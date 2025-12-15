-- ============================================================
-- CqfOracle Database Schema
-- Quantitative Finance Platform
-- Version: 1.0
-- Created: 2025-12-15
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- ENUM TYPES
-- ============================================================

-- Asset classification
CREATE TYPE asset_type AS ENUM (
    'thai_stock',
    'us_stock',
    'crypto',
    'etf',
    'mutual_fund',
    'bond',
    'commodity',
    'forex',
    'index',
    'other'
);

-- Transaction types
CREATE TYPE transaction_type AS ENUM (
    'buy',
    'sell',
    'dividend',
    'split',
    'transfer_in',
    'transfer_out',
    'fee',
    'interest'
);

-- Option types
CREATE TYPE option_type AS ENUM ('call', 'put');
CREATE TYPE exercise_style AS ENUM ('european', 'american', 'bermudan');

-- Derivative types
CREATE TYPE settlement_type AS ENUM ('cash', 'physical');
CREATE TYPE position_type AS ENUM ('long', 'short');

-- ============================================================
-- 1. CORE ENTITIES
-- ============================================================

-- 1.1 Assets - Master asset table
CREATE TABLE assets (
    asset_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    name VARCHAR(255) NOT NULL,
    asset_type asset_type NOT NULL,
    exchange VARCHAR(50),
    currency VARCHAR(10) DEFAULT 'THB',
    sector VARCHAR(100),
    industry VARCHAR(100),
    country VARCHAR(50) DEFAULT 'Thailand',
    is_active BOOLEAN DEFAULT true,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_assets_symbol_exchange ON assets(symbol, exchange);
CREATE INDEX idx_assets_type ON assets(asset_type);
CREATE INDEX idx_assets_sector ON assets(sector);
CREATE INDEX idx_assets_active ON assets(is_active);

-- 1.2 Portfolios
CREATE TABLE portfolios (
    portfolio_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    base_currency VARCHAR(10) DEFAULT 'THB',
    benchmark_symbol VARCHAR(20) DEFAULT '^SET',
    risk_free_rate DECIMAL(8,6) DEFAULT 0.02,
    initial_capital DECIMAL(20,2),
    inception_date DATE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_portfolios_active ON portfolios(is_active);

-- 1.3 Portfolio Holdings
CREATE TABLE portfolio_holdings (
    holding_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    weight DECIMAL(8,6) NOT NULL CHECK (weight >= 0 AND weight <= 1),
    quantity DECIMAL(20,8),
    average_cost DECIMAL(20,8),
    market_value DECIMAL(20,2),
    target_weight DECIMAL(8,6) CHECK (target_weight IS NULL OR (target_weight >= 0 AND target_weight <= 1)),
    min_weight DECIMAL(8,6) DEFAULT 0.00,
    max_weight DECIMAL(8,6) DEFAULT 1.00,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT unique_portfolio_asset UNIQUE (portfolio_id, asset_id)
);

CREATE INDEX idx_holdings_portfolio ON portfolio_holdings(portfolio_id);
CREATE INDEX idx_holdings_asset ON portfolio_holdings(asset_id);

-- 1.4 Historical Prices
CREATE TABLE historical_prices (
    price_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    date DATE NOT NULL,
    open_price DECIMAL(20,8),
    high_price DECIMAL(20,8),
    low_price DECIMAL(20,8),
    close_price DECIMAL(20,8) NOT NULL,
    adj_close DECIMAL(20,8),
    volume BIGINT,
    dividends DECIMAL(20,8) DEFAULT 0,
    stock_splits DECIMAL(10,6) DEFAULT 1,
    source VARCHAR(50) DEFAULT 'yahoo_finance',
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT unique_asset_date UNIQUE (asset_id, date)
);

CREATE INDEX idx_prices_asset_date ON historical_prices(asset_id, date DESC);
CREATE INDEX idx_prices_date ON historical_prices(date DESC);

-- 1.5 Transactions
CREATE TABLE transactions (
    transaction_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    transaction_type transaction_type NOT NULL,
    quantity DECIMAL(20,8) NOT NULL,
    price DECIMAL(20,8) NOT NULL,
    fees DECIMAL(20,8) DEFAULT 0,
    taxes DECIMAL(20,8) DEFAULT 0,
    total_amount DECIMAL(20,2) NOT NULL,
    transaction_date DATE NOT NULL,
    settlement_date DATE,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_transactions_portfolio ON transactions(portfolio_id);
CREATE INDEX idx_transactions_asset ON transactions(asset_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date DESC);

-- ============================================================
-- 2. MODULE 1: MODERN PORTFOLIO THEORY
-- ============================================================

-- 2.1 Optimization Results
CREATE TABLE optimization_results (
    result_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    optimization_type VARCHAR(50) NOT NULL,
    target_return DECIMAL(10,6),
    risk_free_rate DECIMAL(8,6) NOT NULL,
    expected_return DECIMAL(10,6) NOT NULL,
    expected_volatility DECIMAL(10,6) NOT NULL,
    sharpe_ratio DECIMAL(10,6),
    optimal_weights JSONB NOT NULL,
    constraints_used JSONB DEFAULT '{}',
    input_parameters JSONB DEFAULT '{}',
    solver_status VARCHAR(50),
    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_optimization_portfolio ON optimization_results(portfolio_id);
CREATE INDEX idx_optimization_date ON optimization_results(calculated_at DESC);
CREATE INDEX idx_optimization_type ON optimization_results(optimization_type);

-- 2.2 Efficient Frontier Points
CREATE TABLE efficient_frontier (
    frontier_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    result_id UUID NOT NULL REFERENCES optimization_results(result_id) ON DELETE CASCADE,
    point_type VARCHAR(20) NOT NULL,
    return_value DECIMAL(10,6) NOT NULL,
    risk_value DECIMAL(10,6) NOT NULL,
    sharpe_ratio DECIMAL(10,6),
    weights JSONB NOT NULL,
    point_order INTEGER
);

CREATE INDEX idx_frontier_result ON efficient_frontier(result_id);
CREATE INDEX idx_frontier_type ON efficient_frontier(point_type);

-- 2.3 Correlation Matrices
CREATE TABLE correlation_matrices (
    matrix_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    asset_ids UUID[] NOT NULL,
    asset_symbols VARCHAR(20)[],
    correlation_matrix DOUBLE PRECISION[][] NOT NULL,
    covariance_matrix DOUBLE PRECISION[][] NOT NULL,
    annualized BOOLEAN DEFAULT true,
    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_correlation_portfolio ON correlation_matrices(portfolio_id);
CREATE INDEX idx_correlation_period ON correlation_matrices(period_start, period_end);

-- 2.4 Portfolio Metrics
CREATE TABLE portfolio_metrics (
    metric_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    calc_date DATE NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    period_type VARCHAR(20),

    -- Returns
    total_return DECIMAL(12,6),
    annualized_return DECIMAL(10,6),
    cumulative_return DECIMAL(12,6),
    benchmark_return DECIMAL(10,6),
    active_return DECIMAL(10,6),

    -- Risk Metrics
    volatility DECIMAL(10,6),
    downside_deviation DECIMAL(10,6),
    max_drawdown DECIMAL(10,6),
    var_95 DECIMAL(10,6),
    var_99 DECIMAL(10,6),
    cvar_95 DECIMAL(10,6),

    -- Risk-Adjusted Returns
    sharpe_ratio DECIMAL(10,6),
    sortino_ratio DECIMAL(10,6),
    treynor_ratio DECIMAL(10,6),
    calmar_ratio DECIMAL(10,6),
    information_ratio DECIMAL(10,6),
    jensens_alpha DECIMAL(10,6),

    -- Beta & Correlation
    beta DECIMAL(10,6),
    correlation_to_benchmark DECIMAL(10,6),
    tracking_error DECIMAL(10,6),

    -- Risk Decomposition
    systematic_risk DECIMAL(10,6),
    idiosyncratic_risk DECIMAL(10,6),
    r_squared DECIMAL(10,6),

    -- Other
    risk_free_rate DECIMAL(8,6),
    num_observations INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT unique_portfolio_calc_date UNIQUE (portfolio_id, calc_date, period_type)
);

CREATE INDEX idx_metrics_portfolio_date ON portfolio_metrics(portfolio_id, calc_date DESC);
CREATE INDEX idx_metrics_period ON portfolio_metrics(period_start, period_end);

-- ============================================================
-- 3. MODULE 2: OPTIONS PRICING
-- ============================================================

-- 3.1 Option Contracts
CREATE TABLE option_contracts (
    option_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    underlying_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE RESTRICT,
    option_type option_type NOT NULL,
    strike_price DECIMAL(20,8) NOT NULL,
    expiry_date DATE NOT NULL,
    exercise_style exercise_style DEFAULT 'european',
    contract_size INTEGER DEFAULT 100,
    contract_symbol VARCHAR(50),
    exchange VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_options_underlying ON option_contracts(underlying_id);
CREATE INDEX idx_options_expiry ON option_contracts(expiry_date);
CREATE INDEX idx_options_strike ON option_contracts(strike_price);

-- 3.2 Option Valuations
CREATE TABLE option_valuations (
    valuation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    option_id UUID NOT NULL REFERENCES option_contracts(option_id) ON DELETE CASCADE,
    valuation_date DATE NOT NULL,
    model_type VARCHAR(50) NOT NULL,

    -- Input Parameters
    spot_price DECIMAL(20,8) NOT NULL,
    risk_free_rate DECIMAL(10,6) NOT NULL,
    volatility DECIMAL(10,6) NOT NULL,
    dividend_yield DECIMAL(10,6) DEFAULT 0,
    time_to_expiry DECIMAL(10,6) NOT NULL,

    -- Output Values
    option_price DECIMAL(20,8) NOT NULL,
    intrinsic_value DECIMAL(20,8),
    time_value DECIMAL(20,8),
    market_price DECIMAL(20,8),
    implied_volatility DECIMAL(10,6),

    -- Model Parameters
    model_params JSONB DEFAULT '{}',
    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_valuations_option ON option_valuations(option_id);
CREATE INDEX idx_valuations_date ON option_valuations(valuation_date DESC);

-- 3.3 Option Greeks
CREATE TABLE option_greeks (
    greek_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    valuation_id UUID NOT NULL REFERENCES option_valuations(valuation_id) ON DELETE CASCADE,

    -- First-Order Greeks
    delta DECIMAL(12,8),
    theta DECIMAL(12,8),
    vega DECIMAL(12,8),
    rho DECIMAL(12,8),

    -- Second-Order Greeks
    gamma DECIMAL(12,8),
    vanna DECIMAL(12,8),
    charm DECIMAL(12,8),
    volga DECIMAL(12,8),

    -- Third-Order Greeks
    speed DECIMAL(12,8),
    color DECIMAL(12,8),

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_greeks_valuation ON option_greeks(valuation_id);

-- ============================================================
-- 4. MODULE 3: FIXED INCOME
-- ============================================================

-- 4.1 Bonds
CREATE TABLE bonds (
    bond_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID REFERENCES assets(asset_id) ON DELETE CASCADE,
    isin VARCHAR(20) UNIQUE,
    cusip VARCHAR(20),

    -- Bond Terms
    face_value DECIMAL(20,2) NOT NULL DEFAULT 1000,
    coupon_rate DECIMAL(10,6) NOT NULL,
    coupon_frequency INTEGER DEFAULT 2,
    day_count_convention VARCHAR(20) DEFAULT '30/360',
    issue_date DATE NOT NULL,
    maturity_date DATE NOT NULL,
    first_coupon_date DATE,

    -- Issuer Info
    issuer VARCHAR(255),
    issuer_type VARCHAR(50),
    credit_rating VARCHAR(10),
    rating_agency VARCHAR(50),

    -- Special Features
    is_callable BOOLEAN DEFAULT false,
    call_schedule JSONB,
    is_puttable BOOLEAN DEFAULT false,
    put_schedule JSONB,
    is_convertible BOOLEAN DEFAULT false,
    conversion_terms JSONB,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_bonds_asset ON bonds(asset_id);
CREATE INDEX idx_bonds_maturity ON bonds(maturity_date);
CREATE INDEX idx_bonds_issuer ON bonds(issuer);

-- 4.2 Bond Valuations
CREATE TABLE bond_valuations (
    valuation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bond_id UUID NOT NULL REFERENCES bonds(bond_id) ON DELETE CASCADE,
    valuation_date DATE NOT NULL,

    -- Prices
    clean_price DECIMAL(12,6),
    dirty_price DECIMAL(12,6),
    accrued_interest DECIMAL(12,6),
    market_value DECIMAL(20,2),

    -- Yields
    yield_to_maturity DECIMAL(10,6),
    yield_to_call DECIMAL(10,6),
    yield_to_worst DECIMAL(10,6),
    current_yield DECIMAL(10,6),
    spread_to_benchmark DECIMAL(10,6),
    z_spread DECIMAL(10,6),
    oas DECIMAL(10,6),

    -- Duration & Convexity
    macaulay_duration DECIMAL(10,6),
    modified_duration DECIMAL(10,6),
    effective_duration DECIMAL(10,6),
    convexity DECIMAL(12,6),
    effective_convexity DECIMAL(12,6),

    -- Risk Metrics
    dv01 DECIMAL(12,6),
    pvbp DECIMAL(12,6),

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_bond_val_bond ON bond_valuations(bond_id);
CREATE INDEX idx_bond_val_date ON bond_valuations(valuation_date DESC);

-- 4.3 Yield Curves
CREATE TABLE yield_curves (
    curve_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    curve_date DATE NOT NULL,
    curve_type VARCHAR(50) NOT NULL,
    curve_name VARCHAR(100),
    currency VARCHAR(10) NOT NULL DEFAULT 'THB',
    country VARCHAR(50),

    -- Curve Data
    tenors DECIMAL[] NOT NULL,
    rates DECIMAL[] NOT NULL,
    rate_type VARCHAR(20) DEFAULT 'spot',

    -- Metadata
    source VARCHAR(50),
    interpolation_method VARCHAR(50) DEFAULT 'cubic_spline',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_yield_curves_date ON yield_curves(curve_date DESC);
CREATE INDEX idx_yield_curves_type ON yield_curves(curve_type, currency);

-- ============================================================
-- 5. MODULE 4: RISK MANAGEMENT
-- ============================================================

-- 5.1 VaR Calculations
CREATE TABLE var_calculations (
    var_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    calc_date DATE NOT NULL,

    -- Parameters
    method VARCHAR(50) NOT NULL,
    confidence_level DECIMAL(5,4) NOT NULL,
    holding_period INTEGER DEFAULT 1,
    lookback_period INTEGER DEFAULT 252,
    portfolio_value DECIMAL(20,2),

    -- Results
    var_value DECIMAL(20,2) NOT NULL,
    var_percent DECIMAL(10,6),
    cvar_value DECIMAL(20,2),
    cvar_percent DECIMAL(10,6),

    -- Component VaR
    marginal_var JSONB,
    component_var JSONB,
    incremental_var JSONB,

    -- Model Info
    model_params JSONB DEFAULT '{}',
    num_simulations INTEGER,
    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_var_portfolio ON var_calculations(portfolio_id);
CREATE INDEX idx_var_date ON var_calculations(calc_date DESC);
CREATE INDEX idx_var_method ON var_calculations(method);

-- 5.2 Stress Tests
CREATE TABLE stress_tests (
    stress_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    test_name VARCHAR(100) NOT NULL,
    test_type VARCHAR(50) NOT NULL,
    description TEXT,

    -- Shock Parameters
    shock_params JSONB NOT NULL,

    -- Results
    portfolio_value_before DECIMAL(20,2),
    portfolio_value_after DECIMAL(20,2),
    pnl_change DECIMAL(20,2),
    pnl_change_percent DECIMAL(10,6),
    worst_assets JSONB,
    best_assets JSONB,

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_stress_portfolio ON stress_tests(portfolio_id);
CREATE INDEX idx_stress_type ON stress_tests(test_type);

-- 5.3 Scenario Analyses
CREATE TABLE scenario_analyses (
    scenario_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    scenario_name VARCHAR(100) NOT NULL,
    description TEXT,
    probability DECIMAL(5,4),

    -- Scenario Definition
    assumptions JSONB NOT NULL,
    asset_shocks JSONB NOT NULL,
    correlation_adjustment JSONB,

    -- Results
    portfolio_return DECIMAL(10,6),
    portfolio_pnl DECIMAL(20,2),
    risk_metrics JSONB,

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_scenario_portfolio ON scenario_analyses(portfolio_id);

-- ============================================================
-- 6. MODULE 5: MONTE CARLO SIMULATION
-- ============================================================

-- 6.1 MC Simulations
CREATE TABLE mc_simulations (
    simulation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID REFERENCES portfolios(portfolio_id) ON DELETE SET NULL,
    asset_id UUID REFERENCES assets(asset_id) ON DELETE SET NULL,
    simulation_type VARCHAR(50) NOT NULL,
    simulation_name VARCHAR(100),

    -- Simulation Parameters
    num_simulations INTEGER NOT NULL DEFAULT 10000,
    time_horizon INTEGER NOT NULL,
    time_steps INTEGER NOT NULL,
    initial_value DECIMAL(20,2),

    -- Model Parameters
    drift_model VARCHAR(50) DEFAULT 'historical',
    volatility_model VARCHAR(50) DEFAULT 'historical',
    correlation_matrix_id UUID REFERENCES correlation_matrices(matrix_id),
    random_seed INTEGER,

    -- Summary Results
    mean_final_value DECIMAL(20,2),
    std_final_value DECIMAL(20,2),
    median_final_value DECIMAL(20,2),
    var_95 DECIMAL(20,2),
    var_99 DECIMAL(20,2),
    probability_of_loss DECIMAL(10,6),
    expected_shortfall DECIMAL(20,2),

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_mc_portfolio ON mc_simulations(portfolio_id);
CREATE INDEX idx_mc_asset ON mc_simulations(asset_id);
CREATE INDEX idx_mc_type ON mc_simulations(simulation_type);

-- 6.2 MC Results (Percentiles)
CREATE TABLE mc_results (
    result_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    simulation_id UUID NOT NULL REFERENCES mc_simulations(simulation_id) ON DELETE CASCADE,
    percentile DECIMAL(5,2) NOT NULL,
    value DECIMAL(20,2) NOT NULL,
    return_value DECIMAL(10,6)
);

CREATE INDEX idx_mc_results_sim ON mc_results(simulation_id);

-- 6.3 MC Paths (Sample paths for visualization)
CREATE TABLE mc_paths (
    path_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    simulation_id UUID NOT NULL REFERENCES mc_simulations(simulation_id) ON DELETE CASCADE,
    path_number INTEGER NOT NULL,
    path_type VARCHAR(20),
    path_values DECIMAL[] NOT NULL,
    final_value DECIMAL(20,2),
    final_return DECIMAL(10,6)
);

CREATE INDEX idx_mc_paths_sim ON mc_paths(simulation_id);

-- ============================================================
-- 7. MODULE 6: FACTOR MODELS
-- ============================================================

-- 7.1 Factor Definitions
CREATE TABLE factor_definitions (
    factor_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    factor_name VARCHAR(50) UNIQUE NOT NULL,
    factor_code VARCHAR(20) UNIQUE,
    factor_type VARCHAR(50) NOT NULL,
    description TEXT,
    source VARCHAR(100),
    source_url TEXT,
    methodology TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Pre-populate standard factors
INSERT INTO factor_definitions (factor_name, factor_code, factor_type, description) VALUES
    ('Market Risk Premium', 'MKT', 'market', 'Excess return of market over risk-free rate'),
    ('Small Minus Big', 'SMB', 'size', 'Size factor - small cap minus large cap'),
    ('High Minus Low', 'HML', 'value', 'Value factor - high B/M minus low B/M'),
    ('Momentum', 'MOM', 'momentum', 'Winners minus losers'),
    ('Robust Minus Weak', 'RMW', 'quality', 'Profitability factor'),
    ('Conservative Minus Aggressive', 'CMA', 'investment', 'Investment factor');

-- 7.2 Factor Returns
CREATE TABLE factor_returns (
    return_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    factor_id UUID NOT NULL REFERENCES factor_definitions(factor_id) ON DELETE CASCADE,
    date DATE NOT NULL,
    return_value DECIMAL(12,8) NOT NULL,
    source VARCHAR(50),
    CONSTRAINT unique_factor_date UNIQUE (factor_id, date)
);

CREATE INDEX idx_factor_returns_factor ON factor_returns(factor_id);
CREATE INDEX idx_factor_returns_date ON factor_returns(date DESC);

-- 7.3 Factor Exposures (Asset Betas)
CREATE TABLE factor_exposures (
    exposure_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    factor_id UUID NOT NULL REFERENCES factor_definitions(factor_id) ON DELETE CASCADE,
    estimation_date DATE NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,

    -- Regression Results
    beta_loading DECIMAL(10,6) NOT NULL,
    standard_error DECIMAL(10,6),
    t_statistic DECIMAL(10,6),
    p_value DECIMAL(10,6),

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_exposures_asset ON factor_exposures(asset_id);
CREATE INDEX idx_exposures_factor ON factor_exposures(factor_id);
CREATE INDEX idx_exposures_date ON factor_exposures(estimation_date DESC);

-- 7.4 Factor Regressions (Portfolio Level)
CREATE TABLE factor_regressions (
    regression_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_id UUID NOT NULL REFERENCES portfolios(portfolio_id) ON DELETE CASCADE,
    model_type VARCHAR(50) NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,

    -- Regression Results
    alpha DECIMAL(12,8),
    alpha_tstat DECIMAL(10,6),
    alpha_pvalue DECIMAL(10,6),
    factor_betas JSONB NOT NULL,

    -- Model Statistics
    r_squared DECIMAL(10,6),
    adj_r_squared DECIMAL(10,6),
    residual_std DECIMAL(10,6),
    f_statistic DECIMAL(10,6),
    f_pvalue DECIMAL(10,6),
    durbin_watson DECIMAL(10,6),
    num_observations INTEGER,

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_regressions_portfolio ON factor_regressions(portfolio_id);
CREATE INDEX idx_regressions_model ON factor_regressions(model_type);
CREATE INDEX idx_regressions_period ON factor_regressions(period_start, period_end);

-- ============================================================
-- 8. MODULE 7: TIME SERIES
-- ============================================================

-- 8.1 Time Series Models
CREATE TABLE ts_models (
    model_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    model_type VARCHAR(50) NOT NULL,
    model_name VARCHAR(100),
    target_variable VARCHAR(50) DEFAULT 'returns',

    -- Training Period
    train_start DATE NOT NULL,
    train_end DATE NOT NULL,
    num_observations INTEGER,

    -- Model Parameters
    parameters JSONB NOT NULL,

    -- Model Diagnostics
    aic DECIMAL(12,4),
    bic DECIMAL(12,4),
    log_likelihood DECIMAL(12,4),
    rmse DECIMAL(12,8),
    mae DECIMAL(12,8),
    mape DECIMAL(10,6),

    -- Residual Diagnostics
    ljung_box_stat DECIMAL(10,4),
    ljung_box_pvalue DECIMAL(10,6),
    jarque_bera_stat DECIMAL(10,4),
    jarque_bera_pvalue DECIMAL(10,6),

    fitted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ts_models_asset ON ts_models(asset_id);
CREATE INDEX idx_ts_models_type ON ts_models(model_type);

-- 8.2 Time Series Forecasts
CREATE TABLE ts_forecasts (
    forecast_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id UUID NOT NULL REFERENCES ts_models(model_id) ON DELETE CASCADE,
    forecast_date DATE NOT NULL,
    horizon INTEGER NOT NULL,
    target_date DATE NOT NULL,

    -- Forecast Values
    predicted_value DECIMAL(20,8) NOT NULL,
    lower_bound_95 DECIMAL(20,8),
    upper_bound_95 DECIMAL(20,8),
    lower_bound_80 DECIMAL(20,8),
    upper_bound_80 DECIMAL(20,8),

    -- Actual (filled in later)
    actual_value DECIMAL(20,8),
    forecast_error DECIMAL(20,8),
    absolute_error DECIMAL(20,8),

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_forecasts_model ON ts_forecasts(model_id);
CREATE INDEX idx_forecasts_target ON ts_forecasts(target_date);
CREATE INDEX idx_forecasts_horizon ON ts_forecasts(horizon);

-- 8.3 Volatility Models (GARCH Family)
CREATE TABLE volatility_models (
    vol_model_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    model_type VARCHAR(50) NOT NULL,

    -- Training Period
    train_start DATE NOT NULL,
    train_end DATE NOT NULL,

    -- Model Parameters
    parameters JSONB NOT NULL,

    -- Current Estimates
    current_volatility DECIMAL(10,6),
    long_run_volatility DECIMAL(10,6),
    half_life DECIMAL(10,4),
    persistence DECIMAL(10,6),

    -- Model Fit
    aic DECIMAL(12,4),
    bic DECIMAL(12,4),
    log_likelihood DECIMAL(12,4),

    fitted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_vol_models_asset ON volatility_models(asset_id);
CREATE INDEX idx_vol_models_type ON volatility_models(model_type);

-- ============================================================
-- 9. MODULE 8: DERIVATIVES
-- ============================================================

-- 9.1 Futures Contracts
CREATE TABLE futures_contracts (
    future_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    underlying_id UUID REFERENCES assets(asset_id) ON DELETE RESTRICT,
    contract_code VARCHAR(50) NOT NULL,
    contract_name VARCHAR(255),

    -- Contract Specs
    expiry_date DATE NOT NULL,
    contract_size DECIMAL(20,8) NOT NULL,
    tick_size DECIMAL(20,8),
    tick_value DECIMAL(20,8),
    currency VARCHAR(10) DEFAULT 'THB',

    -- Margin Requirements
    initial_margin DECIMAL(20,2),
    maintenance_margin DECIMAL(20,2),

    -- Settlement
    settlement_type settlement_type DEFAULT 'cash',
    last_trading_day DATE,
    first_notice_day DATE,

    exchange VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_futures_underlying ON futures_contracts(underlying_id);
CREATE INDEX idx_futures_expiry ON futures_contracts(expiry_date);

-- 9.2 Forward Contracts
CREATE TABLE forward_contracts (
    forward_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    underlying_id UUID REFERENCES assets(asset_id) ON DELETE RESTRICT,
    contract_name VARCHAR(255),

    -- Contract Terms
    delivery_date DATE NOT NULL,
    forward_price DECIMAL(20,8) NOT NULL,
    notional DECIMAL(20,2) NOT NULL,
    quantity DECIMAL(20,8),

    -- Parties
    counterparty VARCHAR(255),
    position position_type NOT NULL,

    trade_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_forwards_underlying ON forward_contracts(underlying_id);
CREATE INDEX idx_forwards_delivery ON forward_contracts(delivery_date);

-- 9.3 Swap Contracts
CREATE TABLE swap_contracts (
    swap_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    swap_type VARCHAR(50) NOT NULL,
    swap_name VARCHAR(255),

    -- Contract Terms
    notional DECIMAL(20,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'THB',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,

    -- Legs
    pay_leg JSONB NOT NULL,
    receive_leg JSONB NOT NULL,

    -- Payment Schedule
    payment_frequency VARCHAR(20),
    day_count_convention VARCHAR(20) DEFAULT 'ACT/365',
    business_day_convention VARCHAR(20) DEFAULT 'modified_following',

    counterparty VARCHAR(255),
    trade_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_swaps_type ON swap_contracts(swap_type);
CREATE INDEX idx_swaps_end ON swap_contracts(end_date);

-- 9.4 Derivative Valuations
CREATE TABLE derivative_valuations (
    valuation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    derivative_type VARCHAR(50) NOT NULL,
    derivative_id UUID NOT NULL,
    valuation_date DATE NOT NULL,

    -- Values
    market_value DECIMAL(20,2),
    theoretical_value DECIMAL(20,2),
    basis DECIMAL(20,2),

    -- Model Info
    model_type VARCHAR(50),
    model_params JSONB DEFAULT '{}',
    spot_price DECIMAL(20,8),
    risk_free_rate DECIMAL(10,6),

    -- Greeks (if applicable)
    delta DECIMAL(12,8),
    gamma DECIMAL(12,8),
    vega DECIMAL(12,8),
    theta DECIMAL(12,8),
    rho DECIMAL(12,8),

    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_deriv_val_type ON derivative_valuations(derivative_type, derivative_id);
CREATE INDEX idx_deriv_val_date ON derivative_valuations(valuation_date DESC);

-- ============================================================
-- 10. SYSTEM TABLES
-- ============================================================

-- 10.1 App Settings
CREATE TABLE app_settings (
    setting_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    setting_key VARCHAR(100) UNIQUE NOT NULL,
    setting_value TEXT,
    value_type VARCHAR(20) DEFAULT 'string',
    description TEXT,
    category VARCHAR(50),
    is_sensitive BOOLEAN DEFAULT false,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert default settings
INSERT INTO app_settings (setting_key, setting_value, value_type, category, description) VALUES
    ('default_risk_free_rate', '0.02', 'decimal', 'mpt', 'Default risk-free rate (annual)'),
    ('default_benchmark', '^SET', 'string', 'mpt', 'Default benchmark symbol'),
    ('yahoo_finance_enabled', 'true', 'boolean', 'data', 'Enable Yahoo Finance data fetching'),
    ('var_confidence_level', '0.95', 'decimal', 'risk', 'Default VaR confidence level'),
    ('mc_default_simulations', '10000', 'integer', 'monte_carlo', 'Default number of MC simulations'),
    ('price_history_days', '365', 'integer', 'data', 'Days of price history to fetch');

-- 10.2 Calculation Log (Audit Trail)
CREATE TABLE calculation_log (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    module VARCHAR(50) NOT NULL,
    operation VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id UUID,

    -- Execution Details
    input_params JSONB,
    result_summary JSONB,
    execution_time_ms INTEGER,

    -- Status
    status VARCHAR(20) DEFAULT 'success',
    error_message TEXT,
    error_stack TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_calc_log_module ON calculation_log(module);
CREATE INDEX idx_calc_log_entity ON calculation_log(entity_type, entity_id);
CREATE INDEX idx_calc_log_date ON calculation_log(created_at DESC);
CREATE INDEX idx_calc_log_status ON calculation_log(status);

-- ============================================================
-- HELPER FUNCTIONS
-- ============================================================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply triggers to relevant tables
CREATE TRIGGER trigger_assets_updated
    BEFORE UPDATE ON assets
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER trigger_portfolios_updated
    BEFORE UPDATE ON portfolios
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER trigger_holdings_updated
    BEFORE UPDATE ON portfolio_holdings
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- ============================================================
-- COMPLETION MESSAGE
-- ============================================================
DO $$
BEGIN
    RAISE NOTICE '================================================';
    RAISE NOTICE 'CqfOracle Database Schema Created Successfully!';
    RAISE NOTICE '================================================';
    RAISE NOTICE 'Total Tables: 34';
    RAISE NOTICE 'Modules: 8 + Core + System';
    RAISE NOTICE '================================================';
END $$;
