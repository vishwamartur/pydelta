'use client'

import { useState, useEffect } from 'react'
import {
  Activity,
  BarChart3,
  TrendingUp,
  Settings,
  LogOut,
  Menu,
  X,
  Zap,
  Shield,
  Brain,
  AlertTriangle,
  Wifi,
  WifiOff,
  Clock,
  DollarSign,
  Target,
  Gauge,
  TrendingDown,
  ArrowUpRight,
  ArrowDownRight,
  Maximize2,
  Minimize2
} from 'lucide-react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { useLiveData, useAccountSummary, useSystemHealth } from '@/hooks/use-live-data'
import { HFTTradingDashboard } from '@/components/trading/hft-trading-dashboard'
import { LiveTradingPanel } from '@/components/trading/live-trading-panel'
import { DeltaExchangeDashboard } from '@/components/trading/delta-exchange-dashboard'
import { HFTPerformanceChart, LatencyChart, VolumeProfileChart } from '@/components/charts/hft-performance-chart'
import { AdvancedThemeProvider, useAdvancedTheme } from '@/components/providers/advanced-theme-provider'
import { NotificationProvider, useNotificationHelpers, useTradingNotifications } from '@/components/ui/advanced-notifications'
import { KeyboardShortcutsProvider, useKeyboardShortcuts, useTradingShortcuts } from '@/components/ui/keyboard-shortcuts'
import { AdvancedDataTable, Column } from '@/components/ui/advanced-data-table'
import { cn } from '@/lib/utils'

