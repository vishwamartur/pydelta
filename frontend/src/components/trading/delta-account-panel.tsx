/**
 * Delta Exchange Account Panel
 * Displays account information in Delta Exchange style
 */

'use client'

import { useState } from 'react'
import { 
  DollarSign, 
  TrendingUp, 
  TrendingDown, 
  Activity,
  Target,
  AlertTriangle,
  User,
  Wallet,
  PieChart,
  BarChart3
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { LiveAccountData } from '@/lib/services/live-data-service'

interface DeltaAccountPanelProps {
  accountData: LiveAccountData | null
  showBalances: boolean
  className?: string
}

export function DeltaAccountPanel({ accountData, showBalances, className }: DeltaAccountPanelProps) {
  const [expandedSection, setExpandedSection] = useState<'balance' | 'margin' | null>('balance')

  if (!accountData) {
    return (
      <div className={cn('p-4 bg-slate-800', className)}>
        <div className="animate-pulse space-y-3">
          <div className="h-4 bg-slate-700 rounded w-3/4"></div>
          <div className="h-6 bg-slate-700 rounded w-1/2"></div>
          <div className="space-y-2">
            <div className="h-3 bg-slate-700 rounded"></div>
            <div className="h-3 bg-slate-700 rounded w-5/6"></div>
          </div>
        </div>
      </div>
    )
  }

  const balance = accountData.balance || 0
  const availableBalance = accountData.available_balance || 0
  const pnl = accountData.pnl || 0
  const pnlChange = accountData.pnl_change || 0
  const marginUsed = balance - availableBalance
  const marginUtilization = balance > 0 ? (marginUsed / balance) * 100 : 0

  return (
    <div className={cn('bg-slate-800 border-b border-slate-700', className)}>
      {/* Account Header */}
      <div className="p-4 border-b border-slate-700/50">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-full flex items-center justify-center">
            <User className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-medium text-white">
              {accountData.username || 'icy-moon-91536944'}
            </p>
            <p className="text-xs text-slate-400">
              Delta Exchange India
            </p>
          </div>
        </div>
      </div>

      {/* Balance Section */}
      <div className="p-4">
        <button
          onClick={() => setExpandedSection(expandedSection === 'balance' ? null : 'balance')}
          className="w-full flex items-center justify-between text-left"
        >
          <div className="flex items-center space-x-2">
            <Wallet className="h-4 w-4 text-blue-400" />
            <span className="text-sm font-medium text-white">Account Balance</span>
          </div>
          <div className="text-right">
            <p className="text-lg font-bold text-white">
              {showBalances ? `$${balance.toFixed(2)}` : '••••••'}
            </p>
            <p className="text-xs text-slate-400">{accountData.currency || 'USDT'}</p>
          </div>
        </button>

        {expandedSection === 'balance' && (
          <div className="mt-4 space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-400">Available</span>
              <span className="text-sm font-medium text-green-400">
                {showBalances ? `$${availableBalance.toFixed(2)}` : '••••••'}
              </span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-400">Used Margin</span>
              <span className="text-sm font-medium text-orange-400">
                {showBalances ? `$${marginUsed.toFixed(2)}` : '••••••'}
              </span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-400">Margin Utilization</span>
              <span className={cn(
                "text-sm font-medium",
                marginUtilization > 80 ? "text-red-400" : 
                marginUtilization > 60 ? "text-orange-400" : "text-green-400"
              )}>
                {marginUtilization.toFixed(1)}%
              </span>
            </div>
            
            {/* Margin Utilization Bar */}
            <div className="w-full bg-slate-700 rounded-full h-2">
              <div 
                className={cn(
                  "h-2 rounded-full transition-all duration-300",
                  marginUtilization > 80 ? "bg-red-500" : 
                  marginUtilization > 60 ? "bg-orange-500" : "bg-green-500"
                )}
                style={{ width: `${Math.min(marginUtilization, 100)}%` }}
              ></div>
            </div>
          </div>
        )}
      </div>

      {/* P&L Section */}
      <div className="p-4 border-t border-slate-700/50">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <BarChart3 className="h-4 w-4 text-purple-400" />
            <span className="text-sm font-medium text-white">Unrealized P&L</span>
          </div>
          <div className="text-right">
            <p className={cn(
              "text-lg font-bold",
              pnl >= 0 ? "text-green-400" : "text-red-400"
            )}>
              {showBalances ? (
                <>
                  {pnl >= 0 ? '+' : ''}${pnl.toFixed(2)}
                </>
              ) : '••••••'}
            </p>
            <div className="flex items-center space-x-1">
              {pnlChange >= 0 ? (
                <TrendingUp className="h-3 w-3 text-green-400" />
              ) : (
                <TrendingDown className="h-3 w-3 text-red-400" />
              )}
              <span className={cn(
                "text-xs font-medium",
                pnlChange >= 0 ? "text-green-400" : "text-red-400"
              )}>
                {pnlChange >= 0 ? '+' : ''}{pnlChange.toFixed(2)}%
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="p-4 border-t border-slate-700/50">
        <div className="grid grid-cols-2 gap-4">
          <div className="text-center">
            <p className="text-xs text-slate-400">Open Positions</p>
            <p className="text-lg font-bold text-blue-400">
              {accountData.positions?.length || 0}
            </p>
          </div>
          <div className="text-center">
            <p className="text-xs text-slate-400">Active Orders</p>
            <p className="text-lg font-bold text-orange-400">
              {accountData.orders?.length || 0}
            </p>
          </div>
        </div>
      </div>

      {/* Risk Indicator */}
      <div className="p-4 border-t border-slate-700/50">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className={cn(
              "w-2 h-2 rounded-full",
              marginUtilization > 80 ? "bg-red-400" : 
              marginUtilization > 60 ? "bg-orange-400" : "bg-green-400"
            )}></div>
            <span className="text-xs text-slate-400">Risk Level</span>
          </div>
          <span className={cn(
            "text-xs font-medium",
            marginUtilization > 80 ? "text-red-400" : 
            marginUtilization > 60 ? "text-orange-400" : "text-green-400"
          )}>
            {marginUtilization > 80 ? 'High' : 
             marginUtilization > 60 ? 'Medium' : 'Low'}
          </span>
        </div>
      </div>
    </div>
  )
}
