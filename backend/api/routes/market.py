"""
Market Data API Routes
Real-time quotes, historical data, options chain from Yahoo Finance
"""

from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database import db

router = APIRouter()


# ========================================
# Response Models
# ========================================

class StockQuote(BaseModel):
    """Real-time stock quote"""
    symbol: str
    company_name: Optional[str] = None
    current_price: float
    previous_close: Optional[float] = None
    open_price: Optional[float] = None
    day_high: Optional[float] = None
    day_low: Optional[float] = None
    volume: Optional[int] = None
    avg_volume: Optional[int] = None
    change_amount: Optional[float] = None
    change_percent: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    market_cap: Optional[int] = None
    pe_ratio: Optional[float] = None
    eps: Optional[float] = None
    dividend_yield: Optional[float] = None
    exchange: Optional[str] = None
    currency: Optional[str] = None
    quote_time: Optional[datetime] = None


class HistoricalBar(BaseModel):
    """OHLCV bar"""
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    adj_close: Optional[float] = None


class OptionsContract(BaseModel):
    """Options contract data"""
    contract_symbol: str
    option_type: str
    strike: float
    expiration: date
    last_price: Optional[float] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: Optional[int] = None
    open_interest: Optional[int] = None
    implied_volatility: Optional[float] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None
    in_the_money: bool = False


class OptionsChainResponse(BaseModel):
    """Options chain response"""
    underlying_symbol: str
    underlying_price: float
    expiration_dates: List[date]
    calls: List[OptionsContract]
    puts: List[OptionsContract]


class TechnicalIndicators(BaseModel):
    """Technical analysis indicators"""
    symbol: str
    timeframe: str

    # Moving Averages
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    sma_200: Optional[float] = None
    ema_12: Optional[float] = None
    ema_26: Optional[float] = None

    # RSI
    rsi_14: Optional[float] = None

    # MACD
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None

    # Bollinger Bands
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None

    # Stochastic
    stoch_k: Optional[float] = None
    stoch_d: Optional[float] = None

    # Trend
    adx: Optional[float] = None
    atr_14: Optional[float] = None

    # Support/Resistance
    support_1: Optional[float] = None
    resistance_1: Optional[float] = None
    pivot_point: Optional[float] = None

    # Signal
    trend_signal: Optional[str] = None  # bullish, bearish, neutral

    calculated_at: Optional[datetime] = None


class CompanyInfo(BaseModel):
    """Company information"""
    symbol: str
    name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None
    employees: Optional[int] = None
    country: Optional[str] = None
    exchange: Optional[str] = None


# ========================================
# Stock Quote Endpoints
# ========================================

