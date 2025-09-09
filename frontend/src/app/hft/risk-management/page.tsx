/**
 * HFT Risk Management Console
 * Risk monitoring dashboard with limits configuration and alert system
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQuery } from 'react-query';
import { 
  Shield, 
  AlertTriangle, 
  CheckCircle, 
  XCircle,
  Play,
  Square,
  Settings,
  TrendingDown,
  DollarSign,
  Activity,
  Clock,
  Zap
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { hftApi, RiskLimits, RiskStatus } from '@/lib/api/hft';
import { useRiskManagementState, useHFTActions } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';

// Form validation schema
const riskLimitsSchema = z.object({
  max_position_size: z.number().min(0, 'Must be positive'),
  max_daily_loss: z.number().min(0, 'Must be positive'),
  max_drawdown: z.number().min(0).max(1, 'Must be between 0 and 1'),
  max_latency_ms: z.number().min(0, 'Must be positive'),
  max_spread_bps: z.number().min(0, 'Must be positive'),
});

type RiskLimitsFormData = z.infer<typeof riskLimitsSchema>;

interface RiskMetricCardProps {
  title: string;
  value: string | number;
  limit?: string | number;
  status: 'safe' | 'warning' | 'danger';
  icon: React.ElementType;
  description?: string;
}

function RiskMetricCard({ title, value, limit, status, icon: Icon, description }: RiskMetricCardProps) {
  const getStatusColor = () => {
    switch (status) {
      case 'safe': return 'text-green-600 bg-green-50 dark:bg-green-900/20';
      case 'warning': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20';
      case 'danger': return 'text-red-600 bg-red-50 dark:bg-red-900/20';
      default: return 'text-gray-600 bg-gray-50 dark:bg-gray-900/20';
    }
  };

  return (
    <div className={`rounded-lg p-4 border ${getStatusColor()}`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-2">
          <Icon className="h-5 w-5" />
          <h3 className="font-medium">{title}</h3>
        </div>
        <div className={`h-2 w-2 rounded-full ${
          status === 'safe' ? 'bg-green-500' :
          status === 'warning' ? 'bg-yellow-500' : 'bg-red-500'
        }`} />
      </div>
      
      <div className="space-y-1">
        <p className="text-2xl font-bold">{value}</p>
        {limit && (
          <p className="text-sm opacity-75">Limit: {limit}</p>
        )}
        {description && (
          <p className="text-xs opacity-75">{description}</p>
        )}
      </div>
    </div>
  );
}

interface AlertItemProps {
  alert: {
    id: string;
    type: string;
    level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
    message: string;
    timestamp: number;
    acknowledged: boolean;
  };
  onAcknowledge: (id: string) => void;
}

function AlertItem({ alert, onAcknowledge }: AlertItemProps) {
  const getLevelColor = () => {
    switch (alert.level) {
      case 'LOW': return 'text-blue-600 bg-blue-50 dark:bg-blue-900/20';
      case 'MEDIUM': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20';
      case 'HIGH': return 'text-orange-600 bg-orange-50 dark:bg-orange-900/20';
      case 'CRITICAL': return 'text-red-600 bg-red-50 dark:bg-red-900/20';
      default: return 'text-gray-600 bg-gray-50 dark:bg-gray-900/20';
    }
  };

  return (
    <div className={`p-3 rounded-lg border ${getLevelColor()} ${
      alert.acknowledged ? 'opacity-50' : ''
    }`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center space-x-2 mb-1">
            <AlertTriangle className="h-4 w-4" />
            <span className="font-medium text-sm">{alert.type}</span>
            <span className={`px-2 py-1 rounded-full text-xs font-medium ${getLevelColor()}`}>
              {alert.level}
            </span>
          </div>
          <p className="text-sm">{alert.message}</p>
          <p className="text-xs opacity-75 mt-1">
            {new Date(alert.timestamp).toLocaleString()}
          </p>
        </div>
        
        {!alert.acknowledged && (
          <button
            onClick={() => onAcknowledge(alert.id)}
            className="ml-3 px-2 py-1 bg-white dark:bg-gray-700 border border-gray-300 dark:border-gray-600 rounded text-xs hover:bg-gray-50 dark:hover:bg-gray-600"
          >
            Acknowledge
          </button>
        )}
      </div>
    </div>
  );
}

export default function HFTRiskManagementPage() {
  const [pnlHistory, setPnlHistory] = useState<any[]>([]);
  
  const riskState = useRiskManagementState();
  const { setRiskManagementState } = useHFTActions();
  const { subscribe, unsubscribe } = useHFTWebSocket();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isValid }
  } = useForm<RiskLimitsFormData>({
    resolver: zodResolver(riskLimitsSchema),
    defaultValues: {
      max_position_size: 100000,
      max_daily_loss: 10000,
      max_drawdown: 0.05,
      max_latency_ms: 100,
      max_spread_bps: 50,
    }
  });

  // Fetch risk status
  const { data: riskStatus, isLoading: riskLoading } = useQuery(
    'hft-risk-status',
    () => hftApi.risk.getStatus(),
    {
      refetchInterval: 5000,
      onSuccess: (response) => {
        setRiskManagementState({
          riskStatus: response.data,
        });
      },
    }
  );

  // Subscribe to risk alerts
  useEffect(() => {
    subscribe?.('risk_alert');
    return () => unsubscribe?.('risk_alert');
  }, [subscribe, unsubscribe]);

  // Configure risk limits mutation
  const configureRiskMutation = useMutation(
    (data: RiskLimits) => hftApi.risk.configure(data),
    {
      onSuccess: (response) => {
        setRiskManagementState({
          riskLimits: response.data.current_limits,
        });
      },
      onError: (error) => {
        console.error('Risk configuration failed:', error);
      }
    }
  );

  // Start/stop monitoring mutations
  const startMonitoringMutation = useMutation(
    () => hftApi.risk.startMonitoring(),
    {
      onSuccess: () => {
        setRiskManagementState({ isMonitoring: true });
      }
    }
  );

  const stopMonitoringMutation = useMutation(
    () => hftApi.risk.stopMonitoring(),
    {
      onSuccess: () => {
        setRiskManagementState({ isMonitoring: false });
      }
    }
  );

  const onSubmitRiskLimits = (data: RiskLimitsFormData) => {
    configureRiskMutation.mutate(data);
  };

  const handleAcknowledgeAlert = (alertId: string) => {
    setRiskManagementState({
      alerts: riskState.alerts.map(alert =>
        alert.id === alertId ? { ...alert, acknowledged: true } : alert
      )
    });
  };

  const getRiskMetricStatus = (current: number, limit: number, isInverse = false) => {
    const ratio = current / limit;
    if (isInverse) {
      if (ratio <= 0.5) return 'safe';
      if (ratio <= 0.8) return 'warning';
      return 'danger';
    } else {
      if (ratio <= 0.7) return 'safe';
      if (ratio <= 0.9) return 'warning';
      return 'danger';
    }
  };

  // Generate sample P&L history data
  useEffect(() => {
    const generatePnLHistory = () => {
      const data = [];
      const now = Date.now();
      let pnl = 0;
      
      for (let i = 0; i < 24; i++) {
        pnl += (Math.random() - 0.5) * 1000;
        data.push({
          time: new Date(now - (23 - i) * 60 * 60 * 1000).toLocaleTimeString(),
          pnl: pnl,
          drawdown: Math.max(0, -pnl / 100000),
        });
      }
      
      setPnlHistory(data);
    };

    generatePnLHistory();
    const interval = setInterval(generatePnLHistory, 60000); // Update every minute
    
    return () => clearInterval(interval);
  }, []);

  const currentRiskStatus = riskState.riskStatus?.risk_status;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Risk Management
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Monitor and control trading risks in real-time
          </p>
        </div>
        
        <div className="flex items-center space-x-3">
          {riskState.isMonitoring ? (
            <button
              onClick={() => stopMonitoringMutation.mutate()}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-md flex items-center space-x-2"
            >
              <Square className="h-4 w-4" />
              <span>Stop Monitoring</span>
            </button>
          ) : (
            <button
              onClick={() => startMonitoringMutation.mutate()}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-md flex items-center space-x-2"
            >
              <Play className="h-4 w-4" />
              <span>Start Monitoring</span>
            </button>
          )}
        </div>
      </div>

      {/* Risk Metrics Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <RiskMetricCard
          title="Daily P&L"
          value={`$${currentRiskStatus?.daily_pnl?.toLocaleString() || '0'}`}
          limit={`$${riskState.riskLimits.max_daily_loss?.toLocaleString() || '10,000'}`}
          status={getRiskMetricStatus(
            Math.abs(currentRiskStatus?.daily_pnl || 0),
            riskState.riskLimits.max_daily_loss || 10000
          )}
          icon={DollarSign}
          description="Today's profit/loss"
        />
        
        <RiskMetricCard
          title="Drawdown"
          value={`${((currentRiskStatus?.current_drawdown || 0) * 100).toFixed(2)}%`}
          limit={`${((riskState.riskLimits.max_drawdown || 0.05) * 100).toFixed(1)}%`}
          status={getRiskMetricStatus(
            currentRiskStatus?.current_drawdown || 0,
            riskState.riskLimits.max_drawdown || 0.05
          )}
          icon={TrendingDown}
          description="Current drawdown level"
        />
        
        <RiskMetricCard
          title="Position Size"
          value={`$${Object.values(currentRiskStatus?.current_positions || {})
            .reduce((sum: number, pos: any) => sum + Math.abs(pos.value || 0), 0)
            .toLocaleString()}`}
          limit={`$${riskState.riskLimits.max_position_size?.toLocaleString() || '100,000'}`}
          status={getRiskMetricStatus(
            Object.values(currentRiskStatus?.current_positions || {})
              .reduce((sum: number, pos: any) => sum + Math.abs(pos.value || 0), 0),
            riskState.riskLimits.max_position_size || 100000
          )}
          icon={Activity}
          description="Total position exposure"
        />
        
        <RiskMetricCard
          title="Risk Level"
          value={currentRiskStatus?.risk_level || 'UNKNOWN'}
          status={
            currentRiskStatus?.risk_level === 'LOW' ? 'safe' :
            currentRiskStatus?.risk_level === 'MEDIUM' ? 'warning' : 'danger'
          }
          icon={Shield}
          description="Overall risk assessment"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Configuration */}
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Risk Limits Configuration
            </h2>
            
            <form onSubmit={handleSubmit(onSubmitRiskLimits)} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Max Position Size ($)
                </label>
                <input
                  type="number"
                  {...register('max_position_size', { valueAsNumber: true })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
                {errors.max_position_size && (
                  <p className="text-red-500 text-xs mt-1">{errors.max_position_size.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Max Daily Loss ($)
                </label>
                <input
                  type="number"
                  {...register('max_daily_loss', { valueAsNumber: true })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
                {errors.max_daily_loss && (
                  <p className="text-red-500 text-xs mt-1">{errors.max_daily_loss.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Max Drawdown (%)
                </label>
                <input
                  type="number"
                  step="0.01"
                  max="1"
                  {...register('max_drawdown', { valueAsNumber: true })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
                {errors.max_drawdown && (
                  <p className="text-red-500 text-xs mt-1">{errors.max_drawdown.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Max Latency (ms)
                </label>
                <input
                  type="number"
                  {...register('max_latency_ms', { valueAsNumber: true })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
                {errors.max_latency_ms && (
                  <p className="text-red-500 text-xs mt-1">{errors.max_latency_ms.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Max Spread (bps)
                </label>
                <input
                  type="number"
                  {...register('max_spread_bps', { valueAsNumber: true })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                />
                {errors.max_spread_bps && (
                  <p className="text-red-500 text-xs mt-1">{errors.max_spread_bps.message}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={!isValid || configureRiskMutation.isLoading}
                className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-md flex items-center justify-center space-x-2"
              >
                {configureRiskMutation.isLoading ? (
                  <>
                    <Clock className="h-4 w-4 animate-spin" />
                    <span>Updating...</span>
                  </>
                ) : (
                  <>
                    <Settings className="h-4 w-4" />
                    <span>Update Limits</span>
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Circuit Breakers */}
          <div className="mt-6 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Circuit Breakers
            </h2>
            
            <div className="space-y-3">
              {Object.entries(riskState.circuitBreakers).map(([key, isActive]) => (
                <div key={key} className="flex items-center justify-between">
                  <span className="text-sm text-gray-700 dark:text-gray-300">
                    {key.replace('_', ' ').toUpperCase()}
                  </span>
                  <div className={`flex items-center space-x-2 ${
                    isActive ? 'text-red-600' : 'text-green-600'
                  }`}>
                    {isActive ? <XCircle className="h-4 w-4" /> : <CheckCircle className="h-4 w-4" />}
                    <span className="text-xs font-medium">
                      {isActive ? 'ACTIVE' : 'INACTIVE'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* P&L Chart and Alerts */}
        <div className="lg:col-span-2 space-y-6">
          {/* P&L Chart */}
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              P&L and Drawdown (24h)
            </h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={pnlHistory}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="time" />
                  <YAxis />
                  <Tooltip />
                  <Area 
                    type="monotone" 
                    dataKey="pnl" 
                    stroke="#2563eb" 
                    fill="#2563eb" 
                    fillOpacity={0.1}
                    name="P&L ($)"
                  />
                  <Line 
                    type="monotone" 
                    dataKey="drawdown" 
                    stroke="#dc2626" 
                    strokeWidth={2}
                    name="Drawdown (%)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Risk Alerts */}
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                Risk Alerts
              </h2>
              <span className="px-2 py-1 bg-red-100 dark:bg-red-900/20 text-red-800 dark:text-red-200 rounded-full text-xs font-medium">
                {riskState.alerts.filter(alert => !alert.acknowledged).length} Active
              </span>
            </div>
            
            <div className="space-y-3 max-h-64 overflow-y-auto">
              {riskState.alerts.length > 0 ? (
                riskState.alerts.map((alert) => (
                  <AlertItem
                    key={alert.id}
                    alert={alert}
                    onAcknowledge={handleAcknowledgeAlert}
                  />
                ))
              ) : (
                <div className="text-center py-8">
                  <CheckCircle className="h-12 w-12 text-green-500 mx-auto mb-4" />
                  <p className="text-gray-500 dark:text-gray-400">No active alerts</p>
                  <p className="text-sm text-gray-400 dark:text-gray-500">
                    All risk metrics are within acceptable limits
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
