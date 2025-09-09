/**
 * Delta Exchange Orders Panel
 * Displays active orders in Delta Exchange style
 */

'use client'

import { useState } from 'react'
import { 
  Clock, 
  X, 
  Edit3, 
  MoreHorizontal,
  CheckCircle,
  AlertCircle,
  Pause,
  Play
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { LiveOrder } from '@/lib/services/live-data-service'

interface DeltaOrdersPanelProps {
  orders: LiveOrder[]
  showBalances: boolean
  className?: string
}

export function DeltaOrdersPanel({ orders, showBalances, className }: DeltaOrdersPanelProps) {
  const [selectedOrder, setSelectedOrder] = useState<string | null>(null)
  const [filterStatus, setFilterStatus] = useState<'all' | 'open' | 'filled' | 'cancelled'>('all')

  const filteredOrders = orders.filter(order => {
    if (filterStatus === 'all') return true
    return order.status === filterStatus
  })

  const orderCounts = {
    all: orders.length,
    open: orders.filter(o => o.status === 'open').length,
    filled: orders.filter(o => o.status === 'filled').length,
    cancelled: orders.filter(o => o.status === 'cancelled').length
  }

  if (!orders || orders.length === 0) {
    return (
      <div className={cn('p-6 text-center', className)}>
        <div className="text-slate-400">
          <Clock className="h-12 w-12 mx-auto mb-3 opacity-50" />
          <p className="text-sm font-medium">No Orders</p>
          <p className="text-xs mt-1">Your orders will appear here</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('flex flex-col h-full', className)}>
      {/* Header with Filters */}
      <div className="p-4 border-b border-slate-700/50">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-medium text-white">Orders</h3>
          <div className="text-xs text-slate-400">
            {filteredOrders.length} of {orders.length}
          </div>
        </div>
        
        {/* Filter Tabs */}
        <div className="flex space-x-1">
          {[
            { key: 'all', label: 'All', count: orderCounts.all },
            { key: 'open', label: 'Open', count: orderCounts.open },
            { key: 'filled', label: 'Filled', count: orderCounts.filled },
            { key: 'cancelled', label: 'Cancelled', count: orderCounts.cancelled }
          ].map((filter) => (
            <button
              key={filter.key}
              onClick={() => setFilterStatus(filter.key as any)}
              className={cn(
                "px-2 py-1 rounded text-xs font-medium transition-colors",
                filterStatus === filter.key
                  ? "bg-blue-500/20 text-blue-400"
                  : "text-slate-400 hover:text-white hover:bg-slate-700/50"
              )}
            >
              {filter.label}
              {filter.count > 0 && (
                <span className="ml-1 px-1 py-0.5 bg-slate-600 rounded text-xs">
                  {filter.count}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Orders List */}
      <div className="flex-1 overflow-y-auto">
        {filteredOrders.length === 0 ? (
          <div className="p-6 text-center text-slate-400">
            <p className="text-sm">No {filterStatus} orders</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-700/50">
            {filteredOrders.map((order) => (
              <OrderItem
                key={order.id}
                order={order}
                showBalances={showBalances}
                isSelected={selectedOrder === order.id}
                onSelect={() => setSelectedOrder(
                  selectedOrder === order.id ? null : order.id
                )}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

interface OrderItemProps {
  order: LiveOrder
  showBalances: boolean
  isSelected: boolean
  onSelect: () => void
}

function OrderItem({ order, showBalances, isSelected, onSelect }: OrderItemProps) {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'filled':
        return <CheckCircle className="h-3 w-3 text-green-400" />
      case 'cancelled':
        return <X className="h-3 w-3 text-red-400" />
      case 'open':
        return <Clock className="h-3 w-3 text-blue-400" />
      case 'partial':
        return <Pause className="h-3 w-3 text-orange-400" />
      default:
        return <AlertCircle className="h-3 w-3 text-slate-400" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'filled':
        return 'text-green-400'
      case 'cancelled':
        return 'text-red-400'
      case 'open':
        return 'text-blue-400'
      case 'partial':
        return 'text-orange-400'
      default:
        return 'text-slate-400'
    }
  }

  const fillPercentage = order.quantity > 0 
    ? ((order.filled_quantity || 0) / order.quantity) * 100 
    : 0

  return (
    <div className="p-4 hover:bg-slate-800/50 transition-colors">
      <div className="space-y-3">
        {/* Order Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className={cn(
              "w-3 h-3 rounded-full",
              order.side === 'buy' ? "bg-green-400" : "bg-red-400"
            )}></div>
            <div>
              <p className="text-sm font-medium text-white">{order.symbol}</p>
              <div className="flex items-center space-x-2 text-xs">
                <span className={cn(
                  "px-1.5 py-0.5 rounded font-medium",
                  order.side === 'buy' 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-red-500/20 text-red-400"
                )}>
                  {order.side.toUpperCase()}
                </span>
                <span className="text-slate-400">{order.type.toUpperCase()}</span>
              </div>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <div className="flex items-center space-x-1">
              {getStatusIcon(order.status)}
              <span className={cn("text-xs font-medium", getStatusColor(order.status))}>
                {order.status.toUpperCase()}
              </span>
            </div>
            <button
              onClick={onSelect}
              className="p-1 rounded text-slate-400 hover:text-white hover:bg-slate-700 transition-colors"
            >
              <MoreHorizontal className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Order Details */}
        <div className="grid grid-cols-2 gap-4 text-xs">
          <div>
            <p className="text-slate-400">Quantity</p>
            <p className="text-white font-medium">
              {showBalances ? order.quantity.toFixed(4) : '••••'}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Price</p>
            <p className="text-white font-medium">
              {order.type === 'market' ? 'Market' : `$${order.price.toFixed(2)}`}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Filled</p>
            <p className="text-white font-medium">
              {showBalances ? (order.filled_quantity || 0).toFixed(4) : '••••'}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Created</p>
            <p className="text-white font-medium">
              {new Date(order.created_at).toLocaleTimeString()}
            </p>
          </div>
        </div>

        {/* Fill Progress */}
        {fillPercentage > 0 && (
          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">Fill Progress</span>
              <span className="text-white">{fillPercentage.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-slate-700 rounded-full h-1.5">
              <div 
                className="bg-blue-500 h-1.5 rounded-full transition-all duration-300"
                style={{ width: `${fillPercentage}%` }}
              ></div>
            </div>
          </div>
        )}

        {/* Action Buttons - Show when selected */}
        {isSelected && order.status === 'open' && (
          <div className="flex items-center space-x-2 pt-2 border-t border-slate-700/50">
            <button className="flex-1 px-3 py-2 bg-blue-500/20 text-blue-400 rounded text-xs font-medium hover:bg-blue-500/30 transition-colors">
              Modify
            </button>
            <button className="flex-1 px-3 py-2 bg-red-500/20 text-red-400 rounded text-xs font-medium hover:bg-red-500/30 transition-colors">
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
