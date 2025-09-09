/**
 * HFT API Integration Tests
 * Tests for HFT API client functionality
 */

import { hftApi, HFTBacktestRequest, OptimizationRequest, RiskLimits } from '@/lib/api/hft';

// Mock fetch for testing
global.fetch = jest.fn();

const mockFetch = fetch as jest.MockedFunction<typeof fetch>;

describe('HFT API Client', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });

  describe('Backtesting API', () => {
    it('should run backtest with correct parameters', async () => {
      const mockResponse = {
        success: true,
        data: {
          backtest_id: 'test-123',
          status: 'running',
          progress: 0,
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const backtestRequest: HFTBacktestRequest = {
        strategy_type: 'market_making',
        symbols: ['BTCUSDT'],
        start_date: '2024-01-01',
        end_date: '2024-01-31',
        initial_capital: 100000,
        strategy_params: {
          spread_target: 0.001,
          position_limit: 1000,
          order_size: 100,
        },
        tick_data: [],
      };

      const result = await hftApi.backtesting.run(backtestRequest);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/backtesting/run'),
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Content-Type': 'application/json',
          }),
          body: JSON.stringify(backtestRequest),
        })
      );

      expect(result.data.backtest_id).toBe('test-123');
      expect(result.data.status).toBe('running');
    });

    it('should get backtest results', async () => {
      const mockResults = {
        success: true,
        data: {
          backtest_id: 'test-123',
          status: 'completed',
          results: {
            total_return: 0.15,
            sharpe_ratio: 1.8,
            max_drawdown: 0.05,
            total_trades: 1250,
          },
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResults,
      } as Response);

      const result = await hftApi.backtesting.getResults('test-123');

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/backtesting/results/test-123'),
        expect.objectContaining({
          method: 'GET',
        })
      );

      expect(result.data.results?.total_return).toBe(0.15);
      expect(result.data.results?.sharpe_ratio).toBe(1.8);
    });
  });

  describe('Optimization API', () => {
    it('should run genetic optimization', async () => {
      const mockResponse = {
        success: true,
        data: {
          optimization_id: 'opt-456',
          status: 'running',
          progress: 0,
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const optimizationRequest: OptimizationRequest = {
        strategy_type: 'momentum',
        symbols: ['ETHUSDT'],
        parameter_ranges: {
          lookback_ticks: {
            name: 'lookback_ticks',
            min_value: 10,
            max_value: 100,
            is_integer: true,
          },
          momentum_threshold: {
            name: 'momentum_threshold',
            min_value: 0.001,
            max_value: 0.01,
            is_integer: false,
          },
        },
        optimization_config: {
          population_size: 50,
          generations: 100,
          mutation_rate: 0.1,
          crossover_rate: 0.8,
          parallel_processing: true,
        },
        tick_data: [],
      };

      const result = await hftApi.optimization.genetic(optimizationRequest);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/optimization/genetic'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(optimizationRequest),
        })
      );

      expect(result.data.optimization_id).toBe('opt-456');
    });

    it('should run walk-forward analysis', async () => {
      const mockResponse = {
        success: true,
        data: {
          optimization_id: 'wf-789',
          status: 'running',
          progress: 0,
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const optimizationRequest: OptimizationRequest = {
        strategy_type: 'mean_reversion',
        symbols: ['ADAUSDT'],
        parameter_ranges: {
          lookback_period: {
            name: 'lookback_period',
            min_value: 20,
            max_value: 200,
            is_integer: true,
          },
        },
        optimization_config: {
          population_size: 30,
          generations: 50,
          mutation_rate: 0.15,
          crossover_rate: 0.7,
          parallel_processing: true,
        },
        tick_data: [],
      };

      const result = await hftApi.optimization.walkForward(optimizationRequest);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/optimization/walk-forward'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(optimizationRequest),
        })
      );

      expect(result.data.optimization_id).toBe('wf-789');
    });
  });

  describe('Risk Management API', () => {
    it('should configure risk limits', async () => {
      const mockResponse = {
        success: true,
        data: {
          message: 'Risk limits configured successfully',
          current_limits: {
            max_position_size: 100000,
            max_daily_loss: 10000,
            max_drawdown: 0.05,
            max_latency_ms: 100,
            max_spread_bps: 50,
          },
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const riskLimits: RiskLimits = {
        max_position_size: 100000,
        max_daily_loss: 10000,
        max_drawdown: 0.05,
        max_latency_ms: 100,
        max_spread_bps: 50,
      };

      const result = await hftApi.risk.configure(riskLimits);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/risk/configure'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(riskLimits),
        })
      );

      expect(result.data.current_limits.max_position_size).toBe(100000);
    });

    it('should get risk status', async () => {
      const mockResponse = {
        success: true,
        data: {
          risk_status: {
            risk_level: 'LOW',
            daily_pnl: 2500,
            current_drawdown: 0.02,
            current_positions: {
              BTCUSDT: { value: 50000, side: 'long' },
            },
          },
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const result = await hftApi.risk.getStatus();

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/risk/status'),
        expect.objectContaining({
          method: 'GET',
        })
      );

      expect(result.data.risk_status.risk_level).toBe('LOW');
      expect(result.data.risk_status.daily_pnl).toBe(2500);
    });
  });

  describe('Exchange API', () => {
    it('should connect to exchange', async () => {
      const mockResponse = {
        success: true,
        data: {
          exchange_name: 'binance',
          status: 'connected',
          sandbox: true,
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const connectionRequest = {
        exchange_type: 'binance' as const,
        api_key: 'test-key',
        api_secret: 'test-secret',
        sandbox: true,
      };

      const result = await hftApi.exchange.connect(connectionRequest);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/exchange/connect'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(connectionRequest),
        })
      );

      expect(result.data.exchange_name).toBe('binance');
      expect(result.data.status).toBe('connected');
    });

    it('should place order', async () => {
      const mockResponse = {
        success: true,
        data: {
          order: {
            id: 'order-123',
            symbol: 'BTCUSDT',
            side: 'buy',
            quantity: 0.001,
            price: 50000,
            status: 'pending',
          },
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const orderRequest = {
        exchange: 'binance',
        symbol: 'BTCUSDT',
        side: 'buy' as const,
        quantity: 0.001,
        order_type: 'limit' as const,
        price: 50000,
      };

      const result = await hftApi.exchange.placeOrder(orderRequest);

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/exchange/orders'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(orderRequest),
        })
      );

      expect(result.data.order.id).toBe('order-123');
      expect(result.data.order.symbol).toBe('BTCUSDT');
    });
  });

  describe('System API', () => {
    it('should get system status', async () => {
      const mockResponse = {
        success: true,
        data: {
          system_status: 'running',
          uptime: 3600,
          market_data_engine: {
            is_running: true,
            performance: {
              ticks_per_second: 75000,
              messages_per_second: 1250,
              avg_processing_time_us: 25.3,
            },
          },
          execution_engine: {
            is_running: true,
            performance: {
              active_orders: 12,
              avg_execution_time_ms: 2.15,
            },
          },
          strategy_engine: {
            is_running: true,
            statistics: {
              active_strategies: 3,
              signals_generated: 847,
            },
          },
          system_metrics: {
            cpu_usage: 45.2,
            memory_usage: 62.8,
            disk_usage: 35.1,
          },
          latency_stats: {
            avg_latency_ms: 0.85,
            p95_latency_ms: 2.1,
            p99_latency_ms: 4.8,
          },
        },
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const result = await hftApi.system.getStatus();

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/hft/system/status'),
        expect.objectContaining({
          method: 'GET',
        })
      );

      expect(result.data.system_status).toBe('running');
      expect(result.data.market_data_engine.is_running).toBe(true);
      expect(result.data.latency_stats.avg_latency_ms).toBe(0.85);
    });
  });

  describe('Error Handling', () => {
    it('should handle API errors gracefully', async () => {
      const mockErrorResponse = {
        ok: false,
        status: 400,
        json: async () => ({
          success: false,
          error: 'Invalid request parameters',
        }),
      };

      mockFetch.mockResolvedValueOnce(mockErrorResponse as Response);

      await expect(hftApi.system.getStatus()).rejects.toThrow();
    });

    it('should handle network errors', async () => {
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      await expect(hftApi.system.getStatus()).rejects.toThrow('Network error');
    });
  });
});
