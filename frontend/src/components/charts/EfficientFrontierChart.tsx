import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
} from 'recharts';
import type { EfficientFrontierResponse } from '../../types';

interface EfficientFrontierChartProps {
  data: EfficientFrontierResponse;
  showCML?: boolean;
}

export function EfficientFrontierChart({ data, showCML = true }: EfficientFrontierChartProps) {
  // Transform frontier points
  const frontierData = data.frontier_points.map((point) => ({
    x: point.risk_value * 100, // Convert to percentage
    y: point.return_value * 100,
    sharpe: point.sharpe_ratio,
    type: 'frontier',
  }));

  // Special points
  const gmvpPoint = {
    x: data.gmvp.risk_value * 100,
    y: data.gmvp.return_value * 100,
    sharpe: data.gmvp.sharpe_ratio,
    type: 'gmvp',
    name: 'GMVP',
  };

  const tangencyPoint = {
    x: data.tangency_portfolio.risk_value * 100,
    y: data.tangency_portfolio.return_value * 100,
    sharpe: data.tangency_portfolio.sharpe_ratio,
    type: 'tangency',
    name: 'Tangency',
  };

  // CML line data
  const cmlData = showCML
    ? [
        { x: 0, y: data.risk_free_rate * 100 },
        {
          x: tangencyPoint.x * 1.5,
          y: (data.risk_free_rate + data.cml_slope * tangencyPoint.x * 1.5 / 100) * 100,
        },
      ]
    : [];

  return (
    <ResponsiveContainer width="100%" height={400}>
      <ScatterChart margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
        <XAxis
          dataKey="x"
          type="number"
          name="Risk"
          unit="%"
          domain={['auto', 'auto']}
          tick={{ fill: '#94a3b8', fontSize: 12 }}
          axisLine={{ stroke: '#475569' }}
          tickLine={{ stroke: '#475569' }}
          label={{
            value: 'Risk (Standard Deviation)',
            position: 'insideBottom',
            offset: -10,
            fill: '#94a3b8',
          }}
        />
        <YAxis
          dataKey="y"
          type="number"
          name="Return"
          unit="%"
          domain={['auto', 'auto']}
          tick={{ fill: '#94a3b8', fontSize: 12 }}
          axisLine={{ stroke: '#475569' }}
          tickLine={{ stroke: '#475569' }}
          label={{
            value: 'Expected Return',
            angle: -90,
            position: 'insideLeft',
            fill: '#94a3b8',
          }}
        />
        <Tooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length) {
              const data = payload[0].payload;
              return (
                <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                  {data.name && (
                    <p className="text-sm font-semibold text-blue-400 mb-1">{data.name}</p>
                  )}
                  <p className="text-sm text-slate-300">
                    Risk: <span className="text-white font-medium">{data.x.toFixed(2)}%</span>
                  </p>
                  <p className="text-sm text-slate-300">
                    Return: <span className="text-white font-medium">{data.y.toFixed(2)}%</span>
                  </p>
                  <p className="text-sm text-slate-300">
                    Sharpe: <span className="text-white font-medium">{data.sharpe.toFixed(3)}</span>
                  </p>
                </div>
              );
            }
            return null;
          }}
        />
        <Legend />

        {/* CML Line */}
        {showCML && cmlData.length === 2 && (
          <ReferenceLine
            segment={cmlData as [{ x: number; y: number }, { x: number; y: number }]}
            stroke="#f59e0b"
            strokeDasharray="5 5"
            strokeWidth={2}
          />
        )}

        {/* Risk-free rate line */}
        <ReferenceLine
          y={data.risk_free_rate * 100}
          stroke="#6366f1"
          strokeDasharray="3 3"
          label={{ value: `Rf: ${(data.risk_free_rate * 100).toFixed(1)}%`, fill: '#6366f1' }}
        />

        {/* Efficient Frontier */}
        <Scatter
          name="Efficient Frontier"
          data={frontierData}
          fill="#3b82f6"
          line={{ stroke: '#3b82f6', strokeWidth: 2 }}
          lineType="joint"
        />

        {/* GMVP Point */}
        <Scatter
          name="GMVP"
          data={[gmvpPoint]}
          fill="#22c55e"
          shape="diamond"
        />

        {/* Tangency Portfolio */}
        <Scatter
          name="Tangency (Max Sharpe)"
          data={[tangencyPoint]}
          fill="#f59e0b"
          shape="star"
        />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

export default EfficientFrontierChart;
