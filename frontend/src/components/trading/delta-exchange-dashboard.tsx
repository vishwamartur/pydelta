/**
 * Delta Exchange Trading Dashboard
 * Replicates the Delta Exchange trading interface design and functionality
 */

'use client'

import { useState, useEffect } from 'react'
import { 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  DollarSign, 
  Target,
  Settings,
  RefreshCw,
  Eye,
  EyeOff,
  Plus,
  Minus,
  X,
  Edit3,
  BarChart3,
  Clock,
  AlertTriangle,
  CheckCircle,
  Zap
} from 'lucide-react'
import { useLiveData, useAccountSummary } from '@/hooks/use-live-data'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { DeltaAccountPanel } from './delta-account-panel'
import { DeltaPositionsPanel } from './delta-positions-panel'
import { DeltaOrdersPanel } from './delta-orders-panel'
import { DeltaOrderForm } from './delta-order-form'
import { DeltaOrderBook } from './delta-order-book'
import { DeltaTradingChart } from './delta-trading-chart'
import { DeltaMarketSelector } from './delta-market-selector'
import { DeltaRecentTrades } from './delta-recent-trades'
import { cn } from '@/lib/utils'

interface DeltaExchangeDashboardProps {
  className?: string
}

export function DeltaExchangeDashboard({ className }: DeltaExchangeDashboardProps) {
  const [selectedSymbol, setSelectedSymbol] = useState('BTCUSDT')
  const [activeTab, setActiveTab] = useState<'positions' | 'orders' | 'trades' | 'history'>('positions')
  const [showBalances, setShowBalances] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  
  const liveData = useLiveData()
  const accountSummary = useAccountSummary()
  const { subscribe, unsubscribe, tickers, orderbooks, recentTrades, isConnected } = useWebSocketStore()

  useEffect(() => {
    // Subscribe to selected symbol data
    subscribe(selectedSymbol)
    
    return () => {
      unsubscribe(selectedSymbol)
    }
  }, [selectedSymbol, subscribe, unsubscribe])

  const currentTicker = tickers[selectedSymbol]
  const currentOrderbook = orderbooks[selectedSymbol]
  const currentTrades = recentTrades[selectedSymbol] || []

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await liveData.refreshData()
    } finally {
      setRefreshing(false)
    }
  }

  const tabs = [
    { 
      id: 'positions' as const, 
      label: 'Positions', 
      count: liveData.positions?.length || 0,
      color: 'text-blue-400'
    },
    { 
      id: 'orders' as const, 
      label: 'Orders', 
      count: liveData.orders?.length || 0,
      color: 'text-orange-400'
    },
    { 
      id: 'trades' as const, 
      label: 'Trades', 
      count: currentTrades.length,
      color: 'text-green-400'
    },
    { 
      id: 'history' as const, 
      label: 'History', 
      count: 0,
      color: 'text-purple-400'
    }
  ]

  return (
    <div className={cn('h-full flex flex-col bg-slate-950 text-white', className)}>
      {/* Top Header - Delta Exchange Style */}
      <div className="h-16 bg-slate-900 border-b border-slate-800 flex items-center justify-between px-6 shadow-lg">
        <div className="flex items-center space-x-6">
          {/* Delta Exchange Logo/Brand */}
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">Δ</span>
            </div>
            <div className="text-sm">
              <p className="text-white font-medium">Delta Exchange</p>
              <p className="text-xs text-slate-400">India</p>
            </div>
          </div>

          {/* Market Selector */}
          <DeltaMarketSelector
            selectedSymbol={selectedSymbol}
            onSymbolChange={setSelectedSymbol}
          />
          
          {/* Price Display */}
          {currentTicker && (
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <span className="text-2xl font-bold text-white">
                  ${currentTicker.price.toFixed(2)}
                </span>
                <div className={cn(
                  "flex items-center space-x-1 px-2 py-1 rounded text-sm font-medium",
                  currentTicker.change >= 0 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-red-500/20 text-red-400"
                )}>
                  {currentTicker.change >= 0 ? (
                    <TrendingUp className="h-3 w-3" />
                  ) : (
                    <TrendingDown className="h-3 w-3" />
                  )}
                  <span>{currentTicker.changePercent.toFixed(2)}%</span>
                </div>
              </div>
              
              <div className="flex items-center space-x-4 text-sm text-slate-400">
                <div>
                  <span className="text-slate-500">24h High:</span>
                  <span className="ml-1 text-white">${currentTicker.high.toFixed(2)}</span>
                </div>
                <div>
                  <span className="text-slate-500">24h Low:</span>
                  <span className="ml-1 text-white">${currentTicker.low.toFixed(2)}</span>
                </div>
                <div>
                  <span className="text-slate-500">Volume:</span>
                  <span className="ml-1 text-white">${currentTicker.volume.toLocaleString()}</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Connection Status & Controls */}
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2">
            <div className={cn(
              "w-2 h-2 rounded-full",
              isConnected ? "bg-green-400" : "bg-red-400"
            )}></div>
            <span className="text-sm text-slate-400">
              {isConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
          
          <button
            onClick={() => setShowBalances(!showBalances)}
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700 transition-colors"
          >
            {showBalances ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
          </button>
          
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={cn("h-4 w-4", refreshing && "animate-spin")} />
          </button>
        </div>
      </div>

      {/* Main Trading Interface */}
      <div className="flex-1 flex overflow-hidden bg-slate-950">
        {/* Left Panel - Account & Positions/Orders */}
        <div className="w-80 border-r border-slate-800 flex flex-col bg-slate-900">
          {/* Account Information */}
          <div className="border-b border-slate-700">
            <DeltaAccountPanel 
              accountData={liveData.accountData}
              showBalances={showBalances}
            />
          </div>

          {/* Tabs */}
          <div className="border-b border-slate-700">
            <div className="flex">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={cn(
                    "flex-1 px-4 py-3 text-sm font-medium border-b-2 transition-colors",
                    activeTab === tab.id
                      ? "border-blue-500 text-blue-400 bg-slate-800/50"
                      : "border-transparent text-slate-400 hover:text-white hover:bg-slate-800/30"
                  )}
                >
                  <div className="flex items-center justify-center space-x-2">
                    <span>{tab.label}</span>
                    {tab.count > 0 && (
                      <span className={cn(
                        "px-1.5 py-0.5 rounded-full text-xs font-bold",
                        "bg-slate-700 text-slate-300"
                      )}>
                        {tab.count}
                      </span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Tab Content */}
          <div className="flex-1 overflow-hidden">
            {activeTab === 'positions' && (
              <DeltaPositionsPanel 
                positions={liveData.positions}
                showBalances={showBalances}
              />
            )}
            {activeTab === 'orders' && (
              <DeltaOrdersPanel 
                orders={liveData.orders}
                showBalances={showBalances}
              />
            )}
            {activeTab === 'trades' && (
              <DeltaRecentTrades 
                symbol={selectedSymbol}
                trades={currentTrades}
              />
            )}
            {activeTab === 'history' && (
              <div className="p-4 text-center text-slate-400">
                <p className="text-sm">Trade history will be displayed here</p>
              </div>
            )}
          </div>
        </div>

        {/* Center Panel - Chart */}
        <div className="flex-1 flex flex-col">
          <DeltaTradingChart
            symbol={selectedSymbol}
            ticker={currentTicker}
            className="flex-1"
          />
        </div>

        {/* Right Panel - Order Book & Order Form */}
        <div className="w-80 border-l border-slate-700 flex flex-col">
          {/* Order Form */}
          <div className="border-b border-slate-700">
            <DeltaOrderForm
              symbol={selectedSymbol}
              ticker={currentTicker}
              orderbook={currentOrderbook}
              accountData={liveData.accountData}
            />
          </div>

          {/* Order Book */}
          <div className="flex-1">
            <DeltaOrderBook
              symbol={selectedSymbol}
              orderbook={currentOrderbook}
              ticker={currentTicker}
            />
          </div>
        </div>
      </div>
    </div>
  )
}
