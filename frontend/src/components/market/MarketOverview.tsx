import { useState, useEffect, useCallback } from 'react';
import {
  Globe,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  ChevronUp,
  ChevronDown,
  BarChart3,
} from 'lucide-react';
import { marketApi } from '../../api';
import { Card, Button, Loading } from '../common';
import type { StockQuote } from '../../types/market';

type Country = 'US' | 'TH';

interface CountryConfig {
  name: string;
  flag: string;
  indices: { symbol: string; name: string }[];
  defaultGainers: string[];
  defaultLosers: string[];
}

const COUNTRY_CONFIG: Record<Country, CountryConfig> = {
  US: {
    name: 'United States',
    flag: '🇺🇸',
    indices: [
      { symbol: '^DJI', name: 'Dow Jones' },
      { symbol: '^GSPC', name: 'S&P 500' },
      { symbol: '^IXIC', name: 'NASDAQ' },
    ],
    defaultGainers: ['NVDA', 'TSLA', 'AMD', 'META', 'AAPL', 'GOOGL', 'AMZN'],
    defaultLosers: ['INTC', 'BA', 'DIS', 'NFLX', 'PYPL'],
  },
  TH: {
    name: 'Thailand',
    flag: '🇹🇭',
    indices: [
      { symbol: '^SET.BK', name: 'SET Index' },
      { symbol: '^SETI.BK', name: 'SET Industry' },
    ],
    defaultGainers: ['PTT.BK', 'KBANK.BK', 'SCB.BK', 'ADVANC.BK', 'AOT.BK'],
    defaultLosers: ['DELTA.BK', 'INTUCH.BK', 'TRUE.BK'],
  },
};

interface MarketOverviewProps {
  onSymbolSelect: (symbol: string) => void;
}

