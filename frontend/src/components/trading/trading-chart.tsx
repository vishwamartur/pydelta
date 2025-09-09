'use client'

import { useEffect, useRef, useState, useMemo } from 'react'
import { useQuery } from 'react-query'
import { createChart, IChartApi, ISeriesApi, ColorType, Time } from 'lightweight-charts'
import { BarChart3, TrendingUp, Settings } from 'lucide-react'
import { marketDataApi } from '@/lib/api'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { cn } from '@/lib/utils'
import type { TickerData } from '@/lib/stores/websocket-store'

interface TradingChartProps {
  symbol: string
  ticker?: TickerData
  className?: string
}

interface CandleData {
  time: Time
  open: number
  high: number
  low: number
  close: number
  volume: number
}

const timeframes = [
  { label: '1m', value: '1m' },
  { label: '5m', value: '5m' },
  { label: '15m', value: '15m' },
  { label: '1h', value: '1h' },
  { label: '4h', value: '4h' },
  { label: '1d', value: '1d' },
]

export function TradingChart({ symbol, ticker, className }: TradingChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null)
  const volumeSeriesRef = useRef<ISeriesApi<'Histogram'> | null>(null)
  
  const [selectedTimeframe, setSelectedTimeframe] = useState('1h')
  const [chartType, setChartType] = useState<'candlestick' | 'line'>('candlestick')

  // Fetch candle data
  const { data: rawCandleData, isLoading, error } = useQuery<any[]>(
    ['candles', symbol, selectedTimeframe],
    () => {
      const now = Date.now()
      const from = Math.floor((now - 24 * 60 * 60 * 1000) / 1000) // 24 hours ago
      const to = Math.floor(now / 1000)

      return marketDataApi.getCandles({
        symbol,
        resolution: selectedTimeframe,
        from,
        to,
      }).then(res => res.data)
    },
    {
      staleTime: 60000, // 1 minute
      refetchInterval: 60000, // Refetch every minute
    }
  )

  // Convert raw data to proper CandleData format with Time type
  const candleData: CandleData[] = useMemo(() =>
    rawCandleData?.map(candle => ({
      time: (typeof candle.time === 'number' ? candle.time : Math.floor(Date.now() / 1000)) as Time,
      open: candle.open || 0,
      high: candle.high || 0,
      low: candle.low || 0,
      close: candle.close || 0,
      volume: candle.volume || 0,
    })) || [], [rawCandleData]
  )

  // Initialize chart
  useEffect(() => {
    if (!chartContainerRef.current) return

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#d1d5db',
      },
      grid: {
        vertLines: { color: '#374151' },
        horzLines: { color: '#374151' },
      },
      crosshair: {
        mode: 1,
      },
      rightPriceScale: {
        borderColor: '#374151',
      },
      timeScale: {
        borderColor: '#374151',
        timeVisible: true,
        secondsVisible: false,
      },
      watermark: {
        visible: true,
        fontSize: 24,
        horzAlign: 'center',
        vertAlign: 'center',
        color: 'rgba(171, 71, 188, 0.3)',
        text: symbol,
      },
    })

    chartRef.current = chart

    // Create candlestick series
    const candlestickSeries = chart.addCandlestickSeries({
      upColor: '#10b981',
      downColor: '#ef4444',
      borderDownColor: '#ef4444',
      borderUpColor: '#10b981',
      wickDownColor: '#ef4444',
      wickUpColor: '#10b981',
    })

    candlestickSeriesRef.current = candlestickSeries

    // Create volume series
    const volumeSeries = chart.addHistogramSeries({
      color: '#6b7280',
      priceFormat: {
        type: 'volume',
      },
      priceScaleId: '',
    })

    // Configure volume scale margins
    chart.priceScale('').applyOptions({
      scaleMargins: {
        top: 0.8,
        bottom: 0,
      },
    })

    volumeSeriesRef.current = volumeSeries

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
          height: chartContainerRef.current.clientHeight,
        })
      }
    }

    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      if (chartRef.current) {
        chartRef.current.remove()
        chartRef.current = null
      }
    }
  }, [symbol])

  // Update chart data
  useEffect(() => {
    if (!candleData || !candlestickSeriesRef.current || !volumeSeriesRef.current) return

    const candleChartData = candleData.map(candle => ({
      time: candle.time,
      open: candle.open,
      high: candle.high,
      low: candle.low,
      close: candle.close,
    }))

    const volumeChartData = candleData.map(candle => ({
      time: candle.time,
      value: candle.volume,
      color: candle.close >= candle.open ? '#10b981' : '#ef4444',
    }))

    candlestickSeriesRef.current.setData(candleChartData)
    volumeSeriesRef.current.setData(volumeChartData)

    // Fit content
    if (chartRef.current) {
      chartRef.current.timeScale().fitContent()
    }
  }, [candleData])

  // Update real-time price
  useEffect(() => {
    if (!ticker || !candlestickSeriesRef.current) return

    // Update the last candle with current price
    const now = Math.floor(Date.now() / 1000) as Time
    candlestickSeriesRef.current.update({
      time: now,
      open: ticker.price,
      high: ticker.price,
      low: ticker.price,
      close: ticker.price,
    })
  }, [ticker])

  if (isLoading) {
    return (
      <div className={cn('flex items-center justify-center h-full', className)}>
        <LoadingSpinner size="lg" />
      </div>
    )
  }

  if (error) {
    return (
      <div className={cn('flex items-center justify-center h-full', className)}>
        <div className="text-center text-red-500">
          <BarChart3 className="w-12 h-12 mx-auto mb-2 opacity-50" />
          <p className="text-sm">Failed to load chart data</p>
          <p className="text-xs mt-1">Please try again</p>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('flex flex-col h-full bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700', className)}>
      {/* Chart Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center space-x-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            {symbol}
          </h3>
          
          {ticker && (
            <div className="flex items-center space-x-4 text-sm">
              <span className={cn(
                'font-mono font-semibold',
                ticker.change_24h > 0 ? 'text-green-500' : 
                ticker.change_24h < 0 ? 'text-red-500' : 'text-gray-500'
              )}>
                ${ticker.price.toLocaleString()}
              </span>
              
              <span className={cn(
                'flex items-center space-x-1',
                ticker.change_24h > 0 ? 'text-green-500' : 
                ticker.change_24h < 0 ? 'text-red-500' : 'text-gray-500'
              )}>
                <TrendingUp className={cn(
                  'w-4 h-4',
                  ticker.change_24h < 0 && 'rotate-180'
                )} />
                <span>{ticker.change_24h > 0 ? '+' : ''}{ticker.change_24h.toFixed(2)}%</span>
              </span>
            </div>
          )}
        </div>

        <div className="flex items-center space-x-2">
          {/* Timeframe Selector */}
          <div className="flex items-center space-x-1 bg-gray-100 dark:bg-gray-700 rounded-md p-1">
            {timeframes.map((tf) => (
              <button
                key={tf.value}
                onClick={() => setSelectedTimeframe(tf.value)}
                className={cn(
                  'px-2 py-1 text-xs font-medium rounded transition-colors',
                  selectedTimeframe === tf.value
                    ? 'bg-white dark:bg-gray-600 text-gray-900 dark:text-white shadow-sm'
                    : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                )}
              >
                {tf.label}
              </button>
            ))}
          </div>

          {/* Chart Type Selector */}
          <button className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded">
            <Settings className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Chart Container */}
      <div className="flex-1 relative">
        <div
          ref={chartContainerRef}
          className="absolute inset-0"
        />
      </div>
    </div>
  )
}
