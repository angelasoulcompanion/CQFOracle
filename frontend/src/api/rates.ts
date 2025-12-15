import apiClient from './client';

export interface RiskFreeRate {
  key: string;
  name: string;
  symbol: string;
  rate: number;
  rate_percent: number;
  source: string;
  fetched_at: string;
  is_live: boolean;
  note?: string;
}

export interface RiskFreeRatesResponse {
  rates: RiskFreeRate[];
  cached: boolean;
  cache_expires_at: string;
}

export const ratesApi = {
  // Get all risk-free rates
  getRiskFreeRates: async (): Promise<RiskFreeRatesResponse> => {
    const response = await apiClient.get('/rates/risk-free');
    return response.data;
  },

  // Get specific rate by key
  getRate: async (rateKey: string): Promise<RiskFreeRate> => {
    const response = await apiClient.get(`/rates/risk-free/${rateKey}`);
    return response.data;
  },

  // Force refresh rates
  refreshRates: async (): Promise<RiskFreeRatesResponse> => {
    const response = await apiClient.post('/rates/risk-free/refresh');
    return response.data;
  },
};

export default ratesApi;
