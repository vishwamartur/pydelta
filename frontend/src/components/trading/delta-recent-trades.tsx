/**
 * Delta Exchange Recent Trades
 * Real-time trades display in Delta Exchange style
 */

'use client'

import { useState, useEffect } from 'react'
import { Activity, TrendingUp, TrendingDown, Clock } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { TradeData } from '@/lib/stores/websocket-store'

interface DeltaRecentTradesProps {
  symbol: string
  trades: TradeData[]
  className?: string
}

export function DeltaRecentTrades({ symbol, trades, className }: DeltaRecentTradesProps) {
  const [filter, setFilter] = useState<'all' | 'buy' | 'sell'>('all')
  const [animatingTrades, setAnimatingTrades] = useState<Set<string>>(new Set())

  // Animate new trades
  useEffect(() => {
    if (trades.length > 0) {
      const latestTrade = trades[0]
      const tradeId = `${latestTrade.timestamp}-${latestTrade.price}`
      
      setAnimatingTrades(prev => new Set([...prev, tradeId]))
      
      const timer = setTimeout(() => {
        setAnimatingTrades(prev => {
          const newSet = new Set(prev)
          newSet.delete(tradeId)
          return newSet
        })
      }, 1000)

      return () => clearTimeout(timer)
    }
  }, [trades])

  const filteredTrades = trades.filter(trade => {
    if (filter === 'all') return true
    return trade.side === filter
  })

  const buyVolume = trades.filter(t => t.side === 'buy').reduce((sum, t) => sum + t.size, 0)
  const sellVolume = trades.filter(t => t.side === 'sell').reduce((sum, t) => sum + t.size, 0)
  const totalVolume = buyVolume + sellVolume
  const buyPercentage = totalVolume > 0 ? (buyVolume / totalVolume) * 100 : 50

  if (trades.length === 0) {
    return (
      <div className={cn('bg-slate-800 p-4', className)}>
        <div className="text-center text-slate-400">
          <Activity className="h-12 w-12 mx-auto mb-3 opacity-50" />
          <p className="text-sm font-medium">No Recent Trades</p>
          <p className="text-xs mt-1">Waiting for {symbol} trades...</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('bg-slate-800 flex flex-col h-full', className)}>
      {/* Header */}
      <div className="p-4 border-b border-slate-700">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-medium text-white">Recent Trades</h3>
          <div className="text-xs text-slate-400">{symbol}</div>
        </div>

        {/* Volume Distribution */}
        <div className="mb-3">
          <div className="flex justify-between text-xs text-slate-400 mb-1">
            <span>Buy: {buyPercentage.toFixed(1)}%</span>
            <span>Sell: {(100 - buyPercentage).toFixed(1)}%</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-2 overflow-hidden">
            <div className="h-full flex">
              <div 
                className="bg-green-500 transition-all duration-300"
                style={{ width: `${buyPercentage}%` }}
              />
              <div 
                className="bg-red-500 transition-all duration-300"
                style={{ width: `${100 - buyPercentage}%` }}
              />
            </div>
          </div>
        </div>

        {/* Filter Tabs */}
        <div className="flex space-x-1">
          {[
            { key: 'all', label: 'All', count: trades.length },
            { key: 'buy', label: 'Buy', count: trades.filter(t => t.side === 'buy').length },
            { key: 'sell', label: 'Sell', count: trades.filter(t => t.side === 'sell').length }
          ].map((tab) => (
            <button
              key={tab.key}
              onClick={() => setFilter(tab.key as any)}
              className={cn(
                "px-2 py-1 text-xs font-medium rounded transition-colors",
                filter === tab.key
                  ? "bg-blue-500/20 text-blue-400"
                  : "text-slate-400 hover:text-white hover:bg-slate-700/50"
              )}
            >
              {tab.label} ({tab.count})
            </button>
          ))}
        </div>

        {/* Column Headers */}
        <div className="grid grid-cols-3 gap-2 mt-3 text-xs font-medium text-slate-400">
          <div className="text-left">Price</div>
          <div className="text-right">Size</div>
          <div className="text-right">Time</div>
        </div>
      </div>

      {/* Trades List */}
      <div className="flex-1 overflow-y-auto">
        {filteredTrades.length === 0 ? (
          <div className="p-4 text-center text-slate-400">
            <p className="text-sm">No {filter} trades</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-700/30">
            {filteredTrades.slice(0, 50).map((trade, index) => {
              const tradeId = `${trade.timestamp}-${trade.price}`
              const isAnimating = animatingTrades.has(tradeId)
              
              return (
                <TradeItem
                  key={`${tradeId}-${index}`}
                  trade={trade}
                  isAnimating={isAnimating}
                />
              )
            })}
          </div>
        )}
      </div>

      {/* Footer Stats */}
      <div className="p-3 border-t border-slate-700 bg-slate-800/50">
        <div className="grid grid-cols-2 gap-4 text-xs">
          <div className="text-center">
            <p className="text-slate-400">24h Volume</p>
            <p className="text-white font-medium">
              {totalVolume.toLocaleString()} {symbol.replace('USDT', '')}
            </p>
          </div>
          <div className="text-center">
            <p className="text-slate-400">Last Price</p>
            <p className="text-white font-medium">
              ${trades[0]?.price.toFixed(2) || '0.00'}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

interface TradeItemProps {
  trade: TradeData
  isAnimating: boolean
}

function TradeItem({ trade, isAnimating }: TradeItemProps) {
  const formatTime = (timestamp: number) => {
    const date = new Date(timestamp)
    return date.toLocaleTimeString('en-US', { 
      hour12: false, 
      hour: '2-digit', 
      minute: '2-digit', 
      second: '2-digit' 
    })
  }

  const formatSize = (size: number) => {
    if (size >= 1000) {
      return (size / 1000).toFixed(1) + 'K'
    }
    return size.toFixed(4)
  }

  return (
    <div className={cn(
      "grid grid-cols-3 gap-2 px-4 py-2 text-xs font-mono hover:bg-slate-700/30 transition-all duration-200",
      isAnimating && "bg-blue-500/10 border-l-2 border-blue-500"
    )}>
      <div className={cn(
        "text-left font-medium",
        trade.side === 'buy' ? "text-green-400" : "text-red-400"
      )}>
        <div className="flex items-center space-x-1">
          {trade.side === 'buy' ? (
            <TrendingUp className="h-3 w-3" />
          ) : (
            <TrendingDown className="h-3 w-3" />
          )}
          <span>${trade.price.toFixed(2)}</span>
        </div>
      </div>
      
      <div className="text-right text-slate-300">
        {formatSize(trade.size)}
      </div>
      
      <div className="text-right text-slate-400">
        {formatTime(trade.timestamp)}
      </div>
    </div>
  )
}
