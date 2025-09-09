'use client'

import { useState, useEffect } from 'react'
import { cn } from '@/lib/utils'

interface ResponsiveGridProps {
  children: React.ReactNode
  className?: string
  minItemWidth?: number
  gap?: number
}

export function ResponsiveGrid({ 
  children, 
  className, 
  minItemWidth = 300, 
  gap = 24 
}: ResponsiveGridProps) {
  const [columns, setColumns] = useState(1)

  useEffect(() => {
    const calculateColumns = () => {
      const containerWidth = window.innerWidth - 64 // Account for padding
      const availableWidth = containerWidth - gap
      const itemWidthWithGap = minItemWidth + gap
      const calculatedColumns = Math.max(1, Math.floor(availableWidth / itemWidthWithGap))
      setColumns(calculatedColumns)
    }

    calculateColumns()
    window.addEventListener('resize', calculateColumns)
    return () => window.removeEventListener('resize', calculateColumns)
  }, [minItemWidth, gap])

  return (
    <div 
      className={cn('grid w-full', className)}
      style={{
        gridTemplateColumns: `repeat(${columns}, 1fr)`,
        gap: `${gap}px`
      }}
    >
      {children}
    </div>
  )
}

// Responsive Card Component
interface ResponsiveCardProps {
  children: React.ReactNode
  className?: string
  title?: string
  subtitle?: string
  actions?: React.ReactNode
  fullWidth?: boolean
}

export function ResponsiveCard({ 
  children, 
  className, 
  title, 
  subtitle, 
  actions,
  fullWidth = false 
}: ResponsiveCardProps) {
  return (
    <div className={cn(
      'bg-slate-800/30 backdrop-blur-sm border border-slate-700/50 rounded-xl p-6 transition-all duration-200 hover:bg-slate-800/40',
      fullWidth && 'col-span-full',
      className
    )}>
      {(title || subtitle || actions) && (
        <div className="flex items-center justify-between mb-4">
          <div>
            {title && (
              <h3 className="text-lg font-semibold text-white">{title}</h3>
            )}
            {subtitle && (
              <p className="text-sm text-slate-400 mt-1">{subtitle}</p>
            )}
          </div>
          {actions && (
            <div className="flex items-center space-x-2">
              {actions}
            </div>
          )}
        </div>
      )}
      {children}
    </div>
  )
}

// Mobile-optimized metric display
interface MobileMetricProps {
  label: string
  value: string
  change?: number
  icon?: React.ReactNode
  color?: 'blue' | 'green' | 'red' | 'yellow' | 'purple' | 'cyan'
}

export function MobileMetric({ 
  label, 
  value, 
  change, 
  icon, 
  color = 'blue' 
}: MobileMetricProps) {
  const colorClasses = {
    blue: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    green: 'text-green-400 bg-green-500/10 border-green-500/20',
    red: 'text-red-400 bg-red-500/10 border-red-500/20',
    yellow: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20',
    purple: 'text-purple-400 bg-purple-500/10 border-purple-500/20',
    cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20'
  }

  return (
    <div className={cn(
      'flex items-center justify-between p-4 rounded-lg border',
      colorClasses[color]
    )}>
      <div className="flex items-center space-x-3">
        {icon && (
          <div className="flex-shrink-0">
            {icon}
          </div>
        )}
        <div>
          <p className="text-sm text-slate-400">{label}</p>
          <p className="text-xl font-bold text-white">{value}</p>
        </div>
      </div>
      {change !== undefined && (
        <div className={cn(
          'text-sm font-medium',
          change >= 0 ? 'text-green-400' : 'text-red-400'
        )}>
          {change >= 0 ? '+' : ''}{change.toFixed(2)}%
        </div>
      )}
    </div>
  )
}

// Collapsible section for mobile
interface CollapsibleSectionProps {
  title: string
  children: React.ReactNode
  defaultOpen?: boolean
  className?: string
}

export function CollapsibleSection({ 
  title, 
  children, 
  defaultOpen = false, 
  className 
}: CollapsibleSectionProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen)

  return (
    <div className={cn('border border-slate-700/50 rounded-xl overflow-hidden', className)}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between p-4 bg-slate-800/30 hover:bg-slate-800/50 transition-colors"
      >
        <h3 className="text-lg font-semibold text-white">{title}</h3>
        <div className={cn(
          'transform transition-transform duration-200',
          isOpen ? 'rotate-180' : 'rotate-0'
        )}>
          <svg className="w-5 h-5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>
      <div className={cn(
        'transition-all duration-300 ease-in-out overflow-hidden',
        isOpen ? 'max-h-screen opacity-100' : 'max-h-0 opacity-0'
      )}>
        <div className="p-4 bg-slate-800/20">
          {children}
        </div>
      </div>
    </div>
  )
}

// Responsive table for mobile
interface ResponsiveTableProps {
  headers: string[]
  data: Array<Record<string, any>>
  className?: string
}

export function ResponsiveTable({ headers, data, className }: ResponsiveTableProps) {
  const [isMobile, setIsMobile] = useState(false)

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768)
    }
    
    checkMobile()
    window.addEventListener('resize', checkMobile)
    return () => window.removeEventListener('resize', checkMobile)
  }, [])

  if (isMobile) {
    return (
      <div className={cn('space-y-3', className)}>
        {data.map((row, index) => (
          <div key={index} className="bg-slate-700/20 rounded-lg p-3">
            {headers.map((header, headerIndex) => (
              <div key={headerIndex} className="flex justify-between items-center py-1">
                <span className="text-sm text-slate-400">{header}</span>
                <span className="text-sm text-white font-mono">
                  {row[header.toLowerCase().replace(' ', '_')]}
                </span>
              </div>
            ))}
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className={cn('overflow-x-auto', className)}>
      <table className="w-full">
        <thead>
          <tr className="border-b border-slate-700/50">
            {headers.map((header, index) => (
              <th key={index} className="text-left py-3 px-4 text-sm font-medium text-slate-400">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, index) => (
            <tr key={index} className="border-b border-slate-700/30 hover:bg-slate-700/20">
              {headers.map((header, headerIndex) => (
                <td key={headerIndex} className="py-3 px-4 text-sm text-white">
                  {row[header.toLowerCase().replace(' ', '_')]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// Quick action buttons for mobile
interface QuickActionButtonProps {
  icon: React.ReactNode
  label: string
  onClick: () => void
  variant?: 'primary' | 'secondary' | 'danger'
  disabled?: boolean
}

export function QuickActionButton({ 
  icon, 
  label, 
  onClick, 
  variant = 'primary',
  disabled = false 
}: QuickActionButtonProps) {
  const variantClasses = {
    primary: 'bg-blue-600 hover:bg-blue-700 text-white',
    secondary: 'bg-slate-600 hover:bg-slate-700 text-white',
    danger: 'bg-red-600 hover:bg-red-700 text-white'
  }

  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={cn(
        'flex flex-col items-center justify-center p-4 rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed',
        variantClasses[variant]
      )}
    >
      <div className="mb-2">
        {icon}
      </div>
      <span className="text-sm font-medium">{label}</span>
    </button>
  )
}
