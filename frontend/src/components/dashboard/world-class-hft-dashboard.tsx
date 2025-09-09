'use client'

import { useState, useEffect, useCallback, useMemo } from 'react'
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
  Minimize2,
  Sun,
  Moon,
  Palette,
  Bell,
  Search,
  Filter,
  Grid3X3,
  Layout,
  Bookmark,
  Star,
  Eye,
  EyeOff
} from 'lucide-react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { HFTTradingDashboard } from '@/components/trading/hft-trading-dashboard'
import { HFTPerformanceChart, LatencyChart, VolumeProfileChart } from '@/components/charts/hft-performance-chart'
import { useAdvancedTheme, THEMES, COLOR_SCHEMES } from '@/components/providers/advanced-theme-provider'
import { useNotificationHelpers, useTradingNotifications } from '@/components/ui/advanced-notifications'
import { useKeyboardShortcuts, useTradingShortcuts } from '@/components/ui/keyboard-shortcuts'
import { AdvancedDataTable, Column } from '@/components/ui/advanced-data-table'
import { cn } from '@/lib/utils'

interface DashboardWidget {
  id: string
  title: string
  component: React.ComponentType<any>
  size: 'small' | 'medium' | 'large' | 'xlarge'
  category: 'trading' | 'analytics' | 'system' | 'risk'
  visible: boolean
  position: { x: number; y: number }
  props?: any
}

