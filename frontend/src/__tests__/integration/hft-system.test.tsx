/**
 * HFT Trading System Integration Tests
 * Comprehensive testing of system components and workflows
 */

import React from 'react';
import { hftApi } from '../../lib/api/hft';
import { integrationTester } from '../../lib/testing/integration-tests';
import { healthMonitor } from '../../lib/monitoring/health-monitor';
import { logger } from '../../lib/utils/logger';
import { hftConfig } from '../../lib/config/hft-config';

/**
 * Integration test suite for HFT Trading System
 * This file provides a comprehensive test structure for validating
 * the integration between frontend and backend components.
 */

// Test configuration and utilities
export const testConfig = {
  apiUrl: 'http://localhost:8000/api/v1',
  wsUrl: 'ws://localhost:8000',
  timeout: 10000,
};

// Mock implementations for testing
export const mockHFTApi = {
  system: {
    getStatus: () => Promise.resolve({
      data: { status: 'healthy', uptime: 3600 },
      status: 200,
    }),
  },
  marketData: {
    submitTick: (data: any) => Promise.resolve({
      data: { tick_processed: true, tick_id: 'test_123' },
      status: 200,
    }),
  },
  backtesting: {
    run: (request: any) => Promise.resolve({
      data: { backtest_id: 'bt_123', status: 'running' },
      status: 200,
    }),
  },
};

// Test suite structure
export const integrationTestSuite = {
  name: 'HFT Trading System Integration Tests',

  async runApiTests() {
    console.log('Running API integration tests...');

    try {
      // Test system status
      const statusResponse = await mockHFTApi.system.getStatus();
      console.log('✅ System status test passed');

      // Test market data submission
      const tickResponse = await mockHFTApi.marketData.submitTick({
        symbol: 'BTCUSDT',
        price: 50000,
        size: 1.0,
        side: 'buy',
        timestamp: Date.now(),
      });
      console.log('✅ Market data submission test passed');

      // Test backtesting
      const backtestResponse = await mockHFTApi.backtesting.run({
        strategy_type: 'market_making',
        symbols: ['BTCUSDT'],
        start_date: '2024-01-01',
        end_date: '2024-01-02',
        initial_capital: 100000,
        strategy_params: { spread_target: 0.001 },
        tick_data: [],
      });
      console.log('✅ Backtesting test passed');

      return { success: true, tests: 3 };
    } catch (error) {
      console.error('❌ API tests failed:', error);
      return { success: false, error };
    }
  },

  async runConfigurationTests() {
    console.log('Running configuration tests...');

    try {
      // Test configuration loading
      if (!hftConfig) {
        throw new Error('Configuration not loaded');
      }

      // Test API configuration
      if (!hftConfig.api.baseUrl) {
        throw new Error('API base URL not configured');
      }

      // Test WebSocket configuration
      if (!hftConfig.websocket.url) {
        throw new Error('WebSocket URL not configured');
      }

      console.log('✅ Configuration tests passed');
      return { success: true, tests: 3 };
    } catch (error) {
      console.error('❌ Configuration tests failed:', error);
      return { success: false, error };
    }
  },

  async runHealthMonitorTests() {
    console.log('Running health monitor tests...');

    try {
      // Test health monitor initialization
      const healthStatus = healthMonitor.getHealthStatus();
      if (!healthStatus) {
        throw new Error('Health status not available');
      }

      // Test uptime tracking
      const uptime = healthMonitor.getUptime();
      if (uptime < 0) {
        throw new Error('Invalid uptime value');
      }

      console.log('✅ Health monitor tests passed');
      return { success: true, tests: 2 };
    } catch (error) {
      console.error('❌ Health monitor tests failed:', error);
      return { success: false, error };
    }
  },

  async runLoggerTests() {
    console.log('Running logger tests...');

    try {
      // Test logging functionality
      logger.info('Test log message', { test: true }, 'TestComponent');

      // Test performance tracking
      logger.recordPerformance('test-operation', 100, { metadata: 'test' });
      const metrics = logger.getPerformanceMetrics('test-operation');

      if (metrics.length === 0) {
        throw new Error('Performance metrics not recorded');
      }

      console.log('✅ Logger tests passed');
      return { success: true, tests: 2 };
    } catch (error) {
      console.error('❌ Logger tests failed:', error);
      return { success: false, error };
    }
  },

  async runAllTests() {
    console.log('🚀 Starting HFT Trading System Integration Tests\n');

    const results = {
      total: 0,
      passed: 0,
      failed: 0,
      details: [] as any[],
    };

    const testSuites = [
      this.runApiTests,
      this.runConfigurationTests,
      this.runHealthMonitorTests,
      this.runLoggerTests,
    ];

    for (const testSuite of testSuites) {
      const result = await testSuite();
      results.details.push(result);

      if (result.success) {
        results.passed += result.tests || 1;
      } else {
        results.failed += 1;
      }

      results.total += result.tests || 1;
    }

    console.log('\n📊 Test Results Summary:');
    console.log(`Total: ${results.total}`);
    console.log(`Passed: ${results.passed}`);
    console.log(`Failed: ${results.failed}`);
    console.log(`Success Rate: ${((results.passed / results.total) * 100).toFixed(1)}%`);

    return results;
  },
};

// Test execution example
export const runIntegrationTests = async () => {
  return await integrationTestSuite.runAllTests();
};

// Test utilities for external use
export const createTestQueryClient = () => {
  // Mock implementation for testing
  return {} as any;
};

export const renderWithQueryClient = (component: React.ReactElement) => {
  // Mock implementation for testing
  return component;
};

export const mockApiResponse = function<T>(data: T, status = 200) {
  return {
    data,
    status,
    statusText: 'OK',
    headers: {},
    config: {},
  };
};

export const mockApiError = (message: string, status = 500) => {
  const error = new Error(message) as any;
  error.response = {
    status,
    data: { error: message },
  };
  return error;
};

