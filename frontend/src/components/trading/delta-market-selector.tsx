/**
 * Delta Exchange Market Selector
 * Market selection dropdown in Delta Exchange style
 */

'use client'

import { useState, useRef, useEffect } from 'react'
import { Search, ChevronDown, Star, TrendingUp, TrendingDown } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useWebSocketStore } from '@/lib/stores/websocket-store'

interface DeltaMarketSelectorProps {
  selectedSymbol: string
  onSymbolChange: (symbol: string) => void
  className?: string
}

interface Market {
  symbol: string
  baseAsset: string
  quoteAsset: string
  price: number
  change: number
  changePercent: number
  volume: number
  isFavorite?: boolean
}

export function DeltaMarketSelector({ 
  selectedSymbol, 
  onSymbolChange, 
  className 
}: DeltaMarketSelectorProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [activeTab, setActiveTab] = useState<'favorites' | 'usdt' | 'btc' | 'all'>('usdt')
  const dropdownRef = useRef<HTMLDivElement>(null)
  const { tickers } = useWebSocketStore()

  // Mock market data - in real app this would come from API
  const markets: Market[] = [
    { symbol: 'BTCUSDT', baseAsset: 'BTC', quoteAsset: 'USDT', price: 43250.50, change: 1250.30, changePercent: 2.98, volume: 125000000, isFavorite: true },
    { symbol: 'ETHUSDT', baseAsset: 'ETH', quoteAsset: 'USDT', price: 2650.75, change: -45.20, changePercent: -1.68, volume: 85000000, isFavorite: true },
    { symbol: 'ADAUSDT', baseAsset: 'ADA', quoteAsset: 'USDT', price: 0.4850, change: 0.0125, changePercent: 2.65, volume: 15000000 },
    { symbol: 'SOLUSDT', baseAsset: 'SOL', quoteAsset: 'USDT', price: 98.45, change: 3.25, changePercent: 3.42, volume: 45000000 },
    { symbol: 'DOTUSDT', baseAsset: 'DOT', quoteAsset: 'USDT', price: 7.85, change: -0.15, changePercent: -1.88, volume: 12000000 },
    { symbol: 'LINKUSDT', baseAsset: 'LINK', quoteAsset: 'USDT', price: 15.25, change: 0.85, changePercent: 5.91, volume: 25000000 },
    { symbol: 'AVAXUSDT', baseAsset: 'AVAX', quoteAsset: 'USDT', price: 38.50, change: -1.25, changePercent: -3.14, volume: 18000000 },
    { symbol: 'MATICUSDT', baseAsset: 'MATIC', quoteAsset: 'USDT', price: 0.8950, change: 0.0450, changePercent: 5.29, volume: 22000000 }
  ]

  // Update market data with real ticker data if available
  const enrichedMarkets = markets.map(market => {
    const ticker = tickers[market.symbol]
    if (ticker) {
      return {
        ...market,
        price: ticker.price,
        change: ticker.change,
        changePercent: ticker.changePercent,
        volume: ticker.volume
      }
    }
    return market
  })

  // Filter markets based on active tab and search term
  const filteredMarkets = enrichedMarkets.filter(market => {
    const matchesSearch = market.symbol.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         market.baseAsset.toLowerCase().includes(searchTerm.toLowerCase())
    
    if (!matchesSearch) return false

    switch (activeTab) {
      case 'favorites':
        return market.isFavorite
      case 'usdt':
        return market.quoteAsset === 'USDT'
      case 'btc':
        return market.quoteAsset === 'BTC'
      case 'all':
        return true
      default:
        return true
    }
  })

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const selectedMarket = enrichedMarkets.find(m => m.symbol === selectedSymbol)

  const handleMarketSelect = (symbol: string) => {
    onSymbolChange(symbol)
    setIsOpen(false)
    setSearchTerm('')
  }

  const tabs = [
    { key: 'favorites', label: '★', count: enrichedMarkets.filter(m => m.isFavorite).length },
    { key: 'usdt', label: 'USDT', count: enrichedMarkets.filter(m => m.quoteAsset === 'USDT').length },
    { key: 'btc', label: 'BTC', count: enrichedMarkets.filter(m => m.quoteAsset === 'BTC').length },
    { key: 'all', label: 'All', count: enrichedMarkets.length }
  ]

  return (
    <div className={cn('relative', className)} ref={dropdownRef}>
      {/* Trigger Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={cn(
          'flex items-center space-x-3 px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg transition-colors',
          isOpen && 'bg-slate-600'
        )}
      >
        {selectedMarket && (
          <>
            <div>
              <div className="text-left">
                <p className="text-sm font-medium text-white">{selectedMarket.baseAsset}</p>
                <p className="text-xs text-slate-400">{selectedMarket.quoteAsset}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm font-medium text-white">
                ${selectedMarket.price.toFixed(2)}
              </p>
              <div className={cn(
                "flex items-center space-x-1 text-xs",
                selectedMarket.changePercent >= 0 ? "text-green-400" : "text-red-400"
              )}>
                {selectedMarket.changePercent >= 0 ? (
                  <TrendingUp className="h-3 w-3" />
                ) : (
                  <TrendingDown className="h-3 w-3" />
                )}
                <span>{selectedMarket.changePercent.toFixed(2)}%</span>
              </div>
            </div>
          </>
        )}
        <ChevronDown className={cn(
          "h-4 w-4 text-slate-400 transition-transform",
          isOpen && "rotate-180"
        )} />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-slate-800 border border-slate-700 rounded-lg shadow-xl z-50 max-h-96 overflow-hidden">
          {/* Search */}
          <div className="p-3 border-b border-slate-700">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                placeholder="Search markets..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-slate-700 border border-slate-600 rounded text-white text-sm focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-slate-700">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key as any)}
                className={cn(
                  "flex-1 px-3 py-2 text-xs font-medium transition-colors",
                  activeTab === tab.key
                    ? "text-blue-400 bg-slate-700/50"
                    : "text-slate-400 hover:text-white hover:bg-slate-700/30"
                )}
              >
                {tab.label} ({tab.count})
              </button>
            ))}
          </div>

          {/* Markets List */}
          <div className="max-h-64 overflow-y-auto">
            {filteredMarkets.length === 0 ? (
              <div className="p-4 text-center text-slate-400">
                <p className="text-sm">No markets found</p>
              </div>
            ) : (
              <div className="divide-y divide-slate-700/50">
                {filteredMarkets.map((market) => (
                  <MarketItem
                    key={market.symbol}
                    market={market}
                    isSelected={market.symbol === selectedSymbol}
                    onSelect={handleMarketSelect}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

interface MarketItemProps {
  market: Market
  isSelected: boolean
  onSelect: (symbol: string) => void
}

function MarketItem({ market, isSelected, onSelect }: MarketItemProps) {
  return (
    <button
      onClick={() => onSelect(market.symbol)}
      className={cn(
        "w-full p-3 text-left hover:bg-slate-700/50 transition-colors",
        isSelected && "bg-slate-700/50"
      )}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          {market.isFavorite && (
            <Star className="h-3 w-3 text-yellow-400 fill-current" />
          )}
          <div>
            <p className="text-sm font-medium text-white">{market.baseAsset}</p>
            <p className="text-xs text-slate-400">{market.quoteAsset}</p>
          </div>
        </div>
        
        <div className="text-right">
          <p className="text-sm font-medium text-white">
            ${market.price.toFixed(market.price < 1 ? 4 : 2)}
          </p>
          <div className={cn(
            "flex items-center justify-end space-x-1 text-xs",
            market.changePercent >= 0 ? "text-green-400" : "text-red-400"
          )}>
            {market.changePercent >= 0 ? (
              <TrendingUp className="h-3 w-3" />
            ) : (
              <TrendingDown className="h-3 w-3" />
            )}
            <span>{market.changePercent.toFixed(2)}%</span>
          </div>
        </div>
      </div>
    </button>
  )
}
