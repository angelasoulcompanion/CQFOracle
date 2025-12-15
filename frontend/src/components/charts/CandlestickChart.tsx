import { useEffect, useRef, useMemo } from 'react';
import {
  createChart,
  ColorType,
  CrosshairMode,
  CandlestickSeries,
  LineSeries,
  HistogramSeries,
} from 'lightweight-charts';
import type {
  IChartApi,
  ISeriesApi,
  CandlestickData,
  HistogramData,
  Time,
  LineData,
  SeriesMarker,
} from 'lightweight-charts';
import type { HistoricalBar } from '../../types/market';

interface CandlestickChartProps {
  data: HistoricalBar[];
  showVolume?: boolean;
  showSMA?: boolean;
  showMACD?: boolean;
  height?: number;
}

// Calculate EMA
function calculateEMA(data: number[], period: number): number[] {
  const ema: number[] = [];
  const multiplier = 2 / (period + 1);

  // Start with SMA for first period
  let sum = 0;
  for (let i = 0; i < period && i < data.length; i++) {
    sum += data[i];
  }
  ema[period - 1] = sum / period;

  // Calculate EMA for remaining data
  for (let i = period; i < data.length; i++) {
    ema[i] = (data[i] - ema[i - 1]) * multiplier + ema[i - 1];
  }

  return ema;
}

