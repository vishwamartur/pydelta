/**
 * Delta Exchange Order Book
 * Real-time order book display in Delta Exchange style
 */

'use client'

import { useMemo } from 'react'
import { cn } from '@/lib/utils'
import type { OrderbookData, TickerData } from '@/lib/stores/websocket-store'

interface DeltaOrderBookProps {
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

export function DeltaOrderBook({ symbol, orderbook, ticker, className }: DeltaOrderBookProps) {
  const { processedAsks, processedBids, spread, spreadPercentage } = useMemo(() => {
    if (!orderbook || !orderbook.asks || !orderbook.bids) {
      return { processedAsks: [], processedBids: [], spread: 0, spreadPercentage: 0 }
    }

    // Process asks (sell orders) - sort ascending by price
    const asks = [...orderbook.asks]
      .sort((a, b) => a[0] - b[0])
      .slice(0, 15)

    // Process bids (buy orders) - sort descending by price  
    const bids = [...orderbook.bids]
      .sort((a, b) => b[0] - a[0])
      .slice(0, 15)

    // Calculate totals and percentages for asks
    let askTotal = 0
    const processedAsks: OrderBookLevel[] = asks.map(([price, size]) => {
      askTotal += size
      return { price, size, total: askTotal, percentage: 0 }
    })

    // Calculate totals and percentages for bids
    let bidTotal = 0
    const processedBids: OrderBookLevel[] = bids.map(([price, size]) => {
      bidTotal += size
      return { price, size, total: bidTotal, percentage: 0 }
    })

    // Calculate percentages
    const maxAskTotal = Math.max(...processedAsks.map(a => a.total))
    const maxBidTotal = Math.max(...processedBids.map(b => b.total))
    const maxTotal = Math.max(maxAskTotal, maxBidTotal)

    processedAsks.forEach(ask => {
      ask.percentage = maxTotal > 0 ? (ask.total / maxTotal) * 100 : 0
    })

    processedBids.forEach(bid => {
      bid.percentage = maxTotal > 0 ? (bid.total / maxTotal) * 100 : 0
    })

    // Calculate spread
    const bestAsk = asks[0]?.[0] || 0
    const bestBid = bids[0]?.[0] || 0
    const spread = bestAsk - bestBid
    const spreadPercentage = bestBid > 0 ? (spread / bestBid) * 100 : 0

    return { 
      processedAsks: processedAsks.reverse(), // Show highest asks first
      processedBids, 
      spread, 
      spreadPercentage 
    }
  }, [orderbook])

  if (!orderbook) {
    return (
      <div className={cn('bg-slate-800 p-4', className)}>
        <div className="text-center text-slate-400">
          <p className="text-sm">Loading order book...</p>
          <p className="text-xs mt-1">{symbol}</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('bg-slate-800 flex flex-col h-full', className)}>
      {/* Header */}
      <div className="p-4 border-b border-slate-700">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-medium text-white">Order Book</h3>
          <div className="text-xs text-slate-400">{symbol}</div>
        </div>
        
        {/* Column Headers */}
        <div className="grid grid-cols-3 gap-2 mt-3 text-xs font-medium text-slate-400">
          <div className="text-left">Price</div>
          <div className="text-right">Size</div>
          <div className="text-right">Total</div>
        </div>
      </div>

      {/* Order Book Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Asks (Sell Orders) */}
        <div className="flex-1 overflow-y-auto">
          <div className="space-y-0.5 p-2">
            {processedAsks.map((ask, index) => (
              <OrderBookRow
                key={`ask-${ask.price}-${index}`}
                level={ask}
                side="ask"
                currentPrice={ticker?.price}
              />
            ))}
          </div>
        </div>

        {/* Spread Display */}
        <div className="px-4 py-2 bg-slate-700/50 border-y border-slate-700">
          <div className="text-center">
            <div className="text-xs text-slate-400">Spread</div>
            <div className="flex items-center justify-center space-x-2">
              <span className="text-sm font-medium text-white">
                ${spread.toFixed(2)}
              </span>
              <span className="text-xs text-slate-400">
                ({spreadPercentage.toFixed(3)}%)
              </span>
            </div>
            {ticker && (
              <div className="text-xs text-slate-300 mt-1">
                Last: ${ticker.price.toFixed(2)}
              </div>
            )}
          </div>
        </div>

        {/* Bids (Buy Orders) */}
        <div className="flex-1 overflow-y-auto">
          <div className="space-y-0.5 p-2">
            {processedBids.map((bid, index) => (
              <OrderBookRow
                key={`bid-${bid.price}-${index}`}
                level={bid}
                side="bid"
                currentPrice={ticker?.price}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

interface OrderBookRowProps {
  level: OrderBookLevel
  side: 'ask' | 'bid'
  currentPrice?: number
}

function OrderBookRow({ level, side, currentPrice }: OrderBookRowProps) {
  const isNearPrice = currentPrice && Math.abs(level.price - currentPrice) / currentPrice < 0.001

  return (
    <div className="relative group">
      {/* Background bar showing depth */}
      <div 
        className={cn(
          "absolute inset-0 opacity-20",
          side === 'ask' ? "bg-red-500" : "bg-green-500"
        )}
        style={{ width: `${level.percentage}%` }}
      />
      
      {/* Order book row */}
      <div className={cn(
        "relative grid grid-cols-3 gap-2 px-2 py-1 text-xs font-mono hover:bg-slate-700/50 cursor-pointer transition-colors",
        isNearPrice && "bg-blue-500/10 border border-blue-500/30"
      )}>
        <div className={cn(
          "text-left font-medium",
          side === 'ask' ? "text-red-400" : "text-green-400"
        )}>
          {level.price.toFixed(2)}
        </div>
        <div className="text-right text-slate-300">
          {level.size.toFixed(4)}
        </div>
        <div className="text-right text-slate-400">
          {level.total.toFixed(4)}
        </div>
      </div>
    </div>
  )
}
