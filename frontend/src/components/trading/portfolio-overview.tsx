'use client'

import { useQuery } from 'react-query'
import { Wallet, TrendingUp, TrendingDown, DollarSign, Percent } from 'lucide-react'
import { tradingApi } from '@/lib/api'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { cn, formatCurrency, formatPercentage } from '@/lib/utils'

interface Balance {
  asset: string
  available: number
  locked: number
  total: number
  usd_value: number
}

interface AccountInfo {
  total_balance_usd: number
  available_balance_usd: number
  locked_balance_usd: number
  unrealized_pnl: number
  realized_pnl_24h: number
  total_pnl_percentage: number
}

export function PortfolioOverview() {
  const { data: balance, isLoading: balanceLoading } = useQuery<Balance[]>(
    'balance',
    () => tradingApi.getBalance().then(res => res.data),
    {
      refetchInterval: 30000, // Refetch every 30 seconds
      staleTime: 10000, // Consider data stale after 10 seconds
    }
  )

  const { data: accountInfo, isLoading: accountLoading } = useQuery<AccountInfo>(
    'account-info',
    () => tradingApi.getAccountInfo().then(res => res.data),
    {
      refetchInterval: 30000,
      staleTime: 10000,
    }
  )

  const isLoading = balanceLoading || accountLoading

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <LoadingSpinner size="md" />
      </div>
    )
  }

  const totalBalance = accountInfo?.total_balance_usd || 0
  const availableBalance = accountInfo?.available_balance_usd || 0
  const lockedBalance = accountInfo?.locked_balance_usd || 0
  const unrealizedPnl = accountInfo?.unrealized_pnl || 0
  const realizedPnl24h = accountInfo?.realized_pnl_24h || 0
  const totalPnlPercentage = accountInfo?.total_pnl_percentage || 0

  // Get top balances by USD value
  const topBalances = balance
    ?.filter(b => b.total > 0)
    ?.sort((a, b) => b.usd_value - a.usd_value)
    ?.slice(0, 5) || []

  return (
    <div className="space-y-4">
      {/* Main Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Balance */}
        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Balance</p>
              <p className="text-xl font-bold text-gray-900 dark:text-white">
                {formatCurrency(totalBalance)}
              </p>
            </div>
            <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
              <Wallet className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            </div>
          </div>
        </div>

        {/* Available Balance */}
        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Available</p>
              <p className="text-xl font-bold text-gray-900 dark:text-white">
                {formatCurrency(availableBalance)}
              </p>
            </div>
            <div className="p-2 bg-green-100 dark:bg-green-900/20 rounded-lg">
              <DollarSign className="w-5 h-5 text-green-600 dark:text-green-400" />
            </div>
          </div>
        </div>

        {/* Unrealized P&L */}
        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Unrealized P&L</p>
              <p className={cn(
                'text-xl font-bold',
                unrealizedPnl > 0 ? 'text-green-500' : 
                unrealizedPnl < 0 ? 'text-red-500' : 'text-gray-500'
              )}>
                {unrealizedPnl > 0 ? '+' : ''}{formatCurrency(unrealizedPnl)}
              </p>
            </div>
            <div className={cn(
              'p-2 rounded-lg',
              unrealizedPnl > 0 ? 'bg-green-100 dark:bg-green-900/20' : 'bg-red-100 dark:bg-red-900/20'
            )}>
              {unrealizedPnl > 0 ? (
                <TrendingUp className="w-5 h-5 text-green-600 dark:text-green-400" />
              ) : (
                <TrendingDown className="w-5 h-5 text-red-600 dark:text-red-400" />
              )}
            </div>
          </div>
        </div>

        {/* 24h P&L */}
        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">24h P&L</p>
              <div className="flex items-center space-x-2">
                <p className={cn(
                  'text-xl font-bold',
                  realizedPnl24h > 0 ? 'text-green-500' : 
                  realizedPnl24h < 0 ? 'text-red-500' : 'text-gray-500'
                )}>
                  {realizedPnl24h > 0 ? '+' : ''}{formatCurrency(realizedPnl24h)}
                </p>
                <span className={cn(
                  'text-sm font-medium',
                  totalPnlPercentage > 0 ? 'text-green-500' : 
                  totalPnlPercentage < 0 ? 'text-red-500' : 'text-gray-500'
                )}>
                  ({totalPnlPercentage > 0 ? '+' : ''}{formatPercentage(totalPnlPercentage)})
                </span>
              </div>
            </div>
            <div className="p-2 bg-purple-100 dark:bg-purple-900/20 rounded-lg">
              <Percent className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            </div>
          </div>
        </div>
      </div>

      {/* Asset Breakdown */}
      {topBalances.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
          <div className="p-4 border-b border-gray-200 dark:border-gray-700">
            <h3 className="text-sm font-medium text-gray-900 dark:text-white">
              Top Assets
            </h3>
          </div>
          
          <div className="p-4">
            <div className="space-y-3">
              {topBalances.map((asset) => (
                <div key={asset.asset} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="w-8 h-8 bg-gray-100 dark:bg-gray-700 rounded-full flex items-center justify-center">
                      <span className="text-xs font-medium text-gray-600 dark:text-gray-400">
                        {asset.asset.slice(0, 2)}
                      </span>
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                        {asset.asset}
                      </p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">
                        {asset.total.toLocaleString()} {asset.asset}
                      </p>
                    </div>
                  </div>
                  
                  <div className="text-right">
                    <p className="text-sm font-medium text-gray-900 dark:text-white">
                      {formatCurrency(asset.usd_value)}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {totalBalance > 0 ? ((asset.usd_value / totalBalance) * 100).toFixed(1) : 0}%
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Balance Breakdown */}
      {lockedBalance > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
          <h3 className="text-sm font-medium text-gray-900 dark:text-white mb-3">
            Balance Breakdown
          </h3>
          
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-400">Available:</span>
              <span className="font-medium text-gray-900 dark:text-white">
                {formatCurrency(availableBalance)}
              </span>
            </div>
            
            <div className="flex justify-between text-sm">
              <span className="text-gray-600 dark:text-gray-400">In Orders:</span>
              <span className="font-medium text-gray-900 dark:text-white">
                {formatCurrency(lockedBalance)}
              </span>
            </div>
            
            <div className="border-t border-gray-200 dark:border-gray-700 pt-2">
              <div className="flex justify-between text-sm font-medium">
                <span className="text-gray-900 dark:text-white">Total:</span>
                <span className="text-gray-900 dark:text-white">
                  {formatCurrency(totalBalance)}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
