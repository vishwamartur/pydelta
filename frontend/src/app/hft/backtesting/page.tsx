/**
 * HFT Backtesting Interface
 * Comprehensive backtesting UI with strategy configuration and results
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQuery } from 'react-query';
import { 
  Play, 
  Square, 
  BarChart3, 
  Settings, 
  Upload,
  Download,
  TrendingUp,
  TrendingDown,
  Activity,
  Clock
} from 'lucide-react';
import { hftApi, HFTBacktestRequest, HFTTickData } from '@/lib/api/hft';
import { useBacktestingState, useHFTActions } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';

// Form validation schema
const backtestFormSchema = z.object({
  strategy_type: z.enum(['market_making', 'momentum', 'mean_reversion']),
  symbols: z.array(z.string()).min(1, 'At least one symbol is required'),
  initial_capital: z.number().min(1000, 'Minimum capital is $1,000'),
  maker_fee: z.number().min(0).max(100, 'Fee must be between 0-100 bps'),
  taker_fee: z.number().min(0).max(100, 'Fee must be between 0-100 bps'),
  parallel_processing: z.boolean(),
  num_workers: z.number().min(1).max(16),
  // Strategy-specific parameters
  spread_target: z.number().optional(),
  position_limit: z.number().optional(),
  lookback_ticks: z.number().optional(),
  lookback_period: z.number().optional(),
});

type BacktestFormData = z.infer<typeof backtestFormSchema>;

interface PerformanceMetricProps {
  label: string;
  value: string | number;
  change?: number;
  format?: 'number' | 'percentage' | 'currency' | 'time';
}

function PerformanceMetric({ label, value, change, format = 'number' }: PerformanceMetricProps) {
  const formatValue = (val: string | number) => {
    if (typeof val === 'string') return val;
    
    switch (format) {
      case 'percentage':
        return `${(val * 100).toFixed(2)}%`;
      case 'currency':
        return `$${val.toLocaleString()}`;
      case 'time':
        return `${val.toFixed(2)}ms`;
      default:
        return val.toLocaleString();
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400">{label}</p>
          <p className="text-xl font-bold text-gray-900 dark:text-white">
            {formatValue(value)}
          </p>
          {change !== undefined && (
            <div className={`flex items-center text-sm ${
              change >= 0 ? 'text-green-600' : 'text-red-600'
            }`}>
              {change >= 0 ? <TrendingUp className="h-4 w-4 mr-1" /> : <TrendingDown className="h-4 w-4 mr-1" />}
              {Math.abs(change).toFixed(2)}%
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function HFTBacktestingPage() {
  const [tickDataFile, setTickDataFile] = useState<File | null>(null);
  const [tickData, setTickData] = useState<HFTTickData[]>([]);
  const backtestingState = useBacktestingState();
  const { setBacetestingState } = useHFTActions();
  const { subscribe, unsubscribe } = useHFTWebSocket();

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isValid }
  } = useForm<BacktestFormData>({
    resolver: zodResolver(backtestFormSchema),
    defaultValues: {
      strategy_type: 'market_making',
      symbols: ['BTCUSDT'],
      initial_capital: 1000000,
      maker_fee: 0.5,
      taker_fee: 2.0,
      parallel_processing: true,
      num_workers: 4,
      spread_target: 0.001,
      position_limit: 1000,
      lookback_ticks: 100,
      lookback_period: 200,
    }
  });

  const selectedStrategy = watch('strategy_type');

  // Subscribe to backtest progress updates
  useEffect(() => {
    subscribe?.('backtest_progress');
    return () => unsubscribe?.('backtest_progress');
  }, [subscribe, unsubscribe]);

  // Run backtest mutation
  const runBacktestMutation = useMutation(
    (data: HFTBacktestRequest) => hftApi.backtesting.run(data),
    {
      onMutate: () => {
        setBacetestingState({ isRunning: true, progress: 0 });
      },
      onSuccess: (response) => {
        setBacetestingState({
          isRunning: false,
          progress: 100,
          currentBacktest: response.data,
          backtestHistory: [...backtestingState.backtestHistory, response.data]
        });
      },
      onError: (error) => {
        setBacetestingState({ isRunning: false, progress: 0 });
        console.error('Backtest failed:', error);
      }
    }
  );

  // Handle file upload for tick data
  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setTickDataFile(file);
    
    // Parse CSV file (simplified - in production, use a proper CSV parser)
    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result as string;
      const lines = text.split('\n').slice(1); // Skip header
      
      const parsedData: HFTTickData[] = lines
        .filter(line => line.trim())
        .map(line => {
          const [timestamp, symbol, price, size, side, bid_price, ask_price, bid_size, ask_size] = line.split(',');
          return {
            timestamp: parseFloat(timestamp),
            symbol: symbol.trim(),
            price: parseFloat(price),
            size: parseFloat(size),
            side: side.trim() as 'buy' | 'sell',
            bid_price: bid_price ? parseFloat(bid_price) : undefined,
            ask_price: ask_price ? parseFloat(ask_price) : undefined,
            bid_size: bid_size ? parseFloat(bid_size) : undefined,
            ask_size: ask_size ? parseFloat(ask_size) : undefined,
          };
        });
      
      setTickData(parsedData);
      setBacetestingState({ tickData: parsedData });
    };
    
    reader.readAsText(file);
  };

  // Generate sample tick data
  const generateSampleData = () => {
    const sampleData: HFTTickData[] = [];
    const basePrice = 50000;
    const startTime = Date.now() - 24 * 60 * 60 * 1000; // 24 hours ago
    
    for (let i = 0; i < 10000; i++) {
      const price = basePrice + (Math.random() - 0.5) * 1000;
      sampleData.push({
        timestamp: startTime + i * 1000, // 1 second intervals
        symbol: 'BTCUSDT',
        price,
        size: Math.random() * 10,
        side: Math.random() > 0.5 ? 'buy' : 'sell',
        bid_price: price - 0.5,
        ask_price: price + 0.5,
        bid_size: 100,
        ask_size: 100,
      });
    }
    
    setTickData(sampleData);
    setBacetestingState({ tickData: sampleData });
  };

  const onSubmit = (data: BacktestFormData) => {
    if (tickData.length === 0) {
      alert('Please upload tick data or generate sample data first');
      return;
    }

    const backtestRequest: HFTBacktestRequest = {
      strategy_type: data.strategy_type,
      symbols: data.symbols,
      start_date: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 30 days ago
      end_date: new Date().toISOString().split('T')[0], // today
      initial_capital: data.initial_capital,
      strategy_params: {
        spread_target: data.spread_target,
        position_limit: data.position_limit,
        lookback_ticks: data.lookback_ticks,
        lookback_period: data.lookback_period,
      },
      parameters: {
        spread_target: data.spread_target,
        position_limit: data.position_limit,
        lookback_ticks: data.lookback_ticks,
        lookback_period: data.lookback_period,
      },
      config: {
        initial_capital: data.initial_capital,
        maker_fee: data.maker_fee,
        taker_fee: data.taker_fee,
        parallel_processing: data.parallel_processing,
        num_workers: data.num_workers,
      },
      tick_data: tickData,
    };

    runBacktestMutation.mutate(backtestRequest);
  };

  const getStrategyParameters = () => {
    switch (selectedStrategy) {
      case 'market_making':
        return (
          <>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Spread Target (bps)
              </label>
              <input
                type="number"
                step="0.0001"
                {...register('spread_target', { valueAsNumber: true })}
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                Position Limit
              </label>
              <input
                type="number"
                {...register('position_limit', { valueAsNumber: true })}
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
              />
            </div>
          </>
        );
      case 'momentum':
        return (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Lookback Ticks
            </label>
            <input
              type="number"
              {...register('lookback_ticks', { valueAsNumber: true })}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
            />
          </div>
        );
      case 'mean_reversion':
        return (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Lookback Period
            </label>
            <input
              type="number"
              {...register('lookback_period', { valueAsNumber: true })}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
            />
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            HFT Backtesting
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Test and analyze high-frequency trading strategies
          </p>
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={generateSampleData}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-md flex items-center space-x-2"
          >
            <Activity className="h-4 w-4" />
            <span>Generate Sample Data</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Configuration Panel */}
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Backtest Configuration
            </h2>
            
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {/* Strategy Selection */}
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Strategy Type
                </label>
                <select
                  {...register('strategy_type')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                >
                  <option value="market_making">Market Making</option>
                  <option value="momentum">Momentum</option>
                  <option value="mean_reversion">Mean Reversion</option>
                </select>
              </div>

              {/* Symbols */}
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Symbols (comma-separated)
                </label>
                <input
                  type="text"
                  defaultValue="BTCUSDT"
                  onChange={(e) => setValue('symbols', e.target.value.split(',').map(s => s.trim()))}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
              </div>

              {/* Basic Configuration */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Initial Capital
                  </label>
                  <input
                    type="number"
                    {...register('initial_capital', { valueAsNumber: true })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Workers
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="16"
                    {...register('num_workers', { valueAsNumber: true })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Maker Fee (bps)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    {...register('maker_fee', { valueAsNumber: true })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Taker Fee (bps)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    {...register('taker_fee', { valueAsNumber: true })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  />
                </div>
              </div>

              {/* Strategy-specific parameters */}
              <div className="border-t border-gray-200 dark:border-gray-600 pt-4">
                <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                  Strategy Parameters
                </h3>
                <div className="space-y-3">
                  {getStrategyParameters()}
                </div>
              </div>

              {/* Parallel Processing */}
              <div className="flex items-center">
                <input
                  type="checkbox"
                  {...register('parallel_processing')}
                  className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                />
                <label className="ml-2 text-sm text-gray-700 dark:text-gray-300">
                  Enable parallel processing
                </label>
              </div>

              {/* Data Upload */}
              <div className="border-t border-gray-200 dark:border-gray-600 pt-4">
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Tick Data
                </label>
                <div className="flex items-center space-x-3">
                  <input
                    type="file"
                    accept=".csv"
                    onChange={handleFileUpload}
                    className="hidden"
                    id="tick-data-upload"
                  />
                  <label
                    htmlFor="tick-data-upload"
                    className="px-3 py-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-md cursor-pointer hover:bg-gray-200 dark:hover:bg-gray-600 flex items-center space-x-2"
                  >
                    <Upload className="h-4 w-4" />
                    <span>Upload CSV</span>
                  </label>
                  {tickData.length > 0 && (
                    <span className="text-sm text-green-600">
                      {tickData.length.toLocaleString()} ticks loaded
                    </span>
                  )}
                </div>
              </div>

              {/* Run Button */}
              <button
                type="submit"
                disabled={!isValid || backtestingState.isRunning || tickData.length === 0}
                className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-md flex items-center justify-center space-x-2"
              >
                {backtestingState.isRunning ? (
                  <>
                    <Square className="h-4 w-4" />
                    <span>Running... {backtestingState.progress}%</span>
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    <span>Run Backtest</span>
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-2">
          {backtestingState.currentBacktest ? (
            <div className="space-y-6">
              {/* Performance Metrics */}
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                  Backtest Results
                </h2>
                
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                  <PerformanceMetric
                    label="Total Return"
                    value={backtestingState.currentBacktest.performance?.total_return || backtestingState.currentBacktest.results?.total_return || 0}
                    format="percentage"
                  />
                  <PerformanceMetric
                    label="Sharpe Ratio"
                    value={backtestingState.currentBacktest.performance?.sharpe_ratio || backtestingState.currentBacktest.results?.sharpe_ratio || 0}
                  />
                  <PerformanceMetric
                    label="Max Drawdown"
                    value={backtestingState.currentBacktest.performance?.max_drawdown || backtestingState.currentBacktest.results?.max_drawdown || 0}
                    format="percentage"
                  />
                  <PerformanceMetric
                    label="Win Rate"
                    value={backtestingState.currentBacktest.performance?.win_rate || backtestingState.currentBacktest.results?.win_rate || 0}
                    format="percentage"
                  />
                </div>

                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                  <PerformanceMetric
                    label="Total Trades"
                    value={backtestingState.currentBacktest.performance?.total_trades || backtestingState.currentBacktest.results?.total_trades || 0}
                  />
                  <PerformanceMetric
                    label="Profit Factor"
                    value={backtestingState.currentBacktest.performance?.profit_factor || backtestingState.currentBacktest.results?.profit_factor || 0}
                  />
                  <PerformanceMetric
                    label="Avg Latency"
                    value={backtestingState.currentBacktest.performance?.avg_latency_us || backtestingState.currentBacktest.results?.avg_latency_us || 0}
                    format="time"
                  />
                  <PerformanceMetric
                    label="Throughput"
                    value={`${(backtestingState.currentBacktest.performance?.ticks_per_second || backtestingState.currentBacktest.results?.ticks_per_second || 0).toLocaleString()} tps`}
                  />
                </div>
              </div>

              {/* Additional Analysis */}
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                  Performance Analysis
                </h3>
                <div className="text-gray-600 dark:text-gray-400">
                  <p>Strategy: {backtestingState.currentBacktest.strategy_type || 'N/A'}</p>
                  <p>Symbols: {backtestingState.currentBacktest.symbols?.join(', ') || 'N/A'}</p>
                  <p>Ticks Processed: {(backtestingState.currentBacktest.performance?.ticks_processed || backtestingState.currentBacktest.results?.ticks_processed || 0).toLocaleString()}</p>
                  <p>Processing Speed: {(backtestingState.currentBacktest.performance?.ticks_per_second || backtestingState.currentBacktest.results?.ticks_per_second || 0).toLocaleString()} ticks/second</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-12 text-center">
              <BarChart3 className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                No Backtest Results
              </h3>
              <p className="text-gray-600 dark:text-gray-400">
                Configure your strategy and run a backtest to see results here.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