@router.get("/quote/{symbol}", response_model=StockQuote)
async def get_stock_quote(symbol: str, refresh: bool = False):
    """
    Get real-time stock quote from Yahoo Finance

    Args:
        symbol: Stock ticker symbol (e.g., AAPL, MSFT, PTT.BK)
        refresh: Force refresh from Yahoo Finance
    """
    import yfinance as yf

    symbol = symbol.upper()

    # Check cache first (unless refresh requested)
    if not refresh:
        cached = await db.fetchrow(
            """
            SELECT * FROM market_quotes_cache
            WHERE symbol = $1 AND cached_at > NOW() - INTERVAL '5 minutes'
            """,
            symbol
        )
        if cached:
            return StockQuote(**dict(cached))

    # Fetch from Yahoo Finance
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info

        if not info or 'regularMarketPrice' not in info:
            raise HTTPException(status_code=404, detail=f"Symbol {symbol} not found")

        quote = StockQuote(
            symbol=symbol,
            company_name=info.get('shortName') or info.get('longName'),
            current_price=info.get('regularMarketPrice', 0),
            previous_close=info.get('previousClose'),
            open_price=info.get('open'),
            day_high=info.get('dayHigh'),
            day_low=info.get('dayLow'),
            volume=info.get('volume'),
            avg_volume=info.get('averageVolume'),
            change_amount=info.get('regularMarketChange'),
            change_percent=info.get('regularMarketChangePercent'),
            fifty_two_week_high=info.get('fiftyTwoWeekHigh'),
            fifty_two_week_low=info.get('fiftyTwoWeekLow'),
            market_cap=info.get('marketCap'),
            pe_ratio=info.get('trailingPE'),
            eps=info.get('trailingEps'),
            dividend_yield=info.get('dividendYield'),
            exchange=info.get('exchange'),
            currency=info.get('currency'),
            quote_time=datetime.now()
        )

        # Cache the quote
        await db.execute(
            """
            INSERT INTO market_quotes_cache
            (symbol, current_price, previous_close, open_price, day_high, day_low,
             volume, avg_volume, change_amount, change_percent,
             fifty_two_week_high, fifty_two_week_low, market_cap, pe_ratio, eps,
             dividend_yield, company_name, exchange, currency, quote_time, cached_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, NOW())
            ON CONFLICT (symbol) DO UPDATE SET
                current_price = EXCLUDED.current_price,
                previous_close = EXCLUDED.previous_close,
                open_price = EXCLUDED.open_price,
                day_high = EXCLUDED.day_high,
                day_low = EXCLUDED.day_low,
                volume = EXCLUDED.volume,
                avg_volume = EXCLUDED.avg_volume,
                change_amount = EXCLUDED.change_amount,
                change_percent = EXCLUDED.change_percent,
                fifty_two_week_high = EXCLUDED.fifty_two_week_high,
                fifty_two_week_low = EXCLUDED.fifty_two_week_low,
                market_cap = EXCLUDED.market_cap,
                pe_ratio = EXCLUDED.pe_ratio,
                eps = EXCLUDED.eps,
                dividend_yield = EXCLUDED.dividend_yield,
                company_name = EXCLUDED.company_name,
                exchange = EXCLUDED.exchange,
                currency = EXCLUDED.currency,
                quote_time = EXCLUDED.quote_time,
                cached_at = NOW()
            """,
            symbol, quote.current_price, quote.previous_close, quote.open_price,
            quote.day_high, quote.day_low, quote.volume, quote.avg_volume,
            quote.change_amount, quote.change_percent, quote.fifty_two_week_high,
            quote.fifty_two_week_low, quote.market_cap, quote.pe_ratio, quote.eps,
            quote.dividend_yield, quote.company_name, quote.exchange, quote.currency,
            quote.quote_time
        )

        return quote

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch quote: {str(e)}")


@router.get("/quotes")
async def get_multiple_quotes(symbols: str = Query(..., description="Comma-separated symbols")):
    """Get quotes for multiple symbols"""
    symbol_list = [s.strip().upper() for s in symbols.split(",")]
    quotes = []

    for symbol in symbol_list[:20]:  # Limit to 20 symbols
        try:
            quote = await get_stock_quote(symbol)
            quotes.append(quote)
        except:
            continue

    return quotes


# ========================================
# Historical Data Endpoints
# ========================================

@router.get("/historical/{symbol}", response_model=List[HistoricalBar])
async def get_historical_data(
    symbol: str,
    period: str = Query("1y", description="1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max"),
    interval: str = Query("1d", description="1m, 5m, 15m, 30m, 1h, 1d, 1wk, 1mo")
):
    """
    Get historical OHLCV data

    Args:
        symbol: Stock ticker symbol
        period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
        interval: Bar interval (1m, 5m, 15m, 30m, 1h, 1d, 1wk, 1mo)
    """
    import yfinance as yf
    import pandas as pd

    try:
        ticker = yf.Ticker(symbol.upper())
        hist = ticker.history(period=period, interval=interval)

        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")

        bars = []
        for idx, row in hist.iterrows():
            bar_date = idx.date() if hasattr(idx, 'date') else idx
            bars.append(HistoricalBar(
                date=bar_date,
                open=float(row['Open']),
                high=float(row['High']),
                low=float(row['Low']),
                close=float(row['Close']),
                volume=int(row['Volume']),
                adj_close=float(row['Close'])
            ))

        return bars

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch historical data: {str(e)}")


# ========================================
# Options Chain Endpoints
# ========================================

