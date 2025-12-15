import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Briefcase,
  Database,
  BarChart3,
  TrendingUp,
  Shield,
  Calculator,
  LineChart,
  Activity,
  Settings,
  Globe,
  Star,
} from 'lucide-react';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/portfolios', icon: Briefcase, label: 'Portfolios' },
  { to: '/assets', icon: Database, label: 'Assets' },
  { to: '/market', icon: Globe, label: 'Market' },
  { to: '/watchlist', icon: Star, label: 'Watch List' },
  { to: '/mpt', icon: TrendingUp, label: 'MPT Analysis' },
  { to: '/metrics', icon: BarChart3, label: 'Metrics' },
  { to: '/risk', icon: Shield, label: 'Risk' },
  { to: '/options', icon: Calculator, label: 'Options' },
  { to: '/fixed-income', icon: LineChart, label: 'Fixed Income' },
  { to: '/monte-carlo', icon: Activity, label: 'Monte Carlo' },
];

export function Sidebar() {
  return (
    <aside className="w-64 bg-slate-800 border-r border-slate-700 flex flex-col">
      {/* Logo */}
      <div className="h-16 flex items-center px-6 border-b border-slate-700">
        <h1 className="text-xl font-bold text-blue-400">CQF Oracle</h1>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors ${
                isActive
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-300 hover:bg-slate-700 hover:text-white'
              }`
            }
          >
            <item.icon className="w-5 h-5" />
            <span className="text-sm font-medium">{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-3 border-t border-slate-700">
        <NavLink
          to="/settings"
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-slate-300 hover:bg-slate-700 hover:text-white transition-colors"
        >
          <Settings className="w-5 h-5" />
          <span className="text-sm font-medium">Settings</span>
        </NavLink>
      </div>
    </aside>
  );
}

export default Sidebar;
