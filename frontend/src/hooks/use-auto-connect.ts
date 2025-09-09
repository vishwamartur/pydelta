/**
 * Auto-Connect Hook - Automatically connects to live data services
 * Ensures the dashboard connects to production APIs on load
 */

import { useEffect } from 'react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { liveDataService } from '@/lib/services/live-data-service'

export function useAutoConnect() {
  const { connect, isConnected } = useWebSocketStore()

  // Connect WebSocket only once
  useEffect(() => {
    console.log('🔄 Auto-connecting to WebSocket...')

    // Connect WebSocket if not already connected
    if (!isConnected) {
      connect()
    }
  }, [connect, isConnected])

  // Initialize data and subscriptions only once
  useEffect(() => {
    console.log('🔄 Initializing live data service...')

    // Initialize live data service
    liveDataService.refreshAllData()

    // Subscribe to popular trading pairs (only once)
    const popularSymbols = [
      'BTCUSDT',
      'ETHUSDT',
      'ADAUSDT',
      'SOLUSDT',
      'DOTUSDT',
      'LINKUSDT',
      'AVAXUSDT',
      'MATICUSDT'
    ]

    // Use a timeout to ensure WebSocket is connected before subscribing
    const subscribeTimeout = setTimeout(() => {
      popularSymbols.forEach(symbol => {
        liveDataService.subscribeToSymbol(symbol)
      })
      console.log('✅ Auto-connect completed')
    }, 1000)

    // Cleanup function
    return () => {
      console.log('🔄 Cleaning up auto-connect...')
      clearTimeout(subscribeTimeout)
      popularSymbols.forEach(symbol => {
        liveDataService.unsubscribeFromSymbol(symbol)
      })
    }
  }, []) // Empty dependency array - run only once
}

export default useAutoConnect
