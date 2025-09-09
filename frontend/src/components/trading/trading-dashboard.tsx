'use client'

import { useState, useEffect } from 'react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { TradingChart } from './trading-chart'
import { OrderForm } from './order-form'
import { OrderBook } from './order-book'
import { PositionsList } from './positions-list'
import { OrdersList } from './orders-list'
import { MarketSelector } from './market-selector'
import { PortfolioOverview } from './portfolio-overview'
import { RecentTrades } from './recent-trades'
import { cn } from '@/lib/utils'

interface TradingDashboardProps {
  className?: string
}

export function TradingDashboard({ className }: TradingDashboardProps) {
  const [selectedSymbol, setSelectedSymbol] = useState('BTCUSDT')
  const [activeTab, setActiveTab] = useState<'orders' | 'positions' | 'trades'>('orders')
  const { subscribe, unsubscribe, tickers, orderbooks, recentTrades } = useWebSocketStore()

  useEffect(() => {
    // Subscribe to selected symbol data
    subscribe(selectedSymbol)
    
    return () => {
      unsubscribe(selectedSymbol)
    }
  }, [selectedSymbol, subscribe, unsubscribe])

  const currentTicker = tickers[selectedSymbol]
  const currentOrderbook = orderbooks[selectedSymbol]
  const currentTrades = recentTrades[selectedSymbol] || []

  const tabs = [
    { id: 'orders' as const, label: 'Open Orders', count: 0 },
    { id: 'positions' as const, label: 'Positions', count: 0 },
    { id: 'trades' as const, label: 'Recent Trades', count: currentTrades.length },
  ]

  return (
    <div className={cn('h-full flex flex-col', className)}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center space-x-4">
          <MarketSelector
            selectedSymbol={selectedSymbol}
            onSymbolChange={setSelectedSymbol}
          />
          
          {currentTicker && (
            <div className="flex items-center space-x-4 text-sm">
              <div className="flex items-center space-x-2">
                <span className="text-gray-500">Price:</span>
                <span className={cn(
                  'font-mono font-semibold',
                  currentTicker.change_24h > 0 ? 'text-green-500' : 
                  currentTicker.change_24h < 0 ? 'text-red-500' : 'text-gray-500'
                )}>
                  ${currentTicker.price.toLocaleString()}
                </span>
              </div>
              
              <div className="flex items-center space-x-2">
                <span className="text-gray-500">24h Change:</span>
                <span className={cn(
                  'font-mono font-semibold',
                  currentTicker.change_24h > 0 ? 'text-green-500' : 
                  currentTicker.change_24h < 0 ? 'text-red-500' : 'text-gray-500'
                )}>
                  {currentTicker.change_24h > 0 ? '+' : ''}
                  {currentTicker.change_24h.toFixed(2)}%
                </span>
              </div>
              
              <div className="flex items-center space-x-2">
                <span className="text-gray-500">Volume:</span>
                <span className="font-mono">
                  ${currentTicker.volume.toLocaleString()}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel - Chart and Portfolio */}
        <div className="flex-1 flex flex-col">
          {/* Portfolio Overview */}
          <div className="p-4 border-b border-gray-200 dark:border-gray-700">
            <PortfolioOverview />
          </div>
          
          {/* Trading Chart */}
          <div className="flex-1 p-4">
            <TradingChart
              symbol={selectedSymbol}
              ticker={currentTicker}
              className="h-full"
            />
          </div>
        </div>

        {/* Center Panel - Order Book and Recent Trades */}
        <div className="w-80 border-l border-gray-200 dark:border-gray-700 flex flex-col">
          {/* Order Book */}
          <div className="flex-1 border-b border-gray-200 dark:border-gray-700">
            <OrderBook
              symbol={selectedSymbol}
              orderbook={currentOrderbook}
              ticker={currentTicker}
            />
          </div>
          
          {/* Recent Trades */}
          <div className="h-64">
            <RecentTrades
              symbol={selectedSymbol}
              trades={currentTrades}
            />
          </div>
        </div>

        {/* Right Panel - Order Form and Orders/Positions */}
        <div className="w-80 border-l border-gray-200 dark:border-gray-700 flex flex-col">
          {/* Order Form */}
          <div className="border-b border-gray-200 dark:border-gray-700">
            <OrderForm
              symbol={selectedSymbol}
              ticker={currentTicker}
              orderbook={currentOrderbook}
            />
          </div>
          
          {/* Orders/Positions Tabs */}
          <div className="flex-1 flex flex-col">
            {/* Tab Headers */}
            <div className="flex border-b border-gray-200 dark:border-gray-700">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={cn(
                    'flex-1 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600 dark:text-blue-400'
                      : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
                  )}
                >
                  {tab.label}
                  {tab.count > 0 && (
                    <span className="ml-2 px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 rounded-full">
                      {tab.count}
                    </span>
                  )}
                </button>
              ))}
            </div>
            
            {/* Tab Content */}
            <div className="flex-1 overflow-hidden">
              {activeTab === 'orders' && (
                <OrdersList symbol={selectedSymbol} />
              )}
              {activeTab === 'positions' && (
                <PositionsList symbol={selectedSymbol} />
              )}
              {activeTab === 'trades' && (
                <div className="p-4">
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    Trade history will be displayed here
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
