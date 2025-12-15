import apiClient from './client';
import type { Asset, AssetCreate, PriceSeries, AssetType } from '../types';

export const assetsApi = {
  // List assets with filters
  list: async (params?: {
    asset_type?: AssetType;
    sector?: string;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<Asset[]> => {
    const response = await apiClient.get('/assets', { params });
    return response.data;
  },

  // Get single asset
  get: async (assetId: string): Promise<Asset> => {
    const response = await apiClient.get(`/assets/${assetId}`);
    return response.data;
  },

  // Create asset
  create: async (asset: AssetCreate): Promise<Asset> => {
    const response = await apiClient.post('/assets', asset);
    return response.data;
  },

  // Update asset
  update: async (assetId: string, asset: Partial<AssetCreate>): Promise<Asset> => {
    const response = await apiClient.put(`/assets/${assetId}`, asset);
    return response.data;
  },

  // Delete asset (soft delete)
  delete: async (assetId: string): Promise<void> => {
    await apiClient.delete(`/assets/${assetId}`);
  },

  // Get price history
  getPrices: async (
    assetId: string,
    params?: {
      start_date?: string;
      end_date?: string;
      limit?: number;
    }
  ): Promise<PriceSeries> => {
    const response = await apiClient.get(`/assets/${assetId}/prices`, { params });
    return response.data;
  },

  // Fetch prices from Yahoo Finance
  fetchPrices: async (
    assetId: string,
    days: number = 365
  ): Promise<{ message: string; symbol: string; records: number }> => {
    const response = await apiClient.post(`/assets/${assetId}/fetch`, null, {
      params: { days },
    });
    return response.data;
  },

  // Search assets
  search: async (query: string, limit: number = 20): Promise<Asset[]> => {
    const response = await apiClient.get('/assets/search/', {
      params: { q: query, limit },
    });
    return response.data;
  },
};

export default assetsApi;
