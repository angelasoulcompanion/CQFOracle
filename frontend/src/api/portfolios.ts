import apiClient from './client';
import type {
  Portfolio,
  PortfolioCreate,
  PortfolioWithHoldings,
  PortfolioHolding,
  PortfolioHoldingCreate,
  Transaction,
  TransactionCreate,
} from '../types';

export const portfoliosApi = {
  // List portfolios
  list: async (isActive: boolean = true): Promise<Portfolio[]> => {
    const response = await apiClient.get('/portfolios', {
      params: { is_active: isActive },
    });
    return response.data;
  },

  // Get portfolio with holdings
  get: async (portfolioId: string): Promise<PortfolioWithHoldings> => {
    const response = await apiClient.get(`/portfolios/${portfolioId}`);
    return response.data;
  },

  // Create portfolio
  create: async (portfolio: PortfolioCreate): Promise<Portfolio> => {
    const response = await apiClient.post('/portfolios', portfolio);
    return response.data;
  },

  // Update portfolio
  update: async (portfolioId: string, portfolio: Partial<PortfolioCreate>): Promise<Portfolio> => {
    const response = await apiClient.put(`/portfolios/${portfolioId}`, portfolio);
    return response.data;
  },

  // Delete portfolio (soft delete)
  delete: async (portfolioId: string): Promise<void> => {
    await apiClient.delete(`/portfolios/${portfolioId}`);
  },

  // Holdings
  getHoldings: async (portfolioId: string): Promise<PortfolioHolding[]> => {
    const response = await apiClient.get(`/portfolios/${portfolioId}/holdings`);
    return response.data;
  },

  addHolding: async (
    portfolioId: string,
    holding: PortfolioHoldingCreate
  ): Promise<PortfolioHolding> => {
    const response = await apiClient.post(`/portfolios/${portfolioId}/holdings`, holding);
    return response.data;
  },

  removeHolding: async (portfolioId: string, assetId: string): Promise<void> => {
    await apiClient.delete(`/portfolios/${portfolioId}/holdings/${assetId}`);
  },

  updateHolding: async (
    portfolioId: string,
    assetId: string,
    data: { weight?: number; quantity?: number; average_cost?: number }
  ): Promise<PortfolioHolding> => {
    const response = await apiClient.put(`/portfolios/${portfolioId}/holdings/${assetId}`, data);
    return response.data;
  },

  rebalance: async (
    portfolioId: string,
    weights: Record<string, number>
  ): Promise<{ message: string; weights: Record<string, number> }> => {
    const response = await apiClient.put(`/portfolios/${portfolioId}/holdings/rebalance`, weights);
    return response.data;
  },

  // Transactions
  getTransactions: async (
    portfolioId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<Transaction[]> => {
    const response = await apiClient.get(`/portfolios/${portfolioId}/transactions`, { params });
    return response.data;
  },

  createTransaction: async (
    portfolioId: string,
    transaction: TransactionCreate
  ): Promise<Transaction> => {
    const response = await apiClient.post(`/portfolios/${portfolioId}/transactions`, transaction);
    return response.data;
  },
};

export default portfoliosApi;