@router.get("/options/{symbol}", response_model=OptionsChainResponse)
async def get_options_chain(
    symbol: str,
    expiration: Optional[date] = None
):
    """
    Get options chain for a symbol

    Args:
        symbol: Underlying stock symbol
        expiration: Specific expiration date (optional)
    """
    import yfinance as yf

    try:
        ticker = yf.Ticker(symbol.upper())

        # Get available expiration dates
        expirations = ticker.options
        if not expirations:
            raise HTTPException(status_code=404, detail=f"No options available for {symbol}")

        # Get underlying price
        info = ticker.info
        underlying_price = info.get('regularMarketPrice', 0)

        # Select expiration
        if expiration:
            exp_str = expiration.strftime('%Y-%m-%d')
            if exp_str not in expirations:
                raise HTTPException(status_code=400, detail=f"Invalid expiration date")
        else:
            exp_str = expirations[0]  # Use nearest expiration

        # Get options chain
        opt_chain = ticker.option_chain(exp_str)

        # Process calls
        calls = []
        for _, row in opt_chain.calls.iterrows():
            calls.append(OptionsContract(
                contract_symbol=row['contractSymbol'],
                option_type='call',
                strike=float(row['strike']),
                expiration=datetime.strptime(exp_str, '%Y-%m-%d').date(),
                last_price=float(row['lastPrice']) if not pd.isna(row['lastPrice']) else None,
                bid=float(row['bid']) if not pd.isna(row['bid']) else None,
                ask=float(row['ask']) if not pd.isna(row['ask']) else None,
                volume=int(row['volume']) if not pd.isna(row['volume']) else None,
                open_interest=int(row['openInterest']) if not pd.isna(row['openInterest']) else None,
                implied_volatility=float(row['impliedVolatility']) if not pd.isna(row['impliedVolatility']) else None,
                in_the_money=row['inTheMoney']
            ))

        # Process puts
        puts = []
        for _, row in opt_chain.puts.iterrows():
            puts.append(OptionsContract(
                contract_symbol=row['contractSymbol'],
                option_type='put',
                strike=float(row['strike']),
                expiration=datetime.strptime(exp_str, '%Y-%m-%d').date(),
                last_price=float(row['lastPrice']) if not pd.isna(row['lastPrice']) else None,
                bid=float(row['bid']) if not pd.isna(row['bid']) else None,
                ask=float(row['ask']) if not pd.isna(row['ask']) else None,
                volume=int(row['volume']) if not pd.isna(row['volume']) else None,
                open_interest=int(row['openInterest']) if not pd.isna(row['openInterest']) else None,
                implied_volatility=float(row['impliedVolatility']) if not pd.isna(row['impliedVolatility']) else None,
                in_the_money=row['inTheMoney']
            ))

        # Parse expiration dates
        exp_dates = [datetime.strptime(e, '%Y-%m-%d').date() for e in expirations]

        return OptionsChainResponse(
            underlying_symbol=symbol.upper(),
            underlying_price=underlying_price,
            expiration_dates=exp_dates,
            calls=calls,
            puts=puts
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch options chain: {str(e)}")


# ========================================
# Technical Indicators Endpoints
# ========================================

@router.get("/technicals/{symbol}", response_model=TechnicalIndicators)
async def get_technical_indicators(
    symbol: str,
    timeframe: str = Query("1d", description="Timeframe: 1d, 1h, 15m")
):
    """
    Calculate technical indicators for a symbol

    Includes: SMA, EMA, RSI, MACD, Bollinger Bands, Stochastic, ADX, ATR
    """
    import yfinance as yf
    import numpy as np
    import pandas as pd

    try:
        # Fetch historical data
        ticker = yf.Ticker(symbol.upper())

        # Map timeframe to yfinance period/interval
        period_map = {'1d': ('1y', '1d'), '1h': ('1mo', '1h'), '15m': ('5d', '15m')}
        period, interval = period_map.get(timeframe, ('1y', '1d'))

        hist = ticker.history(period=period, interval=interval)

        if hist.empty or len(hist) < 30:
            raise HTTPException(status_code=400, detail="Insufficient data for technical analysis")

        close = hist['Close']
        high = hist['High']
        low = hist['Low']
        volume = hist['Volume']

        # Calculate indicators
        indicators = TechnicalIndicators(symbol=symbol.upper(), timeframe=timeframe)

        # Simple Moving Averages
        if len(close) >= 20:
            indicators.sma_20 = float(close.rolling(20).mean().iloc[-1])
        if len(close) >= 50:
            indicators.sma_50 = float(close.rolling(50).mean().iloc[-1])
        if len(close) >= 200:
            indicators.sma_200 = float(close.rolling(200).mean().iloc[-1])

        # Exponential Moving Averages
        indicators.ema_12 = float(close.ewm(span=12).mean().iloc[-1])
        indicators.ema_26 = float(close.ewm(span=26).mean().iloc[-1])

        # RSI (14-period)
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        indicators.rsi_14 = float(rsi.iloc[-1])

        # MACD
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        indicators.macd_line = float(macd_line.iloc[-1])
        indicators.macd_signal = float(signal_line.iloc[-1])
        indicators.macd_histogram = float((macd_line - signal_line).iloc[-1])

        # Bollinger Bands
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        indicators.bb_upper = float((sma20 + 2 * std20).iloc[-1])
        indicators.bb_middle = float(sma20.iloc[-1])
        indicators.bb_lower = float((sma20 - 2 * std20).iloc[-1])

        # Stochastic Oscillator
        low_14 = low.rolling(14).min()
        high_14 = high.rolling(14).max()
        stoch_k = 100 * (close - low_14) / (high_14 - low_14)
        stoch_d = stoch_k.rolling(3).mean()
        indicators.stoch_k = float(stoch_k.iloc[-1])
        indicators.stoch_d = float(stoch_d.iloc[-1])

        # ATR (Average True Range)
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        indicators.atr_14 = float(atr.iloc[-1])

        # Support & Resistance (Pivot Points)
        prev_high = high.iloc[-2]
        prev_low = low.iloc[-2]
        prev_close = close.iloc[-2]
        pivot = (prev_high + prev_low + prev_close) / 3
        indicators.pivot_point = float(pivot)
        indicators.support_1 = float(2 * pivot - prev_high)
        indicators.resistance_1 = float(2 * pivot - prev_low)

        # Trend Signal
        current_price = float(close.iloc[-1])
        if indicators.sma_50 and indicators.sma_200:
            if current_price > indicators.sma_50 > indicators.sma_200:
                indicators.trend_signal = "bullish"
            elif current_price < indicators.sma_50 < indicators.sma_200:
                indicators.trend_signal = "bearish"
            else:
                indicators.trend_signal = "neutral"

        indicators.calculated_at = datetime.now()

        # Cache indicators
        await db.execute(
            """
            INSERT INTO technical_indicators_cache
            (symbol, timeframe, sma_20, sma_50, sma_200, ema_12, ema_26, rsi_14,
             macd_line, macd_signal, macd_histogram, bb_upper, bb_middle, bb_lower,
             stoch_k, stoch_d, atr_14, support_1, resistance_1, pivot_point,
             trend_signal, calculated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, NOW())
            ON CONFLICT (symbol, timeframe) DO UPDATE SET
                sma_20 = EXCLUDED.sma_20,
                sma_50 = EXCLUDED.sma_50,
                sma_200 = EXCLUDED.sma_200,
                ema_12 = EXCLUDED.ema_12,
                ema_26 = EXCLUDED.ema_26,
                rsi_14 = EXCLUDED.rsi_14,
                macd_line = EXCLUDED.macd_line,
                macd_signal = EXCLUDED.macd_signal,
                macd_histogram = EXCLUDED.macd_histogram,
                bb_upper = EXCLUDED.bb_upper,
                bb_middle = EXCLUDED.bb_middle,
                bb_lower = EXCLUDED.bb_lower,
                stoch_k = EXCLUDED.stoch_k,
                stoch_d = EXCLUDED.stoch_d,
                atr_14 = EXCLUDED.atr_14,
                support_1 = EXCLUDED.support_1,
                resistance_1 = EXCLUDED.resistance_1,
                pivot_point = EXCLUDED.pivot_point,
                trend_signal = EXCLUDED.trend_signal,
                calculated_at = NOW()
            """,
            symbol.upper(), timeframe, indicators.sma_20, indicators.sma_50,
            indicators.sma_200, indicators.ema_12, indicators.ema_26, indicators.rsi_14,
            indicators.macd_line, indicators.macd_signal, indicators.macd_histogram,
            indicators.bb_upper, indicators.bb_middle, indicators.bb_lower,
            indicators.stoch_k, indicators.stoch_d, indicators.atr_14,
            indicators.support_1, indicators.resistance_1, indicators.pivot_point,
            indicators.trend_signal
        )

        return indicators

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to calculate indicators: {str(e)}")


# ========================================
# Company Info Endpoint
# ========================================

@router.get("/company/{symbol}", response_model=CompanyInfo)
async def get_company_info(symbol: str):
    """Get company information"""
    import yfinance as yf

    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        return CompanyInfo(
            symbol=symbol.upper(),
            name=info.get('shortName') or info.get('longName', symbol),
            sector=info.get('sector'),
            industry=info.get('industry'),
            description=info.get('longBusinessSummary'),
            website=info.get('website'),
            employees=info.get('fullTimeEmployees'),
            country=info.get('country'),
            exchange=info.get('exchange')
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch company info: {str(e)}")


# ========================================
# Search Endpoint
# ========================================

@router.get("/search")
async def search_symbols(q: str = Query(..., min_length=1, description="Search query")):
    """Search for stock symbols"""
    import yfinance as yf

    try:
        # Use yfinance search (basic)
        # For production, consider using a dedicated API like Alpha Vantage or Finnhub
        ticker = yf.Ticker(q.upper())
        info = ticker.info

        if info and 'symbol' in info:
            return [{
                "symbol": info.get('symbol', q.upper()),
                "name": info.get('shortName') or info.get('longName', ''),
                "exchange": info.get('exchange', ''),
                "type": info.get('quoteType', '')
            }]

        return []

    except:
        return []


# ========================================
# Financial Statements Endpoint
# ========================================

def format_large_number(value, currency="USD", force_millions=True):
    """Format large numbers - always in Millions for financial statements"""
    if value is None or pd.isna(value):
        return "-"
    abs_val = abs(value)
    sign = "" if value >= 0 else "-"

    if force_millions:
        # Always display in millions for consistency
        millions = abs_val / 1e6
        if millions >= 1000:
            # Show as comma-separated millions (e.g., 4,060M)
            return f"{sign}{millions:,.0f}M"
        elif millions >= 1:
            return f"{sign}{millions:,.2f}M"
        else:
            # Less than 1 million, show actual value
            return f"{sign}{abs_val:,.2f}"
    else:
        # Original behavior with auto-scaling
        if abs_val >= 1e12:
            return f"{sign}{abs_val / 1e12:.2f}T"
        elif abs_val >= 1e9:
            return f"{sign}{abs_val / 1e9:.2f}B"
        elif abs_val >= 1e6:
            return f"{sign}{abs_val / 1e6:.2f}M"
        elif abs_val >= 1e3:
            return f"{sign}{abs_val / 1e3:.2f}K"
        else:
            return f"{sign}{abs_val:.2f}"


def calculate_change_percent(current, previous):
    """Calculate percent change between two values"""
    if current is None or previous is None or previous == 0:
        return None
    if pd.isna(current) or pd.isna(previous):
        return None
    return ((current - previous) / abs(previous)) * 100


def extract_metrics(df, row_names, num_periods=4):
    """Extract metrics from a DataFrame for given row names"""
    metrics = []
    if df is None or df.empty:
        return metrics

    # Get available columns (dates)
    columns = df.columns[:num_periods] if len(df.columns) >= num_periods else df.columns

    for col in columns:
        period_date = col.strftime('%Y-%m-%d') if hasattr(col, 'strftime') else str(col)

        # Try to find the value from multiple possible row names
        value = None
        for name in row_names:
            if name in df.index:
                val = df.loc[name, col]
                if not pd.isna(val):
                    value = float(val)
                    break

        # Calculate change percent
        change_pct = None
        col_idx = list(columns).index(col)
        if col_idx < len(columns) - 1:
            prev_col = columns[col_idx + 1]
            for name in row_names:
                if name in df.index:
                    prev_val = df.loc[name, prev_col]
                    if not pd.isna(prev_val):
                        change_pct = calculate_change_percent(value, float(prev_val))
                        break

        metrics.append({
            "label": period_date[:7],  # YYYY-MM
            "value": value,
            "formatted": format_large_number(value),
            "change_percent": round(change_pct, 2) if change_pct is not None else None,
            "period": period_date
        })

    return metrics


@router.get("/financials/{symbol}")
async def get_financial_statements(symbol: str):
    """
    Get financial statements and key metrics for a symbol

    Returns income statement, balance sheet, cash flow highlights and key ratios
    """
    import yfinance as yf
    import pandas as pd

    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        # Get financial statements
        income_stmt = ticker.financials
        balance_sheet = ticker.balance_sheet
        cash_flow = ticker.cashflow

        # Currency
        currency = info.get('currency', 'USD')

        # Income Statement Metrics
        income_statement = {
            "revenue": extract_metrics(income_stmt, ['Total Revenue', 'Revenue']),
            "cost_of_revenue": extract_metrics(income_stmt, ['Cost Of Revenue', 'Cost Of Goods Sold']),
            "gross_profit": extract_metrics(income_stmt, ['Gross Profit']),
            "research_development": extract_metrics(income_stmt, ['Research And Development', 'Research Development']),
            "sga": extract_metrics(income_stmt, ['Selling General And Administration', 'Selling General Administrative']),
            "depreciation": extract_metrics(income_stmt, ['Depreciation And Amortization In Income Statement', 'Depreciation', 'Depreciation Amortization Depletion']),
            "operating_income": extract_metrics(income_stmt, ['Operating Income', 'EBIT']),
            "interest_expense": extract_metrics(income_stmt, ['Interest Expense', 'Interest Expense Non Operating']),
            "ebitda": extract_metrics(income_stmt, ['EBITDA', 'Normalized EBITDA']),
            "pretax_income": extract_metrics(income_stmt, ['Pretax Income', 'Income Before Tax']),
            "tax_provision": extract_metrics(income_stmt, ['Tax Provision', 'Income Tax Expense']),
            "net_income": extract_metrics(income_stmt, ['Net Income', 'Net Income Common Stockholders']),
            "eps": extract_metrics(income_stmt, ['Basic EPS', 'Diluted EPS']),
        }

        # Balance Sheet Metrics
        balance_sheet_data = {
            "total_assets": extract_metrics(balance_sheet, ['Total Assets']),
            "cash_and_equivalents": extract_metrics(balance_sheet, ['Cash And Cash Equivalents', 'Cash']),
            "accounts_receivable": extract_metrics(balance_sheet, ['Accounts Receivable', 'Receivables', 'Net Receivables']),
            "inventory": extract_metrics(balance_sheet, ['Inventory', 'Total Inventory']),
            "fixed_assets": extract_metrics(balance_sheet, ['Net PPE', 'Property Plant Equipment Net', 'Property Plant And Equipment Net']),
            "total_liabilities": extract_metrics(balance_sheet, ['Total Liabilities Net Minority Interest', 'Total Liab']),
            "accounts_payable": extract_metrics(balance_sheet, ['Accounts Payable', 'Payables', 'Payables And Accrued Expenses']),
            "total_debt": extract_metrics(balance_sheet, ['Total Debt', 'Long Term Debt']),
            "total_equity": extract_metrics(balance_sheet, ['Stockholders Equity', 'Total Stockholders Equity', 'Total Equity Gross Minority Interest']),
        }

        # Cash Flow Metrics
        cash_flow_data = {
            "operating_cash_flow": extract_metrics(cash_flow, ['Operating Cash Flow', 'Total Cash From Operating Activities']),
            "investing_cash_flow": extract_metrics(cash_flow, ['Investing Cash Flow', 'Total Cashflows From Investing Activities']),
            "financing_cash_flow": extract_metrics(cash_flow, ['Financing Cash Flow', 'Total Cash From Financing Activities']),
            "free_cash_flow": extract_metrics(cash_flow, ['Free Cash Flow']),
        }

        # Key Ratios from info
        ratios = {
            "gross_margin": info.get('grossMargins', None),
            "operating_margin": info.get('operatingMargins', None),
            "net_margin": info.get('profitMargins', None),
            "roe": info.get('returnOnEquity', None),
            "roa": info.get('returnOnAssets', None),
            "current_ratio": info.get('currentRatio', None),
            "debt_to_equity": info.get('debtToEquity', None),
            "interest_coverage": None,  # Not directly available
        }

        # Convert ratios from decimal to percentage where applicable
        for key in ['gross_margin', 'operating_margin', 'net_margin', 'roe', 'roa']:
            if ratios[key] is not None:
                ratios[key] = round(ratios[key] * 100, 2)

        if ratios['debt_to_equity'] is not None:
            ratios['debt_to_equity'] = round(ratios['debt_to_equity'] / 100, 2)  # Convert from percentage

        # Generate Insights
        insights = []

        # Revenue trend
        if income_statement['revenue'] and len(income_statement['revenue']) >= 2:
            rev_change = income_statement['revenue'][0].get('change_percent')
            if rev_change is not None:
                if rev_change > 10:
                    insights.append(f"📈 Strong revenue growth of {rev_change:.1f}% YoY")
                elif rev_change > 0:
                    insights.append(f"📊 Moderate revenue growth of {rev_change:.1f}% YoY")
                elif rev_change < -10:
                    insights.append(f"📉 Significant revenue decline of {rev_change:.1f}% YoY")
                else:
                    insights.append(f"📊 Revenue slightly declined {rev_change:.1f}% YoY")

        # Profitability
        if ratios['net_margin'] is not None:
            if ratios['net_margin'] > 20:
                insights.append(f"💰 High profit margin at {ratios['net_margin']:.1f}%")
            elif ratios['net_margin'] > 10:
                insights.append(f"💵 Healthy profit margin at {ratios['net_margin']:.1f}%")
            elif ratios['net_margin'] > 0:
                insights.append(f"📊 Low profit margin at {ratios['net_margin']:.1f}%")
            else:
                insights.append(f"⚠️ Negative profit margin at {ratios['net_margin']:.1f}%")

        # ROE
        if ratios['roe'] is not None:
            if ratios['roe'] > 20:
                insights.append(f"⭐ Excellent ROE of {ratios['roe']:.1f}%")
            elif ratios['roe'] > 10:
                insights.append(f"✅ Good ROE of {ratios['roe']:.1f}%")

        # Debt level
        if ratios['debt_to_equity'] is not None:
            if ratios['debt_to_equity'] > 2:
                insights.append(f"⚠️ High leverage - D/E ratio at {ratios['debt_to_equity']:.2f}")
            elif ratios['debt_to_equity'] < 0.5:
                insights.append(f"✅ Conservative leverage - D/E ratio at {ratios['debt_to_equity']:.2f}")

        # Cash flow
        if cash_flow_data['free_cash_flow'] and cash_flow_data['free_cash_flow'][0]['value']:
            fcf = cash_flow_data['free_cash_flow'][0]['value']
            if fcf > 0:
                insights.append(f"💵 Positive free cash flow: {format_large_number(fcf)}")
            else:
                insights.append(f"⚠️ Negative free cash flow: {format_large_number(fcf)}")

        return {
            "symbol": symbol.upper(),
            "company_name": info.get('shortName') or info.get('longName', symbol),
            "currency": currency,
            "fiscal_year_end": info.get('lastFiscalYearEnd'),
            "income_statement": income_statement,
            "balance_sheet": balance_sheet_data,
            "cash_flow": cash_flow_data,
            "ratios": ratios,
            "insights": insights[:6],  # Limit to 6 insights
            "fetched_at": datetime.now().isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch financial statements: {str(e)}")
