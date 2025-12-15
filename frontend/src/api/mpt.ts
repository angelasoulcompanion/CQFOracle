import apiClient from './client';
import type {
  OptimizationRequest,
  OptimizationResult,
  EfficientFrontierResponse,
  CorrelationMatrixResponse,
  CurrentMetricsResponse,
} from '../types';

export const mptApi = {
  // Get current portfolio metrics (using existing weights)
  getCurrentMetrics: async (
    portfolioId: string,
    lookbackDays?: number,
    riskFreeRateKey: string = 'thai'
  ): Promise<CurrentMetricsResponse> => {
    const response = await apiClient.get(`/mpt/${portfolioId}/current-metrics`, {
      params: { lookback_days: lookbackDays, risk_free_rate_key: riskFreeRateKey },
    });
    return response.data;
  },

  // Optimize portfolio (find optimal weights)
  optimize: async (
    portfolioId: string,
    request: OptimizationRequest
  ): Promise<OptimizationResult> => {
    const response = await apiClient.post(`/mpt/${portfolioId}/optimize`, request);
    return response.data;
  },

  // Get efficient frontier
  getEfficientFrontier: async (
    portfolioId: string,
    params?: {
      n_points?: number;
      risk_free_rate?: number;
      lookback_days?: number;
    }
  ): Promise<EfficientFrontierResponse> => {
    const response = await apiClient.get(`/mpt/${portfolioId}/efficient-frontier`, { params });
    return response.data;
  },

  // Get correlation matrix
  getCorrelationMatrix: async (
    portfolioId: string,
    lookbackDays?: number
  ): Promise<CorrelationMatrixResponse> => {
    const response = await apiClient.get(`/mpt/${portfolioId}/correlation-matrix`, {
      params: { lookback_days: lookbackDays },
    });
    return response.data;
  },
};

export default mptApi;
