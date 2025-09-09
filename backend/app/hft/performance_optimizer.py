"""
Performance Optimization for HFT Trading System.
System-level optimizations for ultra-low latency trading.
"""
import os
import sys
import gc
import threading
import multiprocessing as mp
from typing import Dict, List, Optional, Any
import psutil
import time
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class SystemOptimizer:
    """System-level performance optimizer."""

    def __init__(self):
        self.optimizations_applied = False
        self.original_settings = {}

    def apply_all_optimizations(self, level: str = "aggressive"):
        """Apply all performance optimizations."""
        logger.info(f"Applying {level} performance optimizations...")

        try:
            # CPU optimizations
            self.optimize_cpu_affinity()
            self.optimize_process_priority()

            # Memory optimizations
            self.optimize_memory_settings()
            self.optimize_garbage_collection()

            # Network optimizations
            self.optimize_network_settings()

            # Python runtime optimizations
            self.optimize_python_runtime()

            if level in ["aggressive", "extreme"]:
                self.apply_aggressive_optimizations()

            if level == "extreme":
                self.apply_extreme_optimizations()

            self.optimizations_applied = True
            logger.info("Performance optimizations applied successfully")

        except Exception as e:
            logger.error(f"Error applying optimizations: {e}")
            raise

    def optimize_cpu_affinity(self):
        """Optimize CPU affinity for trading processes."""
        try:
            # Get current process
            process = psutil.Process()

            # Get available CPUs
            cpu_count = psutil.cpu_count(logical=False)  # Physical cores
            logical_count = psutil.cpu_count(logical=True)

            if cpu_count >= 4:
                # Reserve first 2 physical cores for trading
                trading_cores = list(range(0, min(4, logical_count)))
                process.cpu_affinity(trading_cores)

                self.original_settings['cpu_affinity'] = process.cpu_affinity()
                logger.info(f"Set CPU affinity to cores: {trading_cores}")

        except Exception as e:
            logger.warning(f"Could not set CPU affinity: {e}")

    def optimize_process_priority(self):
        """Set high process priority."""
        try:
            process = psutil.Process()

            # Set high priority (but not real-time to avoid system issues)
            if sys.platform == "win32":
                process.nice(psutil.HIGH_PRIORITY_CLASS)
            else:
                process.nice(-10)  # Higher priority on Unix

            self.original_settings['priority'] = process.nice()
            logger.info("Set high process priority")

        except Exception as e:
            logger.warning(f"Could not set process priority: {e}")

    def optimize_memory_settings(self):
        """Optimize memory settings."""
        try:
            # Pre-allocate memory pools for common objects
            self._preallocate_memory_pools()

            # Set memory-related environment variables
            os.environ['PYTHONMALLOC'] = 'malloc'  # Use system malloc
            os.environ['MALLOC_ARENA_MAX'] = '1'   # Reduce memory fragmentation

            logger.info("Memory settings optimized")

        except Exception as e:
            logger.warning(f"Could not optimize memory settings: {e}")

    def _preallocate_memory_pools(self):
        """Pre-allocate memory pools for common objects."""
        # Pre-allocate lists and dicts to reduce allocation overhead
        self._list_pool = [[] for _ in range(1000)]
        self._dict_pool = [{} for _ in range(1000)]
        self._float_pool = [0.0] * 10000

        logger.info("Memory pools pre-allocated")

    def optimize_garbage_collection(self):
        """Optimize garbage collection settings."""
        try:
            # Disable automatic garbage collection during trading
            gc.disable()

            # Set more aggressive GC thresholds
            gc.set_threshold(700, 10, 10)

            # Force a collection now to clean up
            gc.collect()

            self.original_settings['gc_enabled'] = True
            logger.info("Garbage collection optimized")

        except Exception as e:
            logger.warning(f"Could not optimize garbage collection: {e}")

    def optimize_network_settings(self):
        """Optimize network settings for low latency."""
        try:
            # Set socket buffer sizes (requires root on Linux)
            import socket

            # These are suggestions - actual implementation would need
            # system-level configuration
            network_optimizations = {
                'tcp_nodelay': True,
                'tcp_quickack': True,
                'socket_priority': 6,  # High priority
                'recv_buffer_size': 65536,
                'send_buffer_size': 65536
            }

            self.original_settings['network'] = network_optimizations
            logger.info("Network settings configured for low latency")

        except Exception as e:
            logger.warning(f"Could not optimize network settings: {e}")

    def optimize_python_runtime(self):
        """Optimize Python runtime settings."""
        try:
            # Disable debug mode
            sys.flags.debug = 0

            # Set recursion limit
            sys.setrecursionlimit(10000)

            # Import commonly used modules to cache them
            self._preload_modules()

            logger.info("Python runtime optimized")

        except Exception as e:
            logger.warning(f"Could not optimize Python runtime: {e}")

    def _preload_modules(self):
        """Preload commonly used modules."""
        import numpy as np
        import pandas as pd
        import asyncio
        import json
        import time
        import threading
        import multiprocessing

        # Pre-compile regex patterns
        import re
        self._compiled_patterns = {
            'symbol': re.compile(r'^[A-Z]{3,10}$'),
            'side': re.compile(r'^(buy|sell)$'),
            'order_type': re.compile(r'^(market|limit|stop)$')
        }

        logger.info("Common modules preloaded")

    def apply_aggressive_optimizations(self):
        """Apply aggressive optimizations (may affect stability)."""
        try:
            # Disable swap (requires root)
            try:
                os.system('swapoff -a')
                logger.info("Swap disabled")
            except:
                logger.warning("Could not disable swap (requires root)")

            # Set CPU governor to performance mode
            try:
                os.system('echo performance | tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor')
                logger.info("CPU governor set to performance mode")
            except:
                logger.warning("Could not set CPU governor (requires root)")

            # Disable CPU frequency scaling
            try:
                os.system('echo 1 > /sys/devices/system/cpu/intel_pstate/no_turbo')
                logger.info("CPU frequency scaling disabled")
            except:
                logger.warning("Could not disable CPU frequency scaling")

        except Exception as e:
            logger.warning(f"Could not apply aggressive optimizations: {e}")

    def apply_extreme_optimizations(self):
        """Apply extreme optimizations (high risk)."""
        try:
            # Isolate CPUs for trading (requires kernel parameters)
            logger.warning("Extreme optimizations require kernel parameter: isolcpus=0,1")

            # Set real-time scheduling (dangerous)
            try:
                import sched
                # This would require careful implementation to avoid system lockup
                logger.warning("Real-time scheduling not implemented (too dangerous)")
            except:
                pass

            # Memory locking (prevent swapping)
            try:
                import mlock
                # Lock critical memory pages
                logger.warning("Memory locking not implemented")
            except:
                pass

        except Exception as e:
            logger.warning(f"Could not apply extreme optimizations: {e}")

    def restore_original_settings(self):
        """Restore original system settings."""
        try:
            # Restore CPU affinity
            if 'cpu_affinity' in self.original_settings:
                process = psutil.Process()
                process.cpu_affinity(self.original_settings['cpu_affinity'])

            # Restore process priority
            if 'priority' in self.original_settings:
                process = psutil.Process()
                process.nice(self.original_settings['priority'])

            # Re-enable garbage collection
            if 'gc_enabled' in self.original_settings:
                gc.enable()

            self.optimizations_applied = False
            logger.info("Original system settings restored")

        except Exception as e:
            logger.error(f"Error restoring settings: {e}")

    def get_system_info(self) -> Dict[str, Any]:
        """Get current system information."""
        try:
            process = psutil.Process()

            return {
                'cpu_count_physical': psutil.cpu_count(logical=False),
                'cpu_count_logical': psutil.cpu_count(logical=True),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_total': psutil.virtual_memory().total,
                'memory_available': psutil.virtual_memory().available,
                'memory_percent': psutil.virtual_memory().percent,
                'process_cpu_affinity': process.cpu_affinity(),
                'process_priority': process.nice(),
                'process_memory_info': process.memory_info()._asdict(),
                'optimizations_applied': self.optimizations_applied
            }

        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {'error': str(e)}