export function MarketOverview({ onSymbolSelect }: MarketOverviewProps) {
  const [country, setCountry] = useState<Country>('US');
  const [indices, setIndices] = useState<StockQuote[]>([]);
  const [gainers, setGainers] = useState<StockQuote[]>([]);
  const [losers, setLosers] = useState<StockQuote[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const config = COUNTRY_CONFIG[country];

  // Fetch market data
  const fetchMarketData = useCallback(async () => {
    setIsLoading(true);
    try {
      // Fetch indices
      const indicesData = await marketApi.getQuotes(
        config.indices.map((i) => i.symbol)
      );
      setIndices(indicesData);

      // Fetch potential gainers/losers
      const [gainersData, losersData] = await Promise.all([
        marketApi.getQuotes(config.defaultGainers),
        marketApi.getQuotes(config.defaultLosers),
      ]);

      // Sort by change percent
      const sortedGainers = gainersData
        .filter((q) => q.change_percent !== undefined)
        .sort((a, b) => (b.change_percent || 0) - (a.change_percent || 0))
        .slice(0, 7);

      const sortedLosers = losersData
        .filter((q) => q.change_percent !== undefined)
        .sort((a, b) => (a.change_percent || 0) - (b.change_percent || 0))
        .slice(0, 5);

      setGainers(sortedGainers);
      setLosers(sortedLosers);
      setLastUpdated(new Date());
    } catch (err) {
      console.error('Failed to fetch market data:', err);
    } finally {
      setIsLoading(false);
    }
  }, [config]);

  useEffect(() => {
    fetchMarketData();
  }, [country]);

  // Calculate market breadth (mock based on gainers/losers ratio)
  const totalStocks = gainers.length + losers.length;
  const advancers = gainers.filter((g) => (g.change_percent || 0) > 0).length;
  const decliners = losers.filter((l) => (l.change_percent || 0) < 0).length;

  return (
    <div className="space-y-4">
      {/* Country Selector & Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          {/* Country Dropdown */}
          <div className="flex items-center gap-2">
            <Globe className="w-5 h-5 text-slate-400" />
            <select
              value={country}
              onChange={(e) => setCountry(e.target.value as Country)}
              className="px-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white font-medium focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {Object.entries(COUNTRY_CONFIG).map(([code, cfg]) => (
                <option key={code} value={code}>
                  {cfg.flag} {cfg.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {lastUpdated && (
            <span className="text-xs text-slate-500">
              Updated: {lastUpdated.toLocaleTimeString()}
            </span>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={fetchMarketData}
            disabled={isLoading}
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </Button>
        </div>
      </div>

      {isLoading && indices.length === 0 ? (
        <div className="flex items-center justify-center h-64">
          <Loading size="lg" text="Loading market data..." />
        </div>
      ) : (
        <>
          {/* Major Indices */}
          <div className="grid grid-cols-3 gap-4">
            {config.indices.map((idx, i) => {
              const quote = indices[i];
              const isPositive = (quote?.change_percent || 0) >= 0;
              return (
                <button
                  key={idx.symbol}
                  className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-left cursor-pointer hover:bg-slate-700/50 transition-colors"
                  onClick={() => onSymbolSelect(idx.symbol)}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="text-sm text-slate-400">{idx.name}</p>
                      <p className="text-xl font-bold text-white">
                        {quote?.current_price?.toLocaleString(undefined, {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        }) || '-'}
                      </p>
                    </div>
                    {quote && (
                      <div
                        className={`flex items-center gap-1 px-2 py-1 rounded ${
                          isPositive
                            ? 'bg-green-500/20 text-green-400'
                            : 'bg-red-500/20 text-red-400'
                        }`}
                      >
                        {isPositive ? (
                          <ChevronUp className="w-4 h-4" />
                        ) : (
                          <ChevronDown className="w-4 h-4" />
                        )}
                        <span className="text-sm font-medium">
                          {quote.change_percent?.toFixed(2)}%
                        </span>
                      </div>
                    )}
                  </div>
                  {quote && (
                    <p
                      className={`text-sm mt-1 ${
                        isPositive ? 'text-green-400' : 'text-red-400'
                      }`}
                    >
                      {isPositive ? '+' : ''}
                      {quote.change_amount?.toFixed(2)}
                    </p>
                  )}
                </button>
              );
            })}
          </div>

          {/* Market Breadth */}
          <Card className="!p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-white flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-blue-400" />
                Market Overview
              </h3>
              <div className="text-sm text-slate-400">
                Total: {totalStocks} stocks
              </div>
            </div>

            {/* Breadth Bar */}
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="text-green-400">
                  Advancers: {advancers}
                </span>
                <span className="text-red-400">
                  Decliners: {decliners}
                </span>
              </div>
              <div className="h-4 bg-slate-700 rounded-full overflow-hidden flex">
                <div
                  className="bg-green-500 h-full transition-all"
                  style={{
                    width: `${totalStocks > 0 ? (advancers / totalStocks) * 100 : 50}%`,
                  }}
                />
                <div
                  className="bg-red-500 h-full transition-all"
                  style={{
                    width: `${totalStocks > 0 ? (decliners / totalStocks) * 100 : 50}%`,
                  }}
                />
              </div>
            </div>
          </Card>

          {/* Top Gainers & Losers */}
          <div className="grid grid-cols-2 gap-4">
            {/* Top Gainers */}
            <Card className="!p-0 overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-700 bg-green-500/10">
                <h3 className="font-semibold text-green-400 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" />
                  Top Gainers
                </h3>
              </div>
              <div className="divide-y divide-slate-700">
                {gainers.length > 0 ? (
                  gainers.map((stock) => (
                    <button
                      key={stock.symbol}
                      onClick={() => onSymbolSelect(stock.symbol)}
                      className="w-full px-4 py-2.5 flex items-center justify-between hover:bg-slate-700/50 transition-colors"
                    >
                      <div className="text-left">
                        <p className="font-medium text-white">{stock.symbol}</p>
                        <p className="text-xs text-slate-400 truncate max-w-[150px]">
                          {stock.company_name}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-white">
                          {stock.current_price?.toFixed(2)}
                        </p>
                        <p className="text-xs font-mono text-green-400">
                          +{stock.change_percent?.toFixed(2)}%
                        </p>
                      </div>
                    </button>
                  ))
                ) : (
                  <div className="p-4 text-center text-slate-400 text-sm">
                    No data available
                  </div>
                )}
              </div>
            </Card>

            {/* Top Losers */}
            <Card className="!p-0 overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-700 bg-red-500/10">
                <h3 className="font-semibold text-red-400 flex items-center gap-2">
                  <TrendingDown className="w-4 h-4" />
                  Top Losers
                </h3>
              </div>
              <div className="divide-y divide-slate-700">
                {losers.length > 0 ? (
                  losers.map((stock) => (
                    <button
                      key={stock.symbol}
                      onClick={() => onSymbolSelect(stock.symbol)}
                      className="w-full px-4 py-2.5 flex items-center justify-between hover:bg-slate-700/50 transition-colors"
                    >
                      <div className="text-left">
                        <p className="font-medium text-white">{stock.symbol}</p>
                        <p className="text-xs text-slate-400 truncate max-w-[150px]">
                          {stock.company_name}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-white">
                          {stock.current_price?.toFixed(2)}
                        </p>
                        <p className="text-xs font-mono text-red-400">
                          {stock.change_percent?.toFixed(2)}%
                        </p>
                      </div>
                    </button>
                  ))
                ) : (
                  <div className="p-4 text-center text-slate-400 text-sm">
                    No data available
                  </div>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

export default MarketOverview;
