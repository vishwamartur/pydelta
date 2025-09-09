'use client'

import { useMemo } from 'react'
import { cn, formatNumber } from '@/lib/utils'
import type { OrderbookData, TickerData } from '@/lib/stores/websocket-store'

interface OrderBookProps {
  symbol: string
  orderbook?: OrderbookData
  ticker?: TickerData
  className?: string
}

interface OrderBookLevel {
  price: number
  size: number
  total: number
  percentage: number
}

export function OrderBook({ symbol, orderbook, ticker, className }: OrderBookProps) {
  const { processedAsks, processedBids, maxTotal, spread, spreadPercentage } = useMemo(() => {
    if (!orderbook || !orderbook.bids?.length || !orderbook.asks?.length) {
      return {
        processedAsks: [],
        processedBids: [],
        maxTotal: 0,
        spread: 0,
        spreadPercentage: 0,
      }
    }

    // Process bids (buy orders) - highest price first
    const bids = orderbook.bids
      .slice(0, 15)
      .map(([price, size]) => ({ price, size }))
      .sort((a, b) => b.price - a.price)

    // Process asks (sell orders) - lowest price first
    const asks = orderbook.asks
      .slice(0, 15)
      .map(([price, size]) => ({ price, size }))
      .sort((a, b) => a.price - b.price)

    // Calculate cumulative totals
    let bidTotal = 0
    const processedBids: OrderBookLevel[] = bids.map((bid) => {
      bidTotal += bid.size
      return {
        ...bid,
        total: bidTotal,
        percentage: 0, // Will be calculated after we know maxTotal
      }
    })

    let askTotal = 0
    const processedAsks: OrderBookLevel[] = asks.map((ask) => {
      askTotal += ask.size
      return {
        ...ask,
        total: askTotal,
        percentage: 0, // Will be calculated after we know maxTotal
      }
    })

    // Find max total for percentage calculation
    const maxTotal = Math.max(
      Math.max(...processedBids.map(b => b.total)),
      Math.max(...processedAsks.map(a => a.total))
    )

    // Calculate percentages
    processedBids.forEach(bid => {
      bid.percentage = maxTotal > 0 ? (bid.total / maxTotal) * 100 : 0
    })

    processedAsks.forEach(ask => {
      ask.percentage = maxTotal > 0 ? (ask.total / maxTotal) * 100 : 0
    })

    // Calculate spread
    const bestBid = processedBids[0]?.price || 0
    const bestAsk = processedAsks[0]?.price || 0
    const spread = bestAsk - bestBid
    const spreadPercentage = bestBid > 0 ? (spread / bestBid) * 100 : 0

    return {
      processedAsks,
      processedBids,
      maxTotal,
      spread,
      spreadPercentage,
    }
  }, [orderbook])

  if (!orderbook) {
    return (
      <div className={cn('flex items-center justify-center h-full', className)}>
        <div className="text-center text-gray-500 dark:text-gray-400">
          <p className="text-sm">No order book data</p>
          <p className="text-xs mt-1">Waiting for {symbol} data...</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('flex flex-col h-full bg-white dark:bg-gray-800', className)}>
      {/* Header */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-medium text-gray-900 dark:text-white">
          Order Book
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
          <div className="text-right">Total</div>
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        {/* Asks (Sell Orders) */}
        <div className="h-1/2 overflow-y-auto">
          <div className="flex flex-col-reverse">
            {processedAsks.map((ask, index) => (
              <OrderBookRow
                key={`ask-${ask.price}-${index}`}
                level={ask}
                type="ask"
                maxTotal={maxTotal}
              />
            ))}
          </div>
        </div>

        {/* Spread */}
        <div className="px-3 py-2 border-y border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-700">
          <div className="flex items-center justify-between text-xs">
            <span className="text-gray-600 dark:text-gray-400">Spread:</span>
            <div className="text-right">
              <div className="font-mono text-gray-900 dark:text-white">
                {formatNumber(spread, 2, 8)}
              </div>
              <div className="text-gray-500 dark:text-gray-400">
                ({spreadPercentage.toFixed(3)}%)
              </div>
            </div>
          </div>
          
          {ticker && (
            <div className="flex items-center justify-between text-xs mt-1">
              <span className="text-gray-600 dark:text-gray-400">Last Price:</span>
              <span className={cn(
                'font-mono font-medium',
                ticker.change_24h > 0 ? 'text-green-500' : 
                ticker.change_24h < 0 ? 'text-red-500' : 'text-gray-500'
              )}>
                {formatNumber(ticker.price, 2, 8)}
              </span>
            </div>
          )}
        </div>

        {/* Bids (Buy Orders) */}
        <div className="h-1/2 overflow-y-auto">
          {processedBids.map((bid, index) => (
            <OrderBookRow
              key={`bid-${bid.price}-${index}`}
              level={bid}
              type="bid"
              maxTotal={maxTotal}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

interface OrderBookRowProps {
  level: OrderBookLevel
  type: 'bid' | 'ask'
  maxTotal: number
}

function OrderBookRow({ level, type, maxTotal }: OrderBookRowProps) {
  return (
    <div className="relative px-3 py-1 hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer group">
      {/* Background bar */}
      <div
        className={cn(
          'absolute inset-y-0 right-0 opacity-20',
          type === 'bid' ? 'bg-green-500' : 'bg-red-500'
        )}
        style={{ width: `${level.percentage}%` }}
      />
      
      {/* Content */}
      <div className="relative grid grid-cols-3 gap-2 text-xs">
        <div className={cn(
          'text-left font-mono',
          type === 'bid' ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
        )}>
          {formatNumber(level.price, 2, 8)}
        </div>
        <div className="text-right font-mono text-gray-900 dark:text-white">
          {formatNumber(level.size, 0, 8)}
        </div>
        <div className="text-right font-mono text-gray-600 dark:text-gray-400">
          {formatNumber(level.total, 0, 8)}
        </div>
      </div>
      
      {/* Tooltip on hover */}
      <div className="absolute left-0 top-full mt-1 px-2 py-1 bg-gray-900 text-white text-xs rounded shadow-lg opacity-0 group-hover:opacity-100 transition-opacity z-10 whitespace-nowrap">
        {type === 'bid' ? 'Buy' : 'Sell'} {formatNumber(level.size, 0, 8)} at {formatNumber(level.price, 2, 8)}
      </div>
    </div>
  )
}
