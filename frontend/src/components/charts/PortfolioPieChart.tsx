import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts';
import type { PortfolioHolding } from '../../types';

interface PortfolioPieChartProps {
  holdings: PortfolioHolding[];
  showLabels?: boolean;
}

// Modern color palette
const COLORS = [
  '#3b82f6', // blue
  '#22c55e', // green
  '#f59e0b', // amber
  '#ef4444', // red
  '#8b5cf6', // violet
  '#06b6d4', // cyan
  '#ec4899', // pink
  '#f97316', // orange
  '#14b8a6', // teal
  '#6366f1', // indigo
];

export function PortfolioPieChart({ holdings, showLabels = true }: PortfolioPieChartProps) {
  const data = holdings.map((h) => ({
    name: h.symbol || h.asset_id.slice(0, 8),
    value: h.weight * 100,
    holding: h,
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <PieChart>
        <Pie
          data={data}
          cx="50%"
          cy="50%"
          innerRadius={60}
          outerRadius={100}
          paddingAngle={2}
          dataKey="value"
          label={showLabels ? ({ name, value }) => `${name}: ${value.toFixed(1)}%` : false}
          labelLine={showLabels}
        >
          {data.map((_, index) => (
            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length) {
              const data = payload[0].payload;
              return (
                <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                  <p className="text-sm font-semibold text-white mb-1">{data.name}</p>
                  <p className="text-sm text-slate-300">
                    Weight: <span className="text-white font-medium">{data.value.toFixed(2)}%</span>
                  </p>
                  {data.holding.market_value && (
                    <p className="text-sm text-slate-300">
                      Value:{' '}
                      <span className="text-white font-medium">
                        ${data.holding.market_value.toLocaleString()}
                      </span>
                    </p>
                  )}
                </div>
              );
            }
            return null;
          }}
        />
        <Legend />
      </PieChart>
    </ResponsiveContainer>
  );
}

export default PortfolioPieChart;
