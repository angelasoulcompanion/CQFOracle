import apiClient from './client';
import type {
  StockQuote,
  HistoricalBar,
  OptionsChainResponse,
  TechnicalIndicators,
  CompanyInfo,
  FinancialStatements,
} from '../types/market';

export const marketApi = {
  // Get stock quote
  getQuote: async (symbol: string, refresh: boolean = false): Promise<StockQuote> => {
    const response = await apiClient.get(`/market/quote/${symbol}`, {
      params: { refresh },
    });
    return response.data;
  },

  // Get multiple quotes
  getQuotes: async (symbols: string[]): Promise<StockQuote[]> => {
    const response = await apiClient.get('/market/quotes', {
      params: { symbols: symbols.join(',') },
    });
    return response.data;
  },

  // Get historical data
  getHistorical: async (
    symbol: string,
    period: string = '1y',
    interval: string = '1d'
  ): Promise<HistoricalBar[]> => {
    const response = await apiClient.get(`/market/historical/${symbol}`, {
      params: { period, interval },
    });
    return response.data;
  },

  // Get options chain
  getOptionsChain: async (
    symbol: string,
    expiration?: string
  ): Promise<OptionsChainResponse> => {
    const response = await apiClient.get(`/market/options/${symbol}`, {
      params: { expiration },
    });
    return response.data;
  },

  // Get technical indicators
  getTechnicals: async (
    symbol: string,
    timeframe: string = '1d'
  ): Promise<TechnicalIndicators> => {
    const response = await apiClient.get(`/market/technicals/${symbol}`, {
      params: { timeframe },
    });
    return response.data;
  },

  // Get company info
  getCompanyInfo: async (symbol: string): Promise<CompanyInfo> => {
    const response = await apiClient.get(`/market/company/${symbol}`);
    return response.data;
  },

  // Search symbols
  search: async (query: string): Promise<{ symbol: string; name: string; exchange: string; type: string }[]> => {
    const response = await apiClient.get('/market/search', {
      params: { q: query },
    });
    return response.data;
  },

  // Get financial statements
  getFinancials: async (symbol: string): Promise<FinancialStatements> => {
    const response = await apiClient.get(`/market/financials/${symbol}`);
    return response.data;
  },
};

export default marketApi;
