import apiClient from './client';
import type {
  VaRResponse,
  RiskDecompositionResponse,
  ComponentVaRResponse,
} from '../types';

export const riskApi = {
  // Calculate VaR
  getVaR: async (
    portfolioId: string,
    params?: {
      confidence_level?: number;
      holding_period?: number;
      method?: 'historical' | 'parametric';
      lookback_days?: number;
    }
  ): Promise<VaRResponse> => {
    const response = await apiClient.get(`/risk/${portfolioId}/var`, { params });
    return response.data;
  },

  // Get risk decomposition
  getDecomposition: async (
    portfolioId: string,
    lookbackDays?: number
  ): Promise<RiskDecompositionResponse> => {
    const response = await apiClient.get(`/risk/${portfolioId}/decomposition`, {
      params: { lookback_days: lookbackDays },
    });
    return response.data;
  },

  // Get component VaR
  getComponentVaR: async (
    portfolioId: string,
    params?: {
      confidence_level?: number;
      lookback_days?: number;
    }
  ): Promise<ComponentVaRResponse> => {
    const response = await apiClient.get(`/risk/${portfolioId}/component-var`, { params });
    return response.data;
  },
};

export default riskApi;
