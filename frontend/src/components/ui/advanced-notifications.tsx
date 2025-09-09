'use client'

import { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { X, CheckCircle, AlertCircle, AlertTriangle, Info, Zap } from 'lucide-react'
import { cn } from '@/lib/utils'

export type NotificationType = 'success' | 'error' | 'warning' | 'info' | 'trading'
export type NotificationPosition = 'top-right' | 'top-left' | 'bottom-right' | 'bottom-left' | 'top-center' | 'bottom-center'

export interface Notification {
  id: string
  type: NotificationType
  title: string
  message?: string
  duration?: number
  persistent?: boolean
  action?: {
    label: string
    onClick: () => void
  }
  metadata?: Record<string, any>
  timestamp: Date
}

interface NotificationContextType {
  notifications: Notification[]
  addNotification: (notification: Omit<Notification, 'id' | 'timestamp'>) => string
  removeNotification: (id: string) => void
  clearAll: () => void
  updateNotification: (id: string, updates: Partial<Notification>) => void
}

const NotificationContext = createContext<NotificationContextType | undefined>(undefined)

interface NotificationProviderProps {
  children: React.ReactNode
  position?: NotificationPosition
  maxNotifications?: number
  defaultDuration?: number
}

export function NotificationProvider({
  children,
  position = 'top-right',
  maxNotifications = 5,
  defaultDuration = 5000
}: NotificationProviderProps) {
  const [notifications, setNotifications] = useState<Notification[]>([])

  const addNotification = useCallback((notification: Omit<Notification, 'id' | 'timestamp'>) => {
    const id = Math.random().toString(36).substr(2, 9)
    const newNotification: Notification = {
      ...notification,
      id,
      timestamp: new Date(),
      duration: notification.duration ?? defaultDuration
    }

    setNotifications(prev => {
      const updated = [newNotification, ...prev]
      return updated.slice(0, maxNotifications)
    })

    // Auto-remove notification if not persistent
    if (!notification.persistent && newNotification.duration && newNotification.duration > 0) {
      setTimeout(() => {
        setNotifications(prev => prev.filter(n => n.id !== id))
      }, newNotification.duration)
    }

    return id
  }, [defaultDuration, maxNotifications])

  const removeNotification = useCallback((id: string) => {
    setNotifications(prev => prev.filter(notification => notification.id !== id))
  }, [])

  const clearAll = useCallback(() => {
    setNotifications([])
  }, [])

  const updateNotification = useCallback((id: string, updates: Partial<Notification>) => {
    setNotifications(prev =>
      prev.map(notification =>
        notification.id === id ? { ...notification, ...updates } : notification
      )
    )
  }, [])

  const value: NotificationContextType = {
    notifications,
    addNotification,
    removeNotification,
    clearAll,
    updateNotification
  }

  return (
    <NotificationContext.Provider value={value}>
      {children}
      <NotificationContainer position={position} />
    </NotificationContext.Provider>
  )
}

export const useNotifications = () => {
  const context = useContext(NotificationContext)
  if (context === undefined) {
    throw new Error('useNotifications must be used within a NotificationProvider')
  }
  return context
}

// Notification Container Component
function NotificationContainer({ position }: { position: NotificationPosition }) {
  const { notifications } = useNotifications()

  const positionClasses = {
    'top-right': 'top-4 right-4',
    'top-left': 'top-4 left-4',
    'bottom-right': 'bottom-4 right-4',
    'bottom-left': 'bottom-4 left-4',
    'top-center': 'top-4 left-1/2 -translate-x-1/2',
    'bottom-center': 'bottom-4 left-1/2 -translate-x-1/2'
  }

  return (
    <div className={cn('fixed z-50 flex flex-col space-y-2 w-96 max-w-[calc(100vw-2rem)]', positionClasses[position])}>
      {notifications.map((notification) => (
        <NotificationItem key={notification.id} notification={notification} />
      ))}
    </div>
  )
}

// Individual Notification Component
function NotificationItem({ notification }: { notification: Notification }) {
  const { removeNotification } = useNotifications()
  const [isVisible, setIsVisible] = useState(false)
  const [isRemoving, setIsRemoving] = useState(false)

  useEffect(() => {
    // Trigger entrance animation
    const timer = setTimeout(() => setIsVisible(true), 10)
    return () => clearTimeout(timer)
  }, [])

  const handleRemove = () => {
    setIsRemoving(true)
    setTimeout(() => {
      removeNotification(notification.id)
    }, 200)
  }

  const getIcon = () => {
    switch (notification.type) {
      case 'success':
        return <CheckCircle className="h-5 w-5 text-green-500" />
      case 'error':
        return <AlertCircle className="h-5 w-5 text-red-500" />
      case 'warning':
        return <AlertTriangle className="h-5 w-5 text-yellow-500" />
      case 'info':
        return <Info className="h-5 w-5 text-blue-500" />
      case 'trading':
        return <Zap className="h-5 w-5 text-purple-500" />
      default:
        return <Info className="h-5 w-5 text-blue-500" />
    }
  }

  const getTypeStyles = () => {
    switch (notification.type) {
      case 'success':
        return 'notification-success'
      case 'error':
        return 'notification-error'
      case 'warning':
        return 'notification-warning'
      case 'info':
        return 'notification-info'
      case 'trading':
        return 'bg-purple-500/10 border border-purple-500/20 text-purple-700 dark:text-purple-300'
      default:
        return 'notification-info'
    }
  }

  return (
    <div
      className={cn(
        'flex items-start space-x-3 p-4 rounded-xl shadow-lg backdrop-blur-sm',
        'transform transition-all duration-300 ease-out',
        getTypeStyles(),
        isVisible && !isRemoving
          ? 'translate-x-0 opacity-100 scale-100'
          : 'translate-x-full opacity-0 scale-95',
        isRemoving && 'translate-x-full opacity-0 scale-95'
      )}
    >
      <div className="flex-shrink-0 mt-0.5">
        {getIcon()}
      </div>
      
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h4 className="text-sm font-semibold">{notification.title}</h4>
            {notification.message && (
              <p className="text-sm opacity-90 mt-1">{notification.message}</p>
            )}
            {notification.metadata && (
              <div className="text-xs opacity-75 mt-2 font-mono">
                {Object.entries(notification.metadata).map(([key, value]) => (
                  <div key={key}>
                    <span className="font-medium">{key}:</span> {String(value)}
                  </div>
                ))}
              </div>
            )}
          </div>
          
          <button
            onClick={handleRemove}
            className="flex-shrink-0 ml-2 p-1 rounded-md hover:bg-black/10 dark:hover:bg-white/10 transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        
        {notification.action && (
          <button
            onClick={notification.action.onClick}
            className="mt-3 text-sm font-medium underline hover:no-underline transition-all"
          >
            {notification.action.label}
          </button>
        )}
      </div>
    </div>
  )
}

// Convenience hooks for different notification types
export const useNotificationHelpers = () => {
  const { addNotification } = useNotifications()

  const success = useCallback((title: string, message?: string, options?: Partial<Notification>) => {
    return addNotification({ type: 'success', title, message, ...options })
  }, [addNotification])

  const error = useCallback((title: string, message?: string, options?: Partial<Notification>) => {
    return addNotification({ type: 'error', title, message, ...options })
  }, [addNotification])

  const warning = useCallback((title: string, message?: string, options?: Partial<Notification>) => {
    return addNotification({ type: 'warning', title, message, ...options })
  }, [addNotification])

  const info = useCallback((title: string, message?: string, options?: Partial<Notification>) => {
    return addNotification({ type: 'info', title, message, ...options })
  }, [addNotification])

  const trading = useCallback((title: string, message?: string, metadata?: Record<string, any>, options?: Partial<Notification>) => {
    return addNotification({ type: 'trading', title, message, metadata, ...options })
  }, [addNotification])

  return { success, error, warning, info, trading }
}

// Trading-specific notification helpers
export const useTradingNotifications = () => {
  const { trading } = useNotificationHelpers()

  const orderFilled = useCallback((symbol: string, side: 'BUY' | 'SELL', quantity: number, price: number) => {
    return trading(
      'Order Filled',
      `${side} ${quantity} ${symbol} at $${price.toFixed(2)}`,
      { symbol, side, quantity, price, type: 'order_filled' }
    )
  }, [trading])

  const orderCancelled = useCallback((symbol: string, orderId: string) => {
    return trading(
      'Order Cancelled',
      `Order ${orderId} for ${symbol} has been cancelled`,
      { symbol, orderId, type: 'order_cancelled' }
    )
  }, [trading])

  const priceAlert = useCallback((symbol: string, price: number, condition: 'above' | 'below', target: number) => {
    return trading(
      'Price Alert',
      `${symbol} is now ${condition} $${target.toFixed(2)}`,
      { symbol, price, condition, target, type: 'price_alert' }
    )
  }, [trading])

  const systemAlert = useCallback((message: string, severity: 'low' | 'medium' | 'high') => {
    return trading(
      'System Alert',
      message,
      { severity, type: 'system_alert' },
      { persistent: severity === 'high' }
    )
  }, [trading])

  return { orderFilled, orderCancelled, priceAlert, systemAlert }
}
