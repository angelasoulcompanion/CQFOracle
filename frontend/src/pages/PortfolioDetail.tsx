import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Plus,
  Trash2,
  TrendingUp,
  Briefcase,
  PieChart,
  X,
  Pencil,
  Check,
} from 'lucide-react';
import { usePortfolioStore } from '../store';
import { Card, Button, Loading } from '../components/common';
import { portfoliosApi, assetsApi } from '../api';
import type { Asset, PortfolioHolding } from '../types';

export function PortfolioDetail() {
  const { id } = useParams<{ id: string }>();
  const {
    selectedPortfolio,
    isLoadingPortfolio,
    error,
    selectPortfolio,
    clearSelection,
  } = usePortfolioStore();

  // Local state
  const [holdings, setHoldings] = useState<PortfolioHolding[]>([]);
  const [showAddModal, setShowAddModal] = useState(false);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [isLoadingAssets, setIsLoadingAssets] = useState(false);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [newWeight, setNewWeight] = useState('10');
  const [isAdding, setIsAdding] = useState(false);
  const [isRemoving, setIsRemoving] = useState<string | null>(null);

  // Edit weight state
  const [editingAssetId, setEditingAssetId] = useState<string | null>(null);
  const [editWeight, setEditWeight] = useState('');
  const [isUpdating, setIsUpdating] = useState(false);

  // Load portfolio on mount
  useEffect(() => {
    if (id) {
      selectPortfolio(id);
    }
    return () => clearSelection();
  }, [id, selectPortfolio, clearSelection]);

  // Update holdings when portfolio loads
  useEffect(() => {
    if (selectedPortfolio?.holdings) {
      setHoldings(selectedPortfolio.holdings);
    }
  }, [selectedPortfolio]);

  // Load assets when modal opens
  useEffect(() => {
    if (showAddModal) {
      loadAssets();
    }
  }, [showAddModal]);

  const loadAssets = async () => {
    setIsLoadingAssets(true);
    try {
      const allAssets = await assetsApi.list();
      // Filter out assets already in portfolio
      const existingIds = new Set(holdings.map((h) => h.asset_id));
      setAssets(allAssets.filter((a) => !existingIds.has(a.asset_id)));
    } catch (err) {
      console.error('Failed to load assets:', err);
    } finally {
      setIsLoadingAssets(false);
    }
  };

  // Handle asset selection from dropdown
  const handleAssetSelect = (assetId: string) => {
    const asset = assets.find((a) => a.asset_id === assetId);
    setSelectedAsset(asset || null);
  };

  // Add holding
  const handleAddHolding = async () => {
    if (!id || !selectedAsset) return;

    setIsAdding(true);
    try {
      const weightPercent = parseFloat(newWeight);
      if (isNaN(weightPercent) || weightPercent <= 0 || weightPercent > 100) {
        alert('Weight must be between 0% and 100%');
        return;
      }

      const weight = weightPercent / 100;
      const newHolding = await portfoliosApi.addHolding(id, {
        asset_id: selectedAsset.asset_id,
        weight,
      });

      // Add to local state with asset info
      setHoldings((prev) => [
        ...prev,
        {
          ...newHolding,
          symbol: selectedAsset.symbol,
          asset_name: selectedAsset.name,
          asset_type: selectedAsset.asset_type,
        },
      ]);

      // Reset modal
      setShowAddModal(false);
      setSelectedAsset(null);
      setNewWeight('10');
    } catch (err) {
      console.error('Failed to add holding:', err);
      alert('Failed to add holding');
    } finally {
      setIsAdding(false);
    }
  };

  // Remove holding
  const handleRemoveHolding = async (assetId: string) => {
    if (!id) return;
    if (!confirm('Remove this asset from portfolio?')) return;

    setIsRemoving(assetId);
    try {
      await portfoliosApi.removeHolding(id, assetId);
      setHoldings((prev) => prev.filter((h) => h.asset_id !== assetId));
    } catch (err) {
      console.error('Failed to remove holding:', err);
      alert('Failed to remove holding');
    } finally {
      setIsRemoving(null);
    }
  };

  // Start editing weight
  const handleStartEditWeight = (holding: PortfolioHolding) => {
    setEditingAssetId(holding.asset_id);
    setEditWeight(((holding.weight || 0) * 100).toFixed(1));
  };

  // Save edited weight
  const handleSaveWeight = async (assetId: string) => {
    if (!id) return;

    const weightPercent = parseFloat(editWeight);
    if (isNaN(weightPercent) || weightPercent < 0 || weightPercent > 100) {
      alert('Weight must be between 0% and 100%');
      return;
    }

    setIsUpdating(true);
    try {
      const weight = weightPercent / 100;
      await portfoliosApi.updateHolding(id, assetId, { weight });

      // Update local state
      setHoldings((prev) =>
        prev.map((h) =>
          h.asset_id === assetId ? { ...h, weight } : h
        )
      );

      setEditingAssetId(null);
      setEditWeight('');
    } catch (err) {
      console.error('Failed to update weight:', err);
      alert('Failed to update weight');
    } finally {
      setIsUpdating(false);
    }
  };

  // Cancel edit
  const handleCancelEdit = () => {
    setEditingAssetId(null);
    setEditWeight('');
  };

  // Calculate total weight
  const totalWeight = holdings.reduce((sum, h) => sum + (h.weight || 0), 0);

  if (isLoadingPortfolio) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loading size="lg" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-900/30 border border-red-800 rounded-lg text-red-300">
        {error}
      </div>
    );
  }

  if (!selectedPortfolio) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-400">Portfolio not found</p>
        <Link to="/portfolios" className="text-blue-400 hover:underline mt-2 inline-block">
          Back to Portfolios
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link
          to="/portfolios"
          className="p-2 hover:bg-slate-700 rounded-lg transition-colors"
        >
          <ArrowLeft className="w-5 h-5 text-slate-400" />
        </Link>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-white">{selectedPortfolio.name}</h1>
          <p className="text-slate-400 mt-1">
            {selectedPortfolio.description || 'No description'}
          </p>
        </div>
        <Button onClick={() => setShowAddModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
          Add Asset
        </Button>
      </div>

      {/* Portfolio Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600/20 rounded-lg">
              <Briefcase className="w-5 h-5 text-blue-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Holdings</p>
              <p className="text-xl font-semibold text-white">{holdings.length}</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-600/20 rounded-lg">
              <PieChart className="w-5 h-5 text-green-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Total Weight</p>
              <p className={`text-xl font-semibold ${Math.abs(totalWeight - 1) < 0.01 ? 'text-green-400' : 'text-yellow-400'}`}>
                {(totalWeight * 100).toFixed(1)}%
              </p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-purple-600/20 rounded-lg">
              <TrendingUp className="w-5 h-5 text-purple-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Currency</p>
              <p className="text-xl font-semibold text-white">{selectedPortfolio.base_currency}</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-orange-600/20 rounded-lg">
              <TrendingUp className="w-5 h-5 text-orange-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Benchmark</p>
              <p className="text-xl font-semibold text-white">{selectedPortfolio.benchmark_symbol}</p>
            </div>
          </div>
        </Card>
      </div>

      {/* Holdings Table */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Holdings</h2>
          {totalWeight !== 1 && holdings.length > 0 && (
            <span className="text-sm text-yellow-400">
              Weights should sum to 100% (currently {(totalWeight * 100).toFixed(1)}%)
            </span>
          )}
        </div>

        {holdings.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-700">
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Symbol</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Name</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-slate-400">Type</th>
                  <th className="text-right py-3 px-4 text-sm font-medium text-slate-400">Weight</th>
                  <th className="text-right py-3 px-4 text-sm font-medium text-slate-400">Quantity</th>
                  <th className="text-right py-3 px-4 text-sm font-medium text-slate-400">Avg Cost</th>
                  <th className="text-center py-3 px-4 text-sm font-medium text-slate-400">Actions</th>
                </tr>
              </thead>
              <tbody>
                {holdings.map((holding) => (
                  <tr key={holding.asset_id} className="border-b border-slate-700/50 hover:bg-slate-800/50">
                    <td className="py-3 px-4">
                      <span className="font-medium text-white">{holding.symbol || 'N/A'}</span>
                    </td>
                    <td className="py-3 px-4 text-slate-300">{holding.asset_name || 'Unknown'}</td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-1 text-xs rounded-full bg-slate-700 text-slate-300">
                        {holding.asset_type || 'unknown'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      {editingAssetId === holding.asset_id ? (
                        <div className="flex items-center justify-end gap-1">
                          <input
                            type="number"
                            value={editWeight}
                            onChange={(e) => setEditWeight(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleSaveWeight(holding.asset_id);
                              if (e.key === 'Escape') handleCancelEdit();
                            }}
                            className="w-16 px-2 py-1 text-right bg-slate-700 border border-blue-500 rounded text-white text-sm focus:outline-none"
                            autoFocus
                            min="0"
                            max="100"
                            step="0.1"
                          />
                          <span className="text-slate-400 text-sm">%</span>
                          <button
                            onClick={() => handleSaveWeight(holding.asset_id)}
                            disabled={isUpdating}
                            className="p-1 text-green-400 hover:bg-green-900/30 rounded"
                          >
                            <Check className="w-4 h-4" />
                          </button>
                          <button
                            onClick={handleCancelEdit}
                            className="p-1 text-slate-400 hover:bg-slate-700 rounded"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => handleStartEditWeight(holding)}
                          className="group flex items-center justify-end gap-1 hover:text-blue-300 transition-colors"
                        >
                          <span className="text-blue-400 font-medium">
                            {((holding.weight || 0) * 100).toFixed(1)}%
                          </span>
                          <Pencil className="w-3 h-3 text-slate-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                        </button>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-300">
                      {holding.quantity?.toLocaleString() || '-'}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-300">
                      {holding.average_cost ? `฿${holding.average_cost.toLocaleString()}` : '-'}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <button
                        onClick={() => handleRemoveHolding(holding.asset_id)}
                        disabled={isRemoving === holding.asset_id}
                        className="p-1.5 text-red-400 hover:bg-red-900/30 rounded transition-colors disabled:opacity-50"
                      >
                        {isRemoving === holding.asset_id ? (
                          <Loading size="sm" />
                        ) : (
                          <Trash2 className="w-4 h-4" />
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-12">
            <PieChart className="w-12 h-12 text-slate-500 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white mb-2">No holdings yet</h3>
            <p className="text-slate-400 mb-6">Add assets to start building your portfolio</p>
            <Button onClick={() => setShowAddModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
              Add Asset
            </Button>
          </div>
        )}
      </Card>

      {/* Add Asset Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-slate-800 border border-slate-700 rounded-xl w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-white">Add Asset to Portfolio</h2>
              <button
                onClick={() => {
                  setShowAddModal(false);
                  setSelectedAsset(null);
                }}
                className="p-1 hover:bg-slate-700 rounded"
              >
                <X className="w-5 h-5 text-slate-400" />
              </button>
            </div>

            {/* Select Asset */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-slate-300 mb-1">
                Select Asset
              </label>
              {isLoadingAssets ? (
                <div className="flex items-center justify-center py-4">
                  <Loading size="sm" />
                  <span className="ml-2 text-slate-400">Loading assets...</span>
                </div>
              ) : (
                <select
                  value={selectedAsset?.asset_id || ''}
                  onChange={(e) => handleAssetSelect(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">-- Select an asset --</option>
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.symbol} - {asset.name} ({asset.asset_type})
                    </option>
                  ))}
                </select>
              )}
              {assets.length === 0 && !isLoadingAssets && (
                <p className="text-sm text-slate-400 mt-2">
                  All assets are already in this portfolio
                </p>
              )}
            </div>

            {/* Weight Input */}
            {selectedAsset && (
              <div className="mb-4 p-4 bg-slate-700/50 border border-slate-600 rounded-lg">
                <div className="flex items-center gap-2 mb-3">
                  <span className="font-medium text-white">{selectedAsset.symbol}</span>
                  <span className="text-slate-400">- {selectedAsset.name}</span>
                  <span className="text-xs px-2 py-1 bg-slate-600 rounded text-slate-300 ml-auto">
                    {selectedAsset.asset_type}
                  </span>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1">
                    Weight (%)
                  </label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      value={newWeight}
                      onChange={(e) => setNewWeight(e.target.value)}
                      min="0.1"
                      max="100"
                      step="0.1"
                      className="flex-1 px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-slate-400">%</span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Current total: {(totalWeight * 100).toFixed(1)}% → After adding: {((totalWeight + parseFloat(newWeight || '0') / 100) * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
            )}

            {/* Actions */}
            <div className="flex justify-end gap-3 mt-6">
              <Button
                variant="secondary"
                onClick={() => {
                  setShowAddModal(false);
                  setSelectedAsset(null);
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={handleAddHolding}
                isLoading={isAdding}
                disabled={!selectedAsset}
              >
                Add to Portfolio
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default PortfolioDetail;
