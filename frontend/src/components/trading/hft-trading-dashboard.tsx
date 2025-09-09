'use client'

import { useState, useEffect } from 'react'
import {
  TrendingUp,
  TrendingDown,
  Activity,
  DollarSign,
  Target,
  Zap,
  AlertTriangle,
  BarChart3,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
  Play,
  Pause,
  Square
} from 'lucide-react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { HFTPerformanceChart, LatencyChart, VolumeProfileChart } from '@/components/charts/hft-performance-chart'
import { cn } from '@/lib/utils'

export function HFTTradingDashboard() {
  const [selectedSymbol, setSelectedSymbol] = useState('BTCUSDT')
  const [tradingMode, setTradingMode] = useState<'manual' | 'auto'>('manual')
  const [isTrading, setIsTrading] = useState(false)
  const { subscribe, unsubscribe, tickers, orderbooks, recentTrades, isConnected } = useWebSocketStore()

  // Mock real-time trading data
  const [tradingData, setTradingData] = useState({
    price: 43250.50,
    change: 2.34,
    volume: 1234567,
    high: 44100.00,
    low: 42800.00,
    bid: 43249.50,
    ask: 43251.00,
    spread: 1.50,
    positions: [
      { symbol: 'BTCUSDT', side: 'LONG', size: 0.5, pnl: 125.50, entry: 43100.00 },
      { symbol: 'ETHUSDT', side: 'SHORT', size: 2.0, pnl: -45.20, entry: 2650.00 }
    ],
    orders: [
      { id: '1', symbol: 'BTCUSDT', side: 'BUY', size: 0.25, price: 43200.00, status: 'PENDING' },
      { id: '2', symbol: 'ETHUSDT', side: 'SELL', size: 1.0, price: 2680.00, status: 'FILLED' }
    ]
  })

  useEffect(() => {
    subscribe(selectedSymbol)
    return () => unsubscribe(selectedSymbol)
  }, [selectedSymbol, subscribe, unsubscribe])

  // Simulate real-time price updates
  useEffect(() => {
    const interval = setInterval(() => {
      setTradingData(prev => ({
        ...prev,
        price: prev.price + (Math.random() - 0.5) * 10,
        change: (Math.random() - 0.5) * 5,
        bid: prev.price - 0.5,
        ask: prev.price + 0.5,
        spread: Math.random() * 2 + 0.5
      }))
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  const symbols = ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'SOLUSDT', 'DOTUSDT']

  return (
    <div className="h-full flex flex-col bg-slate-900/50">
      {/* Trading Header */}
      <div className="bg-slate-800/50 border-b border-slate-700/50 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-6">
            {/* Symbol Selector */}
            <div className="flex items-center space-x-3">
              <select
                value={selectedSymbol}
                onChange={(e) => setSelectedSymbol(e.target.value)}
                className="bg-slate-700/50 border border-slate-600/50 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50"
              >
                {symbols.map(symbol => (
                  <option key={symbol} value={symbol}>{symbol}</option>
                ))}
              </select>
              
              {/* Price Display */}
              <div className="flex items-center space-x-2">
                <span className="text-2xl font-bold text-white">
                  ${tradingData.price.toLocaleString()}
                </span>
                <div className={cn(
                  "flex items-center space-x-1 px-2 py-1 rounded text-sm font-medium",
                  tradingData.change >= 0 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-red-500/20 text-red-400"
                )}>
                  {tradingData.change >= 0 ? (
                    <ArrowUpRight className="h-3 w-3" />
                  ) : (
                    <ArrowDownRight className="h-3 w-3" />
                  )}
                  <span>{Math.abs(tradingData.change).toFixed(2)}%</span>
                </div>
              </div>
            </div>

            {/* Trading Mode */}
            <div className="flex items-center space-x-2">
              <span className="text-sm text-slate-400">Mode:</span>
              <div className="flex bg-slate-700/50 rounded-lg p-1">
                <button
                  onClick={() => setTradingMode('manual')}
                  className={cn(
                    'px-3 py-1 text-sm rounded transition-colors',
                    tradingMode === 'manual'
                      ? 'bg-blue-600 text-white'
                      : 'text-slate-400 hover:text-white'
                  )}
                >
                  Manual
                </button>
                <button
                  onClick={() => setTradingMode('auto')}
                  className={cn(
                    'px-3 py-1 text-sm rounded transition-colors',
                    tradingMode === 'auto'
                      ? 'bg-blue-600 text-white'
                      : 'text-slate-400 hover:text-white'
                  )}
                >
                  Auto
                </button>
              </div>
            </div>
          </div>

          {/* Trading Controls */}
          <div className="flex items-center space-x-3">
            <div className="flex items-center space-x-2 text-sm">
              <div className={cn(
                "w-2 h-2 rounded-full",
                isConnected ? "bg-green-400" : "bg-red-400"
              )} />
              <span className="text-slate-400">
                {isConnected ? "Connected" : "Disconnected"}
              </span>
            </div>
            
            <button
              onClick={() => setIsTrading(!isTrading)}
              className={cn(
                'flex items-center space-x-2 px-4 py-2 rounded-lg font-medium transition-colors',
                isTrading
                  ? 'bg-red-600 hover:bg-red-700 text-white'
                  : 'bg-green-600 hover:bg-green-700 text-white'
              )}
            >
              {isTrading ? (
                <>
                  <Square className="h-4 w-4" />
                  <span>Stop Trading</span>
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" />
                  <span>Start Trading</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Main Trading Interface */}
      <div className="flex-1 grid grid-cols-12 gap-4 p-4">
        {/* Left Panel - Market Data */}
        <div className="col-span-3 space-y-4">
          {/* Market Stats */}
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-medium text-slate-400 mb-3">Market Stats</h3>
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-sm text-slate-400">24h High</span>
                <span className="text-sm font-mono text-white">${tradingData.high.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-400">24h Low</span>
                <span className="text-sm font-mono text-white">${tradingData.low.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-400">Volume</span>
                <span className="text-sm font-mono text-white">{tradingData.volume.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-slate-400">Spread</span>
                <span className="text-sm font-mono text-cyan-400">${tradingData.spread.toFixed(2)}</span>
              </div>
            </div>
          </div>

          {/* Order Book */}
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-medium text-slate-400 mb-3">Order Book</h3>
            <div className="space-y-2">
              {/* Asks */}
              <div className="space-y-1">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="flex justify-between text-xs">
                    <span className="text-red-400">${(tradingData.ask + i * 0.5).toFixed(2)}</span>
                    <span className="text-slate-400">{(Math.random() * 10).toFixed(3)}</span>
                  </div>
                ))}
              </div>
              
              {/* Spread */}
              <div className="border-t border-slate-700/50 pt-2 pb-2">
                <div className="text-center text-xs text-cyan-400 font-mono">
                  Spread: ${tradingData.spread.toFixed(2)}
                </div>
              </div>
              
              {/* Bids */}
              <div className="space-y-1">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="flex justify-between text-xs">
                    <span className="text-green-400">${(tradingData.bid - i * 0.5).toFixed(2)}</span>
                    <span className="text-slate-400">{(Math.random() * 10).toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Center Panel - Chart */}
        <div className="col-span-6">
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4 h-full">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-medium text-slate-400">Price Chart</h3>
              <div className="flex items-center space-x-2 text-xs">
                <button className="px-2 py-1 bg-blue-600 text-white rounded">1m</button>
                <button className="px-2 py-1 text-slate-400 hover:text-white">5m</button>
                <button className="px-2 py-1 text-slate-400 hover:text-white">15m</button>
                <button className="px-2 py-1 text-slate-400 hover:text-white">1h</button>
              </div>
            </div>
            
            {/* Real-time Trading Chart */}
            <div className="h-full">
              <HFTPerformanceChart height={400} type="area" />
            </div>
          </div>
        </div>

        {/* Right Panel - Trading & Positions */}
        <div className="col-span-3 space-y-4">
          {/* Quick Trade */}
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-medium text-slate-400 mb-3">Quick Trade</h3>
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-2">
                <button className="bg-green-600/20 border border-green-500/30 text-green-400 py-2 rounded-lg text-sm font-medium hover:bg-green-600/30 transition-colors">
                  BUY
                </button>
                <button className="bg-red-600/20 border border-red-500/30 text-red-400 py-2 rounded-lg text-sm font-medium hover:bg-red-600/30 transition-colors">
                  SELL
                </button>
              </div>
              
              <div className="space-y-2">
                <input
                  type="number"
                  placeholder="Amount"
                  className="w-full bg-slate-700/50 border border-slate-600/50 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                />
                <input
                  type="number"
                  placeholder="Price"
                  className="w-full bg-slate-700/50 border border-slate-600/50 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                />
              </div>
              
              <button className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-lg text-sm font-medium transition-colors">
                Place Order
              </button>
            </div>
          </div>

          {/* Positions */}
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-medium text-slate-400 mb-3">Open Positions</h3>
            <div className="space-y-2">
              {tradingData.positions.map((position, i) => (
                <div key={i} className="flex justify-between items-center py-2 border-b border-slate-700/30 last:border-b-0">
                  <div>
                    <div className="text-sm font-medium text-white">{position.symbol}</div>
                    <div className="text-xs text-slate-400">{position.side} {position.size}</div>
                  </div>
                  <div className="text-right">
                    <div className={cn(
                      "text-sm font-medium",
                      position.pnl >= 0 ? "text-green-400" : "text-red-400"
                    )}>
                      ${position.pnl.toFixed(2)}
                    </div>
                    <div className="text-xs text-slate-400">${position.entry.toFixed(2)}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Orders */}
          <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-4">
            <h3 className="text-sm font-medium text-slate-400 mb-3">Recent Orders</h3>
            <div className="space-y-2">
              {tradingData.orders.map((order) => (
                <div key={order.id} className="flex justify-between items-center py-2 border-b border-slate-700/30 last:border-b-0">
                  <div>
                    <div className="text-sm font-medium text-white">{order.symbol}</div>
                    <div className="text-xs text-slate-400">{order.side} {order.size}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium text-white">${order.price.toFixed(2)}</div>
                    <div className={cn(
                      "text-xs",
                      order.status === 'FILLED' ? "text-green-400" : "text-yellow-400"
                    )}>
                      {order.status}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
