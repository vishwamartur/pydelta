/**
 * Delta Exchange Order Form
 * Order placement interface in Delta Exchange style
 */

'use client'

import { useState, useEffect } from 'react'
import { 
  TrendingUp, 
  TrendingDown, 
  Calculator,
  Target,
  Shield,
  AlertTriangle,
  Info
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { TickerData, OrderbookData } from '@/lib/stores/websocket-store'
import type { LiveAccountData } from '@/lib/services/live-data-service'

interface DeltaOrderFormProps {
  symbol: string
  ticker?: TickerData
  orderbook?: OrderbookData
  accountData: LiveAccountData | null
  className?: string
}

export function DeltaOrderForm({ 
  symbol, 
  ticker, 
  orderbook, 
  accountData, 
  className 
}: DeltaOrderFormProps) {
  const [side, setSide] = useState<'buy' | 'sell'>('buy')
  const [orderType, setOrderType] = useState<'market' | 'limit' | 'stop'>('limit')
  const [quantity, setQuantity] = useState('')
  const [price, setPrice] = useState('')
  const [leverage, setLeverage] = useState(1)
  const [reduceOnly, setReduceOnly] = useState(false)
  const [postOnly, setPostOnly] = useState(false)
  const [stopPrice, setStopPrice] = useState('')
  const [takeProfitPrice, setTakeProfitPrice] = useState('')
  const [stopLossPrice, setStopLossPrice] = useState('')

  // Auto-fill price from ticker or orderbook
  useEffect(() => {
    if (orderType === 'limit' && ticker && !price) {
      setPrice(ticker.price.toFixed(2))
    }
  }, [orderType, ticker, price])

  const availableBalance = accountData?.available_balance || 0
  const currentPrice = ticker?.price || 0
  const orderPrice = orderType === 'market' ? currentPrice : parseFloat(price) || 0
  const orderQuantity = parseFloat(quantity) || 0
  const orderValue = orderPrice * orderQuantity
  const requiredMargin = orderValue / leverage
  const canPlaceOrder = requiredMargin <= availableBalance && orderQuantity > 0

  const handleSubmitOrder = async () => {
    if (!canPlaceOrder) return

    const orderData = {
      symbol,
      side,
      type: orderType,
      quantity: orderQuantity,
      price: orderType === 'market' ? undefined : orderPrice,
      leverage,
      reduce_only: reduceOnly,
      post_only: postOnly,
      stop_price: stopPrice ? parseFloat(stopPrice) : undefined,
      take_profit: takeProfitPrice ? parseFloat(takeProfitPrice) : undefined,
      stop_loss: stopLossPrice ? parseFloat(stopLossPrice) : undefined
    }

    try {
      // TODO: Implement order submission to Delta Exchange API
      console.log('Submitting order:', orderData)
    } catch (error) {
      console.error('Order submission failed:', error)
    }
  }

  const leverageOptions = [1, 2, 3, 5, 10, 20, 25, 50, 100]

  return (
    <div className={cn('bg-slate-800 p-4', className)}>
      {/* Order Type Tabs */}
      <div className="flex mb-4">
        <button
          onClick={() => setSide('buy')}
          className={cn(
            "flex-1 py-2 px-4 text-sm font-medium rounded-l border",
            side === 'buy'
              ? "bg-green-500/20 text-green-400 border-green-500/50"
              : "bg-slate-700 text-slate-400 border-slate-600 hover:bg-slate-600"
          )}
        >
          <div className="flex items-center justify-center space-x-1">
            <TrendingUp className="h-4 w-4" />
            <span>Buy</span>
          </div>
        </button>
        <button
          onClick={() => setSide('sell')}
          className={cn(
            "flex-1 py-2 px-4 text-sm font-medium rounded-r border-l-0 border",
            side === 'sell'
              ? "bg-red-500/20 text-red-400 border-red-500/50"
              : "bg-slate-700 text-slate-400 border-slate-600 hover:bg-slate-600"
          )}
        >
          <div className="flex items-center justify-center space-x-1">
            <TrendingDown className="h-4 w-4" />
            <span>Sell</span>
          </div>
        </button>
      </div>

      {/* Order Type Selection */}
      <div className="mb-4">
        <div className="flex space-x-1 mb-3">
          {['market', 'limit', 'stop'].map((type) => (
            <button
              key={type}
              onClick={() => setOrderType(type as any)}
              className={cn(
                "px-3 py-1 text-xs font-medium rounded transition-colors",
                orderType === type
                  ? "bg-blue-500/20 text-blue-400"
                  : "text-slate-400 hover:text-white hover:bg-slate-700"
              )}
            >
              {type.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Price Input */}
      {orderType !== 'market' && (
        <div className="mb-4">
          <label className="block text-xs text-slate-400 mb-2">
            {orderType === 'stop' ? 'Stop Price' : 'Price'}
          </label>
          <div className="relative">
            <input
              type="number"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="0.00"
              className="w-full bg-slate-700 border border-slate-600 rounded px-3 py-2 text-white text-sm focus:border-blue-500 focus:outline-none"
            />
            <div className="absolute right-3 top-2 text-xs text-slate-400">USD</div>
          </div>
          {ticker && (
            <div className="flex justify-between text-xs text-slate-400 mt-1">
              <button
                onClick={() => setPrice((currentPrice * 0.99).toFixed(2))}
                className="hover:text-white"
              >
                -1%
              </button>
              <span>Market: ${currentPrice.toFixed(2)}</span>
              <button
                onClick={() => setPrice((currentPrice * 1.01).toFixed(2))}
                className="hover:text-white"
              >
                +1%
              </button>
            </div>
          )}
        </div>
      )}

      {/* Quantity Input */}
      <div className="mb-4">
        <label className="block text-xs text-slate-400 mb-2">Quantity</label>
        <div className="relative">
          <input
            type="number"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            placeholder="0.0000"
            className="w-full bg-slate-700 border border-slate-600 rounded px-3 py-2 text-white text-sm focus:border-blue-500 focus:outline-none"
          />
          <div className="absolute right-3 top-2 text-xs text-slate-400">
            {symbol.replace('USDT', '')}
          </div>
        </div>
        
        {/* Quantity Shortcuts */}
        <div className="flex justify-between mt-2">
          {[25, 50, 75, 100].map((percent) => (
            <button
              key={percent}
              onClick={() => {
                const maxQuantity = availableBalance / (orderPrice || currentPrice) * leverage
                setQuantity((maxQuantity * percent / 100).toFixed(4))
              }}
              className="px-2 py-1 text-xs text-slate-400 hover:text-white hover:bg-slate-700 rounded"
            >
              {percent}%
            </button>
          ))}
        </div>
      </div>

      {/* Leverage Selector */}
      <div className="mb-4">
        <label className="block text-xs text-slate-400 mb-2">Leverage</label>
        <div className="grid grid-cols-4 gap-1">
          {leverageOptions.slice(0, 8).map((lev) => (
            <button
              key={lev}
              onClick={() => setLeverage(lev)}
              className={cn(
                "py-1 text-xs font-medium rounded transition-colors",
                leverage === lev
                  ? "bg-blue-500/20 text-blue-400"
                  : "bg-slate-700 text-slate-400 hover:bg-slate-600"
              )}
            >
              {lev}x
            </button>
          ))}
        </div>
      </div>

      {/* Advanced Options */}
      <div className="mb-4 space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-xs text-slate-400">Reduce Only</label>
          <button
            onClick={() => setReduceOnly(!reduceOnly)}
            className={cn(
              "w-10 h-5 rounded-full transition-colors",
              reduceOnly ? "bg-blue-500" : "bg-slate-600"
            )}
          >
            <div className={cn(
              "w-4 h-4 rounded-full bg-white transition-transform",
              reduceOnly ? "translate-x-5" : "translate-x-0.5"
            )}></div>
          </button>
        </div>
        
        <div className="flex items-center justify-between">
          <label className="text-xs text-slate-400">Post Only</label>
          <button
            onClick={() => setPostOnly(!postOnly)}
            className={cn(
              "w-10 h-5 rounded-full transition-colors",
              postOnly ? "bg-blue-500" : "bg-slate-600"
            )}
          >
            <div className={cn(
              "w-4 h-4 rounded-full bg-white transition-transform",
              postOnly ? "translate-x-5" : "translate-x-0.5"
            )}></div>
          </button>
        </div>
      </div>

      {/* Order Summary */}
      <div className="mb-4 p-3 bg-slate-700/50 rounded">
        <div className="space-y-2 text-xs">
          <div className="flex justify-between">
            <span className="text-slate-400">Order Value</span>
            <span className="text-white">${orderValue.toFixed(2)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Required Margin</span>
            <span className="text-white">${requiredMargin.toFixed(2)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Available Balance</span>
            <span className="text-white">${availableBalance.toFixed(2)}</span>
          </div>
        </div>
      </div>

      {/* Submit Button */}
      <button
        onClick={handleSubmitOrder}
        disabled={!canPlaceOrder}
        className={cn(
          "w-full py-3 rounded font-medium text-sm transition-colors",
          canPlaceOrder
            ? side === 'buy'
              ? "bg-green-500 hover:bg-green-600 text-white"
              : "bg-red-500 hover:bg-red-600 text-white"
            : "bg-slate-600 text-slate-400 cursor-not-allowed"
        )}
      >
        {side === 'buy' ? 'Buy' : 'Sell'} {symbol.replace('USDT', '')}
      </button>

      {/* Warning Messages */}
      {!canPlaceOrder && orderQuantity > 0 && (
        <div className="mt-2 p-2 bg-red-500/20 border border-red-500/50 rounded">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="h-4 w-4 text-red-400" />
            <span className="text-xs text-red-400">
              Insufficient balance for this order
            </span>
          </div>
        </div>
      )}
    </div>
  )
}
