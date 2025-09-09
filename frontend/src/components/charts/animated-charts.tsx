/**
 * Animated Chart Components for HFT Trading System
 * Real-time data visualization with smooth GSAP animations
 */

'use client';

import React, { useRef, useEffect, useState } from 'react';
import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import { 
  LineChart, 
  Line, 
  AreaChart, 
  Area, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  ReferenceLine,
  Cell
} from 'recharts';
import { TrendingUp, TrendingDown, Activity } from 'lucide-react';
import { cn } from '@/lib/utils';
import { 
  animateChartUpdate, 
  animateDataUpdate, 
  ANIMATION_CONFIG, 
  TRADING_COLORS 
} from '@/lib/animations/gsap';
import { AnimatedNumber, AnimatedPnL } from '@/components/ui/animated-components';

interface AnimatedLineChartProps {
  data: Array<Record<string, any>>;
  dataKey: string;
  xAxisKey: string;
  color?: string;
  height?: number;
  showGrid?: boolean;
  showTooltip?: boolean;
  strokeWidth?: number;
  className?: string;
  onDataUpdate?: (newData: any) => void;
}

export const AnimatedLineChart: React.FC<AnimatedLineChartProps> = ({
  data,
  dataKey,
  xAxisKey,
  color = TRADING_COLORS.INFO,
  height = 300,
  showGrid = true,
  showTooltip = true,
  strokeWidth = 2,
  className,
  onDataUpdate,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const [animatedData, setAnimatedData] = useState(data);

  useGSAP(() => {
    if (chartRef.current && data !== animatedData) {
      animateChartUpdate(chartRef.current, {
        duration: ANIMATION_CONFIG.FAST.duration,
        stagger: 0.01,
      });
      setAnimatedData(data);
      onDataUpdate?.(data);
    }
  }, [data, animatedData, onDataUpdate]);

  return (
    <div ref={chartRef} className={cn("w-full", className)} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={animatedData}>
          {showGrid && <CartesianGrid strokeDasharray="3 3" opacity={0.3} />}
          <XAxis 
            dataKey={xAxisKey} 
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 12, fill: 'currentColor' }}
          />
          <YAxis 
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 12, fill: 'currentColor' }}
          />
          {showTooltip && (
            <Tooltip 
              contentStyle={{
                backgroundColor: 'var(--card)',
                border: '1px solid var(--border)',
                borderRadius: '6px',
                color: 'var(--foreground)',
              }}
            />
          )}
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={strokeWidth}
            dot={false}
            activeDot={{ r: 4, fill: color }}
            data-chart-element
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

interface AnimatedAreaChartProps extends AnimatedLineChartProps {
  fillOpacity?: number;
  gradient?: boolean;
}

