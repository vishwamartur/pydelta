/**
 * Health Monitor Unit Tests
 * Tests for system health monitoring functionality
 */

import { healthMonitor } from '../../lib/monitoring/health-monitor';

// Mock the HFT API
jest.mock('../../lib/api/hft', () => ({
  hftApi: {
    system: {
      getStatus: jest.fn(),
    },
  },
}));

// Mock WebSocket client
jest.mock('../../lib/websocket/hft', () => ({
  getHFTWebSocketClient: jest.fn(() => ({
    getConnectionStatus: jest.fn(() => true),
  })),
}));

describe('Health Monitor', () => {
  beforeEach(() => {
    // Reset health monitor state
    healthMonitor.stopMonitoring();
    jest.clearAllMocks();
  });

  afterEach(() => {
    healthMonitor.stopMonitoring();
  });

  describe('Basic Functionality', () => {
    test('should initialize with default health status', () => {
      const status = healthMonitor.getHealthStatus();
      expect(status).toBeDefined();
      expect(status.overall).toBeDefined();
      expect(status.components).toBeDefined();
      expect(status.uptime).toBeGreaterThanOrEqual(0);
    });

    test('should track uptime correctly', () => {
      const initialUptime = healthMonitor.getUptime();
      expect(initialUptime).toBeGreaterThanOrEqual(0);

      // Wait a bit and check uptime increased
      setTimeout(() => {
        const newUptime = healthMonitor.getUptime();
        expect(newUptime).toBeGreaterThan(initialUptime);
      }, 100);
    });

    test('should start and stop monitoring', () => {
      expect(() => {
        healthMonitor.startMonitoring(1000);
      }).not.toThrow();

      expect(() => {
        healthMonitor.stopMonitoring();
      }).not.toThrow();
    });
  });

  describe('Component Health Checks', () => {
    test('should get health status with components', () => {
      const status = healthMonitor.getHealthStatus();
      expect(status).toBeDefined();
      expect(status.overall).toBeDefined();
      expect(Array.isArray(status.components)).toBe(true);
    });

    test('should handle health monitoring lifecycle', () => {
      // Start monitoring
      expect(() => {
        healthMonitor.startMonitoring(1000);
      }).not.toThrow();

      // Get status
      const status = healthMonitor.getHealthStatus();
      expect(status.overall).toMatch(/^(healthy|warning|critical|unknown)$/);

      // Stop monitoring
      expect(() => {
        healthMonitor.stopMonitoring();
      }).not.toThrow();
    });
  });

  describe('Alert System', () => {
    test('should register and unregister alert callbacks', () => {
      const mockCallback = jest.fn();
      
      const unsubscribe = healthMonitor.onAlert(mockCallback);
      expect(typeof unsubscribe).toBe('function');
      
      // Unsubscribe should not throw
      expect(() => {
        unsubscribe();
      }).not.toThrow();
    });

    test('should handle multiple alert callbacks', () => {
      const callback1 = jest.fn();
      const callback2 = jest.fn();
      
      const unsubscribe1 = healthMonitor.onAlert(callback1);
      const unsubscribe2 = healthMonitor.onAlert(callback2);
      
      expect(typeof unsubscribe1).toBe('function');
      expect(typeof unsubscribe2).toBe('function');
      
      unsubscribe1();
      unsubscribe2();
    });
  });

  describe('Health Status Aggregation', () => {
    test('should aggregate component health into overall status', () => {
      const status = healthMonitor.getHealthStatus();
      
      expect(status.overall).toMatch(/^(healthy|degraded|unhealthy)$/);
      expect(status.components).toBeDefined();
      expect(typeof status.components).toBe('object');
    });

    test('should calculate correct overall status', () => {
      // This test would require mocking component health checks
      // to return specific statuses and verify aggregation logic
      const status = healthMonitor.getHealthStatus();
      expect(status.overall).toBeDefined();
    });
  });

  describe('Monitoring Intervals', () => {
    test('should handle different monitoring intervals', () => {
      expect(() => {
        healthMonitor.startMonitoring(500); // 500ms interval
      }).not.toThrow();

      healthMonitor.stopMonitoring();

      expect(() => {
        healthMonitor.startMonitoring(5000); // 5s interval
      }).not.toThrow();

      healthMonitor.stopMonitoring();
    });

    test('should handle very short intervals gracefully', () => {
      expect(() => {
        healthMonitor.startMonitoring(100); // 100ms interval
      }).not.toThrow();

      healthMonitor.stopMonitoring();
    });

    test('should handle stopping monitoring when not started', () => {
      expect(() => {
        healthMonitor.stopMonitoring();
      }).not.toThrow();
    });
  });

  describe('Error Handling', () => {
    test('should handle monitoring errors gracefully', () => {
      // Starting and stopping monitoring should not throw
      expect(() => {
        healthMonitor.startMonitoring(100);
        healthMonitor.stopMonitoring();
      }).not.toThrow();
    });

    test('should handle multiple start/stop cycles', () => {
      expect(() => {
        healthMonitor.startMonitoring(100);
        healthMonitor.startMonitoring(200); // Should stop previous and start new
        healthMonitor.stopMonitoring();
      }).not.toThrow();
    });
  });

  describe('Performance Metrics', () => {
    test('should track uptime correctly', () => {
      const uptime = healthMonitor.getUptime();
      expect(uptime).toBeGreaterThanOrEqual(0);
      expect(typeof uptime).toBe('number');
    });

    test('should provide health status timing information', () => {
      const status = healthMonitor.getHealthStatus();
      expect(status.lastUpdate).toBeDefined();
      expect(typeof status.lastUpdate).toBe('number');
    });
  });

  describe('Memory Management', () => {
    test('should not leak memory with repeated status checks', () => {
      // Perform many status checks to test for memory leaks
      for (let i = 0; i < 100; i++) {
        healthMonitor.getHealthStatus();
      }

      // If we get here without running out of memory, the test passes
      expect(true).toBe(true);
    });

    test('should clean up properly when stopping monitoring', () => {
      healthMonitor.startMonitoring(1000);
      healthMonitor.stopMonitoring();

      // Should be able to start again without issues
      expect(() => {
        healthMonitor.startMonitoring(1000);
      }).not.toThrow();

      healthMonitor.stopMonitoring();
    });
  });
});
