import { useEffect, useRef, useMemo } from 'react';
import {
  createChart,
  ColorType,
  CrosshairMode,
  LineSeries,
} from 'lightweight-charts';
import type {
  IChartApi,
  ISeriesApi,
  Time,
  LineData,
} from 'lightweight-charts';
import type { HistoricalBar } from '../../types/market';

interface RSIChartProps {
  data: HistoricalBar[];
  period?: number;
  height?: number;
  onTimeRangeChange?: (range: { from: number; to: number } | null) => void;
}

// Calculate RSI
function calculateRSI(data: number[], period: number = 14): number[] {
  const rsi: number[] = [];
  const gains: number[] = [];
  const losses: number[] = [];

  // Calculate price changes
  for (let i = 1; i < data.length; i++) {
    const change = data[i] - data[i - 1];
    gains[i] = change > 0 ? change : 0;
    losses[i] = change < 0 ? Math.abs(change) : 0;
  }

  // Calculate first average gain/loss
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 1; i <= period; i++) {
    avgGain += gains[i] || 0;
    avgLoss += losses[i] || 0;
  }
  avgGain /= period;
  avgLoss /= period;

  // First RSI value
  if (avgLoss === 0) {
    rsi[period] = 100;
  } else {
    const rs = avgGain / avgLoss;
    rsi[period] = 100 - (100 / (1 + rs));
  }

  // Calculate remaining RSI values using smoothed method
  for (let i = period + 1; i < data.length; i++) {
    avgGain = (avgGain * (period - 1) + (gains[i] || 0)) / period;
    avgLoss = (avgLoss * (period - 1) + (losses[i] || 0)) / period;

    if (avgLoss === 0) {
      rsi[i] = 100;
    } else {
      const rs = avgGain / avgLoss;
      rsi[i] = 100 - (100 / (1 + rs));
    }
  }

  return rsi;
}

export function RSIChart({
  data,
  period = 14,
  height = 120,
}: RSIChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const rsiSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);

  // Calculate RSI data
  const rsiData = useMemo(() => {
    const closePrices = data.map(bar => bar.close);
    const rsiValues = calculateRSI(closePrices, period);

    const rsiLine: LineData<Time>[] = [];

    data.forEach((bar, index) => {
      if (rsiValues[index] !== undefined) {
        rsiLine.push({
          time: bar.date as Time,
          value: rsiValues[index],
        });
      }
    });

    return rsiLine;
  }, [data, period]);

  // Get current RSI value
  const currentRSI = rsiData.length > 0 ? rsiData[rsiData.length - 1].value : null;
  const rsiStatus = currentRSI !== null
    ? currentRSI >= 70 ? 'Overbought' : currentRSI <= 30 ? 'Oversold' : 'Neutral'
    : '';
  const rsiStatusColor = currentRSI !== null
    ? currentRSI >= 70 ? 'text-red-400' : currentRSI <= 30 ? 'text-green-400' : 'text-slate-400'
    : '';

  // Create chart
  useEffect(() => {
    if (!chartContainerRef.current) return;

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#94a3b8',
      },
      grid: {
        vertLines: { color: '#334155' },
        horzLines: { color: '#334155' },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: {
          color: '#6366f1',
          width: 1,
          style: 2,
          labelBackgroundColor: '#6366f1',
        },
        horzLine: {
          color: '#6366f1',
          width: 1,
          style: 2,
          labelBackgroundColor: '#6366f1',
        },
      },
      rightPriceScale: {
        borderColor: '#475569',
        scaleMargins: {
          top: 0.1,
          bottom: 0.1,
        },
      },
      timeScale: {
        borderColor: '#475569',
        timeVisible: true,
        secondsVisible: false,
      },
      width: chartContainerRef.current.clientWidth,
      height: height,
    });

    chartRef.current = chart;

    // Add RSI line
    const rsiSeries = chart.addSeries(LineSeries, {
      color: '#a855f7',
      lineWidth: 2,
      title: 'RSI',
      priceFormat: {
        type: 'price',
        precision: 2,
        minMove: 0.01,
      },
    });
    rsiSeriesRef.current = rsiSeries;

    // Add overbought line (70)
    const overboughtLine = chart.addSeries(LineSeries, {
      color: 'rgba(239, 68, 68, 0.5)',
      lineWidth: 1,
      lineStyle: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });

    // Add oversold line (30)
    const oversoldLine = chart.addSeries(LineSeries, {
      color: 'rgba(34, 197, 94, 0.5)',
      lineWidth: 1,
      lineStyle: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });

    // Add middle line (50)
    const middleLine = chart.addSeries(LineSeries, {
      color: 'rgba(148, 163, 184, 0.3)',
      lineWidth: 1,
      lineStyle: 2,
      priceLineVisible: false,
      lastValueVisible: false,
    });

    // Set reference line data
    if (data.length > 0) {
      const times = data.map(d => d.date as Time);
      overboughtLine.setData(times.map(time => ({ time, value: 70 })));
      oversoldLine.setData(times.map(time => ({ time, value: 30 })));
      middleLine.setData(times.map(time => ({ time, value: 50 })));
    }

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
      chartRef.current = null;
    };
  }, [height, data]);

  // Update RSI data
  useEffect(() => {
    if (rsiSeriesRef.current && rsiData.length > 0) {
      rsiSeriesRef.current.setData(rsiData);
    }

    if (chartRef.current) {
      chartRef.current.timeScale().fitContent();
    }
  }, [rsiData]);

  return (
    <div className="w-full">
      <div className="flex items-center gap-4 mb-1 px-2">
        <span className="text-xs text-slate-400 font-medium">RSI ({period})</span>
        <div className="flex items-center gap-3 text-xs">
          <span className="flex items-center gap-1">
            <span className="w-3 h-0.5 bg-purple-500 inline-block"></span>
            <span className="text-slate-400">RSI</span>
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-0.5 bg-red-500/50 inline-block"></span>
            <span className="text-slate-400">70</span>
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-0.5 bg-green-500/50 inline-block"></span>
            <span className="text-slate-400">30</span>
          </span>
        </div>
        {/* Current RSI Value */}
        {currentRSI !== null && (
          <div className="ml-auto flex items-center gap-2">
            <span className="text-xs text-slate-500">Current:</span>
            <span className={`text-xs font-mono font-medium ${rsiStatusColor}`}>
              {currentRSI.toFixed(2)}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded ${
              rsiStatus === 'Overbought' ? 'bg-red-500/20 text-red-400' :
              rsiStatus === 'Oversold' ? 'bg-green-500/20 text-green-400' :
              'bg-slate-500/20 text-slate-400'
            }`}>
              {rsiStatus}
            </span>
          </div>
        )}
      </div>
      <div ref={chartContainerRef} className="w-full" />
    </div>
  );
}

export default RSIChart;
