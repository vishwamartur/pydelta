/**
 * HFT System Overview Page
 * Main dashboard showing system status and key metrics
 */
'use client';

import React, { useEffect } from 'react';
import { useQuery } from 'react-query';
import { 
  Activity, 
  BarChart3, 
  Brain, 
  Shield, 
  TrendingUp, 
  Zap,
  AlertTriangle,
  CheckCircle,
  Clock,
  DollarSign
} from 'lucide-react';
import { hftApi } from '@/lib/api/hft';
import { useHFTStore, usePerformanceState, useRiskManagementState } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';
import {
  AnimatedCard,
  AnimatedNumber,
  AnimatedPnL,
  AnimatedButton,
  LiveDataIndicator
} from '@/components/ui/animated-components';
import {
  AnimatedMetricCard,
  RealTimePnLChart,
  AnimatedLineChart
} from '@/components/charts/animated-charts';
import { ResponsiveGrid, useResponsive } from '@/components/ui/responsive-layout';

// Using AnimatedMetricCard instead of the old MetricCard

interface StatusIndicatorProps {
  status: 'healthy' | 'warning' | 'error' | 'unknown';
  label: string;
  description?: string;
}

function StatusIndicator({ status, label, description }: StatusIndicatorProps) {
  const getStatusColor = () => {
    switch (status) {
      case 'healthy': return 'text-green-600 bg-green-50 dark:bg-green-900/20';
      case 'warning': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20';
      case 'error': return 'text-red-600 bg-red-50 dark:bg-red-900/20';
      default: return 'text-gray-600 bg-gray-50 dark:bg-gray-900/20';
    }
  };

  const getStatusIcon = () => {
    switch (status) {
      case 'healthy': return CheckCircle;
      case 'warning': return AlertTriangle;
      case 'error': return AlertTriangle;
      default: return Clock;
    }
  };

  const StatusIcon = getStatusIcon();

  return (
    <div className={`flex items-center space-x-3 p-3 rounded-lg ${getStatusColor()}`}>
      <StatusIcon className="h-5 w-5" />
      <div>
        <p className="font-medium">{label}</p>
        {description && (
          <p className="text-sm opacity-75">{description}</p>
        )}
      </div>
    </div>
  );
}

