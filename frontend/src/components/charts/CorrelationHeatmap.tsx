import type { CorrelationMatrixResponse } from '../../types';

interface CorrelationHeatmapProps {
  data: CorrelationMatrixResponse;
}

// Color scale from blue (negative) to white (0) to red (positive)
function getCorrelationColor(value: number): string {
  if (value < 0) {
    // Blue scale for negative
    const intensity = Math.abs(value);
    const blue = 180 + Math.floor(75 * (1 - intensity));
    const red = Math.floor(100 * (1 - intensity));
    const green = Math.floor(100 * (1 - intensity));
    return `rgb(${red}, ${green}, ${blue})`;
  } else {
    // Red scale for positive
    const intensity = value;
    const red = 180 + Math.floor(75 * intensity);
    const blue = Math.floor(100 * (1 - intensity));
    const green = Math.floor(100 * (1 - intensity));
    return `rgb(${red}, ${green}, ${blue})`;
  }
}

export function CorrelationHeatmap({ data }: CorrelationHeatmapProps) {
  const { asset_symbols, correlation_matrix } = data;

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full">
        <thead>
          <tr>
            <th className="p-2 text-left text-sm font-medium text-slate-400"></th>
            {asset_symbols.map((symbol) => (
              <th
                key={symbol}
                className="p-2 text-center text-sm font-medium text-slate-300"
                style={{ minWidth: 60 }}
              >
                {symbol}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {correlation_matrix.map((row, i) => (
            <tr key={asset_symbols[i]}>
              <td className="p-2 text-sm font-medium text-slate-300">{asset_symbols[i]}</td>
              {row.map((value, j) => (
                <td
                  key={`${i}-${j}`}
                  className="p-2 text-center text-sm font-mono"
                  style={{
                    backgroundColor: getCorrelationColor(value),
                    color: Math.abs(value) > 0.5 ? 'white' : '#334155',
                  }}
                >
                  {value.toFixed(2)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>

      {/* Legend */}
      <div className="flex items-center justify-center gap-4 mt-4">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgb(100, 100, 255)' }} />
          <span className="text-sm text-slate-400">Negative (-1)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded bg-slate-500" />
          <span className="text-sm text-slate-400">Zero (0)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded" style={{ backgroundColor: 'rgb(255, 100, 100)' }} />
          <span className="text-sm text-slate-400">Positive (+1)</span>
        </div>
      </div>
    </div>
  );
}

export default CorrelationHeatmap;
