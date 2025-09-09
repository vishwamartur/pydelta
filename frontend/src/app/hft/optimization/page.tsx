/**
 * HFT Strategy Optimization Dashboard
 * Genetic algorithm optimization interface with parameter configuration
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation } from 'react-query';
import { 
  Brain, 
  Play, 
  Square, 
  Plus, 
  Minus, 
  TrendingUp,
  BarChart3,
  Settings,
  Target,
  Zap,
  Activity
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ScatterChart, Scatter } from 'recharts';
import { hftApi, OptimizationRequest, OptimizationResult, WalkForwardResult, HFTTickData } from '@/lib/api/hft';
import { useOptimizationState, useHFTActions } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';

// Form validation schema
const optimizationFormSchema = z.object({
  strategy_type: z.enum(['market_making', 'momentum', 'mean_reversion']),
  symbols: z.array(z.string()).min(1),
  optimization_type: z.enum(['genetic', 'walk_forward']),
  population_size: z.number().min(10).max(200),
  generations: z.number().min(10).max(500),
  mutation_rate: z.number().min(0.01).max(0.5),
  crossover_rate: z.number().min(0.1).max(1.0),
  parameter_ranges: z.array(z.object({
    name: z.string(),
    min_value: z.number(),
    max_value: z.number(),
    is_integer: z.boolean(),
  })).min(1),
});

type OptimizationFormData = z.infer<typeof optimizationFormSchema>;

interface ParameterRangeProps {
  index: number;
  register: any;
  remove: (index: number) => void;
  strategyType: string;
}

function ParameterRangeInput({ index, register, remove, strategyType }: ParameterRangeProps) {
  const getParameterOptions = () => {
    switch (strategyType) {
      case 'market_making':
        return ['spread_target', 'position_limit', 'order_size', 'max_spread'];
      case 'momentum':
        return ['lookback_ticks', 'momentum_threshold', 'position_limit', 'min_volume'];
      case 'mean_reversion':
        return ['lookback_period', 'reversion_threshold', 'position_limit', 'volatility_filter'];
      default:
        return ['parameter'];
    }
  };

  return (
    <div className="grid grid-cols-6 gap-3 items-end">
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Parameter
        </label>
        <select
          {...register(`parameter_ranges.${index}.name`)}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
        >
          {getParameterOptions().map(param => (
            <option key={param} value={param}>{param}</option>
          ))}
        </select>
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Min Value
        </label>
        <input
          type="number"
          step="any"
          {...register(`parameter_ranges.${index}.min_value`, { valueAsNumber: true })}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
        />
      </div>
      
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          Max Value
        </label>
        <input
          type="number"
          step="any"
          {...register(`parameter_ranges.${index}.max_value`, { valueAsNumber: true })}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
        />
      </div>
      
      <div className="flex items-center">
        <input
          type="checkbox"
          {...register(`parameter_ranges.${index}.is_integer`)}
          className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
        />
        <label className="ml-2 text-sm text-gray-700 dark:text-gray-300">
          Integer
        </label>
      </div>
      
      <button
        type="button"
        onClick={() => remove(index)}
        className="px-3 py-2 bg-red-600 hover:bg-red-700 text-white rounded-md"
      >
        <Minus className="h-4 w-4" />
      </button>
    </div>
  );
}

export default function HFTOptimizationPage() {
  const [tickData, setTickData] = useState<HFTTickData[]>([]);
  const [optimizationResults, setOptimizationResults] = useState<OptimizationResult | null>(null);
  const [walkForwardResults, setWalkForwardResults] = useState<WalkForwardResult | null>(null);
  
  const optimizationState = useOptimizationState();
  const { setOptimizationState } = useHFTActions();
  const { subscribe, unsubscribe } = useHFTWebSocket();

  const {
    register,
    control,
    handleSubmit,
    watch,
    formState: { errors, isValid }
  } = useForm<OptimizationFormData>({
    resolver: zodResolver(optimizationFormSchema),
    defaultValues: {
      strategy_type: 'market_making',
      symbols: ['BTCUSDT'],
      optimization_type: 'genetic',
      population_size: 50,
      generations: 100,
      mutation_rate: 0.1,
      crossover_rate: 0.8,
      parameter_ranges: [
        { name: 'spread_target', min_value: 0.0001, max_value: 0.01, is_integer: false },
        { name: 'position_limit', min_value: 100, max_value: 1000, is_integer: true },
      ],
    }
  });

  const { fields, append, remove } = useFieldArray({
    control,
    name: 'parameter_ranges'
  });

  const selectedStrategy = watch('strategy_type');
  const optimizationType = watch('optimization_type');

  // Subscribe to optimization progress updates
  useEffect(() => {
    subscribe?.('optimization_progress');
    return () => unsubscribe?.('optimization_progress');
  }, [subscribe, unsubscribe]);

  // Generate sample tick data
  const generateSampleData = () => {
    const sampleData: HFTTickData[] = [];
    const basePrice = 50000;
    const startTime = Date.now() - 24 * 60 * 60 * 1000;
    
    for (let i = 0; i < 50000; i++) {
      const price = basePrice + (Math.random() - 0.5) * 2000;
      sampleData.push({
        timestamp: startTime + i * 500,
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
  };

  // Run genetic optimization
  const geneticOptimizationMutation = useMutation(
    (data: OptimizationRequest) => hftApi.optimization.genetic(data),
    {
      onMutate: () => {
        setOptimizationState({ isOptimizing: true, optimizationProgress: 0 });
      },
      onSuccess: (response) => {
        setOptimizationState({
          isOptimizing: false,
          optimizationProgress: 100,
          currentOptimization: response.data,
          optimizationHistory: [...optimizationState.optimizationHistory, response.data]
        });
        setOptimizationResults(response.data);
      },
      onError: (error) => {
        setOptimizationState({ isOptimizing: false, optimizationProgress: 0 });
        console.error('Optimization failed:', error);
      }
    }
  );

  // Run walk-forward analysis
  const walkForwardMutation = useMutation(
    (data: OptimizationRequest) => hftApi.optimization.walkForward(data),
    {
      onMutate: () => {
        setOptimizationState({ isOptimizing: true, optimizationProgress: 0 });
      },
      onSuccess: (response) => {
        setOptimizationState({
          isOptimizing: false,
          optimizationProgress: 100,
          currentOptimization: response.data,
        });
        setWalkForwardResults(response.data);
      },
      onError: (error) => {
        setOptimizationState({ isOptimizing: false, optimizationProgress: 0 });
        console.error('Walk-forward analysis failed:', error);
      }
    }
  );

  const onSubmit = (data: OptimizationFormData) => {
    if (tickData.length === 0) {
      alert('Please generate sample data first');
      return;
    }

    const optimizationRequest: OptimizationRequest = {
      strategy_type: data.strategy_type,
      symbols: data.symbols,
      parameter_ranges: data.parameter_ranges.reduce((acc, range) => {
        acc[range.name] = {
          name: range.name,
          min_value: range.min_value,
          max_value: range.max_value,
          is_integer: range.is_integer,
        };
        return acc;
      }, {} as Record<string, any>),
      optimization_config: {
        population_size: data.population_size,
        generations: data.generations,
        mutation_rate: data.mutation_rate,
        crossover_rate: data.crossover_rate,
        parallel_processing: true,
      },
      tick_data: tickData,
    };

    if (data.optimization_type === 'genetic') {
      geneticOptimizationMutation.mutate(optimizationRequest);
    } else {
      walkForwardMutation.mutate(optimizationRequest);
    }
  };

  const addParameterRange = () => {
    const defaultParams = {
      market_making: { name: 'order_size', min_value: 10, max_value: 100, is_integer: true },
      momentum: { name: 'momentum_threshold', min_value: 0.001, max_value: 0.01, is_integer: false },
      mean_reversion: { name: 'reversion_threshold', min_value: 0.5, max_value: 2.0, is_integer: false },
    };
    
    append(defaultParams[selectedStrategy] || { name: 'parameter', min_value: 0, max_value: 1, is_integer: false });
  };

  // Generate convergence chart data
  const getConvergenceData = () => {
    if (!optimizationResults?.optimization_result?.convergence_data) return [];
    
    return optimizationResults.optimization_result.convergence_data.map((point: any, index: number) => ({
      generation: index + 1,
      best_fitness: point.best_fitness,
      avg_fitness: point.avg_fitness,
    }));
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Strategy Optimization
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Genetic algorithm optimization and walk-forward analysis
          </p>
        </div>
        
        <button
          onClick={generateSampleData}
          className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-md flex items-center space-x-2"
        >
          <Activity className="h-4 w-4" />
          <span>Generate Sample Data</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Configuration Panel */}
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Optimization Configuration
            </h2>
            
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {/* Strategy and Optimization Type */}
              <div className="grid grid-cols-1 gap-3">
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
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Optimization Type
                  </label>
                  <select
                    {...register('optimization_type')}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  >
                    <option value="genetic">Genetic Algorithm</option>
                    <option value="walk_forward">Walk-Forward Analysis</option>
                  </select>
                </div>
              </div>

              {/* Genetic Algorithm Parameters */}
              {optimizationType === 'genetic' && (
                <div className="border-t border-gray-200 dark:border-gray-600 pt-4">
                  <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                    Genetic Algorithm Settings
                  </h3>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        Population Size
                      </label>
                      <input
                        type="number"
                        min="10"
                        max="200"
                        {...register('population_size', { valueAsNumber: true })}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        Generations
                      </label>
                      <input
                        type="number"
                        min="10"
                        max="500"
                        {...register('generations', { valueAsNumber: true })}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        Mutation Rate
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        min="0.01"
                        max="0.5"
                        {...register('mutation_rate', { valueAsNumber: true })}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        Crossover Rate
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        min="0.1"
                        max="1.0"
                        {...register('crossover_rate', { valueAsNumber: true })}
                        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                      />
                    </div>
                  </div>
                </div>
              )}

              {/* Parameter Ranges */}
              <div className="border-t border-gray-200 dark:border-gray-600 pt-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Parameter Ranges
                  </h3>
                  <button
                    type="button"
                    onClick={addParameterRange}
                    className="px-2 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-sm flex items-center space-x-1"
                  >
                    <Plus className="h-3 w-3" />
                    <span>Add</span>
                  </button>
                </div>
                
                <div className="space-y-3">
                  {fields.map((field, index) => (
                    <ParameterRangeInput
                      key={field.id}
                      index={index}
                      register={register}
                      remove={remove}
                      strategyType={selectedStrategy}
                    />
                  ))}
                </div>
              </div>

              {/* Data Status */}
              <div className="border-t border-gray-200 dark:border-gray-600 pt-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    Tick Data
                  </span>
                  <span className={`text-sm font-medium ${
                    tickData.length > 0 ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {tickData.length > 0 ? `${tickData.length.toLocaleString()} ticks` : 'No data'}
                  </span>
                </div>
              </div>

              {/* Run Button */}
              <button
                type="submit"
                disabled={!isValid || optimizationState.isOptimizing || tickData.length === 0}
                className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-md flex items-center justify-center space-x-2"
              >
                {optimizationState.isOptimizing ? (
                  <>
                    <Square className="h-4 w-4" />
                    <span>Running... {optimizationState.optimizationProgress}%</span>
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    <span>Start Optimization</span>
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-2">
          {optimizationResults || walkForwardResults ? (
            <div className="space-y-6">
              {/* Best Parameters */}
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                  Optimization Results
                </h2>
                
                {optimizationResults && (
                  <div>
                    <h3 className="text-md font-medium text-gray-900 dark:text-white mb-3">
                      Best Parameters
                    </h3>
                    <div className="grid grid-cols-2 gap-4">
                      {Object.entries(optimizationResults.optimization_result.best_individual.parameters).map(([key, value]) => (
                        <div key={key} className="flex justify-between">
                          <span className="text-gray-600 dark:text-gray-400">{key}:</span>
                          <span className="font-medium text-gray-900 dark:text-white">
                            {typeof value === 'number' ? value.toFixed(4) : value}
                          </span>
                        </div>
                      ))}
                    </div>
                    <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
                      <div className="flex items-center space-x-2">
                        <Target className="h-5 w-5 text-green-600" />
                        <span className="font-medium text-green-800 dark:text-green-200">
                          Best Fitness: {optimizationResults.optimization_result.best_individual.fitness.toFixed(4)}
                        </span>
                      </div>
                    </div>
                  </div>
                )}

                {walkForwardResults && (
                  <div>
                    <h3 className="text-md font-medium text-gray-900 dark:text-white mb-3">
                      Walk-Forward Analysis
                    </h3>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                          In-Sample Performance
                        </h4>
                        <div className="space-y-1">
                          {Object.entries(walkForwardResults.walk_forward_result.in_sample_performance).map(([key, value]) => (
                            <div key={key} className="flex justify-between text-sm">
                              <span className="text-gray-600 dark:text-gray-400">{key}:</span>
                              <span className="font-medium text-gray-900 dark:text-white">
                                {typeof value === 'number' ? value.toFixed(4) : value}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                      <div>
                        <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                          Out-of-Sample Performance
                        </h4>
                        <div className="space-y-1">
                          {Object.entries(walkForwardResults.walk_forward_result.out_of_sample_performance).map(([key, value]) => (
                            <div key={key} className="flex justify-between text-sm">
                              <span className="text-gray-600 dark:text-gray-400">{key}:</span>
                              <span className="font-medium text-gray-900 dark:text-white">
                                {typeof value === 'number' ? value.toFixed(4) : value}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                      <div className="flex items-center space-x-2">
                        <BarChart3 className="h-5 w-5 text-blue-600" />
                        <span className="font-medium text-blue-800 dark:text-blue-200">
                          Overfitting Score: {walkForwardResults.walk_forward_result.overfitting_score.toFixed(4)}
                        </span>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Convergence Chart */}
              {optimizationResults && getConvergenceData().length > 0 && (
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                    Optimization Convergence
                  </h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={getConvergenceData()}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="generation" />
                        <YAxis />
                        <Tooltip />
                        <Line 
                          type="monotone" 
                          dataKey="best_fitness" 
                          stroke="#2563eb" 
                          strokeWidth={2}
                          name="Best Fitness"
                        />
                        <Line 
                          type="monotone" 
                          dataKey="avg_fitness" 
                          stroke="#64748b" 
                          strokeWidth={1}
                          name="Average Fitness"
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-12 text-center">
              <Brain className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                No Optimization Results
              </h3>
              <p className="text-gray-600 dark:text-gray-400">
                Configure parameters and run optimization to see results here.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
