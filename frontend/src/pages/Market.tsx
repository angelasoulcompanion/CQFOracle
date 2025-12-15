import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Globe,
  RefreshCw,
  Newspaper,
  Calendar,
  BarChart3,
  Grid3X3,
} from 'lucide-react';
import { marketApi } from '../api';
import { Card, Button, Loading } from '../components/common';
import type { StockQuote, HistoricalBar } from '../types/market';

type Country = 'US' | 'TH';
type ScreenerTab = 'tops' | 'active' | 'etfs' | '52week';
type TimePeriod = '1D' | '7D' | '1MO' | '6MO' | '1Y' | '2Y' | '3Y' | '5Y';
type HeatMapView = 'industries' | 'sectors';

interface EarningsItem {
  symbol: string;
  name: string;
  estimate: string;
}

interface IndustryItem {
  name: string;
  change: number;
  stocks: { sym: string; chg: number }[];
}

interface SectorItem {
  name: string;
  stocks: { sym: string; chg: number }[];
}

interface CountryConfig {
  name: string;
  flag: string;
  indices: { symbol: string; name: string; color: string }[];
  topStocks: string[];
  earnings: EarningsItem[];
  industries: IndustryItem[];
  sectors: SectorItem[];
}

const COUNTRY_CONFIG: Record<Country, CountryConfig> = {
  US: {
    name: 'United States',
    flag: '🇺🇸',
    indices: [
      { symbol: '^DJI', name: 'Dow Jones', color: '#22c55e' },
      { symbol: '^GSPC', name: 'S&P 500', color: '#3b82f6' },
      { symbol: '^IXIC', name: 'NASDAQ', color: '#a855f7' },
    ],
    topStocks: ['NVDA', 'TSLA', 'AMD', 'META', 'AAPL', 'GOOGL', 'AMZN', 'MSFT', 'NFLX', 'INTC', 'BA', 'DIS', 'PYPL', 'COIN', 'PLTR'],
    earnings: [
      { symbol: 'AAPL', name: 'Apple Inc.', estimate: '$2.10' },
      { symbol: 'MSFT', name: 'Microsoft', estimate: '$2.85' },
      { symbol: 'GOOGL', name: 'Alphabet', estimate: '$1.55' },
    ],
    industries: [
      { name: 'Technology', change: 1.85, stocks: [{ sym: 'AAPL', chg: 2.1 }, { sym: 'MSFT', chg: 1.5 }] },
      { name: 'Healthcare', change: 0.92, stocks: [{ sym: 'JNJ', chg: 0.8 }, { sym: 'PFE', chg: 1.1 }] },
      { name: 'Finance', change: -0.45, stocks: [{ sym: 'JPM', chg: -0.3 }, { sym: 'BAC', chg: -0.6 }] },
      { name: 'Energy', change: 2.34, stocks: [{ sym: 'XOM', chg: 2.5 }, { sym: 'CVX', chg: 2.1 }] },
    ],
    sectors: [
      { name: 'Tech', stocks: [{ sym: 'NVDA', chg: 3.2 }, { sym: 'AMD', chg: 2.8 }, { sym: 'AAPL', chg: 1.5 }] },
      { name: 'Comm', stocks: [{ sym: 'META', chg: 1.8 }, { sym: 'GOOGL', chg: 0.9 }, { sym: 'NFLX', chg: 2.1 }] },
      { name: 'Consumer', stocks: [{ sym: 'AMZN', chg: 1.2 }, { sym: 'TSLA', chg: -0.5 }, { sym: 'DIS', chg: 0.3 }] },
      { name: 'Financials', stocks: [{ sym: 'JPM', chg: -0.3 }, { sym: 'BAC', chg: -0.6 }, { sym: 'GS', chg: 0.2 }] },
    ],
  },
  TH: {
    name: 'Thailand',
    flag: '🇹🇭',
    indices: [
      { symbol: '^SET.BK', name: 'SET Index', color: '#22c55e' },
      { symbol: '^SETI.BK', name: 'SET Industry', color: '#3b82f6' },
    ],
    topStocks: ['PTT.BK', 'KBANK.BK', 'SCB.BK', 'ADVANC.BK', 'AOT.BK', 'CPALL.BK', 'SCC.BK', 'GULF.BK', 'BDMS.BK', 'TRUE.BK'],
    earnings: [
      { symbol: 'PTT.BK', name: 'ปตท.', estimate: '฿3.50' },
      { symbol: 'KBANK.BK', name: 'ธ.กสิกรไทย', estimate: '฿5.20' },
      { symbol: 'SCB.BK', name: 'ธ.ไทยพาณิชย์', estimate: '฿4.15' },
    ],
    industries: [
      { name: 'Energy', change: 1.25, stocks: [{ sym: 'PTT', chg: 1.5 }, { sym: 'GULF', chg: 0.9 }] },
      { name: 'Banking', change: 0.68, stocks: [{ sym: 'KBANK', chg: 0.8 }, { sym: 'SCB', chg: 0.5 }] },
      { name: 'Telecom', change: -0.32, stocks: [{ sym: 'ADVANC', chg: -0.2 }, { sym: 'TRUE', chg: -0.5 }] },
      { name: 'Transport', change: 1.45, stocks: [{ sym: 'AOT', chg: 1.8 }, { sym: 'BEM', chg: 1.1 }] },
    ],
    sectors: [
      { name: 'Energy', stocks: [{ sym: 'PTT', chg: 0.8 }, { sym: 'GULF', chg: -0.6 }, { sym: 'GPSC', chg: 0.5 }] },
      { name: 'Bank', stocks: [{ sym: 'KBANK', chg: -0.5 }, { sym: 'SCB', chg: 0.0 }, { sym: 'BBL', chg: 0.3 }] },
      { name: 'ICT', stocks: [{ sym: 'ADVANC', chg: 0.7 }, { sym: 'TRUE', chg: 0.0 }, { sym: 'INTUCH', chg: 0.4 }] },
      { name: 'Commerce', stocks: [{ sym: 'CPALL', chg: 0.6 }, { sym: 'CPN', chg: 1.2 }, { sym: 'HMPRO', chg: -0.3 }] },
    ],
  },
};

