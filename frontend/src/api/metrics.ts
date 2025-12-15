import apiClient from './client';
import type {
  PerformanceMetrics,
  SharpeRatioResponse,
  BetaResponse,
} from '../types';

export const metricsApi = {
  // Get all metrics
  getAll: async (
    portfolioId: string,
    lookbackDays?: number
  ): Promise<PerformanceMetrics> => {
    const response = await apiClient.get(`/metrics/${portfolioId}`, {
      params: { lookback_days: lookbackDays },
    });
    return response.data;
  },

  // Get Sharpe ratio
  getSharpe: async (
    portfolioId: string,
    params?: {
      lookback_days?: number;
      risk_free_rate?: number;
    }
  ): Promise<SharpeRatioResponse> => {
    const response = await apiClient.get(`/metrics/${portfolioId}/sharpe`, { params });
    return response.data;
  },

  // Get Beta and Alpha
  getBeta: async (
    portfolioId: string,
    lookbackDays?: number
  ): Promise<BetaResponse> => {
    const response = await apiClient.get(`/metrics/${portfolioId}/beta`, {
      params: { lookback_days: lookbackDays },
    });
    return response.data;
  },

  // Get Jensen's Alpha
  getAlpha: async (
    portfolioId: string,
    lookbackDays?: number
  ): Promise<{
    portfolio_id: string;
    jensens_alpha: number;
    interpretation: string;
    beta: number;
    benchmark_symbol: string;
  }> => {
    const response = await apiClient.get(`/metrics/${portfolioId}/alpha`, {
      params: { lookback_days: lookbackDays },
    });
    return response.data;
  },
};

export default metricsApi;
