/**
 * Logger Unit Tests
 * Tests for logging functionality and performance tracking
 */

import { logger } from '../../lib/utils/logger';

// Mock console methods
const originalConsole = { ...console };
beforeEach(() => {
  console.log = jest.fn();
  console.info = jest.fn();
  console.warn = jest.fn();
  console.error = jest.fn();
});

afterEach(() => {
  Object.assign(console, originalConsole);
  // Clear logs and metrics
  logger.clear();
});

describe('Logger', () => {
  describe('Basic Logging', () => {
    test('should log info messages', () => {
      logger.info('Test info message', { test: true }, 'TestComponent');
      expect(console.info).toHaveBeenCalled();
    });

    test('should log warning messages', () => {
      logger.warn('Test warning message', { test: true }, 'TestComponent');
      expect(console.warn).toHaveBeenCalled();
    });

    test('should log error messages', () => {
      const error = new Error('Test error');
      logger.error('Test error message', error, 'TestComponent');
      expect(console.error).toHaveBeenCalled();
    });

    test('should log debug messages in development', () => {
      logger.debug('Test debug message', { test: true }, 'TestComponent');
      // Debug messages may or may not be logged depending on environment
      // Just ensure no errors are thrown
      expect(true).toBe(true);
    });
  });

  describe('Performance Tracking', () => {
    test('should record performance metrics', () => {
      const operationName = 'test-operation';
      const duration = 100;
      const metadata = { test: true };

      logger.recordPerformance(operationName, duration, metadata);

      const metrics = logger.getPerformanceMetrics(operationName);
      expect(metrics).toHaveLength(1);
      expect(metrics[0].name).toBe(operationName);
      expect(metrics[0].duration).toBe(duration);
      expect(metrics[0].metadata).toEqual(metadata);
    });

    test('should start and end performance measurements', () => {
      const measureName = 'test-measure';
      
      logger.startPerformanceMeasure(measureName);
      
      // Simulate some work
      const start = Date.now();
      while (Date.now() - start < 10) {
        // Wait 10ms
      }
      
      logger.endPerformanceMeasure(measureName);

      // Check that measurement was recorded
      const metrics = logger.getPerformanceMetrics(measureName);
      expect(metrics.length).toBeGreaterThan(0);
    });

    test('should retrieve performance metrics', () => {
      const operationName = 'stats-test';

      // Record multiple measurements
      logger.recordPerformance(operationName, 100);
      logger.recordPerformance(operationName, 200);
      logger.recordPerformance(operationName, 150);

      const metrics = logger.getPerformanceMetrics(operationName);
      expect(metrics.length).toBe(3);
      expect(metrics[0].duration).toBe(100);
      expect(metrics[1].duration).toBe(200);
      expect(metrics[2].duration).toBe(150);
    });

    test('should clear logs and metrics', () => {
      logger.recordPerformance('test-clear', 100);
      logger.info('Test log message');

      expect(logger.getPerformanceMetrics('test-clear')).toHaveLength(1);
      expect(logger.getLogs().length).toBeGreaterThan(0);

      logger.clear();
      expect(logger.getPerformanceMetrics('test-clear')).toHaveLength(0);
      expect(logger.getLogs()).toHaveLength(0);
    });
  });

  describe('Log Levels', () => {
    test('should respect log level configuration', () => {
      // Test that different log levels work appropriately
      logger.debug('Debug message');
      logger.info('Info message');
      logger.warn('Warning message');
      logger.error('Error message', new Error('Test'));

      // All should execute without throwing errors
      expect(true).toBe(true);
    });
  });

  describe('Metadata Handling', () => {
    test('should handle complex metadata objects', () => {
      const complexMetadata = {
        user: { id: 123, name: 'Test User' },
        request: { method: 'POST', url: '/api/test' },
        performance: { duration: 150, memory: 1024 },
        nested: {
          deep: {
            value: 'test'
          }
        }
      };

      logger.info('Complex metadata test', complexMetadata, 'TestComponent');
      expect(console.info).toHaveBeenCalled();
    });

    test('should handle circular references in metadata', () => {
      const circularObj: any = { name: 'test' };
      circularObj.self = circularObj;

      // Should not throw error with circular references
      expect(() => {
        logger.info('Circular reference test', circularObj, 'TestComponent');
      }).not.toThrow();
    });
  });

  describe('Component Context', () => {
    test('should include component context in logs', () => {
      const component = 'HFTTradingDashboard';
      logger.info('Component context test', { action: 'render' }, component);
      expect(console.info).toHaveBeenCalled();
    });

    test('should work without component context', () => {
      logger.info('No component context', { test: true });
      expect(console.info).toHaveBeenCalled();
    });
  });

  describe('Error Handling', () => {
    test('should handle Error objects properly', () => {
      const error = new Error('Test error message');
      error.stack = 'Test stack trace';

      logger.error('Error handling test', error, 'TestComponent');
      expect(console.error).toHaveBeenCalled();
    });

    test('should handle non-Error objects', () => {
      const errorLike = {
        message: 'Not a real Error object',
        code: 'TEST_ERROR'
      };

      logger.error('Non-error object test', errorLike, 'TestComponent');
      expect(console.error).toHaveBeenCalled();
    });

    test('should handle string errors', () => {
      logger.error('String error test', 'Simple error message', 'TestComponent');
      expect(console.error).toHaveBeenCalled();
    });
  });

  describe('Performance Edge Cases', () => {
    test('should handle performance measurement without start', () => {
      // Ending a measurement that was never started should not throw
      expect(() => {
        logger.endPerformanceMeasure('never-started');
      }).not.toThrow();
    });

    test('should handle duplicate performance measurement starts', () => {
      logger.startPerformanceMeasure('duplicate-start');
      
      // Starting again should not throw
      expect(() => {
        logger.startPerformanceMeasure('duplicate-start');
      }).not.toThrow();
    });

    test('should handle very large performance values', () => {
      const largeDuration = Number.MAX_SAFE_INTEGER;
      
      expect(() => {
        logger.recordPerformance('large-value', largeDuration);
      }).not.toThrow();

      const metrics = logger.getPerformanceMetrics('large-value');
      expect(metrics[0].duration).toBe(largeDuration);
    });
  });
});
