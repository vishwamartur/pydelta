'use client'

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { TrendingUp, TrendingDown } from 'lucide-react'
import { useMutation, useQueryClient } from 'react-query'
import { tradingApi } from '@/lib/api'
import { toast } from '@/components/ui/toaster'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { cn } from '@/lib/utils'
import type { TickerData, OrderbookData } from '@/lib/stores/websocket-store'

const orderSchema = z.object({
  side: z.enum(['buy', 'sell']),
  type: z.enum(['market', 'limit', 'stop', 'stop_limit']),
  quantity: z.number().positive('Quantity must be positive'),
  price: z.number().positive('Price must be positive').optional(),
  stop_price: z.number().positive('Stop price must be positive').optional(),
  time_in_force: z.enum(['GTC', 'IOC', 'FOK']).default('GTC'),
  reduce_only: z.boolean().default(false),
  post_only: z.boolean().default(false),
})

type OrderFormData = z.infer<typeof orderSchema>

interface OrderFormProps {
  symbol: string
  ticker?: TickerData
  orderbook?: OrderbookData
  className?: string
}

export function OrderForm({ symbol, ticker, orderbook, className }: OrderFormProps) {
  const [activeTab, setActiveTab] = useState<'buy' | 'sell'>('buy')
  const queryClient = useQueryClient()

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<OrderFormData>({
    resolver: zodResolver(orderSchema),
    defaultValues: {
      side: 'buy',
      type: 'limit',
      time_in_force: 'GTC',
      reduce_only: false,
      post_only: false,
    },
  })

  const watchedType = watch('type')
  const watchedQuantity = watch('quantity')
  const watchedPrice = watch('price')

  const placeOrderMutation = useMutation(
    (orderData: OrderFormData) => tradingApi.placeOrder({
      symbol,
      ...orderData,
    }),
    {
      onSuccess: () => {
        toast.success('Order placed successfully')
        reset()
        queryClient.invalidateQueries(['orders'])
        queryClient.invalidateQueries(['positions'])
        queryClient.invalidateQueries(['balance'])
      },
      onError: (error: any) => {
        toast.error('Failed to place order', error.response?.data?.detail)
      },
    }
  )

  const onSubmit = (data: OrderFormData) => {
    placeOrderMutation.mutate({
      ...data,
      side: activeTab,
    })
  }

  const handleQuickPrice = (type: 'bid' | 'ask' | 'last') => {
    let price: number | undefined

    if (type === 'last' && ticker) {
      price = ticker.price
    } else if (type === 'bid' && orderbook?.bids?.[0]) {
      price = orderbook.bids[0][0]
    } else if (type === 'ask' && orderbook?.asks?.[0]) {
      price = orderbook.asks[0][0]
    }

    if (price) {
      setValue('price', price)
    }
  }

  const estimatedTotal = watchedQuantity && watchedPrice ? watchedQuantity * watchedPrice : 0

  return (
    <div className={cn('bg-white dark:bg-gray-800', className)}>
      {/* Tab Headers */}
      <div className="flex border-b border-gray-200 dark:border-gray-700">
        <button
          onClick={() => setActiveTab('buy')}
          className={cn(
            'flex-1 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
            activeTab === 'buy'
              ? 'border-green-500 text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-900/20'
              : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          )}
        >
          <TrendingUp className="w-4 h-4 inline mr-2" />
          Buy
        </button>
        <button
          onClick={() => setActiveTab('sell')}
          className={cn(
            'flex-1 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
            activeTab === 'sell'
              ? 'border-red-500 text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20'
              : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          )}
        >
          <TrendingDown className="w-4 h-4 inline mr-2" />
          Sell
        </button>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit(onSubmit)} className="p-4 space-y-4">
        {/* Order Type */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Order Type
          </label>
          <select
            {...register('type')}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value="market">Market</option>
            <option value="limit">Limit</option>
            <option value="stop">Stop</option>
            <option value="stop_limit">Stop Limit</option>
          </select>
        </div>

        {/* Price (for limit orders) */}
        {(watchedType === 'limit' || watchedType === 'stop_limit') && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Price
              </label>
              <div className="flex space-x-1">
                <button
                  type="button"
                  onClick={() => handleQuickPrice('bid')}
                  className="text-xs px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
                >
                  Bid
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickPrice('ask')}
                  className="text-xs px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
                >
                  Ask
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickPrice('last')}
                  className="text-xs px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
                >
                  Last
                </button>
              </div>
            </div>
            <input
              {...register('price', { valueAsNumber: true })}
              type="number"
              step="0.00000001"
              placeholder="0.00"
              className={cn(
                'w-full px-3 py-2 border rounded-md bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                errors.price ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'
              )}
            />
            {errors.price && (
              <p className="mt-1 text-sm text-red-600">{errors.price.message}</p>
            )}
          </div>
        )}

        {/* Stop Price (for stop orders) */}
        {(watchedType === 'stop' || watchedType === 'stop_limit') && (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Stop Price
            </label>
            <input
              {...register('stop_price', { valueAsNumber: true })}
              type="number"
              step="0.00000001"
              placeholder="0.00"
              className={cn(
                'w-full px-3 py-2 border rounded-md bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                errors.stop_price ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'
              )}
            />
            {errors.stop_price && (
              <p className="mt-1 text-sm text-red-600">{errors.stop_price.message}</p>
            )}
          </div>
        )}

        {/* Quantity */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Quantity
          </label>
          <input
            {...register('quantity', { valueAsNumber: true })}
            type="number"
            step="0.00000001"
            placeholder="0.00"
            className={cn(
              'w-full px-3 py-2 border rounded-md bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
              errors.quantity ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'
            )}
          />
          {errors.quantity && (
            <p className="mt-1 text-sm text-red-600">{errors.quantity.message}</p>
          )}
        </div>

        {/* Advanced Options */}
        <div className="space-y-2">
          <div className="flex items-center">
            <input
              {...register('post_only')}
              type="checkbox"
              id="post_only"
              className="mr-2"
            />
            <label htmlFor="post_only" className="text-sm text-gray-700 dark:text-gray-300">
              Post Only
            </label>
          </div>
          
          <div className="flex items-center">
            <input
              {...register('reduce_only')}
              type="checkbox"
              id="reduce_only"
              className="mr-2"
            />
            <label htmlFor="reduce_only" className="text-sm text-gray-700 dark:text-gray-300">
              Reduce Only
            </label>
          </div>
        </div>

        {/* Order Summary */}
        {estimatedTotal > 0 && (
          <div className="p-3 bg-gray-50 dark:bg-gray-700 rounded-md">
            <div className="flex justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-400">Estimated Total:</span>
              <span className="font-medium text-gray-900 dark:text-white">
                ${estimatedTotal.toLocaleString()}
              </span>
            </div>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isSubmitting}
          className={cn(
            'w-full py-3 px-4 rounded-md font-medium text-white transition-colors',
            activeTab === 'buy'
              ? 'bg-green-600 hover:bg-green-700 disabled:bg-green-400'
              : 'bg-red-600 hover:bg-red-700 disabled:bg-red-400',
            'disabled:cursor-not-allowed'
          )}
        >
          {isSubmitting ? (
            <div className="flex items-center justify-center">
              <LoadingSpinner size="sm" className="mr-2" />
              Placing Order...
            </div>
          ) : (
            `${activeTab === 'buy' ? 'Buy' : 'Sell'} ${symbol}`
          )}
        </button>
      </form>
    </div>
  )
}
