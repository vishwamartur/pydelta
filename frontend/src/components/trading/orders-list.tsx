'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { X, Edit3, MoreHorizontal } from 'lucide-react'
import { tradingApi } from '@/lib/api'
import { toast } from '@/components/ui/toaster'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { cn, formatCurrency, formatNumber, formatRelativeTime } from '@/lib/utils'

interface Order {
  id: number
  symbol: string
  side: 'buy' | 'sell'
  type: 'market' | 'limit' | 'stop' | 'stop_limit'
  quantity: number
  remaining_quantity: number
  price?: number
  stop_price?: number
  status: 'pending' | 'open' | 'filled' | 'cancelled' | 'rejected'
  time_in_force: string
  created_at: string
  updated_at: string
  filled_quantity: number
  average_price?: number
}

interface OrdersListProps {
  symbol?: string
  className?: string
}

export function OrdersList({ symbol, className }: OrdersListProps) {
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null)
  const queryClient = useQueryClient()

  const { data: orders = [], isLoading, error } = useQuery<Order[]>(
    ['orders', symbol],
    () => tradingApi.getOrders({ symbol }).then(res => res.data),
    {
      refetchInterval: 5000, // Refetch every 5 seconds
      staleTime: 2000,
    }
  )

  const cancelOrderMutation = useMutation(
    (orderId: number) => tradingApi.cancelOrder(orderId),
    {
      onSuccess: () => {
        toast.success('Order cancelled successfully')
        queryClient.invalidateQueries(['orders'])
        queryClient.invalidateQueries(['balance'])
      },
      onError: (error: any) => {
        toast.error('Failed to cancel order', error.response?.data?.detail)
      },
    }
  )

  const handleCancelOrder = (order: Order) => {
    if (window.confirm(`Cancel ${order.side} order for ${order.quantity} ${order.symbol}?`)) {
      cancelOrderMutation.mutate(order.id)
    }
  }

  if (isLoading) {
    return (
      <div className={cn('flex items-center justify-center py-8', className)}>
        <LoadingSpinner size="md" />
      </div>
    )
  }

  if (error) {
    return (
      <div className={cn('flex items-center justify-center py-8', className)}>
        <div className="text-center text-red-500">
          <p className="text-sm">Failed to load orders</p>
          <p className="text-xs mt-1">Please try again</p>
        </div>
      </div>
    )
  }

  const activeOrders = orders.filter(order => 
    order.status === 'open' || order.status === 'pending'
  )

  if (activeOrders.length === 0) {
    return (
      <div className={cn('flex items-center justify-center py-8', className)}>
        <div className="text-center text-gray-500 dark:text-gray-400">
          <p className="text-sm">No active orders</p>
          <p className="text-xs mt-1">
            {symbol ? `No orders for ${symbol}` : 'Place an order to get started'}
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('h-full flex flex-col', className)}>
      {/* Header */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-medium text-gray-900 dark:text-white">
            Open Orders ({activeOrders.length})
          </h3>
        </div>
      </div>

      {/* Orders List */}
      <div className="flex-1 overflow-y-auto">
        <div className="divide-y divide-gray-200 dark:divide-gray-700">
          {activeOrders.map((order) => (
            <OrderItem
              key={order.id}
              order={order}
              onCancel={handleCancelOrder}
              isLoading={cancelOrderMutation.isLoading}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

interface OrderItemProps {
  order: Order
  onCancel: (order: Order) => void
  isLoading: boolean
}

function OrderItem({ order, onCancel, isLoading }: OrderItemProps) {
  const [showDetails, setShowDetails] = useState(false)

  const fillPercentage = order.quantity > 0 
    ? ((order.quantity - order.remaining_quantity) / order.quantity) * 100 
    : 0

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'open':
        return 'text-blue-600 bg-blue-100 dark:bg-blue-900/20'
      case 'pending':
        return 'text-yellow-600 bg-yellow-100 dark:bg-yellow-900/20'
      case 'filled':
        return 'text-green-600 bg-green-100 dark:bg-green-900/20'
      case 'cancelled':
        return 'text-gray-600 bg-gray-100 dark:bg-gray-900/20'
      case 'rejected':
        return 'text-red-600 bg-red-100 dark:bg-red-900/20'
      default:
        return 'text-gray-600 bg-gray-100 dark:bg-gray-900/20'
    }
  }

  return (
    <div className="p-3 hover:bg-gray-50 dark:hover:bg-gray-700">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          {/* Order Header */}
          <div className="flex items-center space-x-2 mb-2">
            <span className={cn(
              'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
              order.side === 'buy' ? 'text-green-700 bg-green-100 dark:bg-green-900/20' : 'text-red-700 bg-red-100 dark:bg-red-900/20'
            )}>
              {order.side.toUpperCase()}
            </span>
            
            <span className="text-sm font-medium text-gray-900 dark:text-white">
              {order.symbol}
            </span>
            
            <span className={cn(
              'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
              getStatusColor(order.status)
            )}>
              {order.status.toUpperCase()}
            </span>
          </div>

          {/* Order Details */}
          <div className="space-y-1">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-400">
                {order.type.toUpperCase()} • {formatNumber(order.quantity, 0, 8)}
              </span>
              {order.price && (
                <span className="font-mono text-gray-900 dark:text-white">
                  {formatCurrency(order.price)}
                </span>
              )}
            </div>

            {fillPercentage > 0 && (
              <div className="space-y-1">
                <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
                  <span>Filled: {fillPercentage.toFixed(1)}%</span>
                  <span>{formatNumber(order.quantity - order.remaining_quantity, 0, 8)} / {formatNumber(order.quantity, 0, 8)}</span>
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                  <div
                    className={cn(
                      'h-1 rounded-full',
                      order.side === 'buy' ? 'bg-green-500' : 'bg-red-500'
                    )}
                    style={{ width: `${fillPercentage}%` }}
                  />
                </div>
              </div>
            )}

            <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
              <span>{formatRelativeTime(order.created_at)}</span>
              {order.average_price && (
                <span>Avg: {formatCurrency(order.average_price)}</span>
              )}
            </div>
          </div>

          {/* Expanded Details */}
          {showDetails && (
            <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700 space-y-2 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <span className="text-gray-500 dark:text-gray-400">Order ID:</span>
                  <span className="ml-1 font-mono">{order.id}</span>
                </div>
                <div>
                  <span className="text-gray-500 dark:text-gray-400">TIF:</span>
                  <span className="ml-1">{order.time_in_force}</span>
                </div>
                {order.stop_price && (
                  <div>
                    <span className="text-gray-500 dark:text-gray-400">Stop:</span>
                    <span className="ml-1 font-mono">{formatCurrency(order.stop_price)}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center space-x-1 ml-2">
          <button
            onClick={() => setShowDetails(!showDetails)}
            className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded"
          >
            <MoreHorizontal className="w-4 h-4" />
          </button>
          
          {(order.status === 'open' || order.status === 'pending') && (
            <button
              onClick={() => onCancel(order)}
              disabled={isLoading}
              className="p-1 text-red-400 hover:text-red-600 dark:hover:text-red-300 rounded disabled:opacity-50"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
