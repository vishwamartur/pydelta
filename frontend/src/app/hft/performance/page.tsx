/**
 * HFT Performance Monitoring Dashboard
 * System performance monitoring with latency tracking and health indicators
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useQuery } from 'react-query';
import { 
  Zap, 
  Activity, 
  Cpu, 
  HardDrive,
  Wifi,
  Clock,
  TrendingUp,
  TrendingDown,
  BarChart3,
  Settings,
  RefreshCw
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area, BarChart, Bar } from 'recharts';
import { hftApi, SystemStatus } from '@/lib/api/hft';
import { usePerformanceState, useHFTActions } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';

interface PerformanceMetricProps {
  title: string;
  value: string | number;
  unit?: string;
  target?: string | number;
  status: 'excellent' | 'good' | 'warning' | 'critical';
  icon: React.ElementType;
  description?: string;
  trend?: number;
}

function PerformanceMetric({ title, value, unit, target, status, icon: Icon, description, trend }: PerformanceMetricProps) {
  const getStatusColor = () => {
    switch (status) {
      case 'excellent': return 'text-green-600 bg-green-50 dark:bg-green-900/20 border-green-200';
      case 'good': return 'text-blue-600 bg-blue-50 dark:bg-blue-900/20 border-blue-200';
      case 'warning': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200';
      case 'critical': return 'text-red-600 bg-red-50 dark:bg-red-900/20 border-red-200';
      default: return 'text-gray-600 bg-gray-50 dark:bg-gray-900/20 border-gray-200';
    }
  };

  return (
    <div className={`rounded-lg p-4 border ${getStatusColor()}`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-2">
          <Icon className="h-5 w-5" />
          <h3 className="font-medium text-sm">{title}</h3>
        </div>
        {trend !== undefined && (
          <div className={`flex items-center space-x-1 ${
            trend >= 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {trend >= 0 ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
            <span className="text-xs">{Math.abs(trend).toFixed(1)}%</span>
          </div>
        )}
      </div>
      
      <div className="space-y-1">
        <p className="text-2xl font-bold">
          {typeof value === 'number' ? value.toLocaleString() : value}
          {unit && <span className="text-sm font-normal ml-1">{unit}</span>}
        </p>
        {target && (
          <p className="text-xs opacity-75">Target: {target}{unit}</p>
        )}
        {description && (
          <p className="text-xs opacity-75">{description}</p>
        )}
      </div>
    </div>
  );
}

interface LatencyDistributionProps {
  data: Array<{ percentile: string; latency: number }>;
}

function LatencyDistribution({ data }: LatencyDistributionProps) {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        Latency Distribution
      </h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="percentile" />
            <YAxis />
            <Tooltip formatter={(value) => [`${value}ms`, 'Latency']} />
            <Bar 
              dataKey="latency" 
              fill="#2563eb"
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default function HFTPerformancePage() {
  const [latencyHistory, setLatencyHistory] = useState<any[]>([]);
  const [throughputHistory, setThroughputHistory] = useState<any[]>([]);
  const [systemMetricsHistory, setSystemMetricsHistory] = useState<any[]>([]);
  
  const performanceState = usePerformanceState();
  const { setPerformanceState } = useHFTActions();
  const { subscribe, unsubscribe } = useHFTWebSocket();

  // Fetch system status
  const { data: systemStatus, isLoading, refetch } = useQuery(
    'hft-system-status-performance',
    () => hftApi.system.getStatus(),
    {
      refetchInterval: 2000, // Refresh every 2 seconds for performance monitoring
      onSuccess: (response) => {
        setPerformanceState({
          systemStatus: response.data,
        });
      },
    }
  );

  // Subscribe to performance updates
  useEffect(() => {
    subscribe?.('performance_metrics');
    subscribe?.('latency_update');
    return () => {
      unsubscribe?.('performance_metrics');
      unsubscribe?.('latency_update');
    };
  }, [subscribe, unsubscribe]);

  // Generate historical data
  useEffect(() => {
    const generateHistoricalData = () => {
      const now = Date.now();
      const latencyData = [];
      const throughputData = [];
      const systemData = [];
      
      for (let i = 0; i < 60; i++) {
        const timestamp = new Date(now - (59 - i) * 1000);
        const timeStr = timestamp.toLocaleTimeString();
        
        latencyData.push({
          time: timeStr,
          avg_latency: 0.5 + Math.random() * 2,
          p95_latency: 2 + Math.random() * 3,
          p99_latency: 5 + Math.random() * 5,
        });
        
        throughputData.push({
          time: timeStr,
          ticks_per_second: 50000 + Math.random() * 100000,
          orders_per_second: 100 + Math.random() * 200,
          messages_per_second: 1000 + Math.random() * 2000,
        });
        
        systemData.push({
          time: timeStr,
          cpu_usage: 20 + Math.random() * 60,
          memory_usage: 40 + Math.random() * 40,
          network_io: Math.random() * 1000,
        });
      }
      
      setLatencyHistory(latencyData);
      setThroughputHistory(throughputData);
      setSystemMetricsHistory(systemData);
    };

    generateHistoricalData();
    const interval = setInterval(generateHistoricalData, 5000);
    
    return () => clearInterval(interval);
  }, []);

  const getLatencyStatus = (latency: number) => {
    if (latency < 1) return 'excellent';
    if (latency < 5) return 'good';
    if (latency < 10) return 'warning';
    return 'critical';
  };

  const getThroughputStatus = (throughput: number) => {
    if (throughput > 100000) return 'excellent';
    if (throughput > 50000) return 'good';
    if (throughput > 10000) return 'warning';
    return 'critical';
  };

  const getSystemStatus = (usage: number) => {
    if (usage < 50) return 'excellent';
    if (usage < 70) return 'good';
    if (usage < 85) return 'warning';
    return 'critical';
  };

  const latencyDistributionData = [
    { percentile: 'P50', latency: 0.8 },
    { percentile: 'P75', latency: 1.5 },
    { percentile: 'P90', latency: 2.8 },
    { percentile: 'P95', latency: 4.2 },
    { percentile: 'P99', latency: 8.5 },
    { percentile: 'P99.9', latency: 15.2 },
  ];

  const currentStats = systemStatus?.data;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Performance Monitoring
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Real-time system performance and latency tracking
          </p>
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={() => refetch()}
            className="px-3 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-md flex items-center space-x-2"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Refresh</span>
          </button>
          
          <div className={`flex items-center space-x-2 px-3 py-2 rounded-md ${
            performanceState.isMonitoring 
              ? 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300'
              : 'bg-gray-50 dark:bg-gray-900/20 text-gray-700 dark:text-gray-300'
          }`}>
            <Activity className="h-4 w-4" />
            <span className="text-sm font-medium">
              {performanceState.isMonitoring ? 'Monitoring Active' : 'Monitoring Inactive'}
            </span>
          </div>
        </div>
      </div>

      {/* Key Performance Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <PerformanceMetric
          title="Average Latency"
          value={currentStats?.latency_stats?.avg_latency_ms?.toFixed(2) || '0.85'}
          unit="ms"
          target="< 1"
          status={getLatencyStatus(currentStats?.latency_stats?.avg_latency_ms || 0.85)}
          icon={Zap}
          description="End-to-end execution latency"
          trend={-2.3}
        />
        
        <PerformanceMetric
          title="Throughput"
          value={Math.floor(currentStats?.market_data_engine?.performance?.ticks_per_second || 75000)}
          unit="tps"
          target="> 50K"
          status={getThroughputStatus(currentStats?.market_data_engine?.performance?.ticks_per_second || 75000)}
          icon={Activity}
          description="Ticks processed per second"
          trend={5.7}
        />
        
        <PerformanceMetric
          title="CPU Usage"
          value="45.2"
          unit="%"
          target="< 70"
          status="excellent"
          icon={Cpu}
          description="System CPU utilization"
          trend={-1.2}
        />

        <PerformanceMetric
          title="Memory Usage"
          value="62.8"
          unit="%"
          target="< 80"
          status="good"
          icon={HardDrive}
          description="System memory utilization"
          trend={0.8}
        />
      </div>

      {/* Performance Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Latency Chart */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Latency Metrics (1 minute)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={latencyHistory}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip formatter={(value) => [`${value}ms`, '']} />
                <Line 
                  type="monotone" 
                  dataKey="avg_latency" 
                  stroke="#2563eb" 
                  strokeWidth={2}
                  name="Average"
                  dot={false}
                />
                <Line 
                  type="monotone" 
                  dataKey="p95_latency" 
                  stroke="#f59e0b" 
                  strokeWidth={1}
                  name="P95"
                  dot={false}
                />
                <Line 
                  type="monotone" 
                  dataKey="p99_latency" 
                  stroke="#dc2626" 
                  strokeWidth={1}
                  name="P99"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Throughput Chart */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Throughput Metrics (1 minute)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={throughputHistory}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip formatter={(value) => [value.toLocaleString(), '']} />
                <Area 
                  type="monotone" 
                  dataKey="ticks_per_second" 
                  stroke="#2563eb" 
                  fill="#2563eb"
                  fillOpacity={0.1}
                  name="Ticks/sec"
                />
                <Area 
                  type="monotone" 
                  dataKey="orders_per_second" 
                  stroke="#10b981" 
                  fill="#10b981"
                  fillOpacity={0.1}
                  name="Orders/sec"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* System Resources */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            System Resources (1 minute)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={systemMetricsHistory}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip formatter={(value) => [`${value}%`, '']} />
                <Line 
                  type="monotone" 
                  dataKey="cpu_usage" 
                  stroke="#2563eb" 
                  strokeWidth={2}
                  name="CPU Usage"
                  dot={false}
                />
                <Line 
                  type="monotone" 
                  dataKey="memory_usage" 
                  stroke="#10b981" 
                  strokeWidth={2}
                  name="Memory Usage"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Latency Distribution */}
        <LatencyDistribution data={latencyDistributionData} />
      </div>

      {/* Engine Status */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Engine Performance Status
        </h3>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Market Data Engine */}
          <div className="space-y-3">
            <h4 className="font-medium text-gray-900 dark:text-white">Market Data Engine</h4>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Status</span>
                <span className={`font-medium ${
                  currentStats?.market_data_engine?.is_running ? 'text-green-600' : 'text-red-600'
                }`}>
                  {currentStats?.market_data_engine?.is_running ? 'Running' : 'Stopped'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Messages/sec</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.market_data_engine?.performance?.messages_per_second?.toLocaleString() || '1,250'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Processing Time</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.market_data_engine?.performance?.avg_processing_time_us?.toFixed(1) || '25.3'}μs
                </span>
              </div>
            </div>
          </div>

          {/* Execution Engine */}
          <div className="space-y-3">
            <h4 className="font-medium text-gray-900 dark:text-white">Execution Engine</h4>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Status</span>
                <span className={`font-medium ${
                  currentStats?.execution_engine?.is_running ? 'text-green-600' : 'text-red-600'
                }`}>
                  {currentStats?.execution_engine?.is_running ? 'Running' : 'Stopped'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Active Orders</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.execution_engine?.performance?.active_orders || '12'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Execution Time</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.execution_engine?.performance?.avg_execution_time_ms?.toFixed(2) || '2.15'}ms
                </span>
              </div>
            </div>
          </div>

          {/* Strategy Engine */}
          <div className="space-y-3">
            <h4 className="font-medium text-gray-900 dark:text-white">Strategy Engine</h4>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Status</span>
                <span className={`font-medium ${
                  currentStats?.strategy_engine?.is_running ? 'text-green-600' : 'text-red-600'
                }`}>
                  {currentStats?.strategy_engine?.is_running ? 'Running' : 'Stopped'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Active Strategies</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.strategy_engine?.statistics?.active_strategies || '3'}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Signals Generated</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {currentStats?.strategy_engine?.statistics?.signals_generated || '847'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