export function HFTDashboard() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [activeView, setActiveView] = useState<'overview' | 'trading' | 'backtesting' | 'optimization' | 'risk' | 'performance'>('overview')
  const [isFullscreen, setIsFullscreen] = useState(false)
  const { isConnected, connectionError } = useWebSocketStore()

  // Live data hooks
  const liveData = useLiveData()
  const accountSummary = useAccountSummary()
  const systemHealth = useSystemHealth()

  // Live user data from production system
  const liveUser = {
    username: liveData.accountData?.username || 'icy-moon-91536944',
    email: liveData.accountData?.email || 'icy-moon-91536944@delta.exchange',
    id: 'live-user',
    environment: 'PRODUCTION'
  }

  // Live real-time metrics from production system
  const metrics = {
    latency: systemHealth.latency / 1000, // Convert to seconds
    throughput: liveData.marketData.length * 100, // Estimate based on active symbols
    pnl: accountSummary.pnl,
    pnlChange: accountSummary.pnlChange,
    positions: accountSummary.totalPositions,
    orders: accountSummary.activeOrders,
    riskScore: Math.min(1, Math.abs(accountSummary.pnl) / Math.max(accountSummary.balance, 1)),
    systemHealth: systemHealth.healthScore
  }

  // Note: Symbol subscriptions are handled by useAutoConnect hook
  // No need to duplicate subscriptions here to avoid infinite loops

  const navigation = [
    { 
      name: 'Overview', 
      icon: Activity, 
      view: 'overview' as const,
      description: 'System overview and real-time metrics'
    },
    {
      name: 'Delta Exchange',
      icon: TrendingUp,
      view: 'trading' as const,
      description: 'Delta Exchange trading interface'
    },
    { 
      name: 'Backtesting', 
      icon: BarChart3, 
      view: 'backtesting' as const,
      description: 'Strategy backtesting and analysis'
    },
    { 
      name: 'Optimization', 
      icon: Brain, 
      view: 'optimization' as const,
      description: 'Genetic algorithm optimization'
    },
    { 
      name: 'Risk Management', 
      icon: Shield, 
      view: 'risk' as const,
      description: 'Risk monitoring and controls'
    },
    { 
      name: 'Performance', 
      icon: Gauge, 
      view: 'performance' as const,
      description: 'System performance analytics'
    },
  ]

  const handleLogout = () => {
    // In demo mode, just refresh the page
    window.location.reload()
  }

  return (
    <div className={cn(
      "h-screen flex bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white transition-all duration-300",
      isFullscreen && "overflow-hidden"
    )}>
      {/* Sidebar */}
      <div className={cn(
        'flex flex-col bg-slate-800/50 backdrop-blur-sm border-r border-slate-700/50 transition-all duration-300 ease-in-out',
        sidebarCollapsed ? 'w-16' : 'w-72'
      )}>
        {/* Header */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-slate-700/50">
          <div className={cn(
            "flex items-center space-x-3 transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center justify-center w-8 h-8 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-lg">
              <Zap className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">
                HFT Platform
              </h1>
              <p className="text-xs text-slate-400">High-Frequency Trading</p>
            </div>
          </div>
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50 transition-colors"
          >
            {sidebarCollapsed ? <Menu className="h-4 w-4" /> : <X className="h-4 w-4" />}
          </button>
        </div>

        {/* System Status */}
        <div className="p-4 border-b border-slate-700/50">
          <div className={cn(
            "transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-slate-400">SYSTEM STATUS</span>
              <div className="flex items-center space-x-1">
                {systemHealth.isOnline ? (
                  <Wifi className="h-3 w-3 text-green-400" />
                ) : (
                  <WifiOff className="h-3 w-3 text-red-400" />
                )}
                <span className={cn(
                  "text-xs font-medium",
                  systemHealth.isOnline ? "text-green-400" : "text-red-400"
                )}>
                  {systemHealth.isOnline ? "LIVE" : "OFFLINE"}
                </span>
              </div>
            </div>

            {/* Environment Indicator */}
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-slate-400">ENVIRONMENT</span>
              <div className="flex items-center space-x-1">
                <div className="w-2 h-2 bg-orange-400 rounded-full animate-pulse"></div>
                <span className="text-xs font-medium text-orange-400">
                  {systemHealth.environment.toUpperCase()}
                </span>
              </div>
            </div>

            {/* Exchange Indicator */}
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-medium text-slate-400">EXCHANGE</span>
              <span className="text-xs font-medium text-blue-400">
                {systemHealth.exchange}
              </span>
            </div>
            
            {/* Key Metrics */}
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">Latency</span>
                <span className="text-xs font-mono text-cyan-400">{metrics.latency.toFixed(1)}ms</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">P&L</span>
                <span className={cn(
                  "text-xs font-mono",
                  metrics.pnlChange >= 0 ? "text-green-400" : "text-red-400"
                )}>
                  ${metrics.pnl.toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">Health</span>
                <span className="text-xs font-mono text-blue-400">{metrics.systemHealth.toFixed(1)}%</span>
              </div>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4">
          <div className="space-y-1">
            {navigation.map((item) => (
              <button
                key={item.view}
                onClick={() => setActiveView(item.view)}
                className={cn(
                  'w-full flex items-center px-3 py-3 text-sm font-medium rounded-lg transition-all duration-200 group',
                  activeView === item.view
                    ? 'bg-gradient-to-r from-blue-600/20 to-cyan-600/20 text-blue-400 border border-blue-500/30'
                    : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
                )}
              >
                <item.icon className={cn(
                  'flex-shrink-0 transition-colors',
                  sidebarCollapsed ? 'h-5 w-5' : 'h-5 w-5 mr-3',
                  activeView === item.view ? 'text-blue-400' : 'text-slate-400 group-hover:text-white'
                )} />
                <div className={cn(
                  "transition-opacity duration-300 text-left",
                  sidebarCollapsed && "opacity-0"
                )}>
                  <div className="font-medium">{item.name}</div>
                  <div className="text-xs text-slate-500 group-hover:text-slate-400">
                    {item.description}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </nav>

        {/* User Profile */}
        <div className="p-4 border-t border-slate-700/50">
          <div className={cn(
            "transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center mb-3">
              <div className="flex-shrink-0">
                <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-full flex items-center justify-center">
                  <span className="text-sm font-medium text-white">
                    {liveUser.username.charAt(0).toUpperCase()}
                  </span>
                </div>
              </div>
              <div className="ml-3">
                <p className="text-sm font-medium text-white">
                  {liveUser.username}
                </p>
                <p className="text-xs text-slate-400">
                  {liveUser.email}
                </p>
                <p className="text-xs text-orange-400 font-medium">
                  {liveUser.environment}
                </p>
              </div>
            </div>
            
            <button
              onClick={handleLogout}
              className="flex items-center w-full px-3 py-2 text-sm text-slate-400 hover:text-white hover:bg-slate-700/50 rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4 mr-3" />
              Refresh Session
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="h-16 bg-slate-800/30 backdrop-blur-sm border-b border-slate-700/50 flex items-center justify-between px-6">
          <div className="flex items-center space-x-4">
            <h2 className="text-xl font-bold text-white">
              {navigation.find(nav => nav.view === activeView)?.name || 'Dashboard'}
            </h2>
            <div className="flex items-center space-x-2 text-sm text-slate-400">
              <Clock className="h-4 w-4" />
              <span>{new Date().toLocaleTimeString()}</span>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            {/* Quick Stats */}
            <div className="hidden md:flex items-center space-x-6 text-sm">
              <div className="flex items-center space-x-2">
                <Target className="h-4 w-4 text-cyan-400" />
                <span className="text-slate-400">Latency:</span>
                <span className="font-mono text-cyan-400">{metrics.latency.toFixed(1)}ms</span>
              </div>
              <div className="flex items-center space-x-2">
                <DollarSign className="h-4 w-4 text-green-400" />
                <span className="text-slate-400">P&L:</span>
                <span className={cn(
                  "font-mono",
                  metrics.pnlChange >= 0 ? "text-green-400" : "text-red-400"
                )}>
                  ${metrics.pnl.toLocaleString()}
                </span>
              </div>
            </div>
            
            <button
              onClick={() => setIsFullscreen(!isFullscreen)}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50 transition-colors"
            >
              {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-auto">
          {activeView === 'overview' && <HFTOverviewDashboard metrics={metrics} />}
          {activeView === 'trading' && (
            <DeltaExchangeDashboard className="h-full" />
          )}
          {activeView === 'backtesting' && <div className="p-6 text-center text-slate-400">Backtesting Module - Coming Soon</div>}
          {activeView === 'optimization' && <div className="p-6 text-center text-slate-400">Optimization Module - Coming Soon</div>}
          {activeView === 'risk' && <div className="p-6 text-center text-slate-400">Risk Management Module - Coming Soon</div>}
          {activeView === 'performance' && <div className="p-6 text-center text-slate-400">Performance Analytics Module - Coming Soon</div>}
        </div>
      </div>
    </div>
  )
}

// Overview Dashboard Component
function HFTOverviewDashboard({ metrics }: { metrics: any }) {
  const liveData = useLiveData()
  const systemHealth = useSystemHealth()

  return (
    <div className="p-6 space-y-6">
      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="System Latency"
          value={`${metrics.latency.toFixed(1)}ms`}
          change={-0.2}
          icon={<Zap className="h-5 w-5" />}
          color="cyan"
        />
        <MetricCard
          title="Throughput"
          value={`${metrics.throughput.toLocaleString()}`}
          change={5.4}
          icon={<Activity className="h-5 w-5" />}
          color="blue"
        />
        <MetricCard
          title="P&L Today"
          value={`$${metrics.pnl.toLocaleString()}`}
          change={metrics.pnlChange}
          icon={<DollarSign className="h-5 w-5" />}
          color={metrics.pnlChange >= 0 ? "green" : "red"}
        />
        <MetricCard
          title="System Health"
          value={`${metrics.systemHealth.toFixed(1)}%`}
          change={0.3}
          icon={<Shield className="h-5 w-5" />}
          color="emerald"
        />
      </div>
      
      {/* Performance Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Price Performance Chart */}
        <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white">Price Performance</h3>
            <div className="flex items-center space-x-2 text-sm">
              <div className="w-2 h-2 bg-blue-400 rounded-full"></div>
              <span className="text-slate-400">Real-time</span>
            </div>
          </div>
          <HFTPerformanceChart height={250} type="area" />
        </div>

        {/* System Latency Chart */}
        <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white">System Latency</h3>
            <div className="flex items-center space-x-2 text-sm">
              <div className="w-2 h-2 bg-cyan-400 rounded-full"></div>
              <span className="text-slate-400">Target: 2.0ms</span>
            </div>
          </div>
          <LatencyChart height={250} />
        </div>
      </div>

      {/* Volume Profile and System Health */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        {/* Volume Profile */}
        <div className="lg:col-span-2 bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white">Volume Profile</h3>
            <div className="flex items-center space-x-4 text-sm">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span className="text-slate-400">Buy</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-red-400 rounded-full"></div>
                <span className="text-slate-400">Sell</span>
              </div>
            </div>
          </div>
          <VolumeProfileChart height={200} />
        </div>

        {/* System Health Panel */}
        <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-white mb-4">System Health</h3>
          <div className="space-y-4">
            <SystemHealthIndicator
              label="CPU Usage"
              value={45}
              max={100}
              unit="%"
              color="blue"
            />
            <SystemHealthIndicator
              label="Memory"
              value={68}
              max={100}
              unit="%"
              color="green"
            />
            <SystemHealthIndicator
              label="Network"
              value={23}
              max={100}
              unit="%"
              color="cyan"
            />
            <SystemHealthIndicator
              label="Disk I/O"
              value={12}
              max={100}
              unit="%"
              color="purple"
            />
          </div>
        </div>
      </div>

      {/* Live Market Data */}
      <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Live Market Data</h3>
          <div className="flex items-center space-x-2 text-sm">
            <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
            <span className="text-slate-400">Delta Exchange India</span>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {liveData.marketData.slice(0, 6).map((ticker) => (
            <div key={ticker.symbol} className="bg-slate-700/30 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="font-medium text-white">{ticker.symbol}</span>
                <span className={cn(
                  "text-sm font-medium",
                  ticker.change_24h >= 0 ? "text-green-400" : "text-red-400"
                )}>
                  {ticker.change_24h >= 0 ? '+' : ''}{ticker.change_24h.toFixed(2)}%
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-lg font-bold text-white">
                  ${ticker.price.toFixed(2)}
                </span>
                <div className="text-right text-sm text-slate-400">
                  <div>Vol: {(ticker.volume / 1000000).toFixed(1)}M</div>
                  <div>H: ${ticker.high.toFixed(2)} L: ${ticker.low.toFixed(2)}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
        {liveData.marketData.length === 0 && (
          <div className="text-center py-8">
            <Activity className="h-12 w-12 text-slate-400 mx-auto mb-3" />
            <p className="text-slate-400">Connecting to live market data...</p>
            <p className="text-sm text-slate-500">Market data will appear here once connected</p>
          </div>
        )}
      </div>

      {/* Trading Activity Feed */}
      <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Recent Orders</h3>
          <div className="flex items-center space-x-2 text-sm">
            <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></div>
            <span className="text-slate-400">Live</span>
          </div>
        </div>
        <div className="space-y-3 max-h-64 overflow-y-auto">
          {liveData.orders.length > 0 ? (
            liveData.orders.slice(0, 8).map((order) => (
              <TradingActivityItem
                key={order.id}
                timestamp={new Date(order.created_at).toLocaleTimeString()}
                action={order.side.toUpperCase() as 'BUY' | 'SELL' | 'CANCEL'}
                symbol={order.symbol}
                amount={order.quantity}
                price={order.price || 0}
                status={order.status.toUpperCase() as 'FILLED' | 'PENDING' | 'CANCELLED'}
              />
            ))
          ) : (
            <div className="text-center py-8">
              <Target className="h-12 w-12 text-slate-400 mx-auto mb-3" />
              <p className="text-slate-400">No recent orders</p>
              <p className="text-sm text-slate-500">Order history will appear here</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// Metric Card Component
function MetricCard({ title, value, change, icon, color }: {
  title: string
  value: string
  change: number
  icon: React.ReactNode
  color: string
}) {
  const colorClasses = {
    cyan: 'from-cyan-500/20 to-cyan-600/20 border-cyan-500/30 text-cyan-400',
    blue: 'from-blue-500/20 to-blue-600/20 border-blue-500/30 text-blue-400',
    green: 'from-green-500/20 to-green-600/20 border-green-500/30 text-green-400',
    red: 'from-red-500/20 to-red-600/20 border-red-500/30 text-red-400',
    emerald: 'from-emerald-500/20 to-emerald-600/20 border-emerald-500/30 text-emerald-400'
  }

  return (
    <div className={cn(
      'bg-gradient-to-br border backdrop-blur-sm rounded-xl p-6 transition-all duration-200 hover:scale-105',
      colorClasses[color as keyof typeof colorClasses]
    )}>
      <div className="flex items-center justify-between mb-4">
        <div className="text-slate-400">{icon}</div>
        <div className="flex items-center space-x-1 text-sm">
          {change >= 0 ? (
            <ArrowUpRight className="h-4 w-4 text-green-400" />
          ) : (
            <ArrowDownRight className="h-4 w-4 text-red-400" />
          )}
          <span className={change >= 0 ? "text-green-400" : "text-red-400"}>
            {Math.abs(change).toFixed(1)}%
          </span>
        </div>
      </div>
      <div className="space-y-1">
        <p className="text-2xl font-bold text-white">{value}</p>
        <p className="text-sm text-slate-400">{title}</p>
      </div>
    </div>
  )
}

// System Health Indicator Component
function SystemHealthIndicator({
  label,
  value,
  max,
  unit,
  color
}: {
  label: string
  value: number
  max: number
  unit: string
  color: string
}) {
  const percentage = (value / max) * 100

  const colorClasses = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    cyan: 'bg-cyan-500',
    purple: 'bg-purple-500',
    red: 'bg-red-500',
    yellow: 'bg-yellow-500'
  }

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="text-sm text-slate-400">{label}</span>
        <span className="text-sm font-mono text-white">{value}{unit}</span>
      </div>
      <div className="w-full bg-slate-700/50 rounded-full h-2">
        <div
          className={cn(
            'h-2 rounded-full transition-all duration-300',
            colorClasses[color as keyof typeof colorClasses]
          )}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  )
}

// Trading Activity Item Component
function TradingActivityItem({
  timestamp,
  action,
  symbol,
  amount,
  price,
  status
}: {
  timestamp: string
  action: 'BUY' | 'SELL' | 'CANCEL'
  symbol: string
  amount: number
  price: number
  status: 'FILLED' | 'PENDING' | 'CANCELLED'
}) {
  const actionColors = {
    BUY: 'text-green-400',
    SELL: 'text-red-400',
    CANCEL: 'text-yellow-400'
  }

  const statusColors = {
    FILLED: 'text-green-400',
    PENDING: 'text-yellow-400',
    CANCELLED: 'text-red-400'
  }

  return (
    <div className="flex items-center justify-between py-2 px-3 bg-slate-700/20 rounded-lg">
      <div className="flex items-center space-x-3">
        <span className="text-xs text-slate-500 font-mono">{timestamp}</span>
        <span className={cn('text-sm font-medium', actionColors[action])}>
          {action}
        </span>
        <span className="text-sm text-white">{symbol}</span>
      </div>
      <div className="flex items-center space-x-3 text-sm">
        <span className="text-slate-400">{amount.toFixed(3)}</span>
        <span className="text-white font-mono">${price.toFixed(2)}</span>
        <span className={cn('text-xs font-medium', statusColors[status])}>
          {status}
        </span>
      </div>
    </div>
  )
}
