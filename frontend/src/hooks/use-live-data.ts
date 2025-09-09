/**
 * React Hook for Live Trading Data
 * Provides real-time access to production trading data
 */

import { useState, useEffect, useCallback } from 'react'
import { liveDataService, LiveAccountData, LiveMarketData, SystemStatus } from '@/lib/services/live-data-service'

export interface LiveDataHookReturn {
  // Account Data
  accountData: LiveAccountData | null
  balance: number
  availableBalance: number
  positions: any[]
  orders: any[]
  pnl: number
  pnlChange: number

  // Market Data
  marketData: LiveMarketData[]
  getSymbolPrice: (symbol: string) => number | null
  getSymbolData: (symbol: string) => LiveMarketData | null

  // System Status
  systemStatus: SystemStatus
  isOnline: boolean
  isConnected: boolean
  latency: number
  environment: string

  // Actions
  refreshData: () => Promise<void>
  subscribeToSymbol: (symbol: string) => void
  unsubscribeFromSymbol: (symbol: string) => void

  // Loading States
  isLoading: boolean
  error: string | null
}

export function useLiveData(): LiveDataHookReturn {
  const [accountData, setAccountData] = useState<LiveAccountData | null>(null)
  const [marketData, setMarketData] = useState<LiveMarketData[]>([])
  const [systemStatus, setSystemStatus] = useState<SystemStatus>({
    status: 'offline',
    environment: 'production',
    exchange: 'Delta Exchange India',
    api_connected: false,
    websocket_connected: false,
    latency: 0,
    last_update: new Date().toISOString()
  })
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Update data from service - stable callback with no dependencies
  const updateData = useCallback(() => {
    try {
      const newAccountData = liveDataService.getAccountData()
      const newMarketData = liveDataService.getMarketData()
      const newSystemStatus = liveDataService.getSystemStatus()

      setAccountData(newAccountData)
      setMarketData(newMarketData)
      setSystemStatus(newSystemStatus)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setIsLoading(false)
    }
  }, []) // Empty dependency array - this callback is stable

  // Subscribe to live data updates
  useEffect(() => {
    console.log('🔄 Subscribing to live data updates')
    
    // Initial data load
    updateData()

    // Subscribe to updates
    const unsubscribe = liveDataService.subscribeToUpdates(updateData)

    // Cleanup
    return () => {
      console.log('🔄 Unsubscribing from live data updates')
      unsubscribe()
    }
  }, [updateData])

  // Refresh all data
  const refreshData = useCallback(async () => {
    setIsLoading(true)
    try {
      await liveDataService.refreshAllData()
      updateData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to refresh data')
    } finally {
      setIsLoading(false)
    }
  }, [updateData])

  // Subscribe to symbol
  const subscribeToSymbol = useCallback((symbol: string) => {
    liveDataService.subscribeToSymbol(symbol)
  }, [])

  // Unsubscribe from symbol
  const unsubscribeFromSymbol = useCallback((symbol: string) => {
    liveDataService.unsubscribeFromSymbol(symbol)
  }, [])

  // Get symbol price
  const getSymbolPrice = useCallback((symbol: string): number | null => {
    const symbolData = marketData.find(data => data.symbol === symbol)
    return symbolData?.price || null
  }, [marketData])

  // Get symbol data
  const getSymbolData = useCallback((symbol: string): LiveMarketData | null => {
    return marketData.find(data => data.symbol === symbol) || null
  }, [marketData])

  return {
    // Account Data
    accountData,
    balance: accountData?.balance || 0,
    availableBalance: accountData?.available_balance || 0,
    positions: accountData?.positions || [],
    orders: accountData?.orders || [],
    pnl: accountData?.pnl || 0,
    pnlChange: accountData?.pnl_change || 0,

    // Market Data
    marketData,
    getSymbolPrice,
    getSymbolData,

    // System Status
    systemStatus,
    isOnline: systemStatus.status === 'online',
    isConnected: systemStatus.api_connected && systemStatus.websocket_connected,
    latency: systemStatus.latency,
    environment: systemStatus.environment,

    // Actions
    refreshData,
    subscribeToSymbol,
    unsubscribeFromSymbol,

    // Loading States
    isLoading,
    error
  }
}

// Hook for specific symbol data
export function useSymbolData(symbol: string) {
  const { getSymbolData, getSymbolPrice } = useLiveData()

  // Subscribe only once per symbol, don't re-subscribe on every render
  useEffect(() => {
    if (symbol) {
      liveDataService.subscribeToSymbol(symbol)
      return () => liveDataService.unsubscribeFromSymbol(symbol)
    }
  }, [symbol]) // Only depend on symbol, not on callback functions

  return {
    data: getSymbolData(symbol),
    price: getSymbolPrice(symbol),
    isLoading: !getSymbolData(symbol)
  }
}

// Hook for account summary
export function useAccountSummary() {
  const { accountData, balance, availableBalance, pnl, pnlChange, positions, orders } = useLiveData()

  return {
    balance,
    availableBalance,
    pnl,
    pnlChange,
    totalPositions: positions.length,
    activeOrders: orders.filter(order => order.status === 'open' || order.status === 'partially_filled').length,
    longPositions: positions.filter(pos => pos.side === 'long').length,
    shortPositions: positions.filter(pos => pos.side === 'short').length,
    isLoaded: !!accountData
  }
}

// Hook for system health
export function useSystemHealth() {
  const { systemStatus, isOnline, isConnected, latency, environment } = useLiveData()

  return {
    status: systemStatus.status,
    isOnline,
    isConnected,
    latency,
    environment,
    exchange: systemStatus.exchange,
    lastUpdate: systemStatus.last_update,
    healthScore: isConnected ? (latency < 100 ? 100 : Math.max(0, 100 - latency / 10)) : 0
  }
}
