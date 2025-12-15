import { create } from 'zustand';
import type { Portfolio, PortfolioWithHoldings, PerformanceMetrics } from '../types';
import { portfoliosApi, metricsApi } from '../api';

interface PortfolioState {
  // Data
  portfolios: Portfolio[];
  selectedPortfolio: PortfolioWithHoldings | null;
  metrics: PerformanceMetrics | null;

  // Loading states
  isLoading: boolean;
  isLoadingPortfolio: boolean;
  isLoadingMetrics: boolean;

  // Error states
  error: string | null;

  // Actions
  fetchPortfolios: () => Promise<void>;
  selectPortfolio: (portfolioId: string) => Promise<void>;
  fetchMetrics: (portfolioId: string, lookbackDays?: number) => Promise<void>;
  createPortfolio: (data: { name: string; description?: string }) => Promise<Portfolio>;
  clearSelection: () => void;
  setError: (error: string | null) => void;
}

export const usePortfolioStore = create<PortfolioState>((set, get) => ({
  // Initial state
  portfolios: [],
  selectedPortfolio: null,
  metrics: null,
  isLoading: false,
  isLoadingPortfolio: false,
  isLoadingMetrics: false,
  error: null,

  // Actions
  fetchPortfolios: async () => {
    set({ isLoading: true, error: null });
    try {
      const portfolios = await portfoliosApi.list(true);
      set({ portfolios, isLoading: false });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to fetch portfolios';
      set({ error: message, isLoading: false });
    }
  },

  selectPortfolio: async (portfolioId: string) => {
    set({ isLoadingPortfolio: true, error: null });
    try {
      const portfolio = await portfoliosApi.get(portfolioId);
      set({ selectedPortfolio: portfolio, isLoadingPortfolio: false });

      // Also fetch metrics
      get().fetchMetrics(portfolioId);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to fetch portfolio';
      set({ error: message, isLoadingPortfolio: false });
    }
  },

  fetchMetrics: async (portfolioId: string, lookbackDays?: number) => {
    set({ isLoadingMetrics: true });
    try {
      const metrics = await metricsApi.getAll(portfolioId, lookbackDays);
      set({ metrics, isLoadingMetrics: false });
    } catch (error) {
      // Metrics might fail if not enough data - that's ok
      set({ metrics: null, isLoadingMetrics: false });
    }
  },

  createPortfolio: async (data) => {
    set({ isLoading: true, error: null });
    try {
      const portfolio = await portfoliosApi.create(data);
      const portfolios = [...get().portfolios, portfolio];
      set({ portfolios, isLoading: false });
      return portfolio;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to create portfolio';
      set({ error: message, isLoading: false });
      throw error;
    }
  },

  clearSelection: () => {
    set({ selectedPortfolio: null, metrics: null });
  },

  setError: (error) => {
    set({ error });
  },
}));

export default usePortfolioStore;
