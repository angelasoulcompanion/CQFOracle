import apiClient from './client';
import type {
  Watchlist,
  WatchlistWithItems,
  WatchlistItem,
  WatchlistCreate,
  WatchlistItemCreate,
} from '../types/market';

export const watchlistApi = {
  // List all watchlists
  list: async (): Promise<Watchlist[]> => {
    const response = await apiClient.get('/watchlists');
    return response.data;
  },

  // Get watchlist with items
  get: async (watchlistId: string, includeQuotes: boolean = true): Promise<WatchlistWithItems> => {
    const response = await apiClient.get(`/watchlists/${watchlistId}`, {
      params: { include_quotes: includeQuotes },
    });
    return response.data;
  },

  // Create watchlist
  create: async (data: WatchlistCreate): Promise<Watchlist> => {
    const response = await apiClient.post('/watchlists', data);
    return response.data;
  },

  // Update watchlist
  update: async (watchlistId: string, data: Partial<WatchlistCreate>): Promise<Watchlist> => {
    const response = await apiClient.put(`/watchlists/${watchlistId}`, data);
    return response.data;
  },

  // Delete watchlist
  delete: async (watchlistId: string): Promise<void> => {
    await apiClient.delete(`/watchlists/${watchlistId}`);
  },

  // Add item to watchlist
  addItem: async (watchlistId: string, data: WatchlistItemCreate): Promise<WatchlistItem> => {
    const response = await apiClient.post(`/watchlists/${watchlistId}/items`, data);
    return response.data;
  },

  // Remove item from watchlist
  removeItem: async (watchlistId: string, symbol: string): Promise<void> => {
    await apiClient.delete(`/watchlists/${watchlistId}/items/${symbol}`);
  },

  // Update item by item_id
  updateItem: async (itemId: string, data: {
    asset_type?: string;
    display_name?: string;
    notes?: string;
    alert_price_above?: number;
    alert_price_below?: number;
    sort_order?: number;
  }): Promise<WatchlistItem> => {
    const response = await apiClient.put(`/watchlists/items/${itemId}`, data);
    return response.data;
  },

  // Get item by item_id
  getItem: async (itemId: string): Promise<WatchlistItem> => {
    const response = await apiClient.get(`/watchlists/items/${itemId}`);
    return response.data;
  },

  // Quick add to favorites
  addToFavorites: async (symbol: string): Promise<{ message: string; symbol: string }> => {
    const response = await apiClient.post(`/watchlists/favorites/${symbol}`);
    return response.data;
  },

  // Remove from favorites
  removeFromFavorites: async (symbol: string): Promise<void> => {
    await apiClient.delete(`/watchlists/favorites/${symbol}`);
  },

  // Check if symbol is favorite
  checkFavorite: async (symbol: string): Promise<{ symbol: string; is_favorite: boolean }> => {
    const response = await apiClient.get(`/watchlists/favorites/check/${symbol}`);
    return response.data;
  },
};

export default watchlistApi;
