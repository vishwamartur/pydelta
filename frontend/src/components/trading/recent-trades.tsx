'use client'

import { cn, formatNumber, formatRelativeTime } from '@/lib/utils'
import type { TradeData } from '@/lib/stores/websocket-store'

interface RecentTradesProps {
  symbol: string
  trades: TradeData[]
  className?: string
}

export function RecentTrades({ symbol, trades, className }: RecentTradesProps) {
  if (trades.length === 0) {
    return (
      <div className={cn('flex items-center justify-center h-full', className)}>
        <div className="text-center text-gray-500 dark:text-gray-400">
          <p className="text-sm">No recent trades</p>
          <p className="text-xs mt-1">Waiting for {symbol} trades...</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('flex flex-col h-full bg-white dark:bg-gray-800', className)}>
      {/* Header */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-medium text-gray-900 dark:text-white">
          Recent Trades
        </h3>
        <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          {symbol}
        </div>
      </div>

      {/* Column Headers */}
      <div className="px-3 py-2 border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-700">
        <div className="grid grid-cols-3 gap-2 text-xs font-medium text-gray-600 dark:text-gray-400">
          <div className="text-left">Price</div>
          <div className="text-right">Size</div>
          <div className="text-right">Time</div>
        </div>
      </div>

      {/* Trades List */}
      <div className="flex-1 overflow-y-auto">
        <div className="divide-y divide-gray-100 dark:divide-gray-700">
          {trades.map((trade, index) => (
            <TradeItem key={`${trade.timestamp}-${index}`} trade={trade} />
          ))}
        </div>
      </div>
    </div>
  )
}

interface TradeItemProps {
  trade: TradeData
}

function TradeItem({ trade }: TradeItemProps) {
  const isBuy = trade.side === 'buy'

  return (
    <div className="px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
      <div className="grid grid-cols-3 gap-2 text-xs">
        {/* Price */}
        <div className={cn(
          'text-left font-mono font-medium',
          isBuy ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
        )}>
          {formatNumber(trade.price, 2, 8)}
        </div>

        {/* Size */}
        <div className="text-right font-mono text-gray-900 dark:text-white">
          {formatNumber(trade.size, 0, 8)}
        </div>

        {/* Time */}
        <div className="text-right text-gray-500 dark:text-gray-400">
          {formatRelativeTime(trade.timestamp)}
        </div>
      </div>
    </div>
  )
}