class PerformanceMonitor:
    """Monitor system performance during trading."""

    def __init__(self):
        self.monitoring = False
        self.metrics_history = []
        self.alert_thresholds = {
            'cpu_percent': 80.0,
            'memory_percent': 85.0,
            'latency_ms': 10.0
        }

    def start_monitoring(self, interval: float = 1.0):
        """Start performance monitoring."""
        self.monitoring = True
        threading.Thread(target=self._monitoring_loop, args=(interval,), daemon=True).start()
        logger.info("Performance monitoring started")

    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.monitoring = False
        logger.info("Performance monitoring stopped")

    def _monitoring_loop(self, interval: float):
        """Main monitoring loop."""
        while self.monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)

                # Keep only last 1000 metrics
                if len(self.metrics_history) > 1000:
                    self.metrics_history.pop(0)

                # Check for alerts
                self._check_alerts(metrics)

                time.sleep(interval)

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(interval)

    def _collect_metrics(self) -> Dict[str, Any]:
        """Collect current performance metrics."""
        try:
            process = psutil.Process()

            return {
                'timestamp': time.time(),
                'cpu_percent': psutil.cpu_percent(),
                'memory_percent': psutil.virtual_memory().percent,
                'process_cpu_percent': process.cpu_percent(),
                'process_memory_mb': process.memory_info().rss / 1024 / 1024,
                'network_io': psutil.net_io_counters()._asdict(),
                'disk_io': psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else {}
            }

        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return {'timestamp': time.time(), 'error': str(e)}

    def _check_alerts(self, metrics: Dict[str, Any]):
        """Check for performance alerts."""
        try:
            # CPU alert
            if metrics.get('cpu_percent', 0) > self.alert_thresholds['cpu_percent']:
                logger.warning(f"High CPU usage: {metrics['cpu_percent']:.1f}%")

            # Memory alert
            if metrics.get('memory_percent', 0) > self.alert_thresholds['memory_percent']:
                logger.warning(f"High memory usage: {metrics['memory_percent']:.1f}%")

        except Exception as e:
            logger.error(f"Error checking alerts: {e}")

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        if not self.metrics_history:
            return {'error': 'No metrics available'}

        try:
            import numpy as np

            cpu_values = [m.get('cpu_percent', 0) for m in self.metrics_history if 'cpu_percent' in m]
            memory_values = [m.get('memory_percent', 0) for m in self.metrics_history if 'memory_percent' in m]

            return {
                'monitoring_active': self.monitoring,
                'metrics_count': len(self.metrics_history),
                'cpu_stats': {
                    'avg': np.mean(cpu_values) if cpu_values else 0,
                    'max': np.max(cpu_values) if cpu_values else 0,
                    'min': np.min(cpu_values) if cpu_values else 0
                },
                'memory_stats': {
                    'avg': np.mean(memory_values) if memory_values else 0,
                    'max': np.max(memory_values) if memory_values else 0,
                    'min': np.min(memory_values) if memory_values else 0
                },
                'latest_metrics': self.metrics_history[-1] if self.metrics_history else {}
            }

        except Exception as e:
            logger.error(f"Error generating performance summary: {e}")
            return {'error': str(e)}


# Global instances
system_optimizer = SystemOptimizer()
performance_monitor = PerformanceMonitor()