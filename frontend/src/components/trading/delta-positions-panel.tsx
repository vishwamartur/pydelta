/**
 * Delta Exchange Positions Panel
 * Displays active positions in Delta Exchange style
 */

'use client'

import { useState } from 'react'
import { 
  TrendingUp, 
  TrendingDown, 
  X, 
  Edit3, 
  Target,
  AlertTriangle,
  MoreHorizontal,
  ArrowUpRight,
  ArrowDownRight
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { LivePosition } from '@/lib/services/live-data-service'

interface DeltaPositionsPanelProps {
  positions: LivePosition[]
  showBalances: boolean
  className?: string
}

export function DeltaPositionsPanel({ positions, showBalances, className }: DeltaPositionsPanelProps) {
  const [selectedPosition, setSelectedPosition] = useState<string | null>(null)

  if (!positions || positions.length === 0) {
    return (
      <div className={cn('p-6 text-center', className)}>
        <div className="text-slate-400">
          <Target className="h-12 w-12 mx-auto mb-3 opacity-50" />
          <p className="text-sm font-medium">No Open Positions</p>
          <p className="text-xs mt-1">Your positions will appear here</p>
        </div>
      </div>
    )
  }

  const totalUnrealizedPnl = positions.reduce((sum, pos) => sum + (pos.unrealized_pnl || 0), 0)

  return (
    <div className={cn('flex flex-col h-full', className)}>
      {/* Header */}
      <div className="p-4 border-b border-slate-700/50">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-medium text-white">Open Positions</h3>
          <div className="text-right">
            <p className="text-xs text-slate-400">Total P&L</p>
            <p className={cn(
              "text-sm font-bold",
              totalUnrealizedPnl >= 0 ? "text-green-400" : "text-red-400"
            )}>
              {showBalances ? (
                <>
                  {totalUnrealizedPnl >= 0 ? '+' : ''}${totalUnrealizedPnl.toFixed(2)}
                </>
              ) : '••••••'}
            </p>
          </div>
        </div>
      </div>

      {/* Positions List */}
      <div className="flex-1 overflow-y-auto">
        <div className="divide-y divide-slate-700/50">
          {positions.map((position, index) => (
            <PositionItem
              key={`${position.symbol}-${index}`}
              position={position}
              showBalances={showBalances}
              isSelected={selectedPosition === `${position.symbol}-${index}`}
              onSelect={() => setSelectedPosition(
                selectedPosition === `${position.symbol}-${index}` 
                  ? null 
                  : `${position.symbol}-${index}`
              )}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

interface PositionItemProps {
  position: LivePosition
  showBalances: boolean
  isSelected: boolean
  onSelect: () => void
}

function PositionItem({ position, showBalances, isSelected, onSelect }: PositionItemProps) {
  const pnlPercentage = position.entry_price > 0 
    ? ((position.mark_price - position.entry_price) / position.entry_price) * 100 * (position.side === 'long' ? 1 : -1)
    : 0

  const isProfit = (position.unrealized_pnl || 0) >= 0

  return (
    <div className="p-4 hover:bg-slate-800/50 transition-colors">
      <div className="space-y-3">
        {/* Position Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className={cn(
              "w-3 h-3 rounded-full",
              position.side === 'long' ? "bg-green-400" : "bg-red-400"
            )}></div>
            <div>
              <p className="text-sm font-medium text-white">{position.symbol}</p>
              <div className="flex items-center space-x-2 text-xs text-slate-400">
                <span className={cn(
                  "px-1.5 py-0.5 rounded text-xs font-medium",
                  position.side === 'long' 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-red-500/20 text-red-400"
                )}>
                  {position.side.toUpperCase()}
                </span>
                <span>{position.leverage}x</span>
              </div>
            </div>
          </div>
          
          <button
            onClick={onSelect}
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-slate-700 transition-colors"
          >
            <MoreHorizontal className="h-4 w-4" />
          </button>
        </div>

        {/* Position Details */}
        <div className="grid grid-cols-2 gap-4 text-xs">
          <div>
            <p className="text-slate-400">Size</p>
            <p className="text-white font-medium">
              {showBalances ? position.size.toFixed(4) : '••••'}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Entry Price</p>
            <p className="text-white font-medium">
              ${position.entry_price.toFixed(2)}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Mark Price</p>
            <p className="text-white font-medium">
              ${position.mark_price.toFixed(2)}
            </p>
          </div>
          <div>
            <p className="text-slate-400">P&L</p>
            <div className="flex items-center space-x-1">
              {isProfit ? (
                <ArrowUpRight className="h-3 w-3 text-green-400" />
              ) : (
                <ArrowDownRight className="h-3 w-3 text-red-400" />
              )}
              <p className={cn(
                "font-medium",
                isProfit ? "text-green-400" : "text-red-400"
              )}>
                {showBalances ? (
                  <>
                    {isProfit ? '+' : ''}${(position.unrealized_pnl || 0).toFixed(2)}
                  </>
                ) : '••••'}
              </p>
            </div>
          </div>
        </div>

        {/* P&L Percentage */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-xs text-slate-400">P&L %</span>
            <span className={cn(
              "text-xs font-medium",
              pnlPercentage >= 0 ? "text-green-400" : "text-red-400"
            )}>
              {pnlPercentage >= 0 ? '+' : ''}{pnlPercentage.toFixed(2)}%
            </span>
          </div>
          
          {/* Risk Indicator */}
          <div className="flex items-center space-x-1">
            {Math.abs(pnlPercentage) > 10 && (
              <AlertTriangle className="h-3 w-3 text-orange-400" />
            )}
            <span className="text-xs text-slate-400">
              Risk: {Math.abs(pnlPercentage) > 20 ? 'High' : Math.abs(pnlPercentage) > 10 ? 'Med' : 'Low'}
            </span>
          </div>
        </div>

        {/* Action Buttons - Show when selected */}
        {isSelected && (
          <div className="flex items-center space-x-2 pt-2 border-t border-slate-700/50">
            <button className="flex-1 px-3 py-2 bg-blue-500/20 text-blue-400 rounded text-xs font-medium hover:bg-blue-500/30 transition-colors">
              Modify
            </button>
            <button className="flex-1 px-3 py-2 bg-red-500/20 text-red-400 rounded text-xs font-medium hover:bg-red-500/30 transition-colors">
              Close
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
