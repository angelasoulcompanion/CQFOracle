import { useEffect, useState } from 'react';
import {
  Plus,
  Trash2,
  Search,
  Download,
  Database,
  X,
  RefreshCw,
} from 'lucide-react';
import { Card, Button, Loading } from '../components/common';
import { assetsApi } from '../api';
import type { Asset, AssetType } from '../types';

const ASSET_TYPES: { value: AssetType; label: string }[] = [
  { value: 'thai_stock', label: 'Thai Stock' },
  { value: 'us_stock', label: 'US Stock' },
  { value: 'crypto', label: 'Crypto' },
  { value: 'etf', label: 'ETF' },
  { value: 'mutual_fund', label: 'Mutual Fund' },
  { value: 'bond', label: 'Bond' },
  { value: 'index', label: 'Index' },
  { value: 'commodity', label: 'Commodity' },
  { value: 'forex', label: 'Forex' },
  { value: 'other', label: 'Other' },
];

export function Assets() {
  // State
  const [assets, setAssets] = useState<Asset[]>([]);
  const [filteredAssets, setFilteredAssets] = useState<Asset[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Search & Filter
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState<string>('');

  // Add Modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [newAsset, setNewAsset] = useState({
    symbol: '',
    name: '',
    asset_type: 'thai_stock' as AssetType,
    exchange: '',
    currency: 'THB',
    sector: '',
    country: 'Thailand',
  });
  const [isAdding, setIsAdding] = useState(false);

  // Delete
  const [isDeleting, setIsDeleting] = useState<string | null>(null);

  // Fetch prices
  const [isFetching, setIsFetching] = useState<string | null>(null);

  // Load assets
  useEffect(() => {
    loadAssets();
  }, []);

  // Filter assets
  useEffect(() => {
    let filtered = assets;

    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (a) =>
          a.symbol.toLowerCase().includes(query) ||
          a.name.toLowerCase().includes(query)
      );
    }

    if (filterType) {
      filtered = filtered.filter((a) => a.asset_type === filterType);
    }

    setFilteredAssets(filtered);
  }, [assets, searchQuery, filterType]);

  const loadAssets = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await assetsApi.list({ is_active: true, limit: 500 });
      setAssets(data);
    } catch (err) {
      setError('Failed to load assets');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddAsset = async () => {
    if (!newAsset.symbol.trim() || !newAsset.name.trim()) {
      alert('Symbol and Name are required');
      return;
    }

    setIsAdding(true);
    try {
      const created = await assetsApi.create({
        symbol: newAsset.symbol.toUpperCase(),
        name: newAsset.name,
        asset_type: newAsset.asset_type,
        exchange: newAsset.exchange || undefined,
        currency: newAsset.currency || 'THB',
        sector: newAsset.sector || undefined,
        country: newAsset.country || undefined,
      });

      setAssets((prev) => [...prev, created]);
      setShowAddModal(false);
      resetNewAsset();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to create asset');
      console.error(err);
    } finally {
      setIsAdding(false);
    }
  };

  const handleDeleteAsset = async (assetId: string, symbol: string) => {
    if (!confirm(`Delete ${symbol}? This cannot be undone.`)) return;

    setIsDeleting(assetId);
    try {
      await assetsApi.delete(assetId);
      setAssets((prev) => prev.filter((a) => a.asset_id !== assetId));
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to delete asset');
      console.error(err);
    } finally {
      setIsDeleting(null);
    }
  };

  const handleFetchPrices = async (assetId: string, symbol: string) => {
    setIsFetching(assetId);
    try {
      const result = await assetsApi.fetchPrices(assetId, 365);
      alert(`Fetched ${result.records} price records for ${symbol}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || `Failed to fetch prices for ${symbol}`);
      console.error(err);
    } finally {
      setIsFetching(null);
    }
  };

  const resetNewAsset = () => {
    setNewAsset({
      symbol: '',
      name: '',
      asset_type: 'thai_stock',
      exchange: '',
      currency: 'THB',
      sector: '',
      country: 'Thailand',
    });
  };

  // Group assets by type for stats
  const assetStats = assets.reduce((acc, asset) => {
    acc[asset.asset_type] = (acc[asset.asset_type] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loading size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Assets</h1>
          <p className="text-slate-400 mt-1">
            Manage your asset database ({assets.length} assets)
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={loadAssets} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
          <Button onClick={() => setShowAddModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
            Add Asset
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
        {Object.entries(assetStats).map(([type, count]) => (
          <Card key={type} className="!p-3">
            <p className="text-xs text-slate-400 uppercase">{type.replace('_', ' ')}</p>
            <p className="text-xl font-bold text-white">{count}</p>
          </Card>
        ))}
      </div>

      {/* Search & Filter */}
      <Card>
        <div className="flex flex-col md:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by symbol or name..."
              className="w-full pl-10 pr-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Types</option>
            {ASSET_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {/* Error */}
      {error && (
        <div className="p-4 bg-red-900/30 border border-red-800 rounded-lg text-red-300">
          {error}
        </div>
      )}

      {/* Assets Table */}
      <Card>
        {filteredAssets.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-700">
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Symbol</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Name</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Type</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Exchange</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Currency</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Sector</th>
                  <th className="text-center py-3 px-4 text-sm font-medium text-slate-400">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredAssets.map((asset) => (
                  <tr
                    key={asset.asset_id}
                    className="border-b border-slate-700/50 hover:bg-slate-800/50"
                  >
                    <td className="py-3 px-4">
                      <span className="font-medium text-white">{asset.symbol}</span>
                    </td>
                    <td className="py-3 px-4 text-slate-300 max-w-xs truncate">
                      {asset.name}
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-1 text-xs rounded-full bg-slate-700 text-slate-300">
                        {asset.asset_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-400">{asset.exchange || '-'}</td>
                    <td className="py-3 px-4 text-slate-400">{asset.currency}</td>
                    <td className="py-3 px-4 text-slate-400 max-w-xs truncate">
                      {asset.sector || '-'}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center justify-center gap-1">
                        <button
                          onClick={() => handleFetchPrices(asset.asset_id, asset.symbol)}
                          disabled={isFetching === asset.asset_id}
                          className="p-1.5 text-blue-400 hover:bg-blue-900/30 rounded transition-colors disabled:opacity-50"
                          title="Fetch prices from Yahoo Finance"
                        >
                          {isFetching === asset.asset_id ? (
                            <Loading size="sm" />
                          ) : (
                            <Download className="w-4 h-4" />
                          )}
                        </button>
                        <button
                          onClick={() => handleDeleteAsset(asset.asset_id, asset.symbol)}
                          disabled={isDeleting === asset.asset_id}
                          className="p-1.5 text-red-400 hover:bg-red-900/30 rounded transition-colors disabled:opacity-50"
                          title="Delete asset"
                        >
                          {isDeleting === asset.asset_id ? (
                            <Loading size="sm" />
                          ) : (
                            <Trash2 className="w-4 h-4" />
                          )}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-12">
            <Database className="w-12 h-12 text-slate-500 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white mb-2">No assets found</h3>
            <p className="text-slate-400 mb-6">
              {searchQuery || filterType
                ? 'Try adjusting your search or filters'
                : 'Add your first asset to get started'}
            </p>
            {!searchQuery && !filterType && (
              <Button onClick={() => setShowAddModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
                Add Asset
              </Button>
            )}
          </div>
        )}
      </Card>

      {/* Add Asset Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-slate-800 border border-slate-700 rounded-xl w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-white">Add New Asset</h2>
              <button
                onClick={() => {
                  setShowAddModal(false);
                  resetNewAsset();
                }}
                className="p-1 hover:bg-slate-700 rounded"
              >
                <X className="w-5 h-5 text-slate-400" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Symbol & Name */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Symbol *
                  </label>
                  <input
                    type="text"
                    value={newAsset.symbol}
                    onChange={(e) => setNewAsset({ ...newAsset, symbol: e.target.value })}
                    placeholder="e.g., PTT.BK, AAPL"
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Asset Type *
                  </label>
                  <select
                    value={newAsset.asset_type}
                    onChange={(e) =>
                      setNewAsset({ ...newAsset, asset_type: e.target.value as AssetType })
                    }
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    {ASSET_TYPES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Name */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">
                  Name *
                </label>
                <input
                  type="text"
                  value={newAsset.name}
                  onChange={(e) => setNewAsset({ ...newAsset, name: e.target.value })}
                  placeholder="e.g., PTT Public Company Limited"
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* Exchange & Currency */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Exchange
                  </label>
                  <input
                    type="text"
                    value={newAsset.exchange}
                    onChange={(e) => setNewAsset({ ...newAsset, exchange: e.target.value })}
                    placeholder="e.g., SET, NASDAQ"
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Currency
                  </label>
                  <input
                    type="text"
                    value={newAsset.currency}
                    onChange={(e) => setNewAsset({ ...newAsset, currency: e.target.value })}
                    placeholder="e.g., THB, USD"
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              {/* Sector & Country */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Sector
                  </label>
                  <input
                    type="text"
                    value={newAsset.sector}
                    onChange={(e) => setNewAsset({ ...newAsset, sector: e.target.value })}
                    placeholder="e.g., Technology, Energy"
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Country
                  </label>
                  <input
                    type="text"
                    value={newAsset.country}
                    onChange={(e) => setNewAsset({ ...newAsset, country: e.target.value })}
                    placeholder="e.g., Thailand, United States"
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              <p className="text-xs text-slate-400">
                * Required fields. Use Yahoo Finance symbol format (e.g., PTT.BK for Thai stocks)
              </p>
            </div>

            {/* Actions */}
            <div className="flex justify-end gap-3 mt-6">
              <Button
                variant="secondary"
                onClick={() => {
                  setShowAddModal(false);
                  resetNewAsset();
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={handleAddAsset}
                isLoading={isAdding}
                disabled={!newAsset.symbol.trim() || !newAsset.name.trim()}
              >
                Add Asset
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Assets;