export default function HFTOverviewPage() {
  const performanceState = usePerformanceState();
  const riskState = useRiskManagementState();
  const { subscribe } = useHFTWebSocket();
  const { isMobile, isTablet } = useResponsive();

  // Fetch system status
  const { data: systemStatus, isLoading: systemLoading } = useQuery(
    'hft-system-status',
    () => hftApi.system.getStatus(),
    {
      refetchInterval: 5000, // Refresh every 5 seconds
      onSuccess: (response) => {
        useHFTStore.getState().setPerformanceState({
          systemStatus: response.data,
        });
      },
    }
  );

  // Fetch risk status
  const { data: riskStatus, isLoading: riskLoading } = useQuery(
    'hft-risk-status',
    () => hftApi.risk.getStatus(),
    {
      refetchInterval: 10000, // Refresh every 10 seconds
      onSuccess: (response) => {
        useHFTStore.getState().setRiskManagementState({
          riskStatus: response.data,
        });
      },
    }
  );

  // Subscribe to real-time updates
  useEffect(() => {
    subscribe?.('system_status');
    subscribe?.('risk_alerts');
    subscribe?.('performance_metrics');
  }, [subscribe]);

  const getEngineStatus = (engineData: any) => {
    if (!engineData) return 'unknown';
    return engineData.is_running ? 'healthy' : 'error';
  };

  const formatLatency = (latency: number | undefined) => {
    if (!latency) return '--';
    return latency < 1 ? `${(latency * 1000).toFixed(0)}μs` : `${latency.toFixed(2)}ms`;
  };

  const formatThroughput = (throughput: number | undefined) => {
    if (!throughput) return '--';
    if (throughput >= 1000000) return `${(throughput / 1000000).toFixed(1)}M`;
    if (throughput >= 1000) return `${(throughput / 1000).toFixed(1)}K`;
    return throughput.toString();
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
          HFT System Overview
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Real-time monitoring of high-frequency trading system performance and status
        </p>
      </div>

      {/* Key Metrics */}
      <ResponsiveGrid
        cols={{
          default: 1,
          sm: 2,
          lg: 4
        }}
        gap={isMobile ? "sm" : "md"}
      >
        <AnimatedMetricCard
          title="Average Latency"
          value={systemStatus?.data?.latency_stats?.avg_latency_ms || 0}
          formatter={(val) => `${val.toFixed(2)} ms`}
          trend={systemStatus?.data?.latency_stats?.avg_latency_ms < 10 ? 'up' : 'down'}
          icon={<Zap className="h-6 w-6" />}
        />

        <AnimatedMetricCard
          title="Throughput"
          value={systemStatus?.data?.market_data_engine?.performance?.ticks_per_second || 0}
          formatter={(val) => `${val.toLocaleString()} tps`}
          trend="up"
          icon={<Activity className="h-6 w-6" />}
        />

        <AnimatedMetricCard
          title="Active Strategies"
          value={systemStatus?.data?.strategy_engine?.statistics?.active_strategies || 0}
          formatter={(val) => val.toString()}
          trend="neutral"
          icon={<Brain className="h-6 w-6" />}
        />

        <AnimatedMetricCard
          title="Risk Level"
          value={riskStatus?.data?.risk_status?.risk_level === 'LOW' ? 1 :
                 riskStatus?.data?.risk_status?.risk_level === 'MEDIUM' ? 2 :
                 riskStatus?.data?.risk_status?.risk_level === 'HIGH' ? 3 : 0}
          formatter={(val) => val === 1 ? 'LOW' : val === 2 ? 'MEDIUM' : val === 3 ? 'HIGH' : 'UNKNOWN'}
          trend={riskStatus?.data?.risk_status?.risk_level === 'LOW' ? 'up' :
                 riskStatus?.data?.risk_status?.risk_level === 'HIGH' ? 'down' : 'neutral'}
          icon={<Shield className="h-6 w-6" />}
        />
      </ResponsiveGrid>

      {/* System Status */}
      <ResponsiveGrid
        cols={{
          default: 1,
          lg: 2
        }}
        gap={isMobile ? "sm" : "md"}
      >
        {/* Engine Status */}
        <AnimatedCard delay={0.1}>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Engine Status
            </h2>
            <LiveDataIndicator isLive={true} />
          </div>
          <div className="space-y-3">
            <StatusIndicator
              status={getEngineStatus(systemStatus?.data?.market_data_engine)}
              label="Market Data Engine"
              description={`Processing ${formatThroughput(systemStatus?.data?.market_data_engine?.performance?.messages_per_second)} msg/s`}
            />
            <StatusIndicator
              status={getEngineStatus(systemStatus?.data?.execution_engine)}
              label="Execution Engine"
              description={`${systemStatus?.data?.execution_engine?.performance?.active_orders || 0} active orders`}
            />
            <StatusIndicator
              status={getEngineStatus(systemStatus?.data?.strategy_engine)}
              label="Strategy Engine"
              description={`${systemStatus?.data?.strategy_engine?.statistics?.signals_generated || 0} signals generated`}
            />
          </div>
        </AnimatedCard>

        {/* Performance Metrics */}
        <AnimatedCard delay={0.2}>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Performance Metrics
            </h2>
            <BarChart3 className="h-5 w-5 text-blue-600" />
          </div>
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600 dark:text-gray-400">P95 Latency</span>
              <AnimatedNumber
                value={systemStatus?.data?.latency_stats?.p95_latency_ms || 0}
                formatter={(val) => `${val.toFixed(2)} ms`}
                className="font-medium text-gray-900 dark:text-white"
              />
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600 dark:text-gray-400">P99 Latency</span>
              <AnimatedNumber
                value={systemStatus?.data?.latency_stats?.p99_latency_ms || 0}
                formatter={(val) => `${val.toFixed(2)} ms`}
                className="font-medium text-gray-900 dark:text-white"
              />
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600 dark:text-gray-400">CPU Usage</span>
              <AnimatedNumber
                value={performanceState.performanceMetrics?.cpu_usage || 0}
                formatter={(val) => `${val.toFixed(1)}%`}
                className="font-medium text-gray-900 dark:text-white"
              />
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600 dark:text-gray-400">Memory Usage</span>
              <AnimatedNumber
                value={performanceState.performanceMetrics?.memory_usage || 0}
                formatter={(val) => `${val.toFixed(1)}%`}
                className="font-medium text-gray-900 dark:text-white"
              />
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600 dark:text-gray-400">Network I/O</span>
              <AnimatedNumber
                value={performanceState.performanceMetrics?.network_io_rate || 0}
                formatter={(val) => `${val.toLocaleString()} ops/s`}
                className="font-medium text-gray-900 dark:text-white"
              />
            </div>
          </div>
        </AnimatedCard>
      </ResponsiveGrid>

      {/* Quick Actions */}
      <AnimatedCard delay={0.3}>
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Quick Actions
        </h2>
        <ResponsiveGrid
          cols={{
            default: 1,
            md: 3
          }}
          gap={isMobile ? "sm" : "md"}
        >
          <AnimatedButton
            variant="secondary"
            className="flex items-center space-x-3 p-4 h-auto justify-start border border-gray-200 dark:border-gray-600"
          >
            <BarChart3 className="h-5 w-5 text-blue-600" />
            <div className="text-left">
              <p className="font-medium text-gray-900 dark:text-white">Run Backtest</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">Test strategy performance</p>
            </div>
          </AnimatedButton>

          <AnimatedButton
            variant="secondary"
            className="flex items-center space-x-3 p-4 h-auto justify-start border border-gray-200 dark:border-gray-600"
          >
            <Brain className="h-5 w-5 text-green-600" />
            <div className="text-left">
              <p className="font-medium text-gray-900 dark:text-white">Optimize Strategy</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">Run genetic optimization</p>
            </div>
          </AnimatedButton>

          <AnimatedButton
            variant="success"
            className="flex items-center space-x-3 p-4 h-auto justify-start"
          >
            <TrendingUp className="h-5 w-5 text-white" />
            <div className="text-left">
              <p className="font-medium text-white">Start Trading</p>
              <p className="text-sm text-white opacity-90">Begin live trading</p>
            </div>
          </AnimatedButton>
        </ResponsiveGrid>
      </AnimatedCard>
    </div>
  );
}
