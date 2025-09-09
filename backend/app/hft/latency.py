"""
Latency Optimization Engine for High-Frequency Trading.
Sub-millisecond latency optimization and monitoring.
"""
import time
import asyncio
import threading
import psutil
import gc
from typing import Dict, List, Tuple, Optional, Any, Callable
from collections import deque, defaultdict
from dataclasses import dataclass
import numpy as np
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class LatencyMeasurement:
    """Latency measurement data."""
    component: str
    operation: str
    start_time: float
    end_time: float
    duration_ns: int  # nanoseconds
    metadata: Dict[str, Any] = None
    
    @property
    def duration_ms(self) -> float:
        """Duration in milliseconds."""
        return self.duration_ns / 1_000_000
    
    @property
    def duration_us(self) -> float:
        """Duration in microseconds."""
        return self.duration_ns / 1_000


class LatencyProfiler:
    """High-precision latency profiler."""
    
    def __init__(self, max_measurements: int = 100000):
        self.measurements: deque = deque(maxlen=max_measurements)
        self.active_timers: Dict[str, float] = {}
        self.lock = threading.RLock()
        
    def start_timer(self, timer_id: str) -> float:
        """Start a high-precision timer."""
        start_time = time.perf_counter_ns()
        with self.lock:
            self.active_timers[timer_id] = start_time
        return start_time
    
    def end_timer(self, timer_id: str, component: str, operation: str, 
                  metadata: Dict[str, Any] = None) -> Optional[LatencyMeasurement]:
        """End timer and record measurement."""
        end_time = time.perf_counter_ns()
        
        with self.lock:
            if timer_id not in self.active_timers:
                return None
            
            start_time = self.active_timers.pop(timer_id)
            duration_ns = end_time - start_time
            
            measurement = LatencyMeasurement(
                component=component,
                operation=operation,
                start_time=start_time / 1_000_000_000,  # Convert to seconds
                end_time=end_time / 1_000_000_000,
                duration_ns=duration_ns,
                metadata=metadata or {}
            )
            
            self.measurements.append(measurement)
            return measurement
    
    def get_statistics(self, component: str = None, operation: str = None) -> Dict[str, Any]:
        """Get latency statistics."""
        with self.lock:
            measurements = list(self.measurements)
        
        # Filter measurements
        if component:
            measurements = [m for m in measurements if m.component == component]
        if operation:
            measurements = [m for m in measurements if m.operation == operation]
        
        if not measurements:
            return {'error': 'No measurements found'}
        
        durations_ns = [m.duration_ns for m in measurements]
        durations_us = [m.duration_us for m in measurements]
        
        return {
            'count': len(measurements),
            'min_ns': min(durations_ns),
            'max_ns': max(durations_ns),
            'mean_ns': np.mean(durations_ns),
            'median_ns': np.median(durations_ns),
            'p95_ns': np.percentile(durations_ns, 95),
            'p99_ns': np.percentile(durations_ns, 99),
            'p99_9_ns': np.percentile(durations_ns, 99.9),
            'std_ns': np.std(durations_ns),
            'min_us': min(durations_us),
            'max_us': max(durations_us),
            'mean_us': np.mean(durations_us),
            'median_us': np.median(durations_us),
            'p95_us': np.percentile(durations_us, 95),
            'p99_us': np.percentile(durations_us, 99),
            'p99_9_us': np.percentile(durations_us, 99.9)
        }