export const AnimatedAreaChart: React.FC<AnimatedAreaChartProps> = ({
  data,
  dataKey,
  xAxisKey,
  color = TRADING_COLORS.INFO,
  height = 300,
  showGrid = true,
  showTooltip = true,
  strokeWidth = 2,
  fillOpacity = 0.1,
  gradient = true,
  className,
  onDataUpdate,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const [animatedData, setAnimatedData] = useState(data);

  useGSAP(() => {
    if (chartRef.current && data !== animatedData) {
      animateChartUpdate(chartRef.current, {
        duration: ANIMATION_CONFIG.FAST.duration,
        stagger: 0.01,
      });
      setAnimatedData(data);
      onDataUpdate?.(data);
    }
  }, [data, animatedData, onDataUpdate]);

  return (
    <div ref={chartRef} className={cn("w-full", className)} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={animatedData}>
          {gradient && (
            <defs>
              <linearGradient id={`gradient-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={color} stopOpacity={fillOpacity * 2} />
                <stop offset="95%" stopColor={color} stopOpacity={0} />
              </linearGradient>
            </defs>
          )}
          {showGrid && <CartesianGrid strokeDasharray="3 3" opacity={0.3} />}
          <XAxis 
            dataKey={xAxisKey} 
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 12, fill: 'currentColor' }}
          />
          <YAxis 
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 12, fill: 'currentColor' }}
          />
          {showTooltip && (
            <Tooltip 
              contentStyle={{
                backgroundColor: 'var(--card)',
                border: '1px solid var(--border)',
                borderRadius: '6px',
                color: 'var(--foreground)',
              }}
            />
          )}
          <Area
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={strokeWidth}
            fill={gradient ? `url(#gradient-${dataKey})` : color}
            fillOpacity={fillOpacity}
            data-chart-element
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

interface RealTimePnLChartProps {
  data: Array<{
    time: string;
    pnl: number;
    unrealized?: number;
    realized?: number;
  }>;
  height?: number;
  className?: string;
}

export const RealTimePnLChart: React.FC<RealTimePnLChartProps> = ({
  data,
  height = 400,
  className,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const [previousTotal, setPreviousTotal] = useState(0);
  
  const currentPnL = data[data.length - 1]?.pnl || 0;
  const pnlChange = currentPnL - previousTotal;

  useEffect(() => {
    setPreviousTotal(currentPnL);
  }, [currentPnL]);

  useGSAP(() => {
    if (chartRef.current) {
      animateChartUpdate(chartRef.current, {
        duration: ANIMATION_CONFIG.FAST.duration,
      });
    }
  }, [data]);

  return (
    <div className={cn("space-y-4", className)}>
      {/* P&L Summary */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400">Total P&L</p>
            <AnimatedPnL
              value={currentPnL}
              previousValue={previousTotal}
              className="text-2xl"
            />
          </div>
          <div className="flex items-center space-x-1">
            {pnlChange >= 0 ? (
              <TrendingUp className="h-4 w-4 text-green-500" />
            ) : (
              <TrendingDown className="h-4 w-4 text-red-500" />
            )}
            <AnimatedNumber
              value={Math.abs(pnlChange)}
              formatter={(val) => `$${val.toFixed(2)}`}
              className={cn(
                "text-sm font-medium",
                pnlChange >= 0 ? "text-green-600" : "text-red-600"
              )}
            />
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <Activity className="h-4 w-4 text-blue-500" />
          <span className="text-xs text-blue-600 font-medium">LIVE</span>
        </div>
      </div>

      {/* P&L Chart */}
      <div ref={chartRef} style={{ height }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <defs>
              <linearGradient id="pnlGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={TRADING_COLORS.PROFIT} stopOpacity={0.2} />
                <stop offset="95%" stopColor={TRADING_COLORS.PROFIT} stopOpacity={0} />
              </linearGradient>
              <linearGradient id="lossGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={TRADING_COLORS.LOSS} stopOpacity={0.2} />
                <stop offset="95%" stopColor={TRADING_COLORS.LOSS} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
            <XAxis 
              dataKey="time" 
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 12, fill: 'currentColor' }}
            />
            <YAxis 
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 12, fill: 'currentColor' }}
              tickFormatter={(value) => `$${value.toLocaleString()}`}
            />
            <Tooltip 
              contentStyle={{
                backgroundColor: 'var(--card)',
                border: '1px solid var(--border)',
                borderRadius: '6px',
                color: 'var(--foreground)',
              }}
              formatter={(value: number) => [`$${value.toLocaleString()}`, 'P&L']}
            />
            <ReferenceLine y={0} stroke="var(--muted-foreground)" strokeDasharray="2 2" />
            <Area
              type="monotone"
              dataKey="pnl"
              stroke={(currentPnL >= 0) ? TRADING_COLORS.PROFIT : TRADING_COLORS.LOSS}
              strokeWidth={2}
              fill={(currentPnL >= 0) ? "url(#pnlGradient)" : "url(#lossGradient)"}
              data-chart-element
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

interface LiveOrderBookProps {
  bids: Array<[number, number]>;
  asks: Array<[number, number]>;
  maxDepth?: number;
  className?: string;
}

export const LiveOrderBook: React.FC<LiveOrderBookProps> = ({
  bids,
  asks,
  maxDepth = 10,
  className,
}) => {
  const orderBookRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (orderBookRef.current) {
      const rows = orderBookRef.current.querySelectorAll('[data-order-row]');
      gsap.fromTo(rows,
        { opacity: 0.7, x: -5 },
        { 
          opacity: 1, 
          x: 0, 
          duration: 0.1,
          stagger: 0.01,
          ease: 'power2.out'
        }
      );
    }
  }, [bids, asks]);

  const displayBids = bids.slice(0, maxDepth);
  const displayAsks = asks.slice(0, maxDepth).reverse();

  return (
    <div ref={orderBookRef} className={cn("space-y-2", className)}>
      {/* Header */}
      <div className="grid grid-cols-3 gap-4 text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
        <span>Price</span>
        <span className="text-right">Size</span>
        <span className="text-right">Total</span>
      </div>

      {/* Asks */}
      <div className="space-y-1">
        {displayAsks.map(([price, size], index) => (
          <div
            key={`ask-${price}-${index}`}
            data-order-row
            className="grid grid-cols-3 gap-4 text-sm py-1 hover:bg-red-50 dark:hover:bg-red-900/10 transition-colors"
          >
            <span className="font-mono text-red-600">${price.toFixed(2)}</span>
            <span className="font-mono text-right text-gray-900 dark:text-white">
              {size.toFixed(4)}
            </span>
            <span className="font-mono text-right text-gray-600 dark:text-gray-400">
              {(price * size).toFixed(2)}
            </span>
          </div>
        ))}
      </div>

      {/* Spread */}
      <div className="border-t border-b border-gray-200 dark:border-gray-700 py-2">
        <div className="text-center text-sm font-medium text-gray-900 dark:text-white">
          Spread: ${((asks[0]?.[0] || 0) - (bids[0]?.[0] || 0)).toFixed(2)}
        </div>
      </div>

      {/* Bids */}
      <div className="space-y-1">
        {displayBids.map(([price, size], index) => (
          <div
            key={`bid-${price}-${index}`}
            data-order-row
            className="grid grid-cols-3 gap-4 text-sm py-1 hover:bg-green-50 dark:hover:bg-green-900/10 transition-colors"
          >
            <span className="font-mono text-green-600">${price.toFixed(2)}</span>
            <span className="font-mono text-right text-gray-900 dark:text-white">
              {size.toFixed(4)}
            </span>
            <span className="font-mono text-right text-gray-600 dark:text-gray-400">
              {(price * size).toFixed(2)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

interface AnimatedMetricCardProps {
  title: string;
  value: number;
  previousValue?: number;
  formatter?: (value: number) => string;
  trend?: 'up' | 'down' | 'neutral';
  color?: string;
  icon?: React.ReactNode;
  className?: string;
}

export const AnimatedMetricCard: React.FC<AnimatedMetricCardProps> = ({
  title,
  value,
  previousValue = 0,
  formatter = (val) => val.toLocaleString(),
  trend = 'neutral',
  color,
  icon,
  className,
}) => {
  const cardRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (cardRef.current && value !== previousValue) {
      animateDataUpdate(cardRef.current, {
        highlight: true,
        color: color || (trend === 'up' ? TRADING_COLORS.PROFIT : 
                         trend === 'down' ? TRADING_COLORS.LOSS : 
                         TRADING_COLORS.NEUTRAL),
        duration: 0.2,
      });
    }
  }, [value, previousValue, trend, color]);

  const trendIcon = trend === 'up' ? <TrendingUp className="h-4 w-4" /> :
                   trend === 'down' ? <TrendingDown className="h-4 w-4" /> :
                   null;

  const trendColor = trend === 'up' ? 'text-green-600' :
                    trend === 'down' ? 'text-red-600' :
                    'text-gray-600';

  return (
    <div
      ref={cardRef}
      className={cn(
        "bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4",
        className
      )}
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-2">
          {icon}
          <h3 className="text-sm font-medium text-gray-600 dark:text-gray-400">
            {title}
          </h3>
        </div>
        {trendIcon && (
          <div className={cn("flex items-center", trendColor)}>
            {trendIcon}
          </div>
        )}
      </div>
      
      <AnimatedNumber
        value={value}
        previousValue={previousValue}
        formatter={formatter}
        className="text-2xl font-bold text-gray-900 dark:text-white"
        showChange={value !== previousValue}
      />
    </div>
  );
};