export function WorldClassHFTDashboard() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [activeView, setActiveView] = useState<'overview' | 'trading' | 'backtesting' | 'optimization' | 'risk' | 'performance'>('overview')
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [customizationMode, setCustomizationMode] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [favoriteWidgets, setFavoriteWidgets] = useState<Set<string>>(new Set())
  const [mounted, setMounted] = useState(false)

  const { isConnected, connectionError } = useWebSocketStore()
  const { theme, colorScheme, setTheme, setColorScheme, toggleTheme } = useAdvancedTheme()
  const { success, error, warning, info } = useNotificationHelpers()
  const { orderFilled, priceAlert, systemAlert } = useTradingNotifications()
  const { showShortcuts } = useKeyboardShortcuts()
  const { registerTradingShortcuts } = useTradingShortcuts()

  // Mock real-time metrics with enhanced data
  const [metrics, setMetrics] = useState({
    latency: 2.3,
    throughput: 15420,
    pnl: 12847.50,
    pnlChange: 2.34,
    positions: 8,
    orders: 23,
    riskScore: 0.23,
    systemHealth: 98.7,
    cpuUsage: 45,
    memoryUsage: 68,
    networkLatency: 12,
    diskIO: 23,
    activeConnections: 156,
    ordersPerSecond: 342,
    fillRate: 98.5,
    slippage: 0.02
  })

  // Available dashboard widgets
  const availableWidgets: DashboardWidget[] = useMemo(() => [
    {
      id: 'system-metrics',
      title: 'System Metrics',
      component: SystemMetricsWidget,
      size: 'medium',
      category: 'system',
      visible: true,
      position: { x: 0, y: 0 },
      props: { metrics }
    },
    {
      id: 'price-chart',
      title: 'Price Performance',
      component: PriceChartWidget,
      size: 'large',
      category: 'trading',
      visible: true,
      position: { x: 1, y: 0 }
    },
    {
      id: 'order-book',
      title: 'Order Book',
      component: OrderBookWidget,
      size: 'medium',
      category: 'trading',
      visible: true,
      position: { x: 2, y: 0 }
    },
    {
      id: 'latency-monitor',
      title: 'Latency Monitor',
      component: LatencyMonitorWidget,
      size: 'medium',
      category: 'system',
      visible: true,
      position: { x: 0, y: 1 }
    },
    {
      id: 'trading-activity',
      title: 'Trading Activity',
      component: TradingActivityWidget,
      size: 'large',
      category: 'trading',
      visible: true,
      position: { x: 1, y: 1 }
    },
    {
      id: 'risk-dashboard',
      title: 'Risk Dashboard',
      component: RiskDashboardWidget,
      size: 'medium',
      category: 'risk',
      visible: true,
      position: { x: 2, y: 1 }
    }
  ], [metrics])

  // Update metrics with realistic simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setMetrics(prev => ({
        ...prev,
        latency: Math.max(0.1, prev.latency + (Math.random() - 0.5) * 0.5),
        throughput: Math.max(0, prev.throughput + Math.floor((Math.random() - 0.5) * 1000)),
        pnl: prev.pnl + (Math.random() - 0.5) * 100,
        pnlChange: (Math.random() - 0.5) * 5,
        systemHealth: Math.max(90, Math.min(100, prev.systemHealth + (Math.random() - 0.5) * 2)),
        cpuUsage: Math.max(10, Math.min(90, prev.cpuUsage + (Math.random() - 0.5) * 10)),
        memoryUsage: Math.max(30, Math.min(85, prev.memoryUsage + (Math.random() - 0.5) * 5)),
        networkLatency: Math.max(5, Math.min(50, prev.networkLatency + (Math.random() - 0.5) * 5)),
        ordersPerSecond: Math.max(100, prev.ordersPerSecond + Math.floor((Math.random() - 0.5) * 50))
      }))
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  // Register trading shortcuts
  useEffect(() => {
    registerTradingShortcuts({
      quickBuy: () => {
        success('Quick Buy', 'Market buy order placed')
        orderFilled('BTCUSDT', 'BUY', 0.1, 43250)
      },
      quickSell: () => {
        success('Quick Sell', 'Market sell order placed')
        orderFilled('BTCUSDT', 'SELL', 0.1, 43250)
      },
      cancelAllOrders: () => {
        warning('Orders Cancelled', 'All open orders have been cancelled')
      },
      emergencyStop: () => {
        error('Emergency Stop', 'All trading has been halted')
        systemAlert('Emergency stop activated', 'high')
      },
      focusSymbolSearch: () => {
        // Focus symbol search input
        const searchInput = document.querySelector('[data-search="symbol"]') as HTMLInputElement
        searchInput?.focus()
      }
    })
  }, [registerTradingShortcuts, success, error, warning, orderFilled, systemAlert])

  // Handle widget visibility toggle
  const toggleWidgetVisibility = useCallback((widgetId: string) => {
    // Implementation for toggling widget visibility
    console.log('Toggle widget:', widgetId)
  }, [])

  // Handle widget favoriting
  const toggleWidgetFavorite = useCallback((widgetId: string) => {
    setFavoriteWidgets(prev => {
      const newSet = new Set(prev)
      if (newSet.has(widgetId)) {
        newSet.delete(widgetId)
      } else {
        newSet.add(widgetId)
      }
      return newSet
    })
  }, [])

  // Filter widgets based on search
  const filteredWidgets = useMemo(() => {
    if (!searchQuery) return availableWidgets
    return availableWidgets.filter(widget =>
      widget.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      widget.category.toLowerCase().includes(searchQuery.toLowerCase())
    )
  }, [availableWidgets, searchQuery])

  // Prevent hydration mismatch
  useEffect(() => {
    setMounted(true)
  }, [])

  if (!mounted) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <div className="animate-pulse text-muted-foreground">Loading HFT Dashboard...</div>
      </div>
    )
  }

  // Enhanced navigation with descriptions and shortcuts
  const navigation = [
    { 
      name: 'Overview', 
      icon: Activity, 
      view: 'overview' as const,
      description: 'System overview and real-time metrics',
      shortcut: 'Ctrl+1',
      badge: metrics.systemHealth < 95 ? 'warning' : null
    },
    { 
      name: 'Live Trading', 
      icon: TrendingUp, 
      view: 'trading' as const,
      description: 'Real-time trading interface',
      shortcut: 'Ctrl+2',
      badge: metrics.orders > 0 ? 'active' : null
    },
    { 
      name: 'Backtesting', 
      icon: BarChart3, 
      view: 'backtesting' as const,
      description: 'Strategy backtesting and analysis',
      shortcut: 'Ctrl+3'
    },
    { 
      name: 'Optimization', 
      icon: Brain, 
      view: 'optimization' as const,
      description: 'Genetic algorithm optimization',
      shortcut: 'Ctrl+4'
    },
    { 
      name: 'Risk Management', 
      icon: Shield, 
      view: 'risk' as const,
      description: 'Risk monitoring and controls',
      shortcut: 'Ctrl+5',
      badge: metrics.riskScore > 0.5 ? 'danger' : null
    },
    { 
      name: 'Performance', 
      icon: Gauge, 
      view: 'performance' as const,
      description: 'System performance analytics',
      shortcut: 'Ctrl+6'
    },
  ]




  return (
    <div className={cn(
      "h-screen flex bg-gradient-to-br from-background via-background/95 to-background text-foreground transition-all duration-300",
      isFullscreen && "overflow-hidden"
    )}>
      {/* Enhanced Sidebar */}
      <div className={cn(
        'flex flex-col glass border-r border-border/50 transition-all duration-300 ease-in-out',
        sidebarCollapsed ? 'w-16' : 'w-80'
      )}>
        {/* Header with Theme Controls */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-border/50">
          <div className={cn(
            "flex items-center space-x-3 transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center justify-center w-10 h-10 bg-gradient-to-r from-primary to-primary/80 rounded-xl shadow-lg">
              <Zap className="h-6 w-6 text-primary-foreground" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gradient">
                HFT Platform
              </h1>
              <p className="text-xs text-muted-foreground">High-Frequency Trading</p>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            {!sidebarCollapsed && (
              <>
                <button
                  onClick={toggleTheme}
                  className="p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  title="Toggle theme"
                >
                  {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
                </button>
                <button
                  onClick={showShortcuts}
                  className="p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  title="Keyboard shortcuts"
                >
                  <Settings className="h-4 w-4" />
                </button>
              </>
            )}
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
            >
              {sidebarCollapsed ? <Menu className="h-4 w-4" /> : <X className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Enhanced System Status */}
        <div className="p-4 border-b border-border/50">
          <div className={cn(
            "transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-medium text-muted-foreground tracking-wider">SYSTEM STATUS</span>
              <div className="flex items-center space-x-2">
                {isConnected ? (
                  <>
                    <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                    <span className="text-xs font-medium text-green-400">LIVE</span>
                  </>
                ) : (
                  <>
                    <div className="w-2 h-2 bg-red-400 rounded-full animate-pulse"></div>
                    <span className="text-xs font-medium text-red-400">OFFLINE</span>
                  </>
                )}
              </div>
            </div>
            
            {/* Enhanced Metrics */}
            <div className="space-y-3">
              <MetricRow
                label="Latency"
                value={`${metrics.latency.toFixed(1)}ms`}
                status={metrics.latency < 5 ? 'good' : metrics.latency < 10 ? 'warning' : 'danger'}
                trend={Math.random() > 0.5 ? 'up' : 'down'}
              />
              <MetricRow
                label="P&L"
                value={`$${metrics.pnl.toLocaleString()}`}
                status={metrics.pnlChange >= 0 ? 'good' : 'danger'}
                trend={metrics.pnlChange >= 0 ? 'up' : 'down'}
              />
              <MetricRow
                label="Health"
                value={`${metrics.systemHealth.toFixed(1)}%`}
                status={metrics.systemHealth > 95 ? 'good' : metrics.systemHealth > 90 ? 'warning' : 'danger'}
                trend="up"
              />
              <MetricRow
                label="Orders/s"
                value={metrics.ordersPerSecond.toString()}
                status="good"
                trend="up"
              />
            </div>
          </div>
        </div>

        {/* Enhanced Navigation */}
        <nav className="flex-1 p-4 overflow-y-auto">
          <div className="space-y-2">
            {navigation.map((item) => (
              <button
                key={item.view}
                onClick={() => setActiveView(item.view)}
                className={cn(
                  'w-full flex items-center px-4 py-3 text-sm font-medium rounded-xl transition-all duration-200 group relative',
                  activeView === item.view
                    ? 'bg-gradient-to-r from-primary/20 to-primary/10 text-primary border border-primary/30 shadow-lg shadow-primary/10'
                    : 'text-muted-foreground hover:text-foreground hover:bg-muted/50 hover-lift'
                )}
              >
                <item.icon className={cn(
                  'flex-shrink-0 transition-colors',
                  sidebarCollapsed ? 'h-5 w-5' : 'h-5 w-5 mr-3',
                  activeView === item.view ? 'text-primary' : 'text-muted-foreground group-hover:text-foreground'
                )} />
                
                <div className={cn(
                  "transition-opacity duration-300 text-left flex-1",
                  sidebarCollapsed && "opacity-0"
                )}>
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-medium">{item.name}</div>
                      <div className="text-xs text-muted-foreground group-hover:text-muted-foreground/80">
                        {item.description}
                      </div>
                    </div>
                    {item.badge && (
                      <div className={cn(
                        "px-2 py-1 text-xs rounded-full font-medium",
                        item.badge === 'active' && "bg-green-500/20 text-green-400",
                        item.badge === 'warning' && "bg-yellow-500/20 text-yellow-400",
                        item.badge === 'danger' && "bg-red-500/20 text-red-400"
                      )}>
                        {item.badge === 'active' && '●'}
                        {item.badge === 'warning' && '⚠'}
                        {item.badge === 'danger' && '!'}
                      </div>
                    )}
                  </div>
                  {!sidebarCollapsed && (
                    <div className="text-xs text-muted-foreground/60 mt-1">
                      {item.shortcut}
                    </div>
                  )}
                </div>
              </button>
            ))}
          </div>
        </nav>

        {/* Enhanced User Profile */}
        <div className="p-4 border-t border-border/50">
          <div className={cn(
            "transition-opacity duration-300",
            sidebarCollapsed && "opacity-0"
          )}>
            <div className="flex items-center mb-4">
              <div className="flex-shrink-0">
                <div className="w-10 h-10 bg-gradient-to-r from-primary to-primary/80 rounded-xl flex items-center justify-center shadow-lg">
                  <span className="text-sm font-bold text-primary-foreground">HT</span>
                </div>
              </div>
              <div className="ml-3 flex-1">
                <p className="text-sm font-medium text-foreground">HFT Trader</p>
                <p className="text-xs text-muted-foreground">trader@hft.demo</p>
              </div>
            </div>
            
            <button
              onClick={() => window.location.reload()}
              className="flex items-center w-full px-3 py-2 text-sm text-muted-foreground hover:text-foreground hover:bg-muted/50 rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4 mr-3" />
              Refresh Session
            </button>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Enhanced Top Bar */}
        <div className="h-16 glass border-b border-border/50 flex items-center justify-between px-6">
          <div className="flex items-center space-x-6">
            <div className="flex items-center space-x-3">
              <h2 className="text-xl font-bold text-foreground">
                {navigation.find(nav => nav.view === activeView)?.name || 'Dashboard'}
              </h2>
              <div className="flex items-center space-x-2 text-sm text-muted-foreground">
                <Clock className="h-4 w-4" />
                <span className="font-mono">{new Date().toLocaleTimeString()}</span>
              </div>
            </div>
            
            {/* Search Bar */}
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search widgets, symbols..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                data-search="symbol"
                className="pl-10 pr-4 py-2 w-64 bg-muted/30 border border-border/50 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary/50 transition-all"
              />
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            {/* Quick Stats */}
            <div className="hidden lg:flex items-center space-x-6 text-sm">
              <QuickStat
                icon={<Target className="h-4 w-4 text-cyan-400" />}
                label="Latency"
                value={`${metrics.latency.toFixed(1)}ms`}
                status={metrics.latency < 5 ? 'good' : 'warning'}
              />
              <QuickStat
                icon={<DollarSign className="h-4 w-4 text-green-400" />}
                label="P&L"
                value={`$${metrics.pnl.toLocaleString()}`}
                status={metrics.pnlChange >= 0 ? 'good' : 'danger'}
              />
              <QuickStat
                icon={<Activity className="h-4 w-4 text-blue-400" />}
                label="Orders/s"
                value={metrics.ordersPerSecond.toString()}
                status="good"
              />
            </div>
            
            {/* Action Buttons */}
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setCustomizationMode(!customizationMode)}
                className={cn(
                  "p-2 rounded-lg transition-colors",
                  customizationMode
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
                )}
                title="Customize dashboard"
              >
                <Layout className="h-4 w-4" />
              </button>
              
              <button
                onClick={() => setIsFullscreen(!isFullscreen)}
                className="p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                title="Toggle fullscreen"
              >
                {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
              </button>
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-auto p-6">
          {activeView === 'overview' && (
            <WorldClassOverviewDashboard 
              metrics={metrics} 
              widgets={filteredWidgets}
              customizationMode={customizationMode}
              onToggleWidget={toggleWidgetVisibility}
              onToggleFavorite={toggleWidgetFavorite}
              favoriteWidgets={favoriteWidgets}
            />
          )}
          {activeView === 'trading' && <HFTTradingDashboard />}
          {activeView === 'backtesting' && <ComingSoonModule title="Backtesting" />}
          {activeView === 'optimization' && <ComingSoonModule title="Optimization" />}
          {activeView === 'risk' && <ComingSoonModule title="Risk Management" />}
          {activeView === 'performance' && <ComingSoonModule title="Performance Analytics" />}
        </div>
      </div>
    </div>
  )
}

// Supporting Components

// Metric Row Component
function MetricRow({
  label,
  value,
  status,
  trend
}: {
  label: string
  value: string
  status: 'good' | 'warning' | 'danger'
  trend: 'up' | 'down'
}) {
  const statusColors = {
    good: 'text-green-400',
    warning: 'text-yellow-400',
    danger: 'text-red-400'
  }

  return (
    <div className="flex justify-between items-center">
      <span className="text-xs text-muted-foreground">{label}</span>
      <div className="flex items-center space-x-2">
        <span className={cn("text-xs font-mono font-semibold", statusColors[status])}>
          {value}
        </span>
        {trend === 'up' ? (
          <ArrowUpRight className="h-3 w-3 text-green-400" />
        ) : (
          <ArrowDownRight className="h-3 w-3 text-red-400" />
        )}
      </div>
    </div>
  )
}

// Quick Stat Component
function QuickStat({
  icon,
  label,
  value,
  status
}: {
  icon: React.ReactNode
  label: string
  value: string
  status: 'good' | 'warning' | 'danger'
}) {
  const statusColors = {
    good: 'text-green-400',
    warning: 'text-yellow-400',
    danger: 'text-red-400'
  }

  return (
    <div className="flex items-center space-x-2">
      {icon}
      <div>
        <div className="text-xs text-muted-foreground">{label}</div>
        <div className={cn("text-sm font-mono font-semibold", statusColors[status])}>
          {value}
        </div>
      </div>
    </div>
  )
}

// World Class Overview Dashboard
function WorldClassOverviewDashboard({
  metrics,
  widgets,
  customizationMode,
  onToggleWidget,
  onToggleFavorite,
  favoriteWidgets
}: {
  metrics: any
  widgets: DashboardWidget[]
  customizationMode: boolean
  onToggleWidget: (id: string) => void
  onToggleFavorite: (id: string) => void
  favoriteWidgets: Set<string>
}) {
  return (
    <div className="space-y-6">
      {/* Key Performance Indicators */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <EnhancedMetricCard
          title="System Latency"
          value={`${metrics.latency.toFixed(1)}ms`}
          change={-0.2}
          icon={<Zap className="h-6 w-6" />}
          color="cyan"
          target={5.0}
          description="Average execution latency"
        />
        <EnhancedMetricCard
          title="Throughput"
          value={`${metrics.throughput.toLocaleString()}`}
          change={5.4}
          icon={<Activity className="h-6 w-6" />}
          color="blue"
          description="Orders processed per hour"
        />
        <EnhancedMetricCard
          title="P&L Today"
          value={`$${metrics.pnl.toLocaleString()}`}
          change={metrics.pnlChange}
          icon={<DollarSign className="h-6 w-6" />}
          color={metrics.pnlChange >= 0 ? "green" : "red"}
          description="Realized and unrealized P&L"
        />
        <EnhancedMetricCard
          title="System Health"
          value={`${metrics.systemHealth.toFixed(1)}%`}
          change={0.3}
          icon={<Shield className="h-6 w-6" />}
          color="emerald"
          target={95.0}
          description="Overall system performance"
        />
      </div>

      {/* Advanced Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        {/* Price Performance Chart */}
        <div className="xl:col-span-2">
          <AdvancedWidgetCard
            title="Price Performance"
            subtitle="Real-time price and volume analysis"
            customizationMode={customizationMode}
            onToggleFavorite={() => onToggleFavorite('price-chart')}
            isFavorite={favoriteWidgets.has('price-chart')}
            actions={
              <div className="flex items-center space-x-2">
                <button className="p-1 rounded text-xs bg-primary/10 text-primary">1m</button>
                <button className="p-1 rounded text-xs text-muted-foreground hover:text-foreground">5m</button>
                <button className="p-1 rounded text-xs text-muted-foreground hover:text-foreground">15m</button>
                <button className="p-1 rounded text-xs text-muted-foreground hover:text-foreground">1h</button>
              </div>
            }
          >
            <HFTPerformanceChart height={300} type="area" />
          </AdvancedWidgetCard>
        </div>

        {/* System Latency Monitor */}
        <div>
          <AdvancedWidgetCard
            title="Latency Monitor"
            subtitle="Real-time system latency tracking"
            customizationMode={customizationMode}
            onToggleFavorite={() => onToggleFavorite('latency-monitor')}
            isFavorite={favoriteWidgets.has('latency-monitor')}
          >
            <LatencyChart height={300} />
          </AdvancedWidgetCard>
        </div>
      </div>

      {/* Volume Profile and System Health */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Volume Profile */}
        <div className="lg:col-span-2">
          <AdvancedWidgetCard
            title="Volume Profile"
            subtitle="Buy/sell volume distribution analysis"
            customizationMode={customizationMode}
            onToggleFavorite={() => onToggleFavorite('volume-profile')}
            isFavorite={favoriteWidgets.has('volume-profile')}
            actions={
              <div className="flex items-center space-x-4 text-sm">
                <div className="flex items-center space-x-2">
                  <div className="w-3 h-3 bg-green-400 rounded-full"></div>
                  <span className="text-muted-foreground">Buy Volume</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-3 h-3 bg-red-400 rounded-full"></div>
                  <span className="text-muted-foreground">Sell Volume</span>
                </div>
              </div>
            }
          >
            <VolumeProfileChart height={250} />
          </AdvancedWidgetCard>
        </div>

        {/* System Health Panel */}
        <div>
          <AdvancedWidgetCard
            title="System Health"
            subtitle="Real-time system monitoring"
            customizationMode={customizationMode}
            onToggleFavorite={() => onToggleFavorite('system-health')}
            isFavorite={favoriteWidgets.has('system-health')}
          >
            <div className="space-y-4">
              <SystemHealthIndicator
                label="CPU Usage"
                value={metrics.cpuUsage}
                max={100}
                unit="%"
                color="blue"
                threshold={80}
              />
              <SystemHealthIndicator
                label="Memory"
                value={metrics.memoryUsage}
                max={100}
                unit="%"
                color="green"
                threshold={85}
              />
              <SystemHealthIndicator
                label="Network"
                value={metrics.networkLatency}
                max={100}
                unit="ms"
                color="cyan"
                threshold={50}
              />
              <SystemHealthIndicator
                label="Disk I/O"
                value={metrics.diskIO}
                max={100}
                unit="%"
                color="purple"
                threshold={70}
              />
            </div>
          </AdvancedWidgetCard>
        </div>
      </div>

      {/* Trading Activity Feed */}
      <AdvancedWidgetCard
        title="Live Trading Activity"
        subtitle="Real-time trading operations and order flow"
        customizationMode={customizationMode}
        onToggleFavorite={() => onToggleFavorite('trading-activity')}
        isFavorite={favoriteWidgets.has('trading-activity')}
        actions={
          <div className="flex items-center space-x-2">
            <button className="px-3 py-1 text-xs bg-muted rounded-lg hover:bg-muted/80 transition-colors">
              Filter
            </button>
            <button className="px-3 py-1 text-xs bg-muted rounded-lg hover:bg-muted/80 transition-colors">
              Export
            </button>
          </div>
        }
      >
        <TradingActivityTable />
      </AdvancedWidgetCard>
    </div>
  )
}

// Enhanced Metric Card Component
function EnhancedMetricCard({
  title,
  value,
  change,
  icon,
  color,
  target,
  description
}: {
  title: string
  value: string
  change: number
  icon: React.ReactNode
  color: string
  target?: number
  description?: string
}) {
  const colorClasses = {
    cyan: 'from-cyan-500/20 to-cyan-600/20 border-cyan-500/30 text-cyan-400',
    blue: 'from-blue-500/20 to-blue-600/20 border-blue-500/30 text-blue-400',
    green: 'from-green-500/20 to-green-600/20 border-green-500/30 text-green-400',
    red: 'from-red-500/20 to-red-600/20 border-red-500/30 text-red-400',
    emerald: 'from-emerald-500/20 to-emerald-600/20 border-emerald-500/30 text-emerald-400',
    purple: 'from-purple-500/20 to-purple-600/20 border-purple-500/30 text-purple-400'
  }

  return (
    <div className={cn(
      'glass rounded-xl p-6 transition-all duration-300 hover:scale-105 hover-glow group',
      colorClasses[color as keyof typeof colorClasses]
    )}>
      <div className="flex items-center justify-between mb-4">
        <div className="text-muted-foreground group-hover:text-foreground transition-colors">
          {icon}
        </div>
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

      <div className="space-y-2">
        <div className="text-3xl font-bold text-foreground font-mono">
          {value}
        </div>
        <div className="text-sm font-medium text-muted-foreground">
          {title}
        </div>
        {description && (
          <div className="text-xs text-muted-foreground/80">
            {description}
          </div>
        )}
        {target && (
          <div className="text-xs text-muted-foreground">
            Target: {target}
          </div>
        )}
      </div>
    </div>
  )
}

// Advanced Widget Card Component
function AdvancedWidgetCard({
  title,
  subtitle,
  children,
  customizationMode,
  onToggleFavorite,
  isFavorite,
  actions
}: {
  title: string
  subtitle?: string
  children: React.ReactNode
  customizationMode: boolean
  onToggleFavorite: () => void
  isFavorite: boolean
  actions?: React.ReactNode
}) {
  return (
    <div className="glass rounded-xl p-6 transition-all duration-300 hover:shadow-lg group">
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <div className="flex items-center space-x-2">
            <h3 className="text-lg font-semibold text-foreground">{title}</h3>
            {customizationMode && (
              <button
                onClick={onToggleFavorite}
                className={cn(
                  "p-1 rounded transition-colors",
                  isFavorite ? "text-yellow-400" : "text-muted-foreground hover:text-foreground"
                )}
              >
                <Star className={cn("h-4 w-4", isFavorite && "fill-current")} />
              </button>
            )}
          </div>
          {subtitle && (
            <p className="text-sm text-muted-foreground mt-1">{subtitle}</p>
          )}
        </div>

        {actions && (
          <div className="flex items-center space-x-2">
            {actions}
          </div>
        )}

        {customizationMode && (
          <div className="flex items-center space-x-1 ml-2">
            <button className="p-1 rounded text-muted-foreground hover:text-foreground">
              <Eye className="h-4 w-4" />
            </button>
            <button className="p-1 rounded text-muted-foreground hover:text-foreground">
              <Settings className="h-4 w-4" />
            </button>
          </div>
        )}
      </div>

      <div className="relative">
        {children}
      </div>
    </div>
  )
}

// Enhanced System Health Indicator
function SystemHealthIndicator({
  label,
  value,
  max,
  unit,
  color,
  threshold
}: {
  label: string
  value: number
  max: number
  unit: string
  color: string
  threshold?: number
}) {
  const percentage = (value / max) * 100
  const isWarning = threshold && value > threshold

  const colorClasses = {
    blue: isWarning ? 'bg-yellow-500' : 'bg-blue-500',
    green: isWarning ? 'bg-yellow-500' : 'bg-green-500',
    cyan: isWarning ? 'bg-yellow-500' : 'bg-cyan-500',
    purple: isWarning ? 'bg-yellow-500' : 'bg-purple-500',
    red: 'bg-red-500',
    yellow: 'bg-yellow-500'
  }

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="text-sm text-muted-foreground">{label}</span>
        <div className="flex items-center space-x-2">
          <span className="text-sm font-mono text-foreground">{value}{unit}</span>
          {isWarning && <AlertTriangle className="h-4 w-4 text-yellow-400" />}
        </div>
      </div>
      <div className="w-full bg-muted/30 rounded-full h-2 overflow-hidden">
        <div
          className={cn(
            'h-2 rounded-full transition-all duration-500 ease-out',
            colorClasses[color as keyof typeof colorClasses]
          )}
          style={{ width: `${Math.min(percentage, 100)}%` }}
        />
      </div>
      {threshold && (
        <div className="text-xs text-muted-foreground">
          Threshold: {threshold}{unit}
        </div>
      )}
    </div>
  )
}

// Trading Activity Table Component
function TradingActivityTable() {
  const columns: Column[] = [
    {
      id: 'timestamp',
      header: 'Time',
      accessor: 'timestamp',
      width: 100,
      render: (value) => (
        <span className="font-mono text-xs text-muted-foreground">
          {value}
        </span>
      )
    },
    {
      id: 'action',
      header: 'Action',
      accessor: 'action',
      width: 80,
      render: (value) => (
        <span className={cn(
          'px-2 py-1 text-xs font-medium rounded-full',
          value === 'BUY' && 'bg-green-500/20 text-green-400',
          value === 'SELL' && 'bg-red-500/20 text-red-400',
          value === 'CANCEL' && 'bg-yellow-500/20 text-yellow-400'
        )}>
          {value}
        </span>
      )
    },
    {
      id: 'symbol',
      header: 'Symbol',
      accessor: 'symbol',
      width: 100,
      render: (value) => (
        <span className="font-medium text-foreground">{value}</span>
      )
    },
    {
      id: 'amount',
      header: 'Amount',
      accessor: 'amount',
      width: 100,
      align: 'right',
      render: (value) => (
        <span className="font-mono text-sm">{value.toFixed(3)}</span>
      )
    },
    {
      id: 'price',
      header: 'Price',
      accessor: 'price',
      width: 120,
      align: 'right',
      render: (value) => (
        <span className="font-mono text-sm">${value.toFixed(2)}</span>
      )
    },
    {
      id: 'status',
      header: 'Status',
      accessor: 'status',
      width: 80,
      render: (value) => (
        <span className={cn(
          'px-2 py-1 text-xs font-medium rounded-full',
          value === 'FILLED' && 'bg-green-500/20 text-green-400',
          value === 'PENDING' && 'bg-yellow-500/20 text-yellow-400',
          value === 'CANCELLED' && 'bg-red-500/20 text-red-400'
        )}>
          {value}
        </span>
      )
    }
  ]

  const data = Array.from({ length: 20 }, (_, i) => ({
    timestamp: new Date(Date.now() - i * 30000).toLocaleTimeString(),
    action: ['BUY', 'SELL', 'CANCEL'][Math.floor(Math.random() * 3)],
    symbol: ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'SOLUSDT'][Math.floor(Math.random() * 4)],
    amount: Math.random() * 2 + 0.1,
    price: 43000 + Math.random() * 1000,
    status: ['FILLED', 'PENDING', 'CANCELLED'][Math.floor(Math.random() * 3)]
  }))

  return (
    <AdvancedDataTable
      data={data}
      columns={columns}
      pageSize={10}
      maxHeight={400}
      stickyHeader={true}
    />
  )
}

// Coming Soon Module
function ComingSoonModule({ title }: { title: string }) {
  return (
    <div className="flex items-center justify-center h-full">
      <div className="text-center space-y-4">
        <div className="w-16 h-16 mx-auto bg-gradient-to-r from-primary/20 to-primary/10 rounded-xl flex items-center justify-center">
          <Brain className="h-8 w-8 text-primary" />
        </div>
        <div>
          <h3 className="text-xl font-semibold text-foreground mb-2">{title} Module</h3>
          <p className="text-muted-foreground">
            Advanced {title.toLowerCase()} features are coming soon with enhanced AI capabilities.
          </p>
        </div>
        <div className="flex items-center justify-center space-x-2 text-sm text-muted-foreground">
          <div className="w-2 h-2 bg-primary rounded-full animate-pulse"></div>
          <span>In Development</span>
        </div>
      </div>
    </div>
  )
}

// Widget Components (placeholders for now)
function SystemMetricsWidget({ metrics }: { metrics: any }) {
  return <div>System Metrics Widget</div>
}

function PriceChartWidget() {
  return <div>Price Chart Widget</div>
}

function OrderBookWidget() {
  return <div>Order Book Widget</div>
}

function LatencyMonitorWidget() {
  return <div>Latency Monitor Widget</div>
}

function TradingActivityWidget() {
  return <div>Trading Activity Widget</div>
}

function RiskDashboardWidget() {
  return <div>Risk Dashboard Widget</div>
}
