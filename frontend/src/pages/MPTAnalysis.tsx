import { useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, Activity, PieChart, RefreshCw } from 'lucide-react';
import { usePortfolioStore } from '../store';
import { mptApi } from '../api';
import { ratesApi, type RiskFreeRate } from '../api/rates';
import { Card, Button, Loading } from '../components/common';
import { EfficientFrontierChart, CorrelationHeatmap } from '../components/charts';
import type { EfficientFrontierResponse, CorrelationMatrixResponse, OptimizationResult, CurrentMetricsResponse } from '../types';

export function MPTAnalysis() {
  const { portfolios, selectedPortfolio, fetchPortfolios, selectPortfolio } = usePortfolioStore();

  // Current portfolio metrics (from existing weights)
  const [currentMetrics, setCurrentMetrics] = useState<CurrentMetricsResponse | null>(null);
  const [isLoadingMetrics, setIsLoadingMetrics] = useState(false);

  const [frontier, setFrontier] = useState<EfficientFrontierResponse | null>(null);
  const [correlation, setCorrelation] = useState<CorrelationMatrixResponse | null>(null);
  const [optimization, setOptimization] = useState<OptimizationResult | null>(null);

  const [isLoadingFrontier, setIsLoadingFrontier] = useState(false);
  const [isLoadingCorrelation, setIsLoadingCorrelation] = useState(false);
  const [isOptimizing, setIsOptimizing] = useState(false);
  const [optimizationType, setOptimizationType] = useState<string>('max_sharpe');
  const [riskFreeRateKey, setRiskFreeRateKey] = useState<string>('thai');
  const [error, setError] = useState<string | null>(null);

  // Risk-free rates from API
  const [riskFreeRates, setRiskFreeRates] = useState<RiskFreeRate[]>([]);
  const [isLoadingRates, setIsLoadingRates] = useState(false);
  const [ratesCached, setRatesCached] = useState(false);

  // Fetch risk-free rates from API
  const loadRiskFreeRates = async (forceRefresh = false) => {
    setIsLoadingRates(true);
    try {
      const response = forceRefresh
        ? await ratesApi.refreshRates()
        : await ratesApi.getRiskFreeRates();
      setRiskFreeRates(response.rates);
      setRatesCached(response.cached);
    } catch (err) {
      console.error('Failed to fetch risk-free rates:', err);
      // Fallback to static rates
      setRiskFreeRates([
        { key: 'thai', name: 'Thai Government Bond 1Y', symbol: 'TH1Y', rate: 0.0225, rate_percent: 2.25, source: 'Static', fetched_at: '', is_live: false },
        { key: 'us', name: '13-Week US Treasury Bill', symbol: '^IRX', rate: 0.0435, rate_percent: 4.35, source: 'Static', fetched_at: '', is_live: false },
      ]);
    } finally {
      setIsLoadingRates(false);
    }
  };

  useEffect(() => {
    if (portfolios.length === 0) {
      fetchPortfolios();
    }
    // Load risk-free rates on mount
    loadRiskFreeRates();
  }, [portfolios.length, fetchPortfolios]);

  // Auto-load current metrics when portfolio is selected or risk-free rate changes
  const loadCurrentMetrics = async (portfolioId: string, rfKey: string = riskFreeRateKey) => {
    setIsLoadingMetrics(true);
    setError(null);
    try {
      const data = await mptApi.getCurrentMetrics(portfolioId, undefined, rfKey);
      setCurrentMetrics(data);
    } catch (err) {
      setError('Failed to calculate portfolio metrics. Fetching price data from Yahoo Finance...');
      // Retry once after a short delay (data might be fetching)
      setTimeout(async () => {
        try {
          const data = await mptApi.getCurrentMetrics(portfolioId, undefined, rfKey);
          setCurrentMetrics(data);
          setError(null);
        } catch {
          setError('Failed to calculate metrics. Make sure assets have valid Yahoo Finance symbols.');
        }
      }, 3000);
    } finally {
      setIsLoadingMetrics(false);
    }
  };

  // Handle risk-free rate change
  const handleRiskFreeRateChange = async (newKey: string) => {
    setRiskFreeRateKey(newKey);
    setOptimization(null); // Clear optimization when rf changes
    if (selectedPortfolio) {
      loadCurrentMetrics(selectedPortfolio.portfolio_id, newKey);
    }
  };

  const handlePortfolioSelect = async (portfolioId: string) => {
    await selectPortfolio(portfolioId);
    // Reset analysis data
    setCurrentMetrics(null);
    setFrontier(null);
    setCorrelation(null);
    setOptimization(null);
    setError(null);

    // Auto-load current metrics
    if (portfolioId) {
      loadCurrentMetrics(portfolioId);
    }
  };

  const loadEfficientFrontier = async () => {
    if (!selectedPortfolio) return;

    setIsLoadingFrontier(true);
    setError(null);
    try {
      const data = await mptApi.getEfficientFrontier(selectedPortfolio.portfolio_id);
      setFrontier(data);
    } catch (err) {
      setError('Failed to load efficient frontier. Make sure portfolio has at least 2 assets with price data.');
    } finally {
      setIsLoadingFrontier(false);
    }
  };

  const loadCorrelation = async () => {
    if (!selectedPortfolio) return;

    setIsLoadingCorrelation(true);
    setError(null);
    try {
      const data = await mptApi.getCorrelationMatrix(selectedPortfolio.portfolio_id);
      setCorrelation(data);
    } catch (err) {
      setError('Failed to load correlation matrix.');
    } finally {
      setIsLoadingCorrelation(false);
    }
  };

  const runOptimization = async () => {
    if (!selectedPortfolio) return;

    setIsOptimizing(true);
    setError(null);
    try {
      const result = await mptApi.optimize(selectedPortfolio.portfolio_id, {
        optimization_type: optimizationType as 'max_sharpe' | 'min_variance' | 'target_return' | 'target_risk',
        risk_free_rate_key: riskFreeRateKey,
      });
      setOptimization(result);
    } catch (err) {
      setError('Optimization failed. Make sure portfolio has at least 2 assets with sufficient price data.');
    } finally {
      setIsOptimizing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Modern Portfolio Theory</h1>
          <p className="text-slate-400 mt-1">
            Efficient frontier, optimization, and correlation analysis
          </p>
        </div>
      </div>

      {/* Portfolio Selector */}
      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-slate-300">Portfolio:</label>
            <select
              value={selectedPortfolio?.portfolio_id || ''}
              onChange={(e) => handlePortfolioSelect(e.target.value)}
              className="px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Select a portfolio</option>
              {portfolios.map((p) => (
                <option key={p.portfolio_id} value={p.portfolio_id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-slate-300">Risk-Free Rate:</label>
            <select
              value={riskFreeRateKey}
              onChange={(e) => handleRiskFreeRateChange(e.target.value)}
              className="px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-cyan-500"
              disabled={isLoadingRates}
            >
              {riskFreeRates.map((rate) => (
                <option key={rate.key} value={rate.key}>
                  {rate.name} ({rate.rate_percent.toFixed(2)}%)
                  {rate.is_live ? ' 🔴' : ''}
                </option>
              ))}
            </select>
            <button
              onClick={() => loadRiskFreeRates(true)}
              disabled={isLoadingRates}
              className="p-2 text-slate-400 hover:text-cyan-400 transition-colors"
              title="Refresh rates from Yahoo Finance"
            >
              <RefreshCw className={`w-4 h-4 ${isLoadingRates ? 'animate-spin' : ''}`} />
            </button>
            {riskFreeRates.find(r => r.key === riskFreeRateKey)?.is_live && (
              <span className="text-xs text-green-400">Live</span>
            )}
          </div>

          {selectedPortfolio && (
            <span className="text-sm text-slate-400">
              {selectedPortfolio.num_holdings} holdings
            </span>
          )}
        </div>
      </Card>

      {/* Error */}
      {error && (
        <div className="p-4 bg-red-900/30 border border-red-800 rounded-lg text-red-300">
          {error}
        </div>
      )}

      {selectedPortfolio && (
        <>
          {/* Current Portfolio Metrics */}
          {isLoadingMetrics && (
            <Card>
              <div className="flex items-center justify-center py-8">
                <Loading size="lg" />
                <span className="ml-3 text-slate-400">Calculating portfolio metrics...</span>
              </div>
            </Card>
          )}

          {currentMetrics && (
            <Card title="Current Portfolio Performance" subtitle="Based on your current weights">
              {/* Risk-Free Rate Info */}
              <div className="mb-4 p-3 bg-slate-700/30 rounded-lg flex flex-wrap items-center gap-x-6 gap-y-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400">Risk-Free Rate:</span>
                  <span className="text-sm font-medium text-cyan-400">{(currentMetrics.risk_free_rate * 100).toFixed(2)}%</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400">Source:</span>
                  <span className="text-sm font-medium text-slate-300">{currentMetrics.risk_free_rate_source}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400">Data Period:</span>
                  <span className="text-sm font-medium text-slate-300">{currentMetrics.data_period_days} trading days</span>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <div className="flex items-center gap-2 mb-1">
                    <TrendingUp className="w-4 h-4 text-green-400" />
                    <p className="text-sm text-slate-400">Expected Return</p>
                  </div>
                  <p className={`text-2xl font-bold ${currentMetrics.expected_return >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {(currentMetrics.expected_return * 100).toFixed(2)}%
                  </p>
                  <p className="text-xs text-slate-500">annualized</p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <div className="flex items-center gap-2 mb-1">
                    <Activity className="w-4 h-4 text-amber-400" />
                    <p className="text-sm text-slate-400">Volatility</p>
                  </div>
                  <p className="text-2xl font-bold text-amber-400">
                    {(currentMetrics.expected_volatility * 100).toFixed(2)}%
                  </p>
                  <p className="text-xs text-slate-500">annualized risk</p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <div className="flex items-center gap-2 mb-1">
                    <TrendingDown className="w-4 h-4 text-blue-400" />
                    <p className="text-sm text-slate-400">Sharpe Ratio</p>
                  </div>
                  <p className={`text-2xl font-bold ${currentMetrics.sharpe_ratio >= 1 ? 'text-green-400' : currentMetrics.sharpe_ratio >= 0.5 ? 'text-amber-400' : 'text-red-400'}`}>
                    {currentMetrics.sharpe_ratio.toFixed(3)}
                  </p>
                  <p className="text-xs text-slate-500">risk-adjusted return</p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <div className="flex items-center gap-2 mb-1">
                    <PieChart className="w-4 h-4 text-purple-400" />
                    <p className="text-sm text-slate-400">Assets</p>
                  </div>
                  <p className="text-2xl font-bold text-purple-400">
                    {currentMetrics.assets_with_data}/{currentMetrics.total_assets}
                  </p>
                  <p className="text-xs text-slate-500">with price data</p>
                </div>
              </div>

              {/* Current Weights */}
              <h4 className="text-sm font-medium text-slate-300 mb-3">Current Weights</h4>
              <div className="space-y-2">
                {Object.entries(currentMetrics.current_weights)
                  .sort(([, a], [, b]) => b - a)
                  .map(([symbol, weight]) => (
                    <div key={symbol} className="flex items-center gap-3">
                      <span className="w-20 text-sm font-medium text-white">{symbol}</span>
                      <div className="flex-1 bg-slate-700 rounded-full h-2.5">
                        <div
                          className="bg-purple-500 h-2.5 rounded-full"
                          style={{ width: `${weight * 100}%` }}
                        />
                      </div>
                      <span className="w-16 text-sm text-slate-400 text-right">
                        {(weight * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
              </div>
            </Card>
          )}

          {/* Analysis Controls */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Button
              onClick={loadEfficientFrontier}
              isLoading={isLoadingFrontier}
              variant="secondary"
              className="w-full"
            >
              Generate Efficient Frontier
            </Button>
            <Button
              onClick={loadCorrelation}
              isLoading={isLoadingCorrelation}
              variant="secondary"
              className="w-full"
            >
              Show Correlation Matrix
            </Button>
            <div className="flex gap-2">
              <select
                value={optimizationType}
                onChange={(e) => setOptimizationType(e.target.value)}
                className="flex-1 px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="max_sharpe">Max Sharpe</option>
                <option value="min_variance">Min Variance</option>
              </select>
              <Button onClick={runOptimization} isLoading={isOptimizing}>
                Optimize
              </Button>
            </div>
          </div>

          {/* Efficient Frontier Chart */}
          {frontier && (
            <Card title="Efficient Frontier" subtitle="Mean-Variance Optimization">
              <EfficientFrontierChart data={frontier} />
              <div className="mt-6 grid grid-cols-3 gap-4">
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">GMVP Return</p>
                  <p className="text-xl font-semibold text-green-400">
                    {(frontier.gmvp.return_value * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">Tangency Return</p>
                  <p className="text-xl font-semibold text-amber-400">
                    {(frontier.tangency_portfolio.return_value * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">CML Slope (Sharpe)</p>
                  <p className="text-xl font-semibold text-blue-400">
                    {frontier.cml_slope.toFixed(3)}
                  </p>
                </div>
              </div>
            </Card>
          )}

          {/* Correlation Matrix */}
          {correlation && (
            <Card title="Correlation Matrix" subtitle={`${correlation.period_start} to ${correlation.period_end}`}>
              <CorrelationHeatmap data={correlation} />
            </Card>
          )}

          {/* Optimization Result */}
          {optimization && (
            <Card title="Optimal Portfolio (Optimized Weights)" subtitle={`Method: ${optimization.optimization_type === 'max_sharpe' ? 'Max Sharpe Ratio' : 'Min Variance'}`}>
              {/* Risk-Free Rate Info */}
              <div className="mb-4 p-3 bg-slate-700/30 rounded-lg flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400">Risk-Free Rate:</span>
                  <span className="text-sm font-medium text-cyan-400">{(optimization.risk_free_rate * 100).toFixed(2)}%</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400">Source:</span>
                  <span className="text-sm font-medium text-slate-300">{optimization.risk_free_rate_source}</span>
                </div>
              </div>

              {/* Comparison with Current */}
              {currentMetrics && (
                <div className="mb-6 p-4 bg-blue-900/20 border border-blue-800/50 rounded-lg">
                  <h4 className="text-sm font-medium text-blue-300 mb-3">Comparison: Current vs Optimal</h4>
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <p className="text-xs text-slate-400 mb-1">Expected Return</p>
                      <p className="text-sm text-slate-300">{(currentMetrics.expected_return * 100).toFixed(2)}%</p>
                      <p className="text-lg font-bold text-green-400">→ {(optimization.expected_return * 100).toFixed(2)}%</p>
                      <p className={`text-xs ${optimization.expected_return > currentMetrics.expected_return ? 'text-green-400' : 'text-red-400'}`}>
                        {optimization.expected_return > currentMetrics.expected_return ? '+' : ''}{((optimization.expected_return - currentMetrics.expected_return) * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-400 mb-1">Volatility</p>
                      <p className="text-sm text-slate-300">{(currentMetrics.expected_volatility * 100).toFixed(2)}%</p>
                      <p className="text-lg font-bold text-amber-400">→ {(optimization.expected_volatility * 100).toFixed(2)}%</p>
                      <p className={`text-xs ${optimization.expected_volatility < currentMetrics.expected_volatility ? 'text-green-400' : 'text-red-400'}`}>
                        {optimization.expected_volatility < currentMetrics.expected_volatility ? '' : '+'}{((optimization.expected_volatility - currentMetrics.expected_volatility) * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-400 mb-1">Sharpe Ratio</p>
                      <p className="text-sm text-slate-300">{currentMetrics.sharpe_ratio.toFixed(3)}</p>
                      <p className="text-lg font-bold text-blue-400">→ {optimization.sharpe_ratio.toFixed(3)}</p>
                      <p className={`text-xs ${optimization.sharpe_ratio > currentMetrics.sharpe_ratio ? 'text-green-400' : 'text-red-400'}`}>
                        {optimization.sharpe_ratio > currentMetrics.sharpe_ratio ? '+' : ''}{(optimization.sharpe_ratio - currentMetrics.sharpe_ratio).toFixed(3)}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">Expected Return</p>
                  <p className="text-xl font-semibold text-green-400">
                    {(optimization.expected_return * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">Expected Volatility</p>
                  <p className="text-xl font-semibold text-amber-400">
                    {(optimization.expected_volatility * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="p-4 bg-slate-700/50 rounded-lg">
                  <p className="text-sm text-slate-400 mb-1">Sharpe Ratio</p>
                  <p className="text-xl font-semibold text-blue-400">
                    {optimization.sharpe_ratio.toFixed(3)}
                  </p>
                </div>
              </div>

              <h4 className="text-sm font-medium text-slate-300 mb-3">Optimal Weights (Recommended)</h4>
              <div className="space-y-2">
                {Object.entries(optimization.optimal_weights)
                  .sort(([, a], [, b]) => b - a)
                  .map(([symbol, weight]) => (
                    <div key={symbol} className="flex items-center gap-3">
                      <span className="w-20 text-sm font-medium text-white">{symbol}</span>
                      <div className="flex-1 bg-slate-700 rounded-full h-2.5">
                        <div
                          className="bg-blue-500 h-2.5 rounded-full"
                          style={{ width: `${weight * 100}%` }}
                        />
                      </div>
                      <span className="w-16 text-sm text-slate-400 text-right">
                        {(weight * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
              </div>
            </Card>
          )}
        </>
      )}

      {/* Empty State */}
      {!selectedPortfolio && portfolios.length > 0 && (
        <Card>
          <div className="text-center py-12">
            <p className="text-slate-400">Select a portfolio to start MPT analysis</p>
          </div>
        </Card>
      )}
    </div>
  );
}

export default MPTAnalysis;
