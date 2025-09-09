'use client'

import { useQuery, useMutation, useQueryClient } from 'react-query'
import { X, TrendingUp, TrendingDown } from 'lucide-react'
import { tradingApi } from '@/lib/api'
import { toast } from '@/components/ui/toaster'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { cn, formatCurrency, formatNumber, formatPercentage } from '@/lib/utils'

interface Position {
  id: number
  symbol: string
  side: 'long' | 'short'
  size: number
  entry_price: number
  mark_price: number
  unrealized_pnl: number
  unrealized_pnl_percentage: number
  margin: number
  leverage: number
  liquidation_price?: number
  created_at: string
  updated_at: string
}

interface PositionsListProps {
  symbol?: string
  className?: string
}

export function PositionsList({ symbol, className }: PositionsListProps) {
  const queryClient = useQueryClient()

  const { data: positions = [], isLoading, error } = useQuery<Position[]>(
    ['positions', symbol],
    () => tradingApi.getPositions().then(res => res.data),
    {
      refetchInterval: 5000, // Refetch every 5 seconds
      staleTime: 2000,
    }
  )

  const closePositionMutation = useMutation(
    (symbol: string) => tradingApi.closePosition(symbol),
    {
      onSuccess: () => {
        toast.success('Position closed successfully')
        queryClient.invalidateQueries(['positions'])
        queryClient.invalidateQueries(['balance'])
        queryClient.invalidateQueries(['orders'])
      },
      onError: (error: any) => {
        toast.error('Failed to close position', error.response?.data?.detail)
      },
    }
  )

  const handleClosePosition = (position: Position) => {
    if (window.confirm(`Close ${position.side} position for ${position.symbol}?`)) {
      closePositionMutation.mutate(position.symbol)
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
          <p className="text-sm">Failed to load positions</p>
          <p className="text-xs mt-1">Please try again</p>
        </div>
      </div>
    )
  }

  const filteredPositions = symbol 
    ? positions.filter(pos => pos.symbol === symbol)
    : positions

  if (filteredPositions.length === 0) {
    return (
      <div className={cn('flex items-center justify-center py-8', className)}>
        <div className="text-center text-gray-500 dark:text-gray-400">
          <p className="text-sm">No open positions</p>
          <p className="text-xs mt-1">
            {symbol ? `No positions for ${symbol}` : 'Open a position to get started'}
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
            Positions ({filteredPositions.length})
          </h3>
        </div>
      </div>

      {/* Positions List */}
      <div className="flex-1 overflow-y-auto">
        <div className="divide-y divide-gray-200 dark:divide-gray-700">
          {filteredPositions.map((position) => (
            <PositionItem
              key={position.id}
              position={position}
              onClose={handleClosePosition}
              isLoading={closePositionMutation.isLoading}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

interface PositionItemProps {
  position: Position
  onClose: (position: Position) => void
  isLoading: boolean
}

function PositionItem({ position, onClose, isLoading }: PositionItemProps) {
  const isProfit = position.unrealized_pnl > 0
  const pnlColor = isProfit ? 'text-green-500' : position.unrealized_pnl < 0 ? 'text-red-500' : 'text-gray-500'

  return (
    <div className="p-3 hover:bg-gray-50 dark:hover:bg-gray-700">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          {/* Position Header */}
          <div className="flex items-center space-x-2 mb-2">
            <span className={cn(
              'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium',
              position.side === 'long' 
                ? 'text-green-700 bg-green-100 dark:bg-green-900/20' 
                : 'text-red-700 bg-red-100 dark:bg-red-900/20'
            )}>
              {position.side === 'long' ? (
                <TrendingUp className="w-3 h-3 mr-1" />
              ) : (
                <TrendingDown className="w-3 h-3 mr-1" />
              )}
              {position.side.toUpperCase()}
            </span>
            
            <span className="text-sm font-medium text-gray-900 dark:text-white">
              {position.symbol}
            </span>
            
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {position.leverage}x
            </span>
          </div>

          {/* Position Details */}
          <div className="space-y-2">
            {/* Size and Entry Price */}
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-400">
                Size: {formatNumber(position.size, 0, 8)}
              </span>
              <span className="font-mono text-gray-900 dark:text-white">
                Entry: {formatCurrency(position.entry_price)}
              </span>
            </div>

            {/* Mark Price and P&L */}
            <div className="flex items-center justify-between text-sm">
              <span className="font-mono text-gray-900 dark:text-white">
                Mark: {formatCurrency(position.mark_price)}
              </span>
              <div className="text-right">
                <div className={cn('font-medium', pnlColor)}>
                  {position.unrealized_pnl > 0 ? '+' : ''}{formatCurrency(position.unrealized_pnl)}
                </div>
                <div className={cn('text-xs', pnlColor)}>
                  ({position.unrealized_pnl_percentage > 0 ? '+' : ''}{formatPercentage(position.unrealized_pnl_percentage)})
                </div>
              </div>
            </div>

            {/* Margin and Liquidation */}
            <div className="flex items-center justify-between text-xs text-gray-500 dark:text-gray-400">
              <span>Margin: {formatCurrency(position.margin)}</span>
              {position.liquidation_price && (
                <span>Liq: {formatCurrency(position.liquidation_price)}</span>
              )}
            </div>

            {/* Risk Indicator */}
            {position.liquidation_price && (
              <div className="space-y-1">
                <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
                  <span>Distance to liquidation</span>
                  <span>
                    {Math.abs(((position.mark_price - position.liquidation_price) / position.mark_price) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1">
                  <div
                    className={cn(
                      'h-1 rounded-full',
                      Math.abs(((position.mark_price - position.liquidation_price) / position.mark_price) * 100) > 20
                        ? 'bg-green-500'
                        : Math.abs(((position.mark_price - position.liquidation_price) / position.mark_price) * 100) > 10
                        ? 'bg-yellow-500'
                        : 'bg-red-500'
                    )}
                    style={{ 
                      width: `${Math.min(100, Math.abs(((position.mark_price - position.liquidation_price) / position.mark_price) * 100) * 2)}%` 
                    }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center space-x-1 ml-2">
          <button
            onClick={() => onClose(position)}
            disabled={isLoading}
            className="p-1 text-red-400 hover:text-red-600 dark:hover:text-red-300 rounded disabled:opacity-50"
            title="Close Position"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
