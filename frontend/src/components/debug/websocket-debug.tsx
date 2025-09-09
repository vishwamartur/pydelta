'use client'

import { useState, useEffect } from 'react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { cn } from '@/lib/utils'

export function WebSocketDebug() {
  const [isVisible, setIsVisible] = useState(false)
  const [testSymbol, setTestSymbol] = useState('BTCUSDT')
  const [logs, setLogs] = useState<string[]>([])
  
  const { 
    isConnected, 
    connectionError, 
    subscriptions, 
    tickers, 
    orderbooks, 
    recentTrades,
    connect, 
    disconnect, 
    subscribe, 
    unsubscribe,
    sendMessage,
    clearError
  } = useWebSocketStore()

  const addLog = (message: string) => {
    const timestamp = new Date().toLocaleTimeString()
    setLogs(prev => [`[${timestamp}] ${message}`, ...prev.slice(0, 49)]) // Keep last 50 logs
  }

  useEffect(() => {
    if (isConnected) {
      addLog('WebSocket connected')
    } else {
      addLog('WebSocket disconnected')
    }
  }, [isConnected])

  useEffect(() => {
    if (connectionError) {
      addLog(`Error: ${connectionError}`)
    }
  }, [connectionError])

  const handleConnect = () => {
    if (!token) {
      addLog('No authentication token available')
      return
    }
    addLog('Attempting to connect...')
    connect()
  }

  const handleDisconnect = () => {
    addLog('Disconnecting...')
    disconnect()
  }

  const handleSubscribe = () => {
    if (!testSymbol) return
    addLog(`Subscribing to ${testSymbol}`)
    subscribe(testSymbol)
  }

  const handleUnsubscribe = () => {
    if (!testSymbol) return
    addLog(`Unsubscribing from ${testSymbol}`)
    unsubscribe(testSymbol)
  }

  const handlePing = () => {
    addLog('Sending ping')
    sendMessage('ping', {})
  }

  const clearLogs = () => {
    setLogs([])
  }

  if (!isVisible) {
    return (
      <button
        onClick={() => setIsVisible(true)}
        className="fixed bottom-4 right-4 bg-blue-600 text-white px-3 py-2 rounded-md text-sm font-medium shadow-lg hover:bg-blue-700 z-50"
      >
        WS Debug
      </button>
    )
  }

  return (
    <div className="fixed bottom-4 right-4 w-96 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg shadow-xl z-50">
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-medium text-gray-900 dark:text-white">
          WebSocket Debug
        </h3>
        <button
          onClick={() => setIsVisible(false)}
          className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
        >
          ×
        </button>
      </div>

      {/* Status */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center space-x-2 mb-2">
          <div className={cn(
            'w-2 h-2 rounded-full',
            isConnected ? 'bg-green-500' : 'bg-red-500'
          )} />
          <span className="text-sm text-gray-700 dark:text-gray-300">
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
        
        {connectionError && (
          <div className="text-xs text-red-600 dark:text-red-400 mb-2">
            {connectionError}
            <button
              onClick={clearError}
              className="ml-2 text-blue-600 hover:text-blue-800"
            >
              Clear
            </button>
          </div>
        )}

        <div className="text-xs text-gray-500 dark:text-gray-400">
          Subscriptions: {subscriptions.size}
          {subscriptions.size > 0 && (
            <span className="ml-1">
              ({Array.from(subscriptions).join(', ')})
            </span>
          )}
        </div>
      </div>

      {/* Controls */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700 space-y-2">
        <div className="flex space-x-2">
          <button
            onClick={handleConnect}
            disabled={isConnected}
            className="flex-1 px-2 py-1 text-xs bg-green-600 text-white rounded disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Connect
          </button>
          <button
            onClick={handleDisconnect}
            disabled={!isConnected}
            className="flex-1 px-2 py-1 text-xs bg-red-600 text-white rounded disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Disconnect
          </button>
        </div>

        <div className="flex space-x-2">
          <input
            type="text"
            value={testSymbol}
            onChange={(e) => setTestSymbol(e.target.value)}
            placeholder="Symbol"
            className="flex-1 px-2 py-1 text-xs border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          />
          <button
            onClick={handleSubscribe}
            disabled={!isConnected || !testSymbol}
            className="px-2 py-1 text-xs bg-blue-600 text-white rounded disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Sub
          </button>
          <button
            onClick={handleUnsubscribe}
            disabled={!isConnected || !testSymbol}
            className="px-2 py-1 text-xs bg-orange-600 text-white rounded disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Unsub
          </button>
        </div>

        <div className="flex space-x-2">
          <button
            onClick={handlePing}
            disabled={!isConnected}
            className="flex-1 px-2 py-1 text-xs bg-purple-600 text-white rounded disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            Ping
          </button>
          <button
            onClick={clearLogs}
            className="flex-1 px-2 py-1 text-xs bg-gray-600 text-white rounded"
          >
            Clear Logs
          </button>
        </div>
      </div>

      {/* Data Summary */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-700">
        <div className="text-xs text-gray-600 dark:text-gray-400 space-y-1">
          <div>Tickers: {Object.keys(tickers).length}</div>
          <div>Orderbooks: {Object.keys(orderbooks).length}</div>
          <div>Recent Trades: {Object.keys(recentTrades).length}</div>
        </div>
      </div>

      {/* Logs */}
      <div className="p-3">
        <div className="text-xs font-medium text-gray-700 dark:text-gray-300 mb-2">
          Logs ({logs.length}/50)
        </div>
        <div className="h-32 overflow-y-auto bg-gray-50 dark:bg-gray-900 rounded p-2 text-xs font-mono">
          {logs.length === 0 ? (
            <div className="text-gray-500 dark:text-gray-400">No logs yet...</div>
          ) : (
            logs.map((log, index) => (
              <div key={index} className="text-gray-700 dark:text-gray-300 mb-1">
                {log}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