export function Market() {
  const navigate = useNavigate();
  const [country, setCountry] = useState<Country>('US');
  const [screenerTab, setScreenerTab] = useState<ScreenerTab>('tops');
  const [timePeriod, setTimePeriod] = useState<TimePeriod>('1D');
  const [heatMapView, setHeatMapView] = useState<HeatMapView>('industries');

  // Data states
  const [indices, setIndices] = useState<StockQuote[]>([]);
  const [indicesHistory, setIndicesHistory] = useState<Record<string, HistoricalBar[]>>({});
  const [stocks, setStocks] = useState<StockQuote[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const config = COUNTRY_CONFIG[country];

  // Fetch all market data
  const fetchMarketData = useCallback(async () => {
    setIsLoading(true);
    try {
      // Fetch indices
      const indicesData = await marketApi.getQuotes(
        config.indices.map((i) => i.symbol)
      );
      setIndices(indicesData);

      // Fetch historical for indices (mini charts)
      const historyPromises = config.indices.map(async (idx) => {
        try {
          const hist = await marketApi.getHistorical(idx.symbol, '5d', '1h');
          return { symbol: idx.symbol, data: hist };
        } catch {
          return { symbol: idx.symbol, data: [] };
        }
      });
      const histResults = await Promise.all(historyPromises);
      const histMap: Record<string, HistoricalBar[]> = {};
      histResults.forEach((r) => {
        histMap[r.symbol] = r.data;
      });
      setIndicesHistory(histMap);

      // Fetch stocks for screener
      const stocksData = await marketApi.getQuotes(config.topStocks);
      setStocks(stocksData);

      setLastUpdated(new Date());
    } catch (err) {
      console.error('Failed to fetch market data:', err);
    } finally {
      setIsLoading(false);
    }
  }, [config]);

  useEffect(() => {
    // Clear old data when country changes
    setStocks([]);
    setIndices([]);
    setIndicesHistory({});
    fetchMarketData();
  }, [country, fetchMarketData]);

  // Sort stocks for gainers/losers
  const sortedStocks = [...stocks].sort((a, b) =>
    (b.change_percent || 0) - (a.change_percent || 0)
  );
  const gainers = sortedStocks.filter(s => (s.change_percent || 0) > 0).slice(0, 7);

  // Calculate market breadth distribution
  const breadthDistribution = {
    'less10': stocks.filter(s => (s.change_percent || 0) < -10).length,
    'neg5to2': stocks.filter(s => (s.change_percent || 0) >= -10 && (s.change_percent || 0) < -2).length,
    'neg2to0': stocks.filter(s => (s.change_percent || 0) >= -2 && (s.change_percent || 0) < 0).length,
    'zero': stocks.filter(s => (s.change_percent || 0) === 0).length,
    'pos0to2': stocks.filter(s => (s.change_percent || 0) > 0 && (s.change_percent || 0) <= 2).length,
    'pos2to5': stocks.filter(s => (s.change_percent || 0) > 2 && (s.change_percent || 0) <= 5).length,
    'pos5to10': stocks.filter(s => (s.change_percent || 0) > 5 && (s.change_percent || 0) <= 10).length,
    'more10': stocks.filter(s => (s.change_percent || 0) > 10).length,
  };

  const decliners = breadthDistribution.less10 + breadthDistribution.neg5to2 + breadthDistribution.neg2to0;
  const advancers = breadthDistribution.pos0to2 + breadthDistribution.pos2to5 + breadthDistribution.pos5to10 + breadthDistribution.more10;

  // Navigate to watchlist with symbol
  const handleSymbolClick = (symbol: string) => {
    navigate(`/watchlist?symbol=${encodeURIComponent(symbol)}`);
  };

  // Format number
  const formatNumber = (num: number | undefined) => {
    if (num === undefined) return '-';
    if (num >= 1e12) return `${(num / 1e12).toFixed(2)}T`;
    if (num >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
    if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
    if (num >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
    return num.toFixed(2);
  };

  // Mini sparkline component
  const MiniChart = ({ data, color }: { data: HistoricalBar[]; color: string }) => {
    if (!data || data.length === 0) return <div className="w-24 h-8" />;

    const prices = data.map(d => d.close);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const range = max - min || 1;

    const points = prices.map((p, i) => {
      const x = (i / (prices.length - 1)) * 96;
      const y = 32 - ((p - min) / range) * 28;
      return `${x},${y}`;
    }).join(' ');

    return (
      <svg width="96" height="32" className="overflow-visible">
        <polyline
          fill="none"
          stroke={color}
          strokeWidth="1.5"
          points={points}
        />
      </svg>
    );
  };

  return (
    <div className="space-y-4 h-full overflow-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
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
        <div className="flex items-center gap-3">
          {lastUpdated && (
            <span className="text-xs text-slate-500">
              Updated: {lastUpdated.toLocaleTimeString()}
            </span>
          )}
          <Button variant="ghost" size="sm" onClick={fetchMarketData} disabled={isLoading}>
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
          {/* Row 1: Index Chart | Market Overview | News */}
          <div className="grid grid-cols-3 gap-4">
            {/* Index Chart */}
            <Card className="!p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white">Index Chart</h3>
              </div>
              <div className="space-y-3">
                {config.indices.map((idx, i) => {
                  const quote = indices[i];
                  const history = indicesHistory[idx.symbol] || [];
                  const isPositive = (quote?.change_percent || 0) >= 0;
                  return (
                    <button
                      key={idx.symbol}
                      onClick={() => handleSymbolClick(idx.symbol)}
                      className="w-full flex items-center justify-between p-2 rounded-lg hover:bg-slate-700/50 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full" style={{ backgroundColor: idx.color }} />
                        <div className="text-left">
                          <p className="text-xs text-slate-400">{idx.name}</p>
                          <p className="text-sm font-bold text-white">
                            {quote?.current_price?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '-'}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <MiniChart data={history} color={idx.color} />
                        <span className={`text-xs font-mono ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
                          {isPositive ? '+' : ''}{quote?.change_percent?.toFixed(2) || 0}%
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </Card>

            {/* Market Overview (Advance/Decline) */}
            <Card className="!p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-blue-400" />
                  Market Overview
                </h3>
                <span className="text-xs text-slate-400">Total: {stocks.length}</span>
              </div>

              {/* Bar Chart */}
              <div className="flex items-end justify-center gap-1 h-24 mb-2">
                {[
                  { key: 'less10', label: '<-10%', value: breadthDistribution.less10, color: 'bg-red-600' },
                  { key: 'neg5to2', label: '-5~-2%', value: breadthDistribution.neg5to2, color: 'bg-red-500' },
                  { key: 'neg2to0', label: '-2~0%', value: breadthDistribution.neg2to0, color: 'bg-red-400' },
                  { key: 'zero', label: '0', value: breadthDistribution.zero, color: 'bg-slate-500' },
                  { key: 'pos0to2', label: '0~2%', value: breadthDistribution.pos0to2, color: 'bg-green-400' },
                  { key: 'pos2to5', label: '2~5%', value: breadthDistribution.pos2to5, color: 'bg-green-500' },
                  { key: 'pos5to10', label: '5~10%', value: breadthDistribution.pos5to10, color: 'bg-green-600' },
                  { key: 'more10', label: '>10%', value: breadthDistribution.more10, color: 'bg-green-700' },
                ].map((bar) => {
                  const maxVal = Math.max(...Object.values(breadthDistribution), 1);
                  const height = (bar.value / maxVal) * 80;
                  return (
                    <div key={bar.key} className="flex flex-col items-center">
                      <span className="text-xs text-slate-400 mb-1">{bar.value}</span>
                      <div
                        className={`w-6 ${bar.color} rounded-t transition-all`}
                        style={{ height: `${Math.max(height, 4)}px` }}
                      />
                    </div>
                  );
                })}
              </div>

              {/* Labels */}
              <div className="flex justify-between text-xs">
                <span className="text-red-400">Decliners: {decliners}</span>
                <span className="text-green-400">Advancers: {advancers}</span>
              </div>
            </Card>

            {/* News */}
            <Card className="!p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Newspaper className="w-4 h-4 text-blue-400" />
                  News
                </h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="p-2 rounded bg-slate-700/30 hover:bg-slate-700/50 cursor-pointer">
                  <p className="text-white text-xs line-clamp-2">Markets await Fed decision on interest rates</p>
                  <p className="text-slate-500 text-xs mt-1">Reuters · 2h ago</p>
                </div>
                <div className="p-2 rounded bg-slate-700/30 hover:bg-slate-700/50 cursor-pointer">
                  <p className="text-white text-xs line-clamp-2">Tech stocks rally on AI optimism</p>
                  <p className="text-slate-500 text-xs mt-1">Bloomberg · 4h ago</p>
                </div>
                <div className="p-2 rounded bg-slate-700/30 hover:bg-slate-700/50 cursor-pointer">
                  <p className="text-white text-xs line-clamp-2">Oil prices surge amid supply concerns</p>
                  <p className="text-slate-500 text-xs mt-1">CNBC · 5h ago</p>
                </div>
              </div>
            </Card>
          </div>

          {/* Row 2: Screener | Calendar */}
          <div className="grid grid-cols-3 gap-4">
            {/* Stock Screener */}
            <div className="col-span-2">
              <Card className="!p-4">
                {/* Tabs */}
                <div className="flex items-center gap-1 mb-4 border-b border-slate-700 pb-2">
                  {[
                    { id: 'tops', label: 'Tops' },
                    { id: 'active', label: 'Active' },
                    { id: 'etfs', label: 'ETFs' },
                    { id: '52week', label: '52 Week' },
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      onClick={() => setScreenerTab(tab.id as ScreenerTab)}
                      className={`px-3 py-1.5 text-xs font-medium rounded transition-colors ${
                        screenerTab === tab.id
                          ? 'bg-blue-600 text-white'
                          : 'text-slate-400 hover:text-white'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                {/* Sub tabs for Tops */}
                <div className="flex gap-4 mb-3">
                  <span className="text-sm font-medium text-green-400 border-b-2 border-green-400 pb-1">
                    Top Gainers
                  </span>
                  <span className="text-sm font-medium text-slate-400 hover:text-white cursor-pointer pb-1">
                    Top Losers
                  </span>
                </div>

                {/* Gainers Table */}
                <div className="overflow-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-slate-400 text-xs">
                        <th className="text-left py-2 px-2">Symbol</th>
                        <th className="text-left py-2 px-2">Name</th>
                        <th className="text-right py-2 px-2">Price</th>
                        <th className="text-center py-2 px-2">Sparkline</th>
                        <th className="text-right py-2 px-2">% Change</th>
                        <th className="text-right py-2 px-2">Volume</th>
                        <th className="text-right py-2 px-2">Mkt Cap</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700">
                      {gainers.map((stock) => (
                        <tr
                          key={stock.symbol}
                          onClick={() => handleSymbolClick(stock.symbol)}
                          className="hover:bg-slate-700/50 cursor-pointer"
                        >
                          <td className="py-2 px-2 font-medium text-white">{stock.symbol}</td>
                          <td className="py-2 px-2 text-slate-400 truncate max-w-[120px]">
                            {stock.company_name || stock.symbol}
                          </td>
                          <td className="py-2 px-2 text-right font-mono text-green-400">
                            {stock.current_price?.toFixed(2)}
                          </td>
                          <td className="py-2 px-2">
                            <div className="flex justify-center">
                              <svg width="48" height="16">
                                <polyline
                                  fill="none"
                                  stroke="#22c55e"
                                  strokeWidth="1"
                                  points="0,12 8,10 16,8 24,6 32,8 40,4 48,2"
                                />
                              </svg>
                            </div>
                          </td>
                          <td className="py-2 px-2 text-right font-mono text-green-400">
                            +{stock.change_percent?.toFixed(2)}%
                          </td>
                          <td className="py-2 px-2 text-right font-mono text-slate-300">
                            {formatNumber(stock.volume)}
                          </td>
                          <td className="py-2 px-2 text-right font-mono text-slate-300">
                            {formatNumber(stock.market_cap)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            </div>

            {/* Calendar */}
            <Card className="!p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-blue-400" />
                  Calendar
                </h3>
              </div>

              {/* Calendar Tabs */}
              <div className="flex gap-2 mb-3 text-xs">
                <span className="text-green-400 border-b border-green-400 pb-1">Earnings</span>
                <span className="text-slate-400 hover:text-white cursor-pointer">Dividends</span>
                <span className="text-slate-400 hover:text-white cursor-pointer">Splits</span>
              </div>

              {/* Earnings List */}
              <div className="space-y-2 text-xs">
                {config.earnings.map((item) => (
                  <div key={item.symbol} className="flex justify-between items-center p-2 bg-slate-700/30 rounded">
                    <div>
                      <span className="text-white font-medium">{item.symbol.replace('.BK', '')}</span>
                      <p className="text-slate-400">{item.name}</p>
                    </div>
                    <div className="text-right">
                      <span className="text-slate-300">Est: {item.estimate}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* Row 3: Heat Map | Industry */}
          <div className="grid grid-cols-3 gap-4">
            {/* Heat Map */}
            <Card className="!p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Grid3X3 className="w-4 h-4 text-blue-400" />
                  Heat Map
                </h3>
                <select
                  value={heatMapView}
                  onChange={(e) => setHeatMapView(e.target.value as HeatMapView)}
                  className="text-xs bg-slate-700 border border-slate-600 rounded px-2 py-1 text-white"
                >
                  <option value="industries">Industries</option>
                  <option value="sectors">Sectors</option>
                </select>
              </div>

              {/* Treemap-style grid by sector */}
              {heatMapView === 'sectors' ? (
                <div className="space-y-2 h-40 overflow-auto">
                  {config.sectors.map((sector) => (
                    <div key={sector.name} className="bg-slate-700/30 rounded p-2">
                      <p className="text-xs text-slate-400 mb-1">{sector.name}</p>
                      <div className="flex gap-1 flex-wrap">
                        {sector.stocks.map((s) => {
                          const bgColor = s.chg > 2 ? 'bg-green-600' :
                                          s.chg > 0 ? 'bg-green-500/70' :
                                          s.chg < -2 ? 'bg-red-600' :
                                          s.chg < 0 ? 'bg-red-500/70' : 'bg-slate-600';
                          return (
                            <button
                              key={s.sym}
                              onClick={() => handleSymbolClick(s.sym + (country === 'TH' ? '.BK' : ''))}
                              className={`${bgColor} rounded px-2 py-1 hover:opacity-80 transition-opacity`}
                            >
                              <span className="text-white text-xs font-bold">{s.sym}</span>
                              <span className="text-white/80 text-[10px] ml-1">
                                {s.chg >= 0 ? '+' : ''}{s.chg.toFixed(1)}%
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="grid grid-cols-4 gap-1 h-40">
                  {stocks.slice(0, 12).map((stock) => {
                    const change = stock.change_percent || 0;
                    const bgColor = change > 2 ? 'bg-green-600' :
                                    change > 0 ? 'bg-green-500/70' :
                                    change < -2 ? 'bg-red-600' :
                                    change < 0 ? 'bg-red-500/70' : 'bg-slate-600';
                    return (
                      <button
                        key={stock.symbol}
                        onClick={() => handleSymbolClick(stock.symbol)}
                        className={`${bgColor} rounded p-1 flex flex-col items-center justify-center hover:opacity-80 transition-opacity`}
                      >
                        <span className="text-white text-xs font-bold">{stock.symbol}</span>
                        <span className="text-white/80 text-[10px]">
                          {change >= 0 ? '+' : ''}{change.toFixed(1)}%
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </Card>

            {/* Industry Performance */}
            <div className="col-span-2">
              <Card className="!p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold text-white">Industry</h3>
                  <div className="flex gap-1">
                    {(['1D', '7D', '1MO', '6MO', '1Y', '2Y', '3Y', '5Y'] as TimePeriod[]).map((period) => (
                      <button
                        key={period}
                        onClick={() => setTimePeriod(period)}
                        className={`px-2 py-1 text-xs rounded ${
                          timePeriod === period
                            ? 'bg-blue-600 text-white'
                            : 'text-slate-400 hover:text-white'
                        }`}
                      >
                        {period}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Industry Grid */}
                <div className="grid grid-cols-4 gap-3">
                  {config.industries.map((industry) => (
                    <div key={industry.name} className="bg-slate-700/30 rounded-lg p-3">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-xs text-slate-400">{industry.name}</span>
                        <span className={`text-sm font-bold ${
                          industry.change >= 0 ? 'text-green-400' : 'text-red-400'
                        }`}>
                          {industry.change >= 0 ? '+' : ''}{industry.change}%
                        </span>
                      </div>
                      {/* Mini bar for industry performance */}
                      <div className="h-1 bg-slate-600 rounded-full overflow-hidden mb-2">
                        <div
                          className={`h-full ${industry.change >= 0 ? 'bg-green-500' : 'bg-red-500'}`}
                          style={{ width: `${Math.min(Math.abs(industry.change) * 20, 100)}%` }}
                        />
                      </div>
                      {/* Top stocks in industry */}
                      <div className="space-y-1">
                        {industry.stocks.map((s) => (
                          <div key={s.sym} className="flex justify-between text-xs">
                            <span className="text-slate-300">{s.sym}</span>
                            <span className={s.chg >= 0 ? 'text-green-400' : 'text-red-400'}>
                              {s.chg >= 0 ? '+' : ''}{s.chg}%
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default Market;
