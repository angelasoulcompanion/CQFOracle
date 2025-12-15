import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Briefcase, TrendingUp, BarChart3, Shield, ArrowRight } from 'lucide-react';
import { usePortfolioStore } from '../store';
import { Card, MetricCard, LoadingPage } from '../components/common';

export function Dashboard() {
  const { portfolios, selectedPortfolio, metrics, isLoading, fetchPortfolios, selectPortfolio } =
    usePortfolioStore();

  useEffect(() => {
    fetchPortfolios();
  }, [fetchPortfolios]);

  useEffect(() => {
    // Auto-select first portfolio if none selected
    if (portfolios.length > 0 && !selectedPortfolio) {
      selectPortfolio(portfolios[0].portfolio_id);
    }
  }, [portfolios, selectedPortfolio, selectPortfolio]);

  if (isLoading) {
    return <LoadingPage />;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 mt-1">Welcome to CQF Oracle - Quantitative Finance Platform</p>
        </div>
        <Link
          to="/portfolios"
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
        >
          <Briefcase className="w-4 h-4" />
          Manage Portfolios
        </Link>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Total Portfolios"
          value={portfolios.length}
          icon={<Briefcase className="w-5 h-5" />}
        />
        <MetricCard
          label="Sharpe Ratio"
          value={metrics?.sharpe_ratio ?? '-'}
          format="number"
          trend={metrics?.sharpe_ratio && metrics.sharpe_ratio > 1 ? 'up' : 'neutral'}
          icon={<TrendingUp className="w-5 h-5" />}
        />
        <MetricCard
          label="Annualized Return"
          value={metrics?.annualized_return ?? '-'}
          format="percent"
          trend={metrics?.annualized_return && metrics.annualized_return > 0 ? 'up' : 'down'}
          icon={<BarChart3 className="w-5 h-5" />}
        />
        <MetricCard
          label="Volatility"
          value={metrics?.volatility ?? '-'}
          format="percent"
          icon={<Shield className="w-5 h-5" />}
        />
      </div>

      {/* Quick Links */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <QuickLinkCard
          title="Modern Portfolio Theory"
          description="Optimize portfolio weights using mean-variance optimization"
          link="/mpt"
          icon={<TrendingUp className="w-6 h-6" />}
        />
        <QuickLinkCard
          title="Performance Metrics"
          description="View Sharpe ratio, Alpha, Beta, and other metrics"
          link="/metrics"
          icon={<BarChart3 className="w-6 h-6" />}
        />
        <QuickLinkCard
          title="Risk Analysis"
          description="Calculate VaR, CVaR, and risk decomposition"
          link="/risk"
          icon={<Shield className="w-6 h-6" />}
        />
      </div>

      {/* Portfolio List */}
      {portfolios.length > 0 && (
        <Card title="Your Portfolios">
          <div className="space-y-3">
            {portfolios.slice(0, 5).map((portfolio) => (
              <Link
                key={portfolio.portfolio_id}
                to={`/portfolios/${portfolio.portfolio_id}`}
                className="flex items-center justify-between p-4 bg-slate-700/50 hover:bg-slate-700 rounded-lg transition-colors"
              >
                <div>
                  <p className="font-medium text-white">{portfolio.name}</p>
                  <p className="text-sm text-slate-400">{portfolio.description || 'No description'}</p>
                </div>
                <ArrowRight className="w-5 h-5 text-slate-400" />
              </Link>
            ))}
          </div>
        </Card>
      )}

      {/* Empty State */}
      {portfolios.length === 0 && (
        <Card>
          <div className="text-center py-12">
            <Briefcase className="w-12 h-12 text-slate-500 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-white mb-2">No portfolios yet</h3>
            <p className="text-slate-400 mb-6">Create your first portfolio to get started</p>
            <Link
              to="/portfolios"
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
            >
              <Briefcase className="w-4 h-4" />
              Create Portfolio
            </Link>
          </div>
        </Card>
      )}
    </div>
  );
}

function QuickLinkCard({
  title,
  description,
  link,
  icon,
}: {
  title: string;
  description: string;
  link: string;
  icon: React.ReactNode;
}) {
  return (
    <Link
      to={link}
      className="block p-6 bg-slate-800 border border-slate-700 rounded-xl hover:border-blue-500 transition-colors group"
    >
      <div className="flex items-center gap-4 mb-3">
        <div className="p-2 bg-blue-600/20 rounded-lg text-blue-400 group-hover:bg-blue-600/30 transition-colors">
          {icon}
        </div>
        <h3 className="text-lg font-semibold text-white">{title}</h3>
      </div>
      <p className="text-slate-400 text-sm">{description}</p>
    </Link>
  );
}

export default Dashboard;
