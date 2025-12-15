# CqfOracle Database - Entity Relationship Diagram

> **Database:** `postgresql://davidsamanyaporn@localhost:5432/CqfOracle`
> **Generated:** 2025-12-15
> **Total Tables:** 35

---

## Table of Contents

1. [ER Diagram Overview](#er-diagram-overview)
2. [Core Entities](#1-core-entities)
3. [Module 1: Modern Portfolio Theory](#2-module-1-modern-portfolio-theory-mpt)
4. [Module 2: Options Pricing](#3-module-2-options-pricing)
5. [Module 3: Fixed Income](#4-module-3-fixed-income)
6. [Module 4: Risk Management](#5-module-4-risk-management)
7. [Module 5: Monte Carlo Simulation](#6-module-5-monte-carlo-simulation)
8. [Module 6: Factor Models](#7-module-6-factor-models)
9. [Module 7: Time Series](#8-module-7-time-series)
10. [Module 8: Derivatives](#9-module-8-derivatives)
11. [System Tables](#10-system-tables)
12. [Relationships Summary](#relationships-summary)

---

## ER Diagram Overview

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                    CqfOracle Database                                    │
│                              Quantitative Finance Platform                               │
└─────────────────────────────────────────────────────────────────────────────────────────┘

                                    ┌──────────────┐
                                    │   assets     │
                                    │   (master)   │
                                    └──────┬───────┘
                                           │
           ┌───────────────┬───────────────┼───────────────┬───────────────┐
           │               │               │               │               │
           ▼               ▼               ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ historical  │ │   option    │ │   bonds     │ │  futures    │ │  ts_models  │
    │  _prices    │ │ _contracts  │ │             │ │ _contracts  │ │             │
    └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘

                                    ┌──────────────┐
                                    │  portfolios  │
                                    │   (master)   │
                                    └──────┬───────┘
                                           │
       ┌───────────────┬───────────────┬───┴───┬───────────────┬───────────────┐
       │               │               │       │               │               │
       ▼               ▼               ▼       ▼               ▼               ▼
┌─────────────┐ ┌─────────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│  holdings   │ │transactions │ │ metrics  │ │   var    │ │  stress  │ │   mc     │
│             │ │             │ │          │ │  _calc   │ │  _tests  │ │  _sims   │
└─────────────┘ └─────────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘
```

---

## 1. Core Entities

### 1.1 `assets` - Master Asset Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `asset_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `symbol` | VARCHAR(20) | NOT NULL | Trading symbol (e.g., "PTT.BK", "AAPL", "BTC-USD") |
| `name` | VARCHAR(255) | NOT NULL | Full asset name |
| `asset_type` | ENUM | NOT NULL | Asset classification |
| `exchange` | VARCHAR(50) | | Exchange code (SET, NYSE, NASDAQ, BINANCE) |
| `currency` | VARCHAR(10) | DEFAULT 'THB' | Trading currency |
| `sector` | VARCHAR(100) | | Industry sector |
| `industry` | VARCHAR(100) | | Specific industry |
| `country` | VARCHAR(50) | DEFAULT 'Thailand' | Country of origin |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `metadata` | JSONB | DEFAULT '{}' | Additional metadata |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**ENUM `asset_type`:**
```sql
CREATE TYPE asset_type AS ENUM (
    'thai_stock',    -- SET stocks
    'us_stock',      -- US stocks
    'crypto',        -- Cryptocurrency
    'etf',           -- ETF
    'mutual_fund',   -- Mutual Fund
    'bond',          -- Bond
    'commodity',     -- Commodity
    'forex',         -- Foreign Exchange
    'index',         -- Market Index
    'other'
);
```

**Indexes:**
```sql
CREATE UNIQUE INDEX idx_assets_symbol_exchange ON assets(symbol, exchange);
CREATE INDEX idx_assets_type ON assets(asset_type);
CREATE INDEX idx_assets_sector ON assets(sector);
```

---

### 1.2 `portfolios` - Portfolio Master

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `portfolio_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `name` | VARCHAR(100) | NOT NULL | Portfolio name |
| `description` | TEXT | | Portfolio description |
| `base_currency` | VARCHAR(10) | DEFAULT 'THB' | Base currency |
| `benchmark_symbol` | VARCHAR(20) | DEFAULT '^SET' | Benchmark index symbol |
| `risk_free_rate` | DECIMAL(8,6) | DEFAULT 0.02 | Risk-free rate (annual) |
| `initial_capital` | DECIMAL(20,2) | | Starting capital |
| `inception_date` | DATE | | Portfolio start date |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Indexes:**
```sql
CREATE INDEX idx_portfolios_active ON portfolios(is_active);
```

---

### 1.3 `portfolio_holdings` - Asset Allocations

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `holding_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios | Parent portfolio |
| `asset_id` | UUID | FK → assets | Asset reference |
| `weight` | DECIMAL(8,6) | NOT NULL, CHECK (0 <= weight <= 1) | Current weight (0.00-1.00) |
| `quantity` | DECIMAL(20,8) | | Number of shares/units |
| `average_cost` | DECIMAL(20,8) | | Average cost basis |
| `market_value` | DECIMAL(20,2) | | Current market value |
| `target_weight` | DECIMAL(8,6) | CHECK (0 <= target_weight <= 1) | Target allocation |
| `min_weight` | DECIMAL(8,6) | DEFAULT 0.00 | Minimum constraint |
| `max_weight` | DECIMAL(8,6) | DEFAULT 1.00 | Maximum constraint |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Constraints:**
```sql
ALTER TABLE portfolio_holdings
ADD CONSTRAINT unique_portfolio_asset UNIQUE (portfolio_id, asset_id);
```

**Indexes:**
```sql
CREATE INDEX idx_holdings_portfolio ON portfolio_holdings(portfolio_id);
CREATE INDEX idx_holdings_asset ON portfolio_holdings(asset_id);
```

---

### 1.4 `historical_prices` - Price History

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `price_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `asset_id` | UUID | FK → assets, NOT NULL | Asset reference |
| `date` | DATE | NOT NULL | Trading date |
| `open_price` | DECIMAL(20,8) | | Opening price |
| `high_price` | DECIMAL(20,8) | | Highest price |
| `low_price` | DECIMAL(20,8) | | Lowest price |
| `close_price` | DECIMAL(20,8) | NOT NULL | Closing price |
| `adj_close` | DECIMAL(20,8) | | Adjusted close (for splits/dividends) |
| `volume` | BIGINT | | Trading volume |
| `dividends` | DECIMAL(20,8) | DEFAULT 0 | Dividend amount |
| `stock_splits` | DECIMAL(10,6) | DEFAULT 1 | Split ratio |
| `source` | VARCHAR(50) | DEFAULT 'yahoo_finance' | Data source |
| `fetched_at` | TIMESTAMPTZ | DEFAULT NOW() | Fetch timestamp |

**Constraints:**
```sql
ALTER TABLE historical_prices
ADD CONSTRAINT unique_asset_date UNIQUE (asset_id, date);
```

**Indexes:**
```sql
CREATE INDEX idx_prices_asset_date ON historical_prices(asset_id, date DESC);
CREATE INDEX idx_prices_date ON historical_prices(date DESC);
```

---

### 1.5 `transactions` - Buy/Sell History

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `transaction_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `asset_id` | UUID | FK → assets, NOT NULL | Asset reference |
| `transaction_type` | ENUM | NOT NULL | Transaction type |
| `quantity` | DECIMAL(20,8) | NOT NULL | Number of shares |
| `price` | DECIMAL(20,8) | NOT NULL | Price per share |
| `fees` | DECIMAL(20,8) | DEFAULT 0 | Transaction fees |
| `taxes` | DECIMAL(20,8) | DEFAULT 0 | Taxes |
| `total_amount` | DECIMAL(20,2) | NOT NULL | Total transaction value |
| `transaction_date` | DATE | NOT NULL | Transaction date |
| `settlement_date` | DATE | | Settlement date |
| `notes` | TEXT | | Transaction notes |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**ENUM `transaction_type`:**
```sql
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
```

**Indexes:**
```sql
CREATE INDEX idx_transactions_portfolio ON transactions(portfolio_id);
CREATE INDEX idx_transactions_asset ON transactions(asset_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date DESC);
```

---

## 2. Module 1: Modern Portfolio Theory (MPT)

### 2.1 `optimization_results` - Optimization Snapshots

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `result_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `optimization_type` | VARCHAR(50) | NOT NULL | Type of optimization |
| `target_return` | DECIMAL(10,6) | | Target return (for target_return type) |
| `risk_free_rate` | DECIMAL(8,6) | NOT NULL | Risk-free rate used |
| `expected_return` | DECIMAL(10,6) | NOT NULL | Optimal portfolio return (μ_p) |
| `expected_volatility` | DECIMAL(10,6) | NOT NULL | Optimal portfolio volatility (σ_p) |
| `sharpe_ratio` | DECIMAL(10,6) | | Sharpe ratio |
| `optimal_weights` | JSONB | NOT NULL | Optimal weights {asset_id: weight} |
| `constraints_used` | JSONB | DEFAULT '{}' | Constraints applied |
| `input_parameters` | JSONB | DEFAULT '{}' | All input parameters |
| `solver_status` | VARCHAR(50) | | Optimization solver status |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Optimization Types:**
- `max_sharpe` - Maximize Sharpe Ratio (Tangency Portfolio)
- `min_variance` - Minimize Variance (GMVP)
- `target_return` - Minimize risk for target return
- `target_risk` - Maximize return for target risk
- `max_return` - Maximum return (no risk constraint)
- `risk_parity` - Equal risk contribution

**Indexes:**
```sql
CREATE INDEX idx_optimization_portfolio ON optimization_results(portfolio_id);
CREATE INDEX idx_optimization_date ON optimization_results(calculated_at DESC);
CREATE INDEX idx_optimization_type ON optimization_results(optimization_type);
```

---

### 2.2 `efficient_frontier` - Frontier Points

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `frontier_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `result_id` | UUID | FK → optimization_results | Parent optimization |
| `point_type` | VARCHAR(20) | NOT NULL | Point classification |
| `return_value` | DECIMAL(10,6) | NOT NULL | Expected return at this point |
| `risk_value` | DECIMAL(10,6) | NOT NULL | Volatility at this point |
| `sharpe_ratio` | DECIMAL(10,6) | | Sharpe ratio at this point |
| `weights` | JSONB | NOT NULL | Portfolio weights at this point |
| `point_order` | INTEGER | | Order on frontier (0 = min risk) |

**Point Types:**
- `gmvp` - Global Minimum Variance Portfolio
- `tangency` - Tangency Portfolio (Max Sharpe)
- `frontier` - Regular frontier point
- `current` - Current portfolio position

**Indexes:**
```sql
CREATE INDEX idx_frontier_result ON efficient_frontier(result_id);
CREATE INDEX idx_frontier_type ON efficient_frontier(point_type);
```

---

### 2.3 `correlation_matrices` - Correlation/Covariance Cache

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `matrix_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios | Portfolio reference |
| `period_start` | DATE | NOT NULL | Analysis start date |
| `period_end` | DATE | NOT NULL | Analysis end date |
| `asset_ids` | UUID[] | NOT NULL | Ordered list of asset IDs |
| `asset_symbols` | VARCHAR(20)[] | | Asset symbols (for display) |
| `correlation_matrix` | DOUBLE PRECISION[][] | NOT NULL | Correlation matrix (ρ) |
| `covariance_matrix` | DOUBLE PRECISION[][] | NOT NULL | Covariance matrix (Σ) |
| `annualized` | BOOLEAN | DEFAULT true | Is covariance annualized? |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_correlation_portfolio ON correlation_matrices(portfolio_id);
CREATE INDEX idx_correlation_period ON correlation_matrices(period_start, period_end);
```

---

### 2.4 `portfolio_metrics` - Performance Metrics History

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `metric_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `calc_date` | DATE | NOT NULL | Calculation date |
| `period_start` | DATE | NOT NULL | Period start |
| `period_end` | DATE | NOT NULL | Period end |
| `period_type` | VARCHAR(20) | | Period type (daily/weekly/monthly/yearly) |
| | | | |
| **Returns** | | | |
| `total_return` | DECIMAL(12,6) | | Total period return |
| `annualized_return` | DECIMAL(10,6) | | Annualized return (μ_p) |
| `cumulative_return` | DECIMAL(12,6) | | Cumulative return since inception |
| `benchmark_return` | DECIMAL(10,6) | | Benchmark return |
| `active_return` | DECIMAL(10,6) | | Return vs benchmark |
| | | | |
| **Risk Metrics** | | | |
| `volatility` | DECIMAL(10,6) | | Annualized std dev (σ_p) |
| `downside_deviation` | DECIMAL(10,6) | | Downside deviation |
| `max_drawdown` | DECIMAL(10,6) | | Maximum drawdown |
| `var_95` | DECIMAL(10,6) | | 95% VaR |
| `var_99` | DECIMAL(10,6) | | 99% VaR |
| `cvar_95` | DECIMAL(10,6) | | 95% CVaR (Expected Shortfall) |
| | | | |
| **Risk-Adjusted Returns** | | | |
| `sharpe_ratio` | DECIMAL(10,6) | | (μ_p - R_f) / σ_p |
| `sortino_ratio` | DECIMAL(10,6) | | (μ_p - R_f) / downside_dev |
| `treynor_ratio` | DECIMAL(10,6) | | (μ_p - R_f) / β_p |
| `calmar_ratio` | DECIMAL(10,6) | | Annualized return / Max drawdown |
| `information_ratio` | DECIMAL(10,6) | | Active return / Tracking error |
| `jensens_alpha` | DECIMAL(10,6) | | α = R_p - [R_f + β(R_m - R_f)] |
| | | | |
| **Beta & Correlation** | | | |
| `beta` | DECIMAL(10,6) | | Beta to benchmark (β_p) |
| `correlation_to_benchmark` | DECIMAL(10,6) | | Correlation to benchmark |
| `tracking_error` | DECIMAL(10,6) | | Std dev of active returns |
| | | | |
| **Risk Decomposition** | | | |
| `systematic_risk` | DECIMAL(10,6) | | β² × σ_m² |
| `idiosyncratic_risk` | DECIMAL(10,6) | | Total - Systematic |
| `r_squared` | DECIMAL(10,6) | | Systematic / Total |
| | | | |
| **Other** | | | |
| `risk_free_rate` | DECIMAL(8,6) | | R_f used in calculations |
| `num_observations` | INTEGER | | Number of data points |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Constraints:**
```sql
ALTER TABLE portfolio_metrics
ADD CONSTRAINT unique_portfolio_calc_date UNIQUE (portfolio_id, calc_date, period_type);
```

**Indexes:**
```sql
CREATE INDEX idx_metrics_portfolio_date ON portfolio_metrics(portfolio_id, calc_date DESC);
CREATE INDEX idx_metrics_period ON portfolio_metrics(period_start, period_end);
```

---

## 3. Module 2: Options Pricing

### 3.1 `option_contracts` - Option Definitions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `option_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `underlying_id` | UUID | FK → assets, NOT NULL | Underlying asset |
| `option_type` | ENUM | NOT NULL | Call or Put |
| `strike_price` | DECIMAL(20,8) | NOT NULL | Strike price (K) |
| `expiry_date` | DATE | NOT NULL | Expiration date (T) |
| `exercise_style` | ENUM | DEFAULT 'european' | Exercise style |
| `contract_size` | INTEGER | DEFAULT 100 | Shares per contract |
| `contract_symbol` | VARCHAR(50) | | Option symbol |
| `exchange` | VARCHAR(50) | | Trading exchange |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**ENUMs:**
```sql
CREATE TYPE option_type AS ENUM ('call', 'put');
CREATE TYPE exercise_style AS ENUM ('european', 'american', 'bermudan');
```

**Indexes:**
```sql
CREATE INDEX idx_options_underlying ON option_contracts(underlying_id);
CREATE INDEX idx_options_expiry ON option_contracts(expiry_date);
CREATE INDEX idx_options_strike ON option_contracts(strike_price);
```

---

### 3.2 `option_valuations` - Option Pricing Results

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `valuation_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `option_id` | UUID | FK → option_contracts, NOT NULL | Option reference |
| `valuation_date` | DATE | NOT NULL | Valuation date |
| `model_type` | VARCHAR(50) | NOT NULL | Pricing model used |
| | | | |
| **Input Parameters** | | | |
| `spot_price` | DECIMAL(20,8) | NOT NULL | Underlying spot price (S) |
| `risk_free_rate` | DECIMAL(10,6) | NOT NULL | Risk-free rate (r) |
| `volatility` | DECIMAL(10,6) | NOT NULL | Implied/Historical vol (σ) |
| `dividend_yield` | DECIMAL(10,6) | DEFAULT 0 | Dividend yield (q) |
| `time_to_expiry` | DECIMAL(10,6) | NOT NULL | Time to expiry in years (T) |
| | | | |
| **Output Values** | | | |
| `option_price` | DECIMAL(20,8) | NOT NULL | Calculated option price |
| `intrinsic_value` | DECIMAL(20,8) | | Intrinsic value |
| `time_value` | DECIMAL(20,8) | | Time value |
| `market_price` | DECIMAL(20,8) | | Actual market price |
| `implied_volatility` | DECIMAL(10,6) | | Implied volatility (if market price given) |
| | | | |
| **Model Parameters** | | | |
| `model_params` | JSONB | DEFAULT '{}' | Model-specific parameters |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Model Types:**
- `black_scholes` - Black-Scholes-Merton
- `binomial_crr` - Cox-Ross-Rubinstein Binomial
- `binomial_jr` - Jarrow-Rudd Binomial
- `trinomial` - Trinomial Tree
- `monte_carlo` - Monte Carlo Simulation
- `baw` - Barone-Adesi Whaley (American)

**Indexes:**
```sql
CREATE INDEX idx_valuations_option ON option_valuations(option_id);
CREATE INDEX idx_valuations_date ON option_valuations(valuation_date DESC);
```

---

### 3.3 `option_greeks` - Greeks Calculations

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `greek_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `valuation_id` | UUID | FK → option_valuations, NOT NULL | Valuation reference |
| | | | |
| **First-Order Greeks** | | | |
| `delta` | DECIMAL(12,8) | | ∂V/∂S - Price sensitivity |
| `theta` | DECIMAL(12,8) | | ∂V/∂t - Time decay (per day) |
| `vega` | DECIMAL(12,8) | | ∂V/∂σ - Volatility sensitivity |
| `rho` | DECIMAL(12,8) | | ∂V/∂r - Interest rate sensitivity |
| | | | |
| **Second-Order Greeks** | | | |
| `gamma` | DECIMAL(12,8) | | ∂²V/∂S² - Delta sensitivity |
| `vanna` | DECIMAL(12,8) | | ∂²V/∂S∂σ - Delta-vol sensitivity |
| `charm` | DECIMAL(12,8) | | ∂²V/∂S∂t - Delta decay |
| `volga` | DECIMAL(12,8) | | ∂²V/∂σ² - Vega convexity |
| | | | |
| **Third-Order Greeks** | | | |
| `speed` | DECIMAL(12,8) | | ∂³V/∂S³ - Gamma sensitivity |
| `color` | DECIMAL(12,8) | | ∂³V/∂S²∂t - Gamma decay |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_greeks_valuation ON option_greeks(valuation_id);
```

---

## 4. Module 3: Fixed Income

### 4.1 `bonds` - Bond Details

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `bond_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `asset_id` | UUID | FK → assets | Link to master asset |
| `isin` | VARCHAR(20) | UNIQUE | ISIN code |
| `cusip` | VARCHAR(20) | | CUSIP code |
| | | | |
| **Bond Terms** | | | |
| `face_value` | DECIMAL(20,2) | NOT NULL, DEFAULT 1000 | Par value |
| `coupon_rate` | DECIMAL(10,6) | NOT NULL | Annual coupon rate |
| `coupon_frequency` | INTEGER | DEFAULT 2 | Payments per year |
| `day_count_convention` | VARCHAR(20) | DEFAULT '30/360' | Day count method |
| `issue_date` | DATE | NOT NULL | Issue date |
| `maturity_date` | DATE | NOT NULL | Maturity date |
| `first_coupon_date` | DATE | | First coupon payment date |
| | | | |
| **Issuer Info** | | | |
| `issuer` | VARCHAR(255) | | Bond issuer name |
| `issuer_type` | VARCHAR(50) | | Government/Corporate/Municipal |
| `credit_rating` | VARCHAR(10) | | Credit rating (AAA, AA+, etc.) |
| `rating_agency` | VARCHAR(50) | | Rating agency |
| | | | |
| **Special Features** | | | |
| `is_callable` | BOOLEAN | DEFAULT false | Callable bond |
| `call_schedule` | JSONB | | Call dates and prices |
| `is_puttable` | BOOLEAN | DEFAULT false | Puttable bond |
| `put_schedule` | JSONB | | Put dates and prices |
| `is_convertible` | BOOLEAN | DEFAULT false | Convertible bond |
| `conversion_terms` | JSONB | | Conversion details |
| | | | |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_bonds_asset ON bonds(asset_id);
CREATE INDEX idx_bonds_maturity ON bonds(maturity_date);
CREATE INDEX idx_bonds_issuer ON bonds(issuer);
```

---

### 4.2 `bond_valuations` - Bond Analytics

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `valuation_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `bond_id` | UUID | FK → bonds, NOT NULL | Bond reference |
| `valuation_date` | DATE | NOT NULL | Valuation date |
| | | | |
| **Prices** | | | |
| `clean_price` | DECIMAL(12,6) | | Clean price (% of par) |
| `dirty_price` | DECIMAL(12,6) | | Dirty price (with accrued) |
| `accrued_interest` | DECIMAL(12,6) | | Accrued interest |
| `market_value` | DECIMAL(20,2) | | Total market value |
| | | | |
| **Yields** | | | |
| `yield_to_maturity` | DECIMAL(10,6) | | YTM |
| `yield_to_call` | DECIMAL(10,6) | | YTC (if callable) |
| `yield_to_worst` | DECIMAL(10,6) | | YTW |
| `current_yield` | DECIMAL(10,6) | | Current yield |
| `spread_to_benchmark` | DECIMAL(10,6) | | Spread over benchmark |
| `z_spread` | DECIMAL(10,6) | | Z-spread |
| `oas` | DECIMAL(10,6) | | Option-adjusted spread |
| | | | |
| **Duration & Convexity** | | | |
| `macaulay_duration` | DECIMAL(10,6) | | Macaulay duration |
| `modified_duration` | DECIMAL(10,6) | | Modified duration |
| `effective_duration` | DECIMAL(10,6) | | Effective duration |
| `convexity` | DECIMAL(12,6) | | Convexity |
| `effective_convexity` | DECIMAL(12,6) | | Effective convexity |
| | | | |
| **Risk Metrics** | | | |
| `dv01` | DECIMAL(12,6) | | Dollar value of 01 |
| `pvbp` | DECIMAL(12,6) | | Price value of basis point |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_bond_val_bond ON bond_valuations(bond_id);
CREATE INDEX idx_bond_val_date ON bond_valuations(valuation_date DESC);
```

---

### 4.3 `yield_curves` - Interest Rate Curves

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `curve_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `curve_date` | DATE | NOT NULL | Curve date |
| `curve_type` | VARCHAR(50) | NOT NULL | Curve classification |
| `curve_name` | VARCHAR(100) | | Curve name |
| `currency` | VARCHAR(10) | NOT NULL, DEFAULT 'THB' | Currency |
| `country` | VARCHAR(50) | | Country |
| | | | |
| **Curve Data** | | | |
| `tenors` | DECIMAL[] | NOT NULL | Tenor points (in years) |
| `rates` | DECIMAL[] | NOT NULL | Rates at each tenor |
| `rate_type` | VARCHAR(20) | DEFAULT 'spot' | spot/forward/par |
| | | | |
| **Metadata** | | | |
| `source` | VARCHAR(50) | | Data source |
| `interpolation_method` | VARCHAR(50) | DEFAULT 'cubic_spline' | Interpolation method |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Curve Types:**
- `government` - Government bond curve
- `swap` - Interest rate swap curve
- `corporate_aaa` - Corporate AAA curve
- `corporate_bbb` - Corporate BBB curve
- `libor` - LIBOR curve
- `sofr` - SOFR curve
- `thor` - Thai Overnight Repo Rate

**Indexes:**
```sql
CREATE INDEX idx_yield_curves_date ON yield_curves(curve_date DESC);
CREATE INDEX idx_yield_curves_type ON yield_curves(curve_type, currency);
```

---

## 5. Module 4: Risk Management

### 5.1 `var_calculations` - Value at Risk

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `var_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `calc_date` | DATE | NOT NULL | Calculation date |
| | | | |
| **Parameters** | | | |
| `method` | VARCHAR(50) | NOT NULL | VaR method |
| `confidence_level` | DECIMAL(5,4) | NOT NULL | Confidence (0.95, 0.99) |
| `holding_period` | INTEGER | DEFAULT 1 | Holding period (days) |
| `lookback_period` | INTEGER | DEFAULT 252 | Historical lookback |
| `portfolio_value` | DECIMAL(20,2) | | Portfolio value |
| | | | |
| **Results** | | | |
| `var_value` | DECIMAL(20,2) | NOT NULL | VaR in currency |
| `var_percent` | DECIMAL(10,6) | | VaR as % of portfolio |
| `cvar_value` | DECIMAL(20,2) | | CVaR (Expected Shortfall) |
| `cvar_percent` | DECIMAL(10,6) | | CVaR as % |
| | | | |
| **Component VaR** | | | |
| `marginal_var` | JSONB | | Marginal VaR by asset |
| `component_var` | JSONB | | Component VaR by asset |
| `incremental_var` | JSONB | | Incremental VaR by asset |
| | | | |
| **Model Info** | | | |
| `model_params` | JSONB | DEFAULT '{}' | Model parameters |
| `num_simulations` | INTEGER | | MC simulations (if MC method) |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**VaR Methods:**
- `historical` - Historical simulation
- `parametric` - Variance-covariance (Delta-Normal)
- `monte_carlo` - Monte Carlo simulation
- `cornish_fisher` - Cornish-Fisher expansion

**Indexes:**
```sql
CREATE INDEX idx_var_portfolio ON var_calculations(portfolio_id);
CREATE INDEX idx_var_date ON var_calculations(calc_date DESC);
CREATE INDEX idx_var_method ON var_calculations(method);
```

---

### 5.2 `stress_tests` - Stress Testing

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `stress_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `test_name` | VARCHAR(100) | NOT NULL | Stress test name |
| `test_type` | VARCHAR(50) | NOT NULL | Test type |
| `description` | TEXT | | Test description |
| | | | |
| **Shock Parameters** | | | |
| `shock_params` | JSONB | NOT NULL | Shock definitions |
| | | | |
| **Results** | | | |
| `portfolio_value_before` | DECIMAL(20,2) | | Value before stress |
| `portfolio_value_after` | DECIMAL(20,2) | | Value after stress |
| `pnl_change` | DECIMAL(20,2) | | P&L change |
| `pnl_change_percent` | DECIMAL(10,6) | | P&L change % |
| `worst_assets` | JSONB | | Most affected assets |
| `best_assets` | JSONB | | Least affected assets |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Test Types:**
- `historical` - Historical scenario (e.g., 2008 crisis)
- `hypothetical` - User-defined scenario
- `sensitivity` - Single factor sensitivity
- `reverse` - Reverse stress test

**Example shock_params:**
```json
{
  "equity_shock": -0.20,
  "rate_shock": 0.01,
  "vol_shock": 0.50,
  "fx_shock": -0.10
}
```

**Indexes:**
```sql
CREATE INDEX idx_stress_portfolio ON stress_tests(portfolio_id);
CREATE INDEX idx_stress_type ON stress_tests(test_type);
```

---

### 5.3 `scenario_analyses` - Scenario Analysis

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `scenario_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `scenario_name` | VARCHAR(100) | NOT NULL | Scenario name |
| `description` | TEXT | | Scenario description |
| `probability` | DECIMAL(5,4) | | Scenario probability |
| | | | |
| **Scenario Definition** | | | |
| `assumptions` | JSONB | NOT NULL | Economic assumptions |
| `asset_shocks` | JSONB | NOT NULL | Per-asset return shocks |
| `correlation_adjustment` | JSONB | | Correlation changes |
| | | | |
| **Results** | | | |
| `portfolio_return` | DECIMAL(10,6) | | Expected portfolio return |
| `portfolio_pnl` | DECIMAL(20,2) | | Expected P&L |
| `risk_metrics` | JSONB | | Risk metrics under scenario |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_scenario_portfolio ON scenario_analyses(portfolio_id);
```

---

## 6. Module 5: Monte Carlo Simulation

### 6.1 `mc_simulations` - Simulation Definitions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `simulation_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios | Portfolio (or NULL for single asset) |
| `asset_id` | UUID | FK → assets | Asset (for single asset sim) |
| `simulation_type` | VARCHAR(50) | NOT NULL | Simulation type |
| `simulation_name` | VARCHAR(100) | | Simulation name |
| | | | |
| **Simulation Parameters** | | | |
| `num_simulations` | INTEGER | NOT NULL, DEFAULT 10000 | Number of paths |
| `time_horizon` | INTEGER | NOT NULL | Horizon in days |
| `time_steps` | INTEGER | NOT NULL | Steps per path |
| `initial_value` | DECIMAL(20,2) | | Starting value |
| | | | |
| **Model Parameters** | | | |
| `drift_model` | VARCHAR(50) | DEFAULT 'historical' | Drift estimation |
| `volatility_model` | VARCHAR(50) | DEFAULT 'historical' | Volatility model |
| `correlation_matrix_id` | UUID | FK → correlation_matrices | Correlation matrix |
| `random_seed` | INTEGER | | Random seed (reproducibility) |
| | | | |
| **Summary Results** | | | |
| `mean_final_value` | DECIMAL(20,2) | | Mean ending value |
| `std_final_value` | DECIMAL(20,2) | | Std dev of ending value |
| `median_final_value` | DECIMAL(20,2) | | Median ending value |
| `var_95` | DECIMAL(20,2) | | 95% VaR from simulation |
| `var_99` | DECIMAL(20,2) | | 99% VaR from simulation |
| `probability_of_loss` | DECIMAL(10,6) | | P(ending < initial) |
| `expected_shortfall` | DECIMAL(20,2) | | CVaR |
| | | | |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Simulation Types:**
- `price` - Single asset price simulation
- `portfolio` - Portfolio value simulation
- `option` - Option pricing via MC
- `var` - VaR calculation via MC

**Indexes:**
```sql
CREATE INDEX idx_mc_portfolio ON mc_simulations(portfolio_id);
CREATE INDEX idx_mc_asset ON mc_simulations(asset_id);
CREATE INDEX idx_mc_type ON mc_simulations(simulation_type);
```

---

### 6.2 `mc_results` - Simulation Percentiles

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `result_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `simulation_id` | UUID | FK → mc_simulations, NOT NULL | Simulation reference |
| `percentile` | DECIMAL(5,2) | NOT NULL | Percentile (1, 5, 10, 25, 50, 75, 90, 95, 99) |
| `value` | DECIMAL(20,2) | NOT NULL | Value at percentile |
| `return_value` | DECIMAL(10,6) | | Return at percentile |

**Indexes:**
```sql
CREATE INDEX idx_mc_results_sim ON mc_results(simulation_id);
```

---

### 6.3 `mc_paths` - Sample Paths (Optional, for visualization)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `path_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `simulation_id` | UUID | FK → mc_simulations, NOT NULL | Simulation reference |
| `path_number` | INTEGER | NOT NULL | Path index |
| `path_type` | VARCHAR(20) | | Classification |
| `path_values` | DECIMAL[] | NOT NULL | Values at each time step |
| `final_value` | DECIMAL(20,2) | | Ending value |
| `final_return` | DECIMAL(10,6) | | Total return |

**Path Types:**
- `median` - Median path
- `best` - Best performing path
- `worst` - Worst performing path
- `var_95` - 5th percentile path
- `sample` - Random sample paths

---

## 7. Module 6: Factor Models

### 7.1 `factor_definitions` - Factor Master

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `factor_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `factor_name` | VARCHAR(50) | UNIQUE, NOT NULL | Factor name |
| `factor_code` | VARCHAR(20) | UNIQUE | Short code |
| `factor_type` | VARCHAR(50) | NOT NULL | Factor classification |
| `description` | TEXT | | Factor description |
| `source` | VARCHAR(100) | | Data source |
| `source_url` | TEXT | | Source URL |
| `methodology` | TEXT | | Calculation methodology |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Factor Types:**
- `market` - Market factor (MKT-RF)
- `size` - Size factor (SMB)
- `value` - Value factor (HML)
- `momentum` - Momentum factor (MOM/UMD)
- `quality` - Quality/Profitability factor (RMW)
- `investment` - Investment factor (CMA)
- `volatility` - Low volatility factor
- `liquidity` - Liquidity factor
- `custom` - Custom factor

**Pre-populated factors:**
```sql
INSERT INTO factor_definitions (factor_name, factor_code, factor_type) VALUES
('Market Risk Premium', 'MKT', 'market'),
('Small Minus Big', 'SMB', 'size'),
('High Minus Low', 'HML', 'value'),
('Momentum', 'MOM', 'momentum'),
('Robust Minus Weak', 'RMW', 'quality'),
('Conservative Minus Aggressive', 'CMA', 'investment');
```

---

### 7.2 `factor_returns` - Factor Return History

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `return_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `factor_id` | UUID | FK → factor_definitions, NOT NULL | Factor reference |
| `date` | DATE | NOT NULL | Return date |
| `return_value` | DECIMAL(12,8) | NOT NULL | Factor return |
| `source` | VARCHAR(50) | | Data source |

**Constraints:**
```sql
ALTER TABLE factor_returns
ADD CONSTRAINT unique_factor_date UNIQUE (factor_id, date);
```

**Indexes:**
```sql
CREATE INDEX idx_factor_returns_factor ON factor_returns(factor_id);
CREATE INDEX idx_factor_returns_date ON factor_returns(date DESC);
```

---

### 7.3 `factor_exposures` - Asset Factor Betas

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `exposure_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `asset_id` | UUID | FK → assets, NOT NULL | Asset reference |
| `factor_id` | UUID | FK → factor_definitions, NOT NULL | Factor reference |
| `estimation_date` | DATE | NOT NULL | Estimation date |
| `period_start` | DATE | NOT NULL | Estimation period start |
| `period_end` | DATE | NOT NULL | Estimation period end |
| | | | |
| **Regression Results** | | | |
| `beta_loading` | DECIMAL(10,6) | NOT NULL | Factor beta |
| `standard_error` | DECIMAL(10,6) | | Beta standard error |
| `t_statistic` | DECIMAL(10,6) | | T-statistic |
| `p_value` | DECIMAL(10,6) | | P-value |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_exposures_asset ON factor_exposures(asset_id);
CREATE INDEX idx_exposures_factor ON factor_exposures(factor_id);
CREATE INDEX idx_exposures_date ON factor_exposures(estimation_date DESC);
```

---

### 7.4 `factor_regressions` - Portfolio Factor Regressions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `regression_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `portfolio_id` | UUID | FK → portfolios, NOT NULL | Portfolio reference |
| `model_type` | VARCHAR(50) | NOT NULL | Factor model type |
| `period_start` | DATE | NOT NULL | Regression period start |
| `period_end` | DATE | NOT NULL | Regression period end |
| | | | |
| **Regression Results** | | | |
| `alpha` | DECIMAL(12,8) | | Jensen's Alpha (intercept) |
| `alpha_tstat` | DECIMAL(10,6) | | Alpha t-statistic |
| `alpha_pvalue` | DECIMAL(10,6) | | Alpha p-value |
| `factor_betas` | JSONB | NOT NULL | {factor_code: {beta, tstat, pvalue}} |
| | | | |
| **Model Statistics** | | | |
| `r_squared` | DECIMAL(10,6) | | R² |
| `adj_r_squared` | DECIMAL(10,6) | | Adjusted R² |
| `residual_std` | DECIMAL(10,6) | | Residual standard deviation |
| `f_statistic` | DECIMAL(10,6) | | F-statistic |
| `f_pvalue` | DECIMAL(10,6) | | F-test p-value |
| `durbin_watson` | DECIMAL(10,6) | | Durbin-Watson statistic |
| `num_observations` | INTEGER | | Number of observations |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Model Types:**
- `capm` - Capital Asset Pricing Model (1 factor)
- `ff3` - Fama-French 3-Factor
- `ff5` - Fama-French 5-Factor
- `carhart` - Carhart 4-Factor (FF3 + Momentum)
- `custom` - Custom factor model

**Example factor_betas:**
```json
{
  "MKT": {"beta": 1.05, "tstat": 15.2, "pvalue": 0.0001},
  "SMB": {"beta": 0.32, "tstat": 3.5, "pvalue": 0.001},
  "HML": {"beta": -0.15, "tstat": -1.8, "pvalue": 0.075}
}
```

**Indexes:**
```sql
CREATE INDEX idx_regressions_portfolio ON factor_regressions(portfolio_id);
CREATE INDEX idx_regressions_model ON factor_regressions(model_type);
CREATE INDEX idx_regressions_period ON factor_regressions(period_start, period_end);
```

---

## 8. Module 7: Time Series

### 8.1 `ts_models` - Time Series Models

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `model_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `asset_id` | UUID | FK → assets, NOT NULL | Asset reference |
| `model_type` | VARCHAR(50) | NOT NULL | Model type |
| `model_name` | VARCHAR(100) | | Model name/description |
| `target_variable` | VARCHAR(50) | DEFAULT 'returns' | What we're modeling |
| | | | |
| **Training Period** | | | |
| `train_start` | DATE | NOT NULL | Training start date |
| `train_end` | DATE | NOT NULL | Training end date |
| `num_observations` | INTEGER | | Training observations |
| | | | |
| **Model Parameters** | | | |
| `parameters` | JSONB | NOT NULL | Model parameters |
| | | | |
| **Model Diagnostics** | | | |
| `aic` | DECIMAL(12,4) | | Akaike Information Criterion |
| `bic` | DECIMAL(12,4) | | Bayesian Information Criterion |
| `log_likelihood` | DECIMAL(12,4) | | Log-likelihood |
| `rmse` | DECIMAL(12,8) | | Root Mean Square Error |
| `mae` | DECIMAL(12,8) | | Mean Absolute Error |
| `mape` | DECIMAL(10,6) | | Mean Absolute Percentage Error |
| | | | |
| **Residual Diagnostics** | | | |
| `ljung_box_stat` | DECIMAL(10,4) | | Ljung-Box Q statistic |
| `ljung_box_pvalue` | DECIMAL(10,6) | | Ljung-Box p-value |
| `jarque_bera_stat` | DECIMAL(10,4) | | Jarque-Bera statistic |
| `jarque_bera_pvalue` | DECIMAL(10,6) | | Jarque-Bera p-value |
| | | | |
| `fitted_at` | TIMESTAMPTZ | DEFAULT NOW() | Fitting timestamp |

**Model Types:**
- `arima` - ARIMA(p,d,q)
- `sarima` - Seasonal ARIMA
- `ar` - Autoregressive
- `ma` - Moving Average
- `ewma` - Exponentially Weighted MA
- `holt` - Holt's Linear
- `holt_winters` - Holt-Winters Seasonal

**Example parameters (ARIMA):**
```json
{
  "p": 1,
  "d": 1,
  "q": 1,
  "coefficients": {
    "ar1": 0.35,
    "ma1": -0.28,
    "const": 0.0001
  }
}
```

**Indexes:**
```sql
CREATE INDEX idx_ts_models_asset ON ts_models(asset_id);
CREATE INDEX idx_ts_models_type ON ts_models(model_type);
```

---

### 8.2 `ts_forecasts` - Forecasts

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `forecast_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `model_id` | UUID | FK → ts_models, NOT NULL | Model reference |
| `forecast_date` | DATE | NOT NULL | Date forecast was made |
| `horizon` | INTEGER | NOT NULL | Steps ahead (1, 2, 3...) |
| `target_date` | DATE | NOT NULL | Date being forecasted |
| | | | |
| **Forecast Values** | | | |
| `predicted_value` | DECIMAL(20,8) | NOT NULL | Point forecast |
| `lower_bound_95` | DECIMAL(20,8) | | 95% CI lower |
| `upper_bound_95` | DECIMAL(20,8) | | 95% CI upper |
| `lower_bound_80` | DECIMAL(20,8) | | 80% CI lower |
| `upper_bound_80` | DECIMAL(20,8) | | 80% CI upper |
| | | | |
| **Actual (filled in later)** | | | |
| `actual_value` | DECIMAL(20,8) | | Actual observed value |
| `forecast_error` | DECIMAL(20,8) | | Actual - Predicted |
| `absolute_error` | DECIMAL(20,8) | | |Actual - Predicted| |
| | | | |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Indexes:**
```sql
CREATE INDEX idx_forecasts_model ON ts_forecasts(model_id);
CREATE INDEX idx_forecasts_target ON ts_forecasts(target_date);
CREATE INDEX idx_forecasts_horizon ON ts_forecasts(horizon);
```

---

### 8.3 `volatility_models` - GARCH Family Models

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `vol_model_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `asset_id` | UUID | FK → assets, NOT NULL | Asset reference |
| `model_type` | VARCHAR(50) | NOT NULL | Volatility model type |
| | | | |
| **Training Period** | | | |
| `train_start` | DATE | NOT NULL | Training start |
| `train_end` | DATE | NOT NULL | Training end |
| | | | |
| **Model Parameters** | | | |
| `parameters` | JSONB | NOT NULL | Model parameters |
| | | | |
| **Current Estimates** | | | |
| `current_volatility` | DECIMAL(10,6) | | Current conditional vol |
| `long_run_volatility` | DECIMAL(10,6) | | Unconditional vol |
| `half_life` | DECIMAL(10,4) | | Shock half-life (days) |
| `persistence` | DECIMAL(10,6) | | α + β (GARCH) |
| | | | |
| **Model Fit** | | | |
| `aic` | DECIMAL(12,4) | | AIC |
| `bic` | DECIMAL(12,4) | | BIC |
| `log_likelihood` | DECIMAL(12,4) | | Log-likelihood |
| | | | |
| `fitted_at` | TIMESTAMPTZ | DEFAULT NOW() | Fitting timestamp |

**Model Types:**
- `garch` - GARCH(p,q)
- `egarch` - Exponential GARCH
- `gjr_garch` - GJR-GARCH (Asymmetric)
- `figarch` - Fractionally Integrated GARCH
- `ewma` - RiskMetrics EWMA
- `realized_vol` - Realized Volatility

**Example parameters (GARCH(1,1)):**
```json
{
  "p": 1,
  "q": 1,
  "omega": 0.000002,
  "alpha1": 0.08,
  "beta1": 0.90,
  "distribution": "student_t",
  "df": 6.5
}
```

**Indexes:**
```sql
CREATE INDEX idx_vol_models_asset ON volatility_models(asset_id);
CREATE INDEX idx_vol_models_type ON volatility_models(model_type);
```

---

## 9. Module 8: Derivatives

### 9.1 `futures_contracts` - Futures

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `future_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `underlying_id` | UUID | FK → assets | Underlying asset |
| `contract_code` | VARCHAR(50) | NOT NULL | Contract symbol |
| `contract_name` | VARCHAR(255) | | Contract name |
| | | | |
| **Contract Specs** | | | |
| `expiry_date` | DATE | NOT NULL | Expiration date |
| `contract_size` | DECIMAL(20,8) | NOT NULL | Contract multiplier |
| `tick_size` | DECIMAL(20,8) | | Minimum price movement |
| `tick_value` | DECIMAL(20,8) | | Value per tick |
| `currency` | VARCHAR(10) | DEFAULT 'THB' | Contract currency |
| | | | |
| **Margin Requirements** | | | |
| `initial_margin` | DECIMAL(20,2) | | Initial margin |
| `maintenance_margin` | DECIMAL(20,2) | | Maintenance margin |
| | | | |
| **Settlement** | | | |
| `settlement_type` | ENUM | DEFAULT 'cash' | Settlement type |
| `last_trading_day` | DATE | | Last trading day |
| `first_notice_day` | DATE | | First notice day |
| | | | |
| `exchange` | VARCHAR(50) | | Exchange |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**ENUM `settlement_type`:**
```sql
CREATE TYPE settlement_type AS ENUM ('cash', 'physical');
```

**Indexes:**
```sql
CREATE INDEX idx_futures_underlying ON futures_contracts(underlying_id);
CREATE INDEX idx_futures_expiry ON futures_contracts(expiry_date);
```

---

### 9.2 `forward_contracts` - Forwards

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `forward_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `underlying_id` | UUID | FK → assets | Underlying asset |
| `contract_name` | VARCHAR(255) | | Contract description |
| | | | |
| **Contract Terms** | | | |
| `delivery_date` | DATE | NOT NULL | Delivery date |
| `forward_price` | DECIMAL(20,8) | NOT NULL | Agreed forward price |
| `notional` | DECIMAL(20,2) | NOT NULL | Notional amount |
| `quantity` | DECIMAL(20,8) | | Quantity of underlying |
| | | | |
| **Parties** | | | |
| `counterparty` | VARCHAR(255) | | Counterparty name |
| `position` | ENUM | NOT NULL | Long or Short |
| | | | |
| `trade_date` | DATE | | Trade date |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**ENUM `position_type`:**
```sql
CREATE TYPE position_type AS ENUM ('long', 'short');
```

---

### 9.3 `swap_contracts` - Swaps

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `swap_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `swap_type` | VARCHAR(50) | NOT NULL | Swap type |
| `swap_name` | VARCHAR(255) | | Swap description |
| | | | |
| **Contract Terms** | | | |
| `notional` | DECIMAL(20,2) | NOT NULL | Notional principal |
| `currency` | VARCHAR(10) | DEFAULT 'THB' | Currency |
| `start_date` | DATE | NOT NULL | Effective date |
| `end_date` | DATE | NOT NULL | Maturity date |
| | | | |
| **Pay Leg** | | | |
| `pay_leg` | JSONB | NOT NULL | Pay leg details |
| | | | |
| **Receive Leg** | | | |
| `receive_leg` | JSONB | NOT NULL | Receive leg details |
| | | | |
| **Payment Schedule** | | | |
| `payment_frequency` | VARCHAR(20) | | Payment frequency |
| `day_count_convention` | VARCHAR(20) | DEFAULT 'ACT/365' | Day count |
| `business_day_convention` | VARCHAR(20) | DEFAULT 'modified_following' | Business day rule |
| | | | |
| `counterparty` | VARCHAR(255) | | Counterparty |
| `trade_date` | DATE | | Trade date |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Swap Types:**
- `irs` - Interest Rate Swap
- `ccs` - Cross-Currency Swap
- `equity` - Equity Swap
- `commodity` - Commodity Swap
- `total_return` - Total Return Swap

**Example pay_leg (IRS):**
```json
{
  "type": "fixed",
  "rate": 0.025,
  "day_count": "30/360"
}
```

**Example receive_leg (IRS):**
```json
{
  "type": "floating",
  "index": "THOR",
  "spread": 0.005,
  "reset_frequency": "quarterly"
}
```

---

### 9.4 `derivative_valuations` - Derivative Mark-to-Market

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `valuation_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `derivative_type` | VARCHAR(50) | NOT NULL | Type of derivative |
| `derivative_id` | UUID | NOT NULL | Reference to specific contract |
| `valuation_date` | DATE | NOT NULL | Valuation date |
| | | | |
| **Values** | | | |
| `market_value` | DECIMAL(20,2) | | Current market value (MTM) |
| `theoretical_value` | DECIMAL(20,2) | | Model-calculated value |
| `basis` | DECIMAL(20,2) | | Market - Theoretical |
| | | | |
| **Model Info** | | | |
| `model_type` | VARCHAR(50) | | Valuation model |
| `model_params` | JSONB | DEFAULT '{}' | Model parameters |
| `spot_price` | DECIMAL(20,8) | | Underlying spot |
| `risk_free_rate` | DECIMAL(10,6) | | Risk-free rate used |
| | | | |
| **Greeks (if applicable)** | | | |
| `delta` | DECIMAL(12,8) | | Delta |
| `gamma` | DECIMAL(12,8) | | Gamma |
| `vega` | DECIMAL(12,8) | | Vega |
| `theta` | DECIMAL(12,8) | | Theta |
| `rho` | DECIMAL(12,8) | | Rho |
| | | | |
| `calculated_at` | TIMESTAMPTZ | DEFAULT NOW() | Calculation timestamp |

**Derivative Types:**
- `future`
- `forward`
- `swap`
- `option`

**Indexes:**
```sql
CREATE INDEX idx_deriv_val_type ON derivative_valuations(derivative_type, derivative_id);
CREATE INDEX idx_deriv_val_date ON derivative_valuations(valuation_date DESC);
```

---

## 10. System Tables

### 10.1 `app_settings` - Application Settings

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `setting_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `setting_key` | VARCHAR(100) | UNIQUE, NOT NULL | Setting key |
| `setting_value` | TEXT | | Setting value |
| `value_type` | VARCHAR(20) | DEFAULT 'string' | Value type |
| `description` | TEXT | | Setting description |
| `category` | VARCHAR(50) | | Setting category |
| `is_sensitive` | BOOLEAN | DEFAULT false | Contains sensitive data |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Last update |

**Default Settings:**
```sql
INSERT INTO app_settings (setting_key, setting_value, category) VALUES
('default_risk_free_rate', '0.02', 'mpt'),
('default_benchmark', '^SET', 'mpt'),
('yahoo_finance_enabled', 'true', 'data'),
('var_confidence_level', '0.95', 'risk'),
('mc_default_simulations', '10000', 'monte_carlo');
```

---

### 10.2 `calculation_log` - Audit Trail

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `log_id` | UUID | PK, DEFAULT uuid_generate_v4() | Unique identifier |
| `module` | VARCHAR(50) | NOT NULL | Module name |
| `operation` | VARCHAR(100) | NOT NULL | Operation performed |
| `entity_type` | VARCHAR(50) | | Entity type affected |
| `entity_id` | UUID | | Entity ID |
| | | | |
| **Execution Details** | | | |
| `input_params` | JSONB | | Input parameters |
| `result_summary` | JSONB | | Result summary |
| `execution_time_ms` | INTEGER | | Execution time in ms |
| | | | |
| **Status** | | | |
| `status` | VARCHAR(20) | DEFAULT 'success' | success/failed/warning |
| `error_message` | TEXT | | Error message (if failed) |
| `error_stack` | TEXT | | Error stack trace |
| | | | |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

**Indexes:**
```sql
CREATE INDEX idx_calc_log_module ON calculation_log(module);
CREATE INDEX idx_calc_log_entity ON calculation_log(entity_type, entity_id);
CREATE INDEX idx_calc_log_date ON calculation_log(created_at DESC);
CREATE INDEX idx_calc_log_status ON calculation_log(status);
```

---

## Relationships Summary

### Complete Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         ENTITY RELATIONSHIPS                                     │
└─────────────────────────────────────────────────────────────────────────────────┘

CORE:
──────
assets ─────────────┬──────────────┬───────────────┬───────────────┬──────────────┐
   │                │              │               │               │              │
   │ 1:N            │ 1:N          │ 1:1           │ 1:N           │ 1:N          │
   ▼                ▼              ▼               ▼               ▼              ▼
historical     option        bonds          futures       ts_models    factor
_prices        _contracts                   _contracts                 _exposures

portfolios ─────────┬──────────────┬───────────────┬───────────────┬──────────────┐
   │                │              │               │               │              │
   │ 1:N            │ 1:N          │ 1:N           │ 1:N           │ 1:N          │
   ▼                ▼              ▼               ▼               ▼              ▼
portfolio      transactions  optimization   var_          stress_    factor_
_holdings                    _results       calculations  tests      regressions

MPT:
──────
optimization_results ──── 1:N ────► efficient_frontier

OPTIONS:
─────────
option_contracts ──── 1:N ────► option_valuations ──── 1:1 ────► option_greeks

FIXED INCOME:
─────────────
bonds ──── 1:N ────► bond_valuations

MONTE CARLO:
────────────
mc_simulations ──── 1:N ────► mc_results

FACTOR MODELS:
──────────────
factor_definitions ──┬── 1:N ──► factor_returns
                     └── 1:N ──► factor_exposures

TIME SERIES:
────────────
ts_models ──── 1:N ────► ts_forecasts
volatility_models (standalone per asset)

DERIVATIVES:
────────────
futures_contracts  ─┐
forward_contracts  ─┼── All linked via ──► derivative_valuations
swap_contracts     ─┘
```

### Foreign Key Summary

| Child Table | Foreign Key | Parent Table | On Delete |
|-------------|-------------|--------------|-----------|
| portfolio_holdings | portfolio_id | portfolios | CASCADE |
| portfolio_holdings | asset_id | assets | RESTRICT |
| historical_prices | asset_id | assets | CASCADE |
| transactions | portfolio_id | portfolios | CASCADE |
| transactions | asset_id | assets | RESTRICT |
| optimization_results | portfolio_id | portfolios | CASCADE |
| efficient_frontier | result_id | optimization_results | CASCADE |
| correlation_matrices | portfolio_id | portfolios | CASCADE |
| portfolio_metrics | portfolio_id | portfolios | CASCADE |
| option_contracts | underlying_id | assets | RESTRICT |
| option_valuations | option_id | option_contracts | CASCADE |
| option_greeks | valuation_id | option_valuations | CASCADE |
| bonds | asset_id | assets | CASCADE |
| bond_valuations | bond_id | bonds | CASCADE |
| var_calculations | portfolio_id | portfolios | CASCADE |
| stress_tests | portfolio_id | portfolios | CASCADE |
| scenario_analyses | portfolio_id | portfolios | CASCADE |
| mc_simulations | portfolio_id | portfolios | SET NULL |
| mc_simulations | asset_id | assets | SET NULL |
| mc_results | simulation_id | mc_simulations | CASCADE |
| factor_returns | factor_id | factor_definitions | CASCADE |
| factor_exposures | asset_id | assets | CASCADE |
| factor_exposures | factor_id | factor_definitions | CASCADE |
| factor_regressions | portfolio_id | portfolios | CASCADE |
| ts_models | asset_id | assets | CASCADE |
| ts_forecasts | model_id | ts_models | CASCADE |
| volatility_models | asset_id | assets | CASCADE |
| futures_contracts | underlying_id | assets | RESTRICT |
| forward_contracts | underlying_id | assets | RESTRICT |

---

## Quick Stats

| Category | Tables | Description |
|----------|--------|-------------|
| Core | 5 | assets, portfolios, holdings, prices, transactions |
| MPT | 4 | optimization, frontier, correlation, metrics |
| Options | 3 | contracts, valuations, greeks |
| Fixed Income | 3 | bonds, valuations, yield curves |
| Risk | 3 | VaR, stress tests, scenarios |
| Monte Carlo | 3 | simulations, results, paths |
| Factor Models | 4 | definitions, returns, exposures, regressions |
| Time Series | 3 | models, forecasts, volatility |
| Derivatives | 4 | futures, forwards, swaps, valuations |
| System | 2 | settings, calculation log |
| **Total** | **34** | |

---

*Document generated for CqfOracle - Quantitative Finance Platform*
*Last Updated: 2025-12-15*
