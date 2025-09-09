'use client'

import { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts'
import { cn } from '@/lib/utils'

interface HFTPerformanceChartProps {
  className?: string
  type?: 'line' | 'area'
  height?: number
}

export function HFTPerformanceChart({ className, type = 'area', height = 300 }: HFTPerformanceChartProps) {
  const [data, setData] = useState<Array<{
    time: string
    price: number
    volume: number
    pnl: number
    latency: number
  }>>([])

  // Generate mock real-time data
  useEffect(() => {
    const generateData = () => {
      const now = new Date()
      const newData = []
      
      for (let i = 59; i >= 0; i--) {
        const time = new Date(now.getTime() - i * 1000)
        newData.push({
          time: time.toLocaleTimeString(),
          price: 43000 + Math.sin(i * 0.1) * 500 + Math.random() * 100,
          volume: Math.random() * 1000 + 500,
          pnl: Math.sin(i * 0.05) * 1000 + Math.random() * 200,
          latency: 1.5 + Math.random() * 2
        })
      }
      
      setData(newData)
    }

    generateData()
    const interval = setInterval(() => {
      setData(prevData => {
        const newPoint = {
          time: new Date().toLocaleTimeString(),
          price: 43000 + Math.sin(Date.now() * 0.001) * 500 + Math.random() * 100,
          volume: Math.random() * 1000 + 500,
          pnl: Math.sin(Date.now() * 0.0005) * 1000 + Math.random() * 200,
          latency: 1.5 + Math.random() * 2
        }
        
        return [...prevData.slice(1), newPoint]
      })
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-slate-800/90 backdrop-blur-sm border border-slate-700/50 rounded-lg p-3 shadow-lg">
          <p className="text-slate-400 text-sm mb-2">{label}</p>
          {payload.map((entry: any, index: number) => (
            <div key={index} className="flex items-center justify-between space-x-4">
              <span className="text-sm" style={{ color: entry.color }}>
                {entry.dataKey === 'price' && 'Price'}
                {entry.dataKey === 'pnl' && 'P&L'}
                {entry.dataKey === 'latency' && 'Latency'}
                {entry.dataKey === 'volume' && 'Volume'}
              </span>
              <span className="text-sm font-mono text-white">
                {entry.dataKey === 'price' && `$${entry.value.toFixed(2)}`}
                {entry.dataKey === 'pnl' && `$${entry.value.toFixed(2)}`}
                {entry.dataKey === 'latency' && `${entry.value.toFixed(2)}ms`}
                {entry.dataKey === 'volume' && entry.value.toFixed(0)}
              </span>
            </div>
          ))}
        </div>
      )
    }
    return null
  }

  if (type === 'area') {
    return (
      <div className={cn('w-full', className)}>
        <ResponsiveContainer width="100%" height={height}>
          <AreaChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
            <defs>
              <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
              </linearGradient>
              <linearGradient id="pnlGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
            <XAxis 
              dataKey="time" 
              stroke="#9ca3af" 
              fontSize={12}
              tickLine={false}
              axisLine={false}
            />
            <YAxis 
              stroke="#9ca3af" 
              fontSize={12}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey="price"
              stroke="#3b82f6"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#priceGradient)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    )
  }

  return (
    <div className={cn('w-full', className)}>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
          <XAxis 
            dataKey="time" 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <YAxis 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Line
            type="monotone"
            dataKey="price"
            stroke="#3b82f6"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#3b82f6' }}
          />
          <Line
            type="monotone"
            dataKey="pnl"
            stroke="#10b981"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#10b981' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

// Latency Chart Component
export function LatencyChart({ className, height = 200 }: { className?: string, height?: number }) {
  const [latencyData, setLatencyData] = useState<Array<{
    time: string
    latency: number
    target: number
  }>>([])

  useEffect(() => {
    const generateLatencyData = () => {
      const now = new Date()
      const newData = []
      
      for (let i = 29; i >= 0; i--) {
        const time = new Date(now.getTime() - i * 1000)
        newData.push({
          time: time.toLocaleTimeString(),
          latency: 1.5 + Math.random() * 2,
          target: 2.0
        })
      }
      
      setLatencyData(newData)
    }

    generateLatencyData()
    const interval = setInterval(() => {
      setLatencyData(prevData => {
        const newPoint = {
          time: new Date().toLocaleTimeString(),
          latency: 1.5 + Math.random() * 2,
          target: 2.0
        }
        
        return [...prevData.slice(1), newPoint]
      })
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  return (
    <div className={cn('w-full', className)}>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={latencyData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
          <XAxis 
            dataKey="time" 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <YAxis 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
            domain={[0, 5]}
          />
          <Tooltip 
            contentStyle={{
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              border: '1px solid rgba(71, 85, 105, 0.5)',
              borderRadius: '8px',
              color: 'white'
            }}
          />
          <Line
            type="monotone"
            dataKey="latency"
            stroke="#06b6d4"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#06b6d4' }}
          />
          <Line
            type="monotone"
            dataKey="target"
            stroke="#ef4444"
            strokeWidth={1}
            strokeDasharray="5 5"
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

// Volume Profile Chart
export function VolumeProfileChart({ className, height = 300 }: { className?: string, height?: number }) {
  const [volumeData, setVolumeData] = useState<Array<{
    time: string
    volume: number
    buyVolume: number
    sellVolume: number
  }>>([])

  useEffect(() => {
    const generateVolumeData = () => {
      const now = new Date()
      const newData = []
      
      for (let i = 19; i >= 0; i--) {
        const time = new Date(now.getTime() - i * 1000)
        const totalVolume = Math.random() * 1000 + 200
        const buyRatio = Math.random() * 0.6 + 0.2
        
        newData.push({
          time: time.toLocaleTimeString(),
          volume: totalVolume,
          buyVolume: totalVolume * buyRatio,
          sellVolume: totalVolume * (1 - buyRatio)
        })
      }
      
      setVolumeData(newData)
    }

    generateVolumeData()
    const interval = setInterval(() => {
      setVolumeData(prevData => {
        const totalVolume = Math.random() * 1000 + 200
        const buyRatio = Math.random() * 0.6 + 0.2
        
        const newPoint = {
          time: new Date().toLocaleTimeString(),
          volume: totalVolume,
          buyVolume: totalVolume * buyRatio,
          sellVolume: totalVolume * (1 - buyRatio)
        }
        
        return [...prevData.slice(1), newPoint]
      })
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  return (
    <div className={cn('w-full', className)}>
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={volumeData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
          <defs>
            <linearGradient id="buyVolumeGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.6}/>
              <stop offset="95%" stopColor="#10b981" stopOpacity={0.1}/>
            </linearGradient>
            <linearGradient id="sellVolumeGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.6}/>
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0.1}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
          <XAxis 
            dataKey="time" 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <YAxis 
            stroke="#9ca3af" 
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip 
            contentStyle={{
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              border: '1px solid rgba(71, 85, 105, 0.5)',
              borderRadius: '8px',
              color: 'white'
            }}
          />
          <Area
            type="monotone"
            dataKey="buyVolume"
            stackId="1"
            stroke="#10b981"
            strokeWidth={1}
            fill="url(#buyVolumeGradient)"
          />
          <Area
            type="monotone"
            dataKey="sellVolume"
            stackId="1"
            stroke="#ef4444"
            strokeWidth={1}
            fill="url(#sellVolumeGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