class SystemOptimizer:
    """System-level optimization for low latency."""
    
    def __init__(self):
        self.optimization_applied = False
        self.original_settings = {}
        
    def optimize_python_runtime(self):
        """Optimize Python runtime for low latency."""
        try:
            # Disable garbage collection during critical sections
            gc.disable()
            
            # Set thread priority (if possible)
            try:
                import os
                if hasattr(os, 'nice'):
                    current_nice = os.nice(0)
                    os.nice(-10)  # Higher priority
                    self.original_settings['nice'] = current_nice
            except:
                pass
            
            logger.info("Python runtime optimized for low latency")
            
        except Exception as e:
            logger.error(f"Error optimizing Python runtime: {e}")
    
    def optimize_memory_allocation(self):
        """Optimize memory allocation patterns."""
        try:
            # Pre-allocate common data structures
            self._preallocate_buffers()
            
            # Force garbage collection now to avoid later
            gc.collect()
            
            logger.info("Memory allocation optimized")
            
        except Exception as e:
            logger.error(f"Error optimizing memory allocation: {e}")
    
    def _preallocate_buffers(self):
        """Pre-allocate commonly used buffers."""
        # Pre-allocate numpy arrays
        self.float_buffer_1k = np.zeros(1000, dtype=np.float64)
        self.float_buffer_10k = np.zeros(10000, dtype=np.float64)
        
        # Pre-allocate lists
        self.list_buffer_100 = [None] * 100
        self.list_buffer_1k = [None] * 1000
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics."""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_freq = psutil.cpu_freq()
            
            # Memory metrics
            memory = psutil.virtual_memory()
            
            # Process metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return {
                'cpu_percent': cpu_percent,
                'cpu_frequency_mhz': cpu_freq.current if cpu_freq else None,
                'memory_total_gb': memory.total / (1024**3),
                'memory_available_gb': memory.available / (1024**3),
                'memory_percent': memory.percent,
                'process_memory_rss_mb': process_memory.rss / (1024**2),
                'process_memory_vms_mb': process_memory.vms / (1024**2),
                'process_cpu_percent': process.cpu_percent(),
                'thread_count': process.num_threads()
            }
            
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {'error': str(e)}
    
    def restore_settings(self):
        """Restore original system settings."""
        try:
            # Re-enable garbage collection
            gc.enable()
            
            # Restore nice value
            if 'nice' in self.original_settings:
                import os
                if hasattr(os, 'nice'):
                    os.nice(self.original_settings['nice'])
            
            logger.info("System settings restored")
            
        except Exception as e:
            logger.error(f"Error restoring settings: {e}")


class NetworkLatencyMonitor:
    """Monitor network latency to exchanges."""
    
    def __init__(self):
        self.ping_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.is_monitoring = False
        
    async def ping_endpoint(self, endpoint: str, timeout: float = 1.0) -> Optional[float]:
        """Ping network endpoint and measure latency."""
        try:
            start_time = time.perf_counter()
            
            # Simple TCP connection test
            import socket
            host, port = endpoint.split(':')
            port = int(port)
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            
            result = sock.connect_ex((host, port))
            end_time = time.perf_counter()
            
            sock.close()
            
            if result == 0:
                latency_ms = (end_time - start_time) * 1000
                self.ping_history[endpoint].append(latency_ms)
                return latency_ms
            
        except Exception as e:
            logger.debug(f"Ping failed for {endpoint}: {e}")
        
        return None
    
    async def monitor_endpoints(self, endpoints: List[str], interval: float = 1.0):
        """Continuously monitor endpoint latencies."""
        self.is_monitoring = True
        
        while self.is_monitoring:
            try:
                tasks = [self.ping_endpoint(endpoint) for endpoint in endpoints]
                await asyncio.gather(*tasks, return_exceptions=True)
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"Error in network monitoring: {e}")
                await asyncio.sleep(interval)
    
    def get_network_statistics(self) -> Dict[str, Dict[str, float]]:
        """Get network latency statistics."""
        stats = {}
        
        for endpoint, history in self.ping_history.items():
            if not history:
                continue
            
            latencies = list(history)
            stats[endpoint] = {
                'count': len(latencies),
                'min_ms': min(latencies),
                'max_ms': max(latencies),
                'mean_ms': np.mean(latencies),
                'median_ms': np.median(latencies),
                'p95_ms': np.percentile(latencies, 95),
                'p99_ms': np.percentile(latencies, 99),
                'std_ms': np.std(latencies),
                'last_ms': latencies[-1] if latencies else None
            }
        
        return stats
    
    def stop_monitoring(self):
        """Stop network monitoring."""
        self.is_monitoring = False


class LatencyOptimizer:
    """Main latency optimization engine."""
    
    def __init__(self):
        self.profiler = LatencyProfiler()
        self.system_optimizer = SystemOptimizer()
        self.network_monitor = NetworkLatencyMonitor()
        
        self.is_optimized = False
        self.optimization_level = "standard"  # standard, aggressive, extreme
        
        # Latency targets (microseconds)
        self.latency_targets = {
            'tick_processing': 100,      # 100 μs
            'signal_generation': 200,    # 200 μs
            'order_creation': 50,        # 50 μs
            'order_submission': 500,     # 500 μs
            'market_data_parse': 25,     # 25 μs
            'risk_check': 10             # 10 μs
        }
        
        # Alert thresholds
        self.alert_thresholds = {
            'tick_processing': 1000,     # 1 ms
            'signal_generation': 2000,   # 2 ms
            'order_submission': 5000     # 5 ms
        }
    
    def apply_optimizations(self, level: str = "standard"):
        """Apply latency optimizations."""
        self.optimization_level = level
        
        try:
            # Always apply basic optimizations
            self.system_optimizer.optimize_python_runtime()
            self.system_optimizer.optimize_memory_allocation()
            
            if level in ["aggressive", "extreme"]:
                # Additional aggressive optimizations
                self._apply_aggressive_optimizations()
            
            if level == "extreme":
                # Extreme optimizations (may affect stability)
                self._apply_extreme_optimizations()
            
            self.is_optimized = True
            logger.info(f"Applied {level} latency optimizations")
            
        except Exception as e:
            logger.error(f"Error applying optimizations: {e}")
    
    def _apply_aggressive_optimizations(self):
        """Apply aggressive optimizations."""
        try:
            # Disable debug logging
            import logging
            logging.getLogger().setLevel(logging.WARNING)
            
            # Pre-compile regex patterns
            import re
            self._precompile_patterns()
            
        except Exception as e:
            logger.error(f"Error in aggressive optimizations: {e}")
    
    def _apply_extreme_optimizations(self):
        """Apply extreme optimizations."""
        try:
            # Disable all non-critical logging
            import logging
            logging.getLogger().setLevel(logging.ERROR)
            
            # Force CPU affinity (if available)
            try:
                import os
                if hasattr(os, 'sched_setaffinity'):
                    # Pin to specific CPU cores
                    os.sched_setaffinity(0, {0, 1})  # Use cores 0 and 1
            except:
                pass
            
        except Exception as e:
            logger.error(f"Error in extreme optimizations: {e}")
    
    def _precompile_patterns(self):
        """Pre-compile commonly used regex patterns."""
        import re
        self.symbol_pattern = re.compile(r'^[A-Z]{3,10}$')
        self.price_pattern = re.compile(r'^\d+\.?\d*$')
    
    def measure_operation(self, component: str, operation: str):
        """Context manager for measuring operation latency."""
        class LatencyContext:
            def __init__(self, profiler, component, operation):
                self.profiler = profiler
                self.component = component
                self.operation = operation
                self.timer_id = None
            
            def __enter__(self):
                self.timer_id = f"{self.component}_{self.operation}_{time.time_ns()}"
                self.profiler.start_timer(self.timer_id)
                return self
            
            def __exit__(self, exc_type, exc_val, exc_tb):
                measurement = self.profiler.end_timer(
                    self.timer_id, self.component, self.operation
                )
                if measurement and self._should_alert(measurement):
                    self._send_latency_alert(measurement)
            
            def _should_alert(self, measurement):
                """Check if measurement exceeds alert threshold."""
                key = measurement.operation
                threshold = self.profiler.parent.alert_thresholds.get(key)
                return threshold and measurement.duration_ns > threshold * 1000
            
            def _send_latency_alert(self, measurement):
                """Send latency alert."""
                logger.warning(
                    f"High latency detected: {measurement.component}.{measurement.operation} "
                    f"took {measurement.duration_us:.1f} μs"
                )
        
        context = LatencyContext(self.profiler, component, operation)
        context.profiler.parent = self  # Reference back to optimizer
        return context
    
    def get_latency_report(self) -> Dict[str, Any]:
        """Get comprehensive latency report."""
        report = {
            'optimization_level': self.optimization_level,
            'is_optimized': self.is_optimized,
            'latency_targets': self.latency_targets,
            'alert_thresholds': self.alert_thresholds
        }
        
        # Component statistics
        components = set()
        operations = set()
        
        for measurement in self.profiler.measurements:
            components.add(measurement.component)
            operations.add(measurement.operation)
        
        report['component_stats'] = {}
        for component in components:
            report['component_stats'][component] = self.profiler.get_statistics(component=component)
        
        report['operation_stats'] = {}
        for operation in operations:
            report['operation_stats'][operation] = self.profiler.get_statistics(operation=operation)
        
        # System metrics
        report['system_metrics'] = self.system_optimizer.get_system_metrics()
        
        # Network statistics
        report['network_stats'] = self.network_monitor.get_network_statistics()
        
        # Performance summary
        report['performance_summary'] = self._generate_performance_summary()
        
        return report
    
    def _generate_performance_summary(self) -> Dict[str, Any]:
        """Generate performance summary."""
        summary = {
            'total_measurements': len(self.profiler.measurements),
            'optimization_effectiveness': 'unknown'
        }
        
        if not self.profiler.measurements:
            return summary
        
        # Check if we're meeting latency targets
        targets_met = 0
        targets_total = 0
        
        for operation, target_us in self.latency_targets.items():
            stats = self.profiler.get_statistics(operation=operation)
            if 'mean_us' in stats:
                targets_total += 1
                if stats['mean_us'] <= target_us:
                    targets_met += 1
        
        if targets_total > 0:
            effectiveness = targets_met / targets_total
            if effectiveness >= 0.9:
                summary['optimization_effectiveness'] = 'excellent'
            elif effectiveness >= 0.7:
                summary['optimization_effectiveness'] = 'good'
            elif effectiveness >= 0.5:
                summary['optimization_effectiveness'] = 'fair'
            else:
                summary['optimization_effectiveness'] = 'poor'
            
            summary['targets_met_ratio'] = effectiveness
        
        return summary
    
    async def start_monitoring(self, exchange_endpoints: List[str] = None):
        """Start latency monitoring."""
        if exchange_endpoints:
            await self.network_monitor.monitor_endpoints(exchange_endpoints)
    
    def stop_monitoring(self):
        """Stop latency monitoring."""
        self.network_monitor.stop_monitoring()
    
    def cleanup(self):
        """Cleanup and restore system settings."""
        self.stop_monitoring()
        self.system_optimizer.restore_settings()
        logger.info("Latency optimizer cleaned up")


# Global instance
latency_optimizer = LatencyOptimizer()
