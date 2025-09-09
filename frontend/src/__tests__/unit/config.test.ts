/**
 * Configuration Unit Tests
 * Tests for HFT configuration management
 */

import { hftConfig, configUtils } from '../../lib/config/hft-config';

describe('HFT Configuration', () => {
  describe('Configuration Loading', () => {
    test('should load configuration successfully', () => {
      expect(hftConfig).toBeDefined();
      expect(typeof hftConfig).toBe('object');
    });

    test('should have all required configuration sections', () => {
      expect(hftConfig.api).toBeDefined();
      expect(hftConfig.websocket).toBeDefined();
      expect(hftConfig.trading).toBeDefined();
      expect(hftConfig.performance).toBeDefined();
      expect(hftConfig.ui).toBeDefined();
      expect(hftConfig.development).toBeDefined();
    });
  });

  describe('API Configuration', () => {
    test('should have valid API configuration', () => {
      expect(hftConfig.api.baseUrl).toBeDefined();
      expect(typeof hftConfig.api.baseUrl).toBe('string');
      expect(hftConfig.api.timeout).toBeGreaterThan(0);
      expect(hftConfig.api.retryAttempts).toBeGreaterThanOrEqual(0);
      expect(hftConfig.api.retryDelay).toBeGreaterThan(0);
    });

    test('should generate correct API URLs', () => {
      const endpoint = '/test-endpoint';
      const fullUrl = configUtils.getApiUrl(endpoint);
      expect(fullUrl).toContain(hftConfig.api.baseUrl);
      expect(fullUrl).toContain(endpoint);
    });
  });

  describe('WebSocket Configuration', () => {
    test('should have valid WebSocket configuration', () => {
      expect(hftConfig.websocket.url).toBeDefined();
      expect(typeof hftConfig.websocket.url).toBe('string');
      expect(hftConfig.websocket.reconnectionAttempts).toBeGreaterThan(0);
      expect(hftConfig.websocket.heartbeatInterval).toBeGreaterThan(0);
    });

    test('should generate correct WebSocket URL', () => {
      const wsUrl = configUtils.getWebSocketUrl();
      expect(wsUrl).toBe(hftConfig.websocket.url);
    });
  });

  describe('Trading Configuration', () => {
    test('should have valid trading configuration', () => {
      expect(Array.isArray(hftConfig.trading.defaultSymbols)).toBe(true);
      expect(hftConfig.trading.maxPositionSize).toBeGreaterThan(0);
      expect(hftConfig.trading.maxDailyLoss).toBeGreaterThan(0);
      expect(hftConfig.trading.riskLimits).toBeDefined();
    });

    test('should have valid risk limits', () => {
      const riskLimits = configUtils.getRiskLimits();
      expect(riskLimits.maxDrawdown).toBeLessThanOrEqual(1);
      expect(riskLimits.maxLatencyMs).toBeGreaterThan(0);
      expect(riskLimits.maxSpreadBps).toBeGreaterThan(0);
    });
  });

  describe('Performance Configuration', () => {
    test('should have valid performance thresholds', () => {
      const thresholds = configUtils.getPerformanceThresholds();
      expect(thresholds.latency.warning).toBeLessThan(thresholds.latency.critical);
      expect(thresholds.throughput.ticksPerSecond).toBeGreaterThan(0);
      expect(thresholds.throughput.ordersPerSecond).toBeGreaterThan(0);
    });
  });

  describe('Configuration Utils', () => {
    test('should detect development mode correctly', () => {
      const isDev = configUtils.isDevelopment();
      expect(typeof isDev).toBe('boolean');
    });

    test('should detect production mode correctly', () => {
      const isProd = configUtils.isProduction();
      expect(typeof isProd).toBe('boolean');
    });

    test('should check feature flags correctly', () => {
      const animationsEnabled = configUtils.isFeatureEnabled('animations');
      expect(typeof animationsEnabled).toBe('boolean');
    });
  });
});

describe('Configuration Validation', () => {
  test('should validate API timeout values', () => {
    expect(hftConfig.api.timeout).toBeGreaterThanOrEqual(1000);
    expect(hftConfig.api.timeout).toBeLessThanOrEqual(60000);
  });

  test('should validate WebSocket configuration', () => {
    expect(hftConfig.websocket.reconnectionAttempts).toBeLessThanOrEqual(20);
    expect(hftConfig.websocket.reconnectionDelay).toBeGreaterThanOrEqual(500);
  });

  test('should validate trading limits', () => {
    expect(hftConfig.trading.riskLimits.maxDrawdown).toBeLessThanOrEqual(1);
    expect(hftConfig.trading.riskLimits.maxDrawdown).toBeGreaterThanOrEqual(0);
  });
});

describe('Environment-specific Configuration', () => {
  test('should have appropriate configuration for current environment', () => {
    // Test that configuration is appropriate for the current NODE_ENV
    if (process.env.NODE_ENV === 'production') {
      expect(hftConfig.development.enableDebugMode).toBe(false);
      expect(hftConfig.development.showErrorDetails).toBe(false);
    } else {
      // Development or test environment
      expect(hftConfig.development.logLevel).toBeDefined();
    }
  });

  test('should have valid URLs for current environment', () => {
    expect(hftConfig.api.baseUrl).toMatch(/^https?:\/\/.+/);
    expect(hftConfig.websocket.url).toMatch(/^wss?:\/\/.+/);
  });
});