export function CandlestickChart({
  data,
  showVolume = true,
  showSMA = false,
  showMACD = true,
  height = 400,
}: CandlestickChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const macdContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const macdChartRef = useRef<IChartApi | null>(null);
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const sma20SeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const sma50SeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const macdLineSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const signalLineSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const macdHistogramSeriesRef = useRef<ISeriesApi<'Histogram'> | null>(null);

  // Transform data for lightweight-charts
  const chartDataResult = useMemo(() => {
    const candlestick: CandlestickData<Time>[] = [];
    const volume: HistogramData<Time>[] = [];
    const sma20: LineData<Time>[] = [];
    const sma50: LineData<Time>[] = [];
    const macdLine: LineData<Time>[] = [];
    const signalLine: LineData<Time>[] = [];
    const macdHistogram: HistogramData<Time>[] = [];
    const macdSignals: SeriesMarker<Time>[] = [];

    // Extract close prices for calculations
    const closePrices = data.map(bar => bar.close);

    // Calculate EMA 12 and EMA 26 for MACD
    const ema12 = calculateEMA(closePrices, 12);
    const ema26 = calculateEMA(closePrices, 26);

    // Calculate MACD line (EMA12 - EMA26)
    const macdValues: number[] = [];
    for (let i = 25; i < data.length; i++) {
      if (ema12[i] !== undefined && ema26[i] !== undefined) {
        macdValues[i] = ema12[i] - ema26[i];
      }
    }

    // Calculate Signal line (EMA9 of MACD)
    const macdFiltered = macdValues.filter(v => v !== undefined);
    const signalValues = calculateEMA(macdFiltered, 9);

    // Map signal values back to correct indices
    const signalMap: number[] = [];
    let signalIdx = 0;
    for (let i = 25; i < data.length; i++) {
      if (macdValues[i] !== undefined) {
        if (signalIdx >= 8 && signalValues[signalIdx] !== undefined) {
          signalMap[i] = signalValues[signalIdx];
        }
        signalIdx++;
      }
    }

    // Track previous MACD/Signal for crossover detection
    let prevMacd: number | undefined;
    let prevSignal: number | undefined;

    data.forEach((bar, index) => {
      const time = bar.date as Time;
      const isUp = bar.close >= bar.open;

      candlestick.push({
        time,
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
      });

      volume.push({
        time,
        value: bar.volume,
        color: isUp ? 'rgba(34, 197, 94, 0.5)' : 'rgba(239, 68, 68, 0.5)',
      });

      // Calculate SMA20
      if (showSMA && index >= 19) {
        const last20 = data.slice(index - 19, index + 1);
        const sma20Val = last20.reduce((sum, b) => sum + b.close, 0) / 20;
        sma20.push({ time, value: sma20Val });
      }

      // Calculate SMA50
      if (showSMA && index >= 49) {
        const last50 = data.slice(index - 49, index + 1);
        const sma50Val = last50.reduce((sum, b) => sum + b.close, 0) / 50;
        sma50.push({ time, value: sma50Val });
      }

      // MACD data
      if (showMACD && macdValues[index] !== undefined) {
        macdLine.push({ time, value: macdValues[index] });

        if (signalMap[index] !== undefined) {
          signalLine.push({ time, value: signalMap[index] });

          const histValue = macdValues[index] - signalMap[index];
          macdHistogram.push({
            time,
            value: histValue,
            color: histValue >= 0 ? 'rgba(34, 197, 94, 0.8)' : 'rgba(239, 68, 68, 0.8)',
          });

          // Detect Buy/Sell signals (MACD crossover)
          if (prevMacd !== undefined && prevSignal !== undefined) {
            // Buy signal: MACD crosses above Signal
            if (prevMacd <= prevSignal && macdValues[index] > signalMap[index]) {
              macdSignals.push({
                time,
                position: 'belowBar',
                color: '#22c55e',
                shape: 'arrowUp',
                text: 'BUY',
              });
            }
            // Sell signal: MACD crosses below Signal
            else if (prevMacd >= prevSignal && macdValues[index] < signalMap[index]) {
              macdSignals.push({
                time,
                position: 'aboveBar',
                color: '#ef4444',
                shape: 'arrowDown',
                text: 'SELL',
              });
            }
          }

          prevMacd = macdValues[index];
          prevSignal = signalMap[index];
        }
      }
    });

    return {
      candlestickData: candlestick,
      volumeData: volume,
      sma20Data: sma20,
      sma50Data: sma50,
      macdLineData: macdLine,
      signalLineData: signalLine,
      macdHistogramData: macdHistogram,
      macdSignals,
    };
  }, [data, showSMA, showMACD]);

  const {
    candlestickData,
    volumeData,
    sma20Data,
    sma50Data,
    macdLineData,
    signalLineData,
    macdHistogramData,
    macdSignals,
  } = chartDataResult;

  // Create main chart on mount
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
          bottom: showVolume ? 0.2 : 0.1,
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

    // Add candlestick series
    const candlestickSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#22c55e',
      downColor: '#ef4444',
      borderUpColor: '#22c55e',
      borderDownColor: '#ef4444',
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
    });
    candlestickSeriesRef.current = candlestickSeries;

    // Add volume series
    if (showVolume) {
      const volumeSeries = chart.addSeries(HistogramSeries, {
        priceFormat: {
          type: 'volume',
        },
        priceScaleId: '',
      });
      volumeSeries.priceScale().applyOptions({
        scaleMargins: {
          top: 0.85,
          bottom: 0,
        },
      });
      volumeSeriesRef.current = volumeSeries;
    }

    // Add SMA lines if enabled
    if (showSMA) {
      const sma20Series = chart.addSeries(LineSeries, {
        color: '#f59e0b',
        lineWidth: 2,
        title: 'SMA 20',
      });
      sma20SeriesRef.current = sma20Series;

      const sma50Series = chart.addSeries(LineSeries, {
        color: '#8b5cf6',
        lineWidth: 2,
        title: 'SMA 50',
      });
      sma50SeriesRef.current = sma50Series;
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
  }, [height, showVolume, showSMA]);

  // Create MACD chart
  useEffect(() => {
    if (!macdContainerRef.current || !showMACD) return;

    const macdChart = createChart(macdContainerRef.current, {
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
      },
      timeScale: {
        borderColor: '#475569',
        timeVisible: true,
        secondsVisible: false,
      },
      width: macdContainerRef.current.clientWidth,
      height: 150,
    });

    macdChartRef.current = macdChart;

    // Add MACD histogram
    const macdHistogramSeries = macdChart.addSeries(HistogramSeries, {
      priceFormat: {
        type: 'price',
        precision: 4,
        minMove: 0.0001,
      },
    });
    macdHistogramSeriesRef.current = macdHistogramSeries;

    // Add MACD line
    const macdLineSeries = macdChart.addSeries(LineSeries, {
      color: '#3b82f6',
      lineWidth: 2,
      title: 'MACD',
    });
    macdLineSeriesRef.current = macdLineSeries;

    // Add Signal line
    const signalLineSeries = macdChart.addSeries(LineSeries, {
      color: '#f97316',
      lineWidth: 2,
      title: 'Signal',
    });
    signalLineSeriesRef.current = signalLineSeries;

    // Handle resize
    const handleResize = () => {
      if (macdContainerRef.current && macdChartRef.current) {
        macdChartRef.current.applyOptions({
          width: macdContainerRef.current.clientWidth,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      macdChart.remove();
      macdChartRef.current = null;
    };
  }, [showMACD]);

  // Sync timescales between main and MACD charts
  useEffect(() => {
    if (!chartRef.current || !macdChartRef.current || !showMACD) return;

    const mainChart = chartRef.current;
    const macdChart = macdChartRef.current;

    // Sync from main to MACD
    mainChart.timeScale().subscribeVisibleLogicalRangeChange((range) => {
      if (range) {
        macdChart.timeScale().setVisibleLogicalRange(range);
      }
    });

    // Sync from MACD to main
    macdChart.timeScale().subscribeVisibleLogicalRangeChange((range) => {
      if (range) {
        mainChart.timeScale().setVisibleLogicalRange(range);
      }
    });
  }, [showMACD, candlestickData]);

  // Update main chart data when it changes
  useEffect(() => {
    if (candlestickSeriesRef.current && candlestickData.length > 0) {
      candlestickSeriesRef.current.setData(candlestickData);
    }

    if (volumeSeriesRef.current && volumeData.length > 0) {
      volumeSeriesRef.current.setData(volumeData);
    }

    if (sma20SeriesRef.current && sma20Data.length > 0) {
      sma20SeriesRef.current.setData(sma20Data);
    }

    if (sma50SeriesRef.current && sma50Data.length > 0) {
      sma50SeriesRef.current.setData(sma50Data);
    }

    // Fit content to view
    if (chartRef.current) {
      chartRef.current.timeScale().fitContent();
    }
  }, [candlestickData, volumeData, sma20Data, sma50Data]);

  // Update MACD chart data
  useEffect(() => {
    if (!showMACD) return;

    if (macdHistogramSeriesRef.current && macdHistogramData.length > 0) {
      macdHistogramSeriesRef.current.setData(macdHistogramData);
    }

    if (macdLineSeriesRef.current && macdLineData.length > 0) {
      macdLineSeriesRef.current.setData(macdLineData);
    }

    if (signalLineSeriesRef.current && signalLineData.length > 0) {
      signalLineSeriesRef.current.setData(signalLineData);
    }

    // Fit content to view
    if (macdChartRef.current) {
      macdChartRef.current.timeScale().fitContent();
    }
  }, [macdHistogramData, macdLineData, signalLineData, showMACD]);

  return (
    <div className="w-full">
      {/* Main Candlestick Chart */}
      <div ref={chartContainerRef} className="w-full" />

      {/* MACD Chart */}
      {showMACD && (
        <div className="mt-2 border-t border-slate-700 pt-2">
          <div className="flex items-center gap-4 mb-1 px-2">
            <span className="text-xs text-slate-400 font-medium">MACD (12, 26, 9)</span>
            <div className="flex items-center gap-3 text-xs">
              <span className="flex items-center gap-1">
                <span className="w-3 h-0.5 bg-blue-500 inline-block"></span>
                <span className="text-slate-400">MACD</span>
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-0.5 bg-orange-500 inline-block"></span>
                <span className="text-slate-400">Signal</span>
              </span>
              <span className="flex items-center gap-1">
                <span className="w-3 h-2 bg-green-500/80 inline-block"></span>
                <span className="text-slate-400">Histogram</span>
              </span>
            </div>
            {/* Recent Signals */}
            {macdSignals.length > 0 && (
              <div className="ml-auto flex items-center gap-2">
                <span className="text-xs text-slate-500">Recent Signals:</span>
                {macdSignals.slice(-5).reverse().map((signal, idx) => (
                  <span
                    key={idx}
                    className={`text-xs px-2 py-0.5 rounded ${
                      signal.text === 'BUY'
                        ? 'bg-green-500/20 text-green-400'
                        : 'bg-red-500/20 text-red-400'
                    }`}
                  >
                    {signal.text === 'BUY' ? '▲' : '▼'} {String(signal.time).slice(5)}
                  </span>
                ))}
              </div>
            )}
          </div>
          <div ref={macdContainerRef} className="w-full" />
        </div>
      )}
    </div>
  );
}

export default CandlestickChart;
