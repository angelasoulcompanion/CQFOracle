import { useState, useEffect, useCallback } from 'react';
import {
  Search,
  Star,
  StarOff,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  Activity,
  BarChart3,
  LineChart,
  Pencil,
  X,
  FileText,
} from 'lucide-react';
import { marketApi, watchlistApi, assetsApi } from '../api';
import type { Asset } from '../types';
import { Card, Button, Loading } from '../components/common';
import { CandlestickChart } from '../components/charts/CandlestickChart';
import { RSIChart } from '../components/charts/RSIChart';
import type {
  StockQuote,
  HistoricalBar,
  TechnicalIndicators,
  WatchlistWithItems,
  OptionsChainResponse,
  FinancialStatements,
} from '../types/market';

type TabType = 'chart' | 'technicals' | 'options' | 'financials';
type TimeframeType = '1d' | '7d' | '1mo' | '6mo' | '1y' | '2y' | '3y' | '5y';

export function WatchList() {
  // State
  const [symbol, setSymbol] = useState('');
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedAssetId, setSelectedAssetId] = useState<string>('');
  const [quote, setQuote] = useState<StockQuote | null>(null);
  const [historical, setHistorical] = useState<HistoricalBar[]>([]);
  const [technicals, setTechnicals] = useState<TechnicalIndicators | null>(null);
  const [options, setOptions] = useState<OptionsChainResponse | null>(null);
  const [financials, setFinancials] = useState<FinancialStatements | null>(null);
  const [watchlist, setWatchlist] = useState<WatchlistWithItems | null>(null);
  const [isFavorite, setIsFavorite] = useState(false);

  // UI State
  const [activeTab, setActiveTab] = useState<TabType>('chart');
  const [timeframe, setTimeframe] = useState<TimeframeType>('1y');
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingWatchlist, setIsLoadingWatchlist] = useState(false);
  const [showSMA, setShowSMA] = useState(true);
  const [showMACD, setShowMACD] = useState(true);
  const [showRSI, setShowRSI] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Edit Modal State
  const [editingItem, setEditingItem] = useState<{
    item_id: string;
    symbol: string;
    asset_type: string;
    display_name: string;
    notes: string;
  } | null>(null);

  // Fetch quote and historical data
  const fetchData = useCallback(async (sym: string) => {
    setIsLoading(true);
    setError(null);

    try {
      const [quoteData, histData] = await Promise.all([
        marketApi.getQuote(sym),
        marketApi.getHistorical(sym, timeframe, '1d'),
      ]);

      setQuote(quoteData);
      setHistorical(histData);

      // Check if favorite
      const favCheck = await watchlistApi.checkFavorite(sym);
      setIsFavorite(favCheck.is_favorite);

    } catch (err) {
      setError('Failed to fetch market data. Please check the symbol.');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }, [timeframe]);

  // Fetch technicals
  const fetchTechnicals = useCallback(async (sym: string) => {
    try {
      const data = await marketApi.getTechnicals(sym);
      setTechnicals(data);
    } catch (err) {
      console.error('Failed to fetch technicals:', err);
    }
  }, []);

  // Fetch options chain
  const fetchOptions = useCallback(async (sym: string) => {
    try {
      const data = await marketApi.getOptionsChain(sym);
      setOptions(data);
    } catch (err) {
      console.error('Failed to fetch options:', err);
    }
  }, []);

  // Fetch financials
  const fetchFinancials = useCallback(async (sym: string) => {
    try {
      const data = await marketApi.getFinancials(sym);
      setFinancials(data);
    } catch (err) {
      console.error('Failed to fetch financials:', err);
    }
  }, []);

  // Fetch watchlist
  const fetchWatchlist = useCallback(async (selectFirst = false) => {
    setIsLoadingWatchlist(true);
    try {
      const watchlists = await watchlistApi.list();
      const defaultWatchlist = watchlists.find(w => w.is_default);
      if (defaultWatchlist) {
        const data = await watchlistApi.get(defaultWatchlist.watchlist_id);
        setWatchlist(data);

        // Select first item if requested and watchlist has items
        if (selectFirst && data.items && data.items.length > 0) {
          const firstSymbol = data.items[0].symbol;
          setSymbol(firstSymbol);
          fetchData(firstSymbol);
        }
      }
    } catch (err) {
      console.error('Failed to fetch watchlist:', err);
    } finally {
      setIsLoadingWatchlist(false);
    }
  }, []);

  // Fetch assets from database
  const fetchAssets = useCallback(async () => {
    try {
      const data = await assetsApi.list();
      setAssets(data);
    } catch (err) {
      console.error('Failed to fetch assets:', err);
    }
  }, []);

  // Initial load - fetch watchlist, assets, and select first item
  useEffect(() => {
    fetchWatchlist(true);
    fetchAssets();
  }, []);

  // Reload on timeframe change
  useEffect(() => {
    if (symbol) {
      fetchData(symbol);
    }
  }, [timeframe]);

  // Fetch technicals/options/financials when tab changes
  useEffect(() => {
    if (activeTab === 'technicals' && !technicals) {
      fetchTechnicals(symbol);
    }
    if (activeTab === 'options' && !options) {
      fetchOptions(symbol);
    }
    if (activeTab === 'financials' && !financials) {
      fetchFinancials(symbol);
    }
  }, [activeTab, symbol]);

  // Handle symbol change
  const handleSymbolChange = (newSymbol: string) => {
    setSymbol(newSymbol.toUpperCase());
    setTechnicals(null);
    setOptions(null);
    setFinancials(null);
    fetchData(newSymbol.toUpperCase());
  };

  // Handle asset selection from dropdown
  const handleAssetSelect = (assetId: string) => {
    const asset = assets.find(a => a.asset_id === assetId);
    if (asset) {
      setSelectedAssetId(assetId);
      handleSymbolChange(asset.symbol);
    }
  };

  // Toggle favorite
  const toggleFavorite = async () => {
    try {
      if (isFavorite) {
        await watchlistApi.removeFromFavorites(symbol);
        setIsFavorite(false);
      } else {
        await watchlistApi.addToFavorites(symbol);
        setIsFavorite(true);
      }
      fetchWatchlist();
    } catch (err) {
      console.error('Failed to toggle favorite:', err);
    }
  };

  // Edit watchlist item
  const handleEditItem = (item: {
    item_id: string;
    symbol: string;
    asset_type: string;
    display_name?: string | null;
    notes?: string | null;
  }) => {
    setEditingItem({
      item_id: item.item_id,
      symbol: item.symbol,
      asset_type: item.asset_type || 'us_stock',
      display_name: item.display_name || '',
      notes: item.notes || '',
    });
  };

  // Save edited item
  const handleSaveEdit = async () => {
    if (!editingItem) return;

    try {
      await watchlistApi.updateItem(editingItem.item_id, {
        asset_type: editingItem.asset_type,
        display_name: editingItem.display_name || undefined,
        notes: editingItem.notes || undefined,
      });
      setEditingItem(null);
      fetchWatchlist();
    } catch (err) {
      console.error('Failed to update item:', err);
    }
  };

  // Format large numbers
  const formatNumber = (num: number | undefined | null, decimals = 2) => {
    if (num == null) return '-';  // handles both null and undefined
    if (num >= 1e12) return `${(num / 1e12).toFixed(decimals)}T`;
    if (num >= 1e9) return `${(num / 1e9).toFixed(decimals)}B`;
    if (num >= 1e6) return `${(num / 1e6).toFixed(decimals)}M`;
    if (num >= 1e3) return `${(num / 1e3).toFixed(decimals)}K`;
    return num.toFixed(decimals);
  };

  // Get currency symbol based on symbol or currency
  const getCurrencySymbol = (sym: string, currency?: string) => {
    // Check by currency first
    if (currency === 'THB') return '฿';
    if (currency === 'USD') return '$';
    if (currency === 'EUR') return '€';
    if (currency === 'GBP') return '£';
    if (currency === 'JPY') return '¥';
    // Fallback: check by symbol suffix
    if (sym.endsWith('.BK')) return '฿';
    if (sym.endsWith('.T')) return '¥';
    if (sym.endsWith('.L')) return '£';
    return '$'; // Default USD
  };

  const currencySymbol = getCurrencySymbol(symbol, quote?.currency);
  const isPositive = (quote?.change_percent ?? 0) >= 0;

  return (
    <div className="flex gap-4 h-[calc(100vh-8rem)]">
      {/* Watchlist Sidebar */}
      <div className="w-64 flex-shrink-0">
        <Card className="h-full overflow-hidden flex flex-col">
          <div className="px-4 py-3 border-b border-slate-700">
            <h3 className="font-semibold text-white flex items-center gap-2">
              <Star className="w-4 h-4 text-yellow-400" />
              Watchlist
            </h3>
          </div>
          <div className="flex-1 overflow-auto">
            {isLoadingWatchlist ? (
              <div className="flex items-center justify-center h-32">
                <Loading size="sm" />
              </div>
            ) : watchlist?.items && watchlist.items.length > 0 ? (
              <div className="divide-y divide-slate-700">
                {watchlist.items.map((item) => (
                  <div
                    key={item.item_id}
                    className={`group relative px-4 py-3 hover:bg-slate-700 transition-colors ${
                      item.symbol === symbol ? 'bg-slate-700' : ''
                    }`}
                  >
                    <button
                      onClick={() => handleSymbolChange(item.symbol)}
                      className="w-full text-left"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium text-white">{item.symbol}</p>
                          <p className="text-xs text-slate-400 truncate w-24">
                            {item.company_name || item.display_name || ''}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="font-mono text-white">
                            {item.current_price?.toFixed(2) || '-'}
                          </p>
                          {item.change_percent != null && (
                            <p className={`text-xs font-mono ${
                              item.change_percent >= 0 ? 'text-green-400' : 'text-red-400'
                            }`}>
                              {item.change_percent >= 0 ? '+' : ''}
                              {item.change_percent.toFixed(2)}%
                            </p>
                          )}
                        </div>
                      </div>
                    </button>
                    {/* Edit Button */}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleEditItem(item);
                      }}
                      className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 rounded bg-slate-600 hover:bg-blue-600 opacity-0 group-hover:opacity-100 transition-opacity"
                      title="Edit item"
                    >
                      <Pencil className="w-3 h-3 text-white" />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-4 text-center text-slate-400 text-sm">
                No items in watchlist
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col gap-4 min-w-0">
        {/* Header */}
        <Card className="!p-4">
          <div className="flex items-center gap-4">
            {/* Asset Selector Dropdown */}
            <div className="relative flex-1 max-w-xs">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none z-10" />
              <select
                value={selectedAssetId}
                onChange={(e) => handleAssetSelect(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500 appearance-none cursor-pointer"
              >
                <option value="">Select from Assets...</option>
                {assets.map((asset) => (
                  <option key={asset.asset_id} value={asset.asset_id}>
                    {asset.symbol} - {asset.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Quote Info */}
            {quote && (
              <div className="flex items-center gap-6 flex-1">
                <div className="flex items-center gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-xl font-bold text-white">{symbol}</h2>
                      <button
                        onClick={toggleFavorite}
                        className="p-1 hover:bg-slate-700 rounded transition-colors"
                      >
                        {isFavorite ? (
                          <Star className="w-5 h-5 text-yellow-400 fill-yellow-400" />
                        ) : (
                          <StarOff className="w-5 h-5 text-slate-400" />
                        )}
                      </button>
                    </div>
                    <p className="text-sm text-slate-400">{quote.company_name}</p>
                  </div>
                </div>

                <div className="flex items-baseline gap-3">
                  <span className="text-2xl font-bold text-white">
                    {currencySymbol}{quote.current_price?.toFixed(2) ?? '-'}
                  </span>
                  {quote.change_percent != null && (
                    <div className={`flex items-center gap-1 ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
                      {isPositive ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                      <span className="font-medium">
                        {isPositive ? '+' : ''}{quote.change_amount?.toFixed(2) ?? '-'}
                      </span>
                      <span className="text-sm">
                        ({isPositive ? '+' : ''}{quote.change_percent?.toFixed(2)}%)
                      </span>
                    </div>
                  )}
                </div>

                <div className="flex gap-4 text-sm ml-auto">
                  <div>
                    <span className="text-slate-400">Vol: </span>
                    <span className="text-white font-mono">{quote.volume ? formatNumber(quote.volume, 0) : '-'}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Mkt Cap: </span>
                    <span className="text-white font-mono">{quote.market_cap ? formatNumber(quote.market_cap) : '-'}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">P/E: </span>
                    <span className="text-white font-mono">{quote.pe_ratio?.toFixed(2) || '-'}</span>
                  </div>
                </div>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => fetchData(symbol)}
                  disabled={isLoading}
                >
                  <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
                </Button>
              </div>
            )}
          </div>
        </Card>

        {/* Tabs & Controls */}
        <div className="flex items-center justify-between">
          <div className="flex gap-1 bg-slate-800 rounded-lg p-1">
            {[
              { id: 'chart', label: 'Chart', icon: LineChart },
              { id: 'technicals', label: 'Technicals', icon: Activity },
              { id: 'options', label: 'Options', icon: BarChart3 },
              { id: 'financials', label: 'Financials', icon: FileText },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as TabType)}
                className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </div>

          {activeTab === 'chart' && (
            <div className="flex items-center gap-2">
              {/* Timeframe selector */}
              <div className="flex gap-1 bg-slate-800 rounded-lg p-1">
                {(['1d', '7d', '1mo', '6mo', '1y', '2y', '3y', '5y'] as TimeframeType[]).map((tf) => (
                  <button
                    key={tf}
                    onClick={() => setTimeframe(tf)}
                    className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                      timeframe === tf
                        ? 'bg-slate-600 text-white'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    {tf.toUpperCase()}
                  </button>
                ))}
              </div>

              {/* SMA toggle */}
              <Button
                variant={showSMA ? 'primary' : 'secondary'}
                size="sm"
                onClick={() => setShowSMA(!showSMA)}
              >
                SMA
              </Button>

              {/* MACD toggle */}
              <Button
                variant={showMACD ? 'primary' : 'secondary'}
                size="sm"
                onClick={() => setShowMACD(!showMACD)}
              >
                MACD
              </Button>

              {/* RSI toggle */}
              <Button
                variant={showRSI ? 'primary' : 'secondary'}
                size="sm"
                onClick={() => setShowRSI(!showRSI)}
              >
                RSI
              </Button>
            </div>
          )}
        </div>

        {/* Main Content Area */}
        <Card className="flex-1 overflow-auto">
          {error ? (
            <div className="flex items-center justify-center h-full">
              <p className="text-red-400">{error}</p>
            </div>
          ) : isLoading ? (
            <div className="flex items-center justify-center h-full">
              <Loading size="lg" text="Loading market data..." />
            </div>
          ) : (
            <>

              {/* Chart Tab */}
              {activeTab === 'chart' && historical.length > 0 && (
                <div className="space-y-2">
                  <CandlestickChart
                    data={historical}
                    showVolume={true}
                    showSMA={showSMA}
                    showMACD={showMACD}
                    height={400}
                  />

                  {/* RSI Chart (separate component) */}
                  {showRSI && (
                    <div className="border-t border-slate-700 pt-2">
                      <RSIChart
                        data={historical}
                        period={14}
                        height={120}
                      />
                    </div>
                  )}
                </div>
              )}

              {/* Technicals Tab */}
              {activeTab === 'technicals' && (
                <TechnicalsPanel
                  technicals={technicals}
                  onRefresh={() => fetchTechnicals(symbol)}
                />
              )}

              {/* Options Tab */}
              {activeTab === 'options' && (
                <OptionsPanel
                  options={options}
                  onRefresh={() => fetchOptions(symbol)}
                />
              )}

              {/* Financials Tab */}
              {activeTab === 'financials' && (
                <FinancialsPanel
                  financials={financials}
                  onRefresh={() => fetchFinancials(symbol)}
                />
              )}
            </>
          )}
        </Card>
      </div>

      {/* Edit Item Modal */}
      {editingItem && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-lg p-6 w-full max-w-md border border-slate-700">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">
                Edit {editingItem.symbol}
              </h3>
              <button
                onClick={() => setEditingItem(null)}
                className="p-1 hover:bg-slate-700 rounded"
              >
                <X className="w-5 h-5 text-slate-400" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Asset Type */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">
                  Asset Type
                </label>
                <select
                  value={editingItem.asset_type}
                  onChange={(e) => setEditingItem({ ...editingItem, asset_type: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="us_stock">US Stock</option>
                  <option value="thai_stock">Thai Stock</option>
                  <option value="crypto">Crypto</option>
                  <option value="etf">ETF</option>
                  <option value="index">Index</option>
                  <option value="forex">Forex</option>
                </select>
              </div>

              {/* Display Name */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">
                  Display Name
                </label>
                <input
                  type="text"
                  value={editingItem.display_name}
                  onChange={(e) => setEditingItem({ ...editingItem, display_name: e.target.value })}
                  placeholder="e.g. เสนาดีเวลลอปเม้นท์"
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* Notes */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">
                  Notes
                </label>
                <textarea
                  value={editingItem.notes}
                  onChange={(e) => setEditingItem({ ...editingItem, notes: e.target.value })}
                  placeholder="Personal notes..."
                  rows={3}
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            <div className="flex gap-3 mt-6">
              <Button
                variant="secondary"
                className="flex-1"
                onClick={() => setEditingItem(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                className="flex-1"
                onClick={handleSaveEdit}
              >
                Save Changes
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Technicals Panel Component
function TechnicalsPanel({
  technicals,
  onRefresh,
}: {
  technicals: TechnicalIndicators | null;
  onRefresh: () => void;
}) {
  if (!technicals) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loading text="Loading technical indicators..." />
      </div>
    );
  }

  const indicators = [
    { label: 'RSI (14)', value: technicals.rsi_14?.toFixed(2), signal: technicals.rsi_14 ? (technicals.rsi_14 > 70 ? 'Overbought' : technicals.rsi_14 < 30 ? 'Oversold' : 'Neutral') : '-' },
    { label: 'MACD', value: technicals.macd_line?.toFixed(4), signal: technicals.macd_histogram ? (technicals.macd_histogram > 0 ? 'Bullish' : 'Bearish') : '-' },
    { label: 'SMA 20', value: technicals.sma_20?.toFixed(2) },
    { label: 'SMA 50', value: technicals.sma_50?.toFixed(2) },
    { label: 'SMA 200', value: technicals.sma_200?.toFixed(2) },
    { label: 'EMA 12', value: technicals.ema_12?.toFixed(2) },
    { label: 'EMA 26', value: technicals.ema_26?.toFixed(2) },
    { label: 'BB Upper', value: technicals.bb_upper?.toFixed(2) },
    { label: 'BB Middle', value: technicals.bb_middle?.toFixed(2) },
    { label: 'BB Lower', value: technicals.bb_lower?.toFixed(2) },
    { label: 'Stoch %K', value: technicals.stoch_k?.toFixed(2) },
    { label: 'Stoch %D', value: technicals.stoch_d?.toFixed(2) },
    { label: 'ATR (14)', value: technicals.atr_14?.toFixed(2) },
    { label: 'Pivot', value: technicals.pivot_point?.toFixed(2) },
    { label: 'Support 1', value: technicals.support_1?.toFixed(2) },
    { label: 'Resistance 1', value: technicals.resistance_1?.toFixed(2) },
  ];

  return (
    <div className="space-y-6">
      {/* Trend Signal */}
      <div className="flex items-center justify-between p-4 bg-slate-700/50 rounded-lg">
        <div>
          <p className="text-sm text-slate-400">Overall Trend</p>
          <p className={`text-xl font-bold ${
            technicals.trend_signal === 'bullish' ? 'text-green-400' :
            technicals.trend_signal === 'bearish' ? 'text-red-400' : 'text-slate-300'
          }`}>
            {technicals.trend_signal?.toUpperCase() || 'N/A'}
          </p>
        </div>
        <Button variant="ghost" size="sm" onClick={onRefresh}>
          <RefreshCw className="w-4 h-4" />
        </Button>
      </div>

      {/* Indicators Grid */}
      <div className="grid grid-cols-4 gap-4">
        {indicators.map((ind) => (
          <div key={ind.label} className="p-3 bg-slate-700/50 rounded-lg">
            <p className="text-xs text-slate-400 mb-1">{ind.label}</p>
            <p className="text-lg font-mono text-white">{ind.value || '-'}</p>
            {ind.signal && (
              <p className={`text-xs mt-1 ${
                ind.signal === 'Bullish' || ind.signal === 'Oversold' ? 'text-green-400' :
                ind.signal === 'Bearish' || ind.signal === 'Overbought' ? 'text-red-400' : 'text-slate-400'
              }`}>
                {ind.signal}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// Options Panel Component
function OptionsPanel({
  options,
  onRefresh,
}: {
  options: OptionsChainResponse | null;
  onRefresh: () => void;
}) {
  const [selectedExpiry, setSelectedExpiry] = useState<string | null>(null);

  useEffect(() => {
    if (options?.expiration_dates && options.expiration_dates.length > 0) {
      setSelectedExpiry(options.expiration_dates[0]);
    }
  }, [options]);

  if (!options) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loading text="Loading options chain..." />
      </div>
    );
  }

  const filteredCalls = selectedExpiry
    ? options.calls.filter(c => c.expiration === selectedExpiry)
    : options.calls;
  const filteredPuts = selectedExpiry
    ? options.puts.filter(p => p.expiration === selectedExpiry)
    : options.puts;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <span className="text-slate-400">Underlying:</span>
          <span className="text-white font-bold">${options.underlying_price.toFixed(2)}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-slate-400">Expiration:</span>
          <select
            value={selectedExpiry || ''}
            onChange={(e) => setSelectedExpiry(e.target.value)}
            className="px-3 py-1.5 bg-slate-700 border border-slate-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {options.expiration_dates.map((exp) => (
              <option key={exp} value={exp}>{exp}</option>
            ))}
          </select>
          <Button variant="ghost" size="sm" onClick={onRefresh}>
            <RefreshCw className="w-4 h-4" />
          </Button>
        </div>
      </div>

      {/* Options Chain Table */}
      <div className="grid grid-cols-2 gap-4">
        {/* Calls */}
        <div>
          <h4 className="text-sm font-medium text-green-400 mb-2">CALLS</h4>
          <div className="overflow-auto max-h-96">
            <table className="w-full text-sm">
              <thead className="bg-slate-700 sticky top-0">
                <tr>
                  <th className="px-2 py-1 text-left text-slate-400">Strike</th>
                  <th className="px-2 py-1 text-right text-slate-400">Last</th>
                  <th className="px-2 py-1 text-right text-slate-400">Bid</th>
                  <th className="px-2 py-1 text-right text-slate-400">Ask</th>
                  <th className="px-2 py-1 text-right text-slate-400">IV</th>
                  <th className="px-2 py-1 text-right text-slate-400">Vol</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {filteredCalls.slice(0, 20).map((call) => (
                  <tr
                    key={call.contract_symbol}
                    className={`hover:bg-slate-700/50 ${call.in_the_money ? 'bg-green-900/20' : ''}`}
                  >
                    <td className="px-2 py-1 font-mono text-white">{call.strike.toFixed(2)}</td>
                    <td className="px-2 py-1 text-right font-mono text-white">{call.last_price?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{call.bid?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{call.ask?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">
                      {call.implied_volatility ? `${(call.implied_volatility * 100).toFixed(1)}%` : '-'}
                    </td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{call.volume || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Puts */}
        <div>
          <h4 className="text-sm font-medium text-red-400 mb-2">PUTS</h4>
          <div className="overflow-auto max-h-96">
            <table className="w-full text-sm">
              <thead className="bg-slate-700 sticky top-0">
                <tr>
                  <th className="px-2 py-1 text-left text-slate-400">Strike</th>
                  <th className="px-2 py-1 text-right text-slate-400">Last</th>
                  <th className="px-2 py-1 text-right text-slate-400">Bid</th>
                  <th className="px-2 py-1 text-right text-slate-400">Ask</th>
                  <th className="px-2 py-1 text-right text-slate-400">IV</th>
                  <th className="px-2 py-1 text-right text-slate-400">Vol</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {filteredPuts.slice(0, 20).map((put) => (
                  <tr
                    key={put.contract_symbol}
                    className={`hover:bg-slate-700/50 ${put.in_the_money ? 'bg-red-900/20' : ''}`}
                  >
                    <td className="px-2 py-1 font-mono text-white">{put.strike.toFixed(2)}</td>
                    <td className="px-2 py-1 text-right font-mono text-white">{put.last_price?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{put.bid?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{put.ask?.toFixed(2) || '-'}</td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">
                      {put.implied_volatility ? `${(put.implied_volatility * 100).toFixed(1)}%` : '-'}
                    </td>
                    <td className="px-2 py-1 text-right font-mono text-slate-300">{put.volume || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

// Financials Panel Component
function FinancialsPanel({
  financials,
  onRefresh,
}: {
  financials: FinancialStatements | null;
  onRefresh: () => void;
}) {
  const [activeSection, setActiveSection] = useState<'income' | 'balance' | 'cashflow' | 'ratios'>('income');

  if (!financials) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loading text="Loading financial statements..." />
      </div>
    );
  }

  // Get periods (column headers) from the first available metric
  const periods = financials.income_statement.revenue.map(m => m.label);

  // Format percentage
  const formatPercent = (value: number | null | undefined) => {
    if (value == null) return '-';
    return `${value.toFixed(1)}%`;
  };

  // Format ratio
  const formatRatio = (value: number | null | undefined) => {
    if (value == null) return '-';
    return value.toFixed(2);
  };

  // Render table row
  // isExpense = true means increase is BAD (red), decrease is GOOD (green)
  const renderTableRow = (
    label: string,
    metrics: { formatted: string; change_percent?: number | null }[],
    isHighlight = false,
    isExpense = false
  ) => (
    <tr className={`border-b border-slate-700 ${isHighlight ? 'bg-slate-700/30' : 'hover:bg-slate-700/20'}`}>
      <td className={`py-3 px-4 text-sm ${isHighlight ? 'font-semibold text-white' : 'text-slate-300'}`}>
        {label}
      </td>
      {metrics.map((m, idx) => {
        // For expenses: increase = bad (red), decrease = good (green)
        // For income/profit: increase = good (green), decrease = bad (red)
        const isPositiveChange = m.change_percent != null && m.change_percent >= 0;
        const colorClass = isExpense
          ? (isPositiveChange ? 'text-red-400' : 'text-green-400')
          : (isPositiveChange ? 'text-green-400' : 'text-red-400');

        return (
          <td key={idx} className="py-3 px-4 text-right">
            <div className="font-mono text-sm text-white">{m.formatted}</div>
            {m.change_percent != null && (
              <div className={`text-xs font-mono ${colorClass}`}>
                {m.change_percent >= 0 ? '+' : ''}{m.change_percent.toFixed(1)}%
              </div>
            )}
          </td>
        );
      })}
    </tr>
  );

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white">{financials.company_name}</h3>
          <p className="text-sm text-slate-400">
            Currency: {financials.currency} | Annual Financial Statements
          </p>
        </div>
        <Button variant="ghost" size="sm" onClick={onRefresh}>
          <RefreshCw className="w-4 h-4" />
        </Button>
      </div>

      {/* Insights */}
      {financials.insights.length > 0 && (
        <div className="grid grid-cols-3 gap-2">
          {financials.insights.map((insight, idx) => (
            <div key={idx} className="p-2 bg-slate-700/50 rounded-lg text-sm text-slate-200">
              {insight}
            </div>
          ))}
        </div>
      )}

      {/* Section Tabs */}
      <div className="flex gap-1 bg-slate-800 rounded-lg p-1">
        {[
          { id: 'income', label: 'Income Statement' },
          { id: 'balance', label: 'Balance Sheet' },
          { id: 'cashflow', label: 'Cash Flow' },
          { id: 'ratios', label: 'Key Ratios' },
        ].map((section) => (
          <button
            key={section.id}
            onClick={() => setActiveSection(section.id as typeof activeSection)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors flex-1 ${
              activeSection === section.id
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            {section.label}
          </button>
        ))}
      </div>

      {/* Income Statement Table */}
      {activeSection === 'income' && (
        <div className="overflow-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-slate-700">
                <th className="py-3 px-4 text-left text-sm font-semibold text-slate-300 w-48">
                  Income Statement
                </th>
                {periods.map((period, idx) => (
                  <th key={idx} className="py-3 px-4 text-right text-sm font-semibold text-slate-300">
                    {period}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {/* Revenue Section */}
              <tr className="bg-blue-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-blue-400 uppercase">
                  Revenue
                </td>
              </tr>
              {renderTableRow('Total Revenue', financials.income_statement.revenue, true)}
              {renderTableRow('Cost of Revenue', financials.income_statement.cost_of_revenue, false, true)}
              {renderTableRow('Gross Profit', financials.income_statement.gross_profit, true)}

              {/* Operating Expenses */}
              <tr className="bg-orange-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-orange-400 uppercase">
                  Operating Expenses
                </td>
              </tr>
              {financials.income_statement.sga?.length > 0 &&
                renderTableRow('SG&A (Selling, General & Admin)', financials.income_statement.sga, false, true)}

              {/* Operating Income */}
              <tr className="bg-green-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-green-400 uppercase">
                  Operating Results
                </td>
              </tr>
              {renderTableRow('Operating Income (EBIT)', financials.income_statement.operating_income, true)}
              {renderTableRow('EBITDA', financials.income_statement.ebitda)}

              {/* Net Income */}
              <tr className="bg-purple-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-purple-400 uppercase">
                  Bottom Line
                </td>
              </tr>
              {financials.income_statement.pretax_income?.length > 0 &&
                renderTableRow('Pretax Income', financials.income_statement.pretax_income)}
              {financials.income_statement.tax_provision?.length > 0 &&
                renderTableRow('Tax Provision', financials.income_statement.tax_provision, false, true)}
              {renderTableRow('Net Income', financials.income_statement.net_income, true)}
              {renderTableRow('Earnings Per Share (EPS)', financials.income_statement.eps)}
            </tbody>
          </table>

          {/* Margin Analysis */}
          <div className="mt-4 p-4 bg-slate-700/30 rounded-lg">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-sm font-semibold text-slate-300">Profitability Analysis</h4>
              <span className="text-xs text-orange-400 bg-slate-700 px-2 py-1 rounded">TTM (Trailing 12 Months)</span>
            </div>
            <div className="grid grid-cols-4 gap-4">
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Gross Margin</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.gross_margin)}</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Operating Margin</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.operating_margin)}</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Net Margin</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.net_margin)}</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">ROE</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.roe)}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Balance Sheet Table */}
      {activeSection === 'balance' && (
        <div className="overflow-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-slate-700">
                <th className="py-3 px-4 text-left text-sm font-semibold text-slate-300 w-48">
                  Balance Sheet
                </th>
                {periods.map((period, idx) => (
                  <th key={idx} className="py-3 px-4 text-right text-sm font-semibold text-slate-300">
                    {period}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {/* Assets */}
              <tr className="bg-blue-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-blue-400 uppercase">
                  Assets
                </td>
              </tr>
              {renderTableRow('Total Assets', financials.balance_sheet.total_assets, true)}
              {renderTableRow('Cash & Equivalents', financials.balance_sheet.cash_and_equivalents)}
              {financials.balance_sheet.accounts_receivable?.length > 0 &&
                renderTableRow('Accounts Receivable', financials.balance_sheet.accounts_receivable)}
              {financials.balance_sheet.inventory?.length > 0 &&
                renderTableRow('Inventory', financials.balance_sheet.inventory)}
              {financials.balance_sheet.fixed_assets?.length > 0 &&
                renderTableRow('Fixed Assets (PP&E)', financials.balance_sheet.fixed_assets)}

              {/* Liabilities */}
              <tr className="bg-red-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-red-400 uppercase">
                  Liabilities
                </td>
              </tr>
              {renderTableRow('Total Liabilities', financials.balance_sheet.total_liabilities, true)}
              {financials.balance_sheet.accounts_payable?.length > 0 &&
                renderTableRow('Accounts Payable', financials.balance_sheet.accounts_payable)}
              {renderTableRow('Total Debt', financials.balance_sheet.total_debt)}

              {/* Equity */}
              <tr className="bg-green-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-green-400 uppercase">
                  Shareholders Equity
                </td>
              </tr>
              {renderTableRow('Total Equity', financials.balance_sheet.total_equity, true)}
            </tbody>
          </table>

          {/* Financial Health */}
          <div className="mt-4 p-4 bg-slate-700/30 rounded-lg">
            <h4 className="text-sm font-semibold text-slate-300 mb-3">Financial Health</h4>
            <div className="grid grid-cols-4 gap-4">
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Current Ratio</p>
                <p className="text-lg font-mono text-white">{formatRatio(financials.ratios.current_ratio)}</p>
                <p className="text-xs text-slate-500">Liquidity</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Debt/Equity</p>
                <p className="text-lg font-mono text-white">{formatRatio(financials.ratios.debt_to_equity)}</p>
                <p className="text-xs text-slate-500">Leverage</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">ROA</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.roa)}</p>
                <p className="text-xs text-slate-500">Asset Efficiency</p>
              </div>
              <div className="text-center p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">ROE</p>
                <p className="text-lg font-mono text-white">{formatPercent(financials.ratios.roe)}</p>
                <p className="text-xs text-slate-500">Return on Equity</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Cash Flow Table */}
      {activeSection === 'cashflow' && (
        <div className="overflow-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-slate-700">
                <th className="py-3 px-4 text-left text-sm font-semibold text-slate-300 w-48">
                  Cash Flow Statement
                </th>
                {periods.map((period, idx) => (
                  <th key={idx} className="py-3 px-4 text-right text-sm font-semibold text-slate-300">
                    {period}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {/* Operating */}
              <tr className="bg-green-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-green-400 uppercase">
                  Operating Activities
                </td>
              </tr>
              {renderTableRow('Operating Cash Flow', financials.cash_flow.operating_cash_flow, true)}

              {/* Investing */}
              <tr className="bg-blue-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-blue-400 uppercase">
                  Investing Activities
                </td>
              </tr>
              {renderTableRow('Investing Cash Flow', financials.cash_flow.investing_cash_flow)}

              {/* Financing */}
              <tr className="bg-purple-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-purple-400 uppercase">
                  Financing Activities
                </td>
              </tr>
              {renderTableRow('Financing Cash Flow', financials.cash_flow.financing_cash_flow)}

              {/* Free Cash Flow */}
              <tr className="bg-yellow-900/20">
                <td colSpan={periods.length + 1} className="py-2 px-4 text-xs font-semibold text-yellow-400 uppercase">
                  Free Cash Flow
                </td>
              </tr>
              {renderTableRow('Free Cash Flow (FCF)', financials.cash_flow.free_cash_flow, true)}
            </tbody>
          </table>

          {/* Cash Flow Analysis */}
          <div className="mt-4 p-4 bg-slate-700/30 rounded-lg">
            <h4 className="text-sm font-semibold text-slate-300 mb-3">Cash Flow Analysis</h4>
            <div className="grid grid-cols-3 gap-4">
              <div className="p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Latest Operating CF</p>
                <p className="text-lg font-mono text-white">
                  {financials.cash_flow.operating_cash_flow[0]?.formatted || '-'}
                </p>
                <p className="text-xs text-green-400">Cash from core business</p>
              </div>
              <div className="p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Latest Free Cash Flow</p>
                <p className="text-lg font-mono text-white">
                  {financials.cash_flow.free_cash_flow[0]?.formatted || '-'}
                </p>
                <p className="text-xs text-yellow-400">Available for distribution</p>
              </div>
              <div className="p-3 bg-slate-800 rounded">
                <p className="text-xs text-slate-400 mb-1">Cash Position</p>
                <p className="text-lg font-mono text-white">
                  {financials.balance_sheet.cash_and_equivalents[0]?.formatted || '-'}
                </p>
                <p className="text-xs text-blue-400">Current cash holdings</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Key Ratios Section */}
      {activeSection === 'ratios' && (
        <div className="space-y-4">
          {/* Profitability Ratios */}
          <div className="p-4 bg-slate-700/30 rounded-lg">
            <h4 className="text-sm font-semibold text-green-400 mb-3">Profitability Ratios</h4>
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-600">
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Metric</th>
                  <th className="py-2 px-4 text-right text-sm text-slate-400">Value</th>
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Description</th>
                  <th className="py-2 px-4 text-center text-sm text-slate-400">Assessment</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Gross Margin</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatPercent(financials.ratios.gross_margin)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Revenue retained after COGS</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.gross_margin != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.gross_margin > 40 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.gross_margin > 20 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.gross_margin > 40 ? 'Excellent' : financials.ratios.gross_margin > 20 ? 'Average' : 'Low'}
                      </span>
                    )}
                  </td>
                </tr>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Operating Margin</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatPercent(financials.ratios.operating_margin)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Operating profit per revenue</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.operating_margin != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.operating_margin > 20 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.operating_margin > 10 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.operating_margin > 20 ? 'Excellent' : financials.ratios.operating_margin > 10 ? 'Average' : 'Low'}
                      </span>
                    )}
                  </td>
                </tr>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Net Profit Margin</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatPercent(financials.ratios.net_margin)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Bottom line profitability</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.net_margin != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.net_margin > 15 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.net_margin > 5 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.net_margin > 15 ? 'Excellent' : financials.ratios.net_margin > 5 ? 'Average' : 'Low'}
                      </span>
                    )}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* Return Ratios */}
          <div className="p-4 bg-slate-700/30 rounded-lg">
            <h4 className="text-sm font-semibold text-blue-400 mb-3">Return Ratios</h4>
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-600">
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Metric</th>
                  <th className="py-2 px-4 text-right text-sm text-slate-400">Value</th>
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Description</th>
                  <th className="py-2 px-4 text-center text-sm text-slate-400">Assessment</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Return on Equity (ROE)</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatPercent(financials.ratios.roe)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Profit generated from equity</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.roe != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.roe > 15 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.roe > 10 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.roe > 15 ? 'Excellent' : financials.ratios.roe > 10 ? 'Average' : 'Low'}
                      </span>
                    )}
                  </td>
                </tr>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Return on Assets (ROA)</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatPercent(financials.ratios.roa)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Profit generated from assets</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.roa != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.roa > 10 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.roa > 5 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.roa > 10 ? 'Excellent' : financials.ratios.roa > 5 ? 'Average' : 'Low'}
                      </span>
                    )}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* Leverage Ratios */}
          <div className="p-4 bg-slate-700/30 rounded-lg">
            <h4 className="text-sm font-semibold text-purple-400 mb-3">Leverage & Liquidity Ratios</h4>
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-600">
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Metric</th>
                  <th className="py-2 px-4 text-right text-sm text-slate-400">Value</th>
                  <th className="py-2 px-4 text-left text-sm text-slate-400">Description</th>
                  <th className="py-2 px-4 text-center text-sm text-slate-400">Assessment</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Current Ratio</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatRatio(financials.ratios.current_ratio)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Short-term liquidity</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.current_ratio != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.current_ratio > 1.5 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.current_ratio > 1 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.current_ratio > 1.5 ? 'Healthy' : financials.ratios.current_ratio > 1 ? 'Adequate' : 'Risk'}
                      </span>
                    )}
                  </td>
                </tr>
                <tr className="border-b border-slate-700 hover:bg-slate-700/20">
                  <td className="py-3 px-4 text-sm text-white font-medium">Debt to Equity</td>
                  <td className="py-3 px-4 text-right font-mono text-lg text-white">{formatRatio(financials.ratios.debt_to_equity)}</td>
                  <td className="py-3 px-4 text-sm text-slate-400">Financial leverage</td>
                  <td className="py-3 px-4 text-center">
                    {financials.ratios.debt_to_equity != null && (
                      <span className={`px-2 py-1 rounded text-xs ${
                        financials.ratios.debt_to_equity < 0.5 ? 'bg-green-900/50 text-green-400' :
                        financials.ratios.debt_to_equity < 1.5 ? 'bg-yellow-900/50 text-yellow-400' :
                        'bg-red-900/50 text-red-400'
                      }`}>
                        {financials.ratios.debt_to_equity < 0.5 ? 'Conservative' : financials.ratios.debt_to_equity < 1.5 ? 'Moderate' : 'High Leverage'}
                      </span>
                    )}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default WatchList;
