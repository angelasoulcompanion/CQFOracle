-- ============================================================
-- CqfOracle - Market Terminal Schema
-- Migration: 002_market_terminal
-- Created: 2025-12-15
-- ============================================================

-- ============================================================
-- WATCHLIST TABLES
-- ============================================================

-- Watchlists (collections of favorite tickers)
CREATE TABLE IF NOT EXISTS watchlists (
    watchlist_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    is_default BOOLEAN DEFAULT false,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Watchlist Items (tickers in a watchlist)
CREATE TABLE IF NOT EXISTS watchlist_items (
    item_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    watchlist_id UUID NOT NULL REFERENCES watchlists(watchlist_id) ON DELETE CASCADE,
    symbol VARCHAR(20) NOT NULL,
    asset_type asset_type DEFAULT 'us_stock',
    display_name VARCHAR(255),
    notes TEXT,
    alert_price_above DECIMAL(20, 8),
    alert_price_below DECIMAL(20, 8),
    sort_order INTEGER DEFAULT 0,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(watchlist_id, symbol)
);

-- Create indexes for watchlist queries
CREATE INDEX IF NOT EXISTS idx_watchlist_items_watchlist ON watchlist_items(watchlist_id);
CREATE INDEX IF NOT EXISTS idx_watchlist_items_symbol ON watchlist_items(symbol);

-- ============================================================
-- MARKET DATA CACHE
-- ============================================================

-- Cached quotes (to reduce API calls)
CREATE TABLE IF NOT EXISTS market_quotes_cache (
    cache_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,

    -- Price Data
    current_price DECIMAL(20, 8),
    previous_close DECIMAL(20, 8),
    open_price DECIMAL(20, 8),
    day_high DECIMAL(20, 8),
    day_low DECIMAL(20, 8),

    -- Volume
    volume BIGINT,
    avg_volume BIGINT,

    -- Change
    change_amount DECIMAL(20, 8),
    change_percent DECIMAL(10, 4),

    -- 52-week Range
    fifty_two_week_high DECIMAL(20, 8),
    fifty_two_week_low DECIMAL(20, 8),

    -- Market Cap & Fundamentals
    market_cap BIGINT,
    pe_ratio DECIMAL(10, 4),
    eps DECIMAL(10, 4),
    dividend_yield DECIMAL(10, 4),

    -- Company Info
    company_name VARCHAR(255),
    exchange VARCHAR(50),
    currency VARCHAR(10),

    -- Timestamps
    quote_time TIMESTAMP WITH TIME ZONE,
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(symbol)
);

CREATE INDEX IF NOT EXISTS idx_quotes_cache_symbol ON market_quotes_cache(symbol);
CREATE INDEX IF NOT EXISTS idx_quotes_cache_time ON market_quotes_cache(cached_at);

-- ============================================================
-- OPTIONS DATA
-- ============================================================

-- Options Chain Cache
CREATE TABLE IF NOT EXISTS options_chain_cache (
    chain_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    underlying_symbol VARCHAR(20) NOT NULL,
    expiration_date DATE NOT NULL,

    -- Option Details
    contract_symbol VARCHAR(50) NOT NULL,
    option_type option_type NOT NULL,
    strike_price DECIMAL(20, 8) NOT NULL,

    -- Pricing
    last_price DECIMAL(20, 8),
    bid DECIMAL(20, 8),
    ask DECIMAL(20, 8),

    -- Greeks
    implied_volatility DECIMAL(10, 6),
    delta DECIMAL(10, 6),
    gamma DECIMAL(10, 6),
    theta DECIMAL(10, 6),
    vega DECIMAL(10, 6),
    rho DECIMAL(10, 6),

    -- Volume & OI
    volume INTEGER,
    open_interest INTEGER,

    -- Flags
    in_the_money BOOLEAN,

    -- Timestamps
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(contract_symbol)
);

CREATE INDEX IF NOT EXISTS idx_options_underlying ON options_chain_cache(underlying_symbol);
CREATE INDEX IF NOT EXISTS idx_options_expiry ON options_chain_cache(expiration_date);
CREATE INDEX IF NOT EXISTS idx_options_strike ON options_chain_cache(underlying_symbol, strike_price);

-- ============================================================
-- TECHNICAL INDICATORS CACHE
-- ============================================================

CREATE TABLE IF NOT EXISTS technical_indicators_cache (
    indicator_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    timeframe VARCHAR(10) DEFAULT '1d', -- 1m, 5m, 15m, 1h, 1d, 1w, 1mo

    -- Moving Averages
    sma_20 DECIMAL(20, 8),
    sma_50 DECIMAL(20, 8),
    sma_200 DECIMAL(20, 8),
    ema_12 DECIMAL(20, 8),
    ema_26 DECIMAL(20, 8),

    -- RSI
    rsi_14 DECIMAL(10, 4),

    -- MACD
    macd_line DECIMAL(20, 8),
    macd_signal DECIMAL(20, 8),
    macd_histogram DECIMAL(20, 8),

    -- Bollinger Bands
    bb_upper DECIMAL(20, 8),
    bb_middle DECIMAL(20, 8),
    bb_lower DECIMAL(20, 8),

    -- Stochastic
    stoch_k DECIMAL(10, 4),
    stoch_d DECIMAL(10, 4),

    -- ADX
    adx DECIMAL(10, 4),
    plus_di DECIMAL(10, 4),
    minus_di DECIMAL(10, 4),

    -- ATR
    atr_14 DECIMAL(20, 8),

    -- Volume Indicators
    obv BIGINT,
    vwap DECIMAL(20, 8),

    -- Support/Resistance
    support_1 DECIMAL(20, 8),
    support_2 DECIMAL(20, 8),
    resistance_1 DECIMAL(20, 8),
    resistance_2 DECIMAL(20, 8),

    -- Pivot Points
    pivot_point DECIMAL(20, 8),

    -- Trend Signal
    trend_signal VARCHAR(20), -- 'bullish', 'bearish', 'neutral'

    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(symbol, timeframe)
);

CREATE INDEX IF NOT EXISTS idx_technicals_symbol ON technical_indicators_cache(symbol);

-- ============================================================
-- USER ALERTS
-- ============================================================

CREATE TABLE IF NOT EXISTS price_alerts (
    alert_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    alert_type VARCHAR(20) NOT NULL, -- 'price_above', 'price_below', 'percent_change', 'volume_spike'
    trigger_value DECIMAL(20, 8) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    is_triggered BOOLEAN DEFAULT false,
    triggered_at TIMESTAMP WITH TIME ZONE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_alerts_symbol ON price_alerts(symbol);
CREATE INDEX IF NOT EXISTS idx_alerts_active ON price_alerts(is_active) WHERE is_active = true;

-- ============================================================
-- HELPER FUNCTIONS
-- ============================================================

-- Function to clean old cache data
CREATE OR REPLACE FUNCTION clean_market_cache(max_age_minutes INTEGER DEFAULT 30)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM market_quotes_cache
    WHERE cached_at < NOW() - (max_age_minutes || ' minutes')::INTERVAL;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- INSERT DEFAULT WATCHLIST
-- ============================================================

INSERT INTO watchlists (name, description, is_default, sort_order)
VALUES
    ('Favorites', 'My favorite stocks and ETFs', true, 1),
    ('Tech Stocks', 'Technology sector watchlist', false, 2),
    ('Crypto', 'Cryptocurrency watchlist', false, 3),
    ('Options Plays', 'Stocks for options trading', false, 4)
ON CONFLICT DO NOTHING;
