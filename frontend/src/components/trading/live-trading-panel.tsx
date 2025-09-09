/**
 * Live Trading Panel - Real-time trading interface
 * Displays live account data, positions, and orders from Delta Exchange
 */

'use client'

import { useState, useEffect } from 'react'
import { useLiveData, useAccountSummary } from '@/hooks/use-live-data'
import { 
  DollarSign, 
  TrendingUp, 
  TrendingDown, 
  Activity,
  Target,
  AlertTriangle,
  RefreshCw,
  Eye,
  EyeOff
} from 'lucide-react'
import { cn } from '@/lib/utils'

export function LiveTradingPanel() {
  const liveData = useLiveData()
  const accountSummary = useAccountSummary()
  const [showBalances, setShowBalances] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await liveData.refreshData()
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Account Summary */}
      <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Live Account Summary</h3>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowBalances(!showBalances)}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50 transition-colors"
            >
              {showBalances ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
            </button>
            <button
              onClick={handleRefresh}
              disabled={refreshing}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50 transition-colors disabled:opacity-50"
            >
              <RefreshCw className={cn("h-4 w-4", refreshing && "animate-spin")} />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400">Total Balance</p>
                <p className="text-xl font-bold text-white">
                  {showBalances ? `$${accountSummary.balance.toFixed(2)}` : '••••••'}
                </p>
              </div>
              <DollarSign className="h-8 w-8 text-blue-400" />
            </div>
          </div>

          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400">Available</p>
                <p className="text-xl font-bold text-white">
                  {showBalances ? `$${accountSummary.availableBalance.toFixed(2)}` : '••••••'}
                </p>
              </div>
              <Target className="h-8 w-8 text-green-400" />
            </div>
          </div>

          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400">Unrealized P&L</p>
                <p className={cn(
                  "text-xl font-bold",
                  accountSummary.pnl >= 0 ? "text-green-400" : "text-red-400"
                )}>
                  {showBalances ? `$${accountSummary.pnl.toFixed(2)}` : '••••••'}
                </p>
              </div>
              {accountSummary.pnl >= 0 ? (
                <TrendingUp className="h-8 w-8 text-green-400" />
              ) : (
                <TrendingDown className="h-8 w-8 text-red-400" />
              )}
            </div>
          </div>

          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400">Active Positions</p>
                <p className="text-xl font-bold text-white">
                  {accountSummary.totalPositions}
                </p>
              </div>
              <Activity className="h-8 w-8 text-cyan-400" />
            </div>
          </div>
        </div>
      </div>

      {/* Live Positions */}
      <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Live Positions</h3>
          <div className="flex items-center space-x-2 text-sm">
            <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
            <span className="text-slate-400">Real-time</span>
          </div>
        </div>

        {liveData.positions.length > 0 ? (
          <div className="space-y-3">
            {liveData.positions.map((position, index) => (
              <div key={index} className="bg-slate-700/30 rounded-lg p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={cn(
                      "w-3 h-3 rounded-full",
                      position.side === 'long' ? "bg-green-400" : "bg-red-400"
                    )}></div>
                    <div>
                      <p className="font-medium text-white">{position.symbol}</p>
                      <p className="text-sm text-slate-400">
                        {position.side.toUpperCase()} • {position.leverage}x
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="font-medium text-white">
                      {showBalances ? position.size.toFixed(4) : '••••'}
                    </p>
                    <p className="text-sm text-slate-400">
                      Entry: ${position.entry_price.toFixed(2)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-medium text-white">
                      ${position.mark_price.toFixed(2)}
                    </p>
                    <p className={cn(
                      "text-sm font-medium",
                      position.unrealized_pnl >= 0 ? "text-green-400" : "text-red-400"
                    )}>
                      {showBalances ? `$${position.unrealized_pnl.toFixed(2)}` : '••••'}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <AlertTriangle className="h-12 w-12 text-slate-400 mx-auto mb-3" />
            <p className="text-slate-400">No active positions</p>
            <p className="text-sm text-slate-500">Positions will appear here when you have open trades</p>
          </div>
        )}
      </div>

      {/* Live Orders */}
      <div className="bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Active Orders</h3>
          <div className="flex items-center space-x-2 text-sm">
            <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></div>
            <span className="text-slate-400">{accountSummary.activeOrders} active</span>
          </div>
        </div>

        {liveData.orders.length > 0 ? (
          <div className="space-y-3">
            {liveData.orders.slice(0, 10).map((order) => (
              <div key={order.id} className="bg-slate-700/30 rounded-lg p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={cn(
                      "w-3 h-3 rounded-full",
                      order.side === 'buy' ? "bg-green-400" : "bg-red-400"
                    )}></div>
                    <div>
                      <p className="font-medium text-white">{order.symbol}</p>
                      <p className="text-sm text-slate-400">
                        {order.side.toUpperCase()} • {order.type.toUpperCase()}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="font-medium text-white">
                      {showBalances ? order.quantity.toFixed(4) : '••••'}
                    </p>
                    <p className="text-sm text-slate-400">
                      {order.price ? `$${order.price.toFixed(2)}` : 'Market'}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className={cn(
                      "text-sm font-medium px-2 py-1 rounded",
                      order.status === 'open' ? "bg-blue-500/20 text-blue-400" :
                      order.status === 'filled' ? "bg-green-500/20 text-green-400" :
                      order.status === 'cancelled' ? "bg-red-500/20 text-red-400" :
                      "bg-yellow-500/20 text-yellow-400"
                    )}>
                      {order.status.toUpperCase()}
                    </p>
                    <p className="text-xs text-slate-500 mt-1">
                      {new Date(order.created_at).toLocaleTimeString()}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <Target className="h-12 w-12 text-slate-400 mx-auto mb-3" />
            <p className="text-slate-400">No active orders</p>
            <p className="text-sm text-slate-500">Orders will appear here when you place trades</p>
          </div>
        )}
      </div>

      {/* Connection Status */}
      {liveData.error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4">
          <div className="flex items-center space-x-3">
            <AlertTriangle className="h-5 w-5 text-red-400" />
            <div>
              <p className="text-red-400 font-medium">Connection Error</p>
              <p className="text-sm text-red-300">{liveData.error}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
