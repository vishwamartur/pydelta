/**
 * Delta Exchange Trading Chart
 * Advanced trading chart in Delta Exchange style
 */

'use client'

import { useState, useEffect, useRef } from 'react'
import { 
  BarChart3, 
  TrendingUp, 
  TrendingDown, 
  Settings, 
  Maximize2,
  Activity,
  Target,
  Clock
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { TickerData } from '@/lib/stores/websocket-store'

interface DeltaTradingChartProps {
  symbol: string
  ticker?: TickerData
  className?: string
}

export function DeltaTradingChart({ symbol, ticker, className }: DeltaTradingChartProps) {
  const [timeframe, setTimeframe] = useState('1h')
  const [chartType, setChartType] = useState<'candlestick' | 'line' | 'area'>('candlestick')
  const [indicators, setIndicators] = useState<string[]>(['MA', 'Volume'])
  const chartRef = useRef<HTMLDivElement>(null)

  // Mock price data - in real app this would come from API
  const generateMockData = () => {
    const data = []
    const basePrice = ticker?.price || 43250
    let currentPrice = basePrice
    
    for (let i = 0; i < 100; i++) {
      const change = (Math.random() - 0.5) * basePrice * 0.02
      currentPrice += change
      const high = currentPrice + Math.random() * basePrice * 0.01
      const low = currentPrice - Math.random() * basePrice * 0.01
      const volume = Math.random() * 1000000
      
      data.push({
        time: Date.now() - (100 - i) * 3600000, // 1 hour intervals
        open: currentPrice - change,
        high,
        low,
        close: currentPrice,
        volume
      })
    }
    return data
  }

  const mockData = generateMockData()
  const currentPrice = ticker?.price || mockData[mockData.length - 1]?.close || 43250
  const priceChange = ticker?.change || 0
  const priceChangePercent = ticker?.changePercent || 0

  const timeframes = [
    { key: '1m', label: '1m' },
    { key: '5m', label: '5m' },
    { key: '15m', label: '15m' },
    { key: '1h', label: '1h' },
    { key: '4h', label: '4h' },
    { key: '1d', label: '1D' },
    { key: '1w', label: '1W' }
  ]

  const chartTypes = [
    { key: 'candlestick', label: 'Candles', icon: BarChart3 },
    { key: 'line', label: 'Line', icon: TrendingUp },
    { key: 'area', label: 'Area', icon: Activity }
  ]

  const availableIndicators = [
    'MA', 'EMA', 'RSI', 'MACD', 'Bollinger', 'Volume', 'Stoch'
  ]

  return (
    <div className={cn('bg-slate-800 flex flex-col', className)}>
      {/* Chart Header */}
      <div className="p-4 border-b border-slate-700">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-6">
            {/* Symbol and Price */}
            <div>
              <h2 className="text-lg font-bold text-white">{symbol}</h2>
              <div className="flex items-center space-x-3">
                <span className="text-2xl font-bold text-white">
                  ${currentPrice.toFixed(2)}
                </span>
                <div className={cn(
                  "flex items-center space-x-1 px-2 py-1 rounded text-sm font-medium",
                  priceChangePercent >= 0 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-red-500/20 text-red-400"
                )}>
                  {priceChangePercent >= 0 ? (
                    <TrendingUp className="h-3 w-3" />
                  ) : (
                    <TrendingDown className="h-3 w-3" />
                  )}
                  <span>
                    {priceChangePercent >= 0 ? '+' : ''}${priceChange.toFixed(2)} 
                    ({priceChangePercent.toFixed(2)}%)
                  </span>
                </div>
              </div>
            </div>

            {/* Timeframe Selector */}
            <div className="flex space-x-1">
              {timeframes.map((tf) => (
                <button
                  key={tf.key}
                  onClick={() => setTimeframe(tf.key)}
                  className={cn(
                    "px-3 py-1 text-xs font-medium rounded transition-colors",
                    timeframe === tf.key
                      ? "bg-blue-500/20 text-blue-400"
                      : "text-slate-400 hover:text-white hover:bg-slate-700"
                  )}
                >
                  {tf.label}
                </button>
              ))}
            </div>
          </div>

          {/* Chart Controls */}
          <div className="flex items-center space-x-2">
            {/* Chart Type */}
            <div className="flex space-x-1">
              {chartTypes.map((type) => (
                <button
                  key={type.key}
                  onClick={() => setChartType(type.key as any)}
                  className={cn(
                    "p-2 rounded transition-colors",
                    chartType === type.key
                      ? "bg-blue-500/20 text-blue-400"
                      : "text-slate-400 hover:text-white hover:bg-slate-700"
                  )}
                  title={type.label}
                >
                  <type.icon className="h-4 w-4" />
                </button>
              ))}
            </div>

            {/* Indicators */}
            <div className="flex items-center space-x-1">
              {availableIndicators.slice(0, 4).map((indicator) => (
                <button
                  key={indicator}
                  onClick={() => {
                    setIndicators(prev => 
                      prev.includes(indicator)
                        ? prev.filter(i => i !== indicator)
                        : [...prev, indicator]
                    )
                  }}
                  className={cn(
                    "px-2 py-1 text-xs font-medium rounded transition-colors",
                    indicators.includes(indicator)
                      ? "bg-purple-500/20 text-purple-400"
                      : "text-slate-400 hover:text-white hover:bg-slate-700"
                  )}
                >
                  {indicator}
                </button>
              ))}
            </div>

            <button className="p-2 rounded text-slate-400 hover:text-white hover:bg-slate-700 transition-colors">
              <Settings className="h-4 w-4" />
            </button>
            
            <button className="p-2 rounded text-slate-400 hover:text-white hover:bg-slate-700 transition-colors">
              <Maximize2 className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Chart Area */}
      <div className="flex-1 relative" ref={chartRef}>
        {/* Mock Chart Display */}
        <div className="absolute inset-0 p-4">
          <div className="w-full h-full bg-slate-900/50 rounded-lg border border-slate-700/50 flex items-center justify-center">
            <div className="text-center text-slate-400">
              <BarChart3 className="h-16 w-16 mx-auto mb-4 opacity-50" />
              <p className="text-lg font-medium">Trading Chart</p>
              <p className="text-sm mt-2">
                {symbol} • {timeframe.toUpperCase()} • {chartType.charAt(0).toUpperCase() + chartType.slice(1)}
              </p>
              <div className="mt-4 space-y-2">
                <div className="flex justify-center space-x-4 text-xs">
                  <span>O: ${currentPrice.toFixed(2)}</span>
                  <span>H: ${(currentPrice * 1.02).toFixed(2)}</span>
                  <span>L: ${(currentPrice * 0.98).toFixed(2)}</span>
                  <span>C: ${currentPrice.toFixed(2)}</span>
                </div>
                {indicators.length > 0 && (
                  <div className="flex justify-center space-x-2 text-xs">
                    <span className="text-slate-500">Indicators:</span>
                    {indicators.map((indicator, index) => (
                      <span key={indicator} className="text-purple-400">
                        {indicator}{index < indicators.length - 1 ? ',' : ''}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Chart Grid Lines */}
        <svg className="absolute inset-0 w-full h-full pointer-events-none opacity-10">
          <defs>
            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="currentColor" strokeWidth="1"/>
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#grid)" />
        </svg>
      </div>

      {/* Chart Footer */}
      <div className="p-3 border-t border-slate-700 bg-slate-800/50">
        <div className="flex items-center justify-between text-xs text-slate-400">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-1">
              <Clock className="h-3 w-3" />
              <span>Last update: {new Date().toLocaleTimeString()}</span>
            </div>
            <div className="flex items-center space-x-1">
              <Target className="h-3 w-3" />
              <span>Volume: ${ticker?.volume.toLocaleString() || '0'}</span>
            </div>
          </div>
          <div className="text-slate-500">
            TradingView integration coming soon
          </div>
        </div>
      </div>
    </div>
  )
}
