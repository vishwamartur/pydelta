'use client'

import { useState } from 'react'
import {
  BarChart3,
  TrendingUp,
  Wallet,
  Settings,
  LogOut,
  Menu,
  X
} from 'lucide-react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { TradingDashboard } from '@/components/trading/trading-dashboard'
import { WebSocketDebug } from '@/components/debug/websocket-debug'
import { cn } from '@/lib/utils'

export function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [activeView, setActiveView] = useState<'overview' | 'trading' | 'portfolio' | 'settings'>('trading')
  const { isConnected, connectionError } = useWebSocketStore()

  // Default user for demo mode
  const defaultUser = {
    username: 'Trader',
    email: 'trader@hft.demo',
    id: 'demo-user'
  }

  const navigation = [
    { name: 'Overview', icon: BarChart3, view: 'overview' as const },
    { name: 'Trading', icon: TrendingUp, view: 'trading' as const },
    { name: 'Portfolio', icon: Wallet, view: 'portfolio' as const },
    { name: 'Settings', icon: Settings, view: 'settings' as const },
  ]

  const handleLogout = () => {
    // In demo mode, just refresh the page
    window.location.reload()
  }

  return (
    <div className="h-screen flex bg-gray-100 dark:bg-gray-900">
      {/* Sidebar */}
      <div className={cn(
        'fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-gray-800 shadow-lg transform transition-transform duration-300 ease-in-out lg:translate-x-0 lg:static lg:inset-0',
        sidebarOpen ? 'translate-x-0' : '-translate-x-full'
      )}>
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200 dark:border-gray-700">
          <h1 className="text-xl font-bold text-gray-900 dark:text-white">
            Trading Platform
          </h1>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-700"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="mt-8 px-4">
          <ul className="space-y-2">
            {navigation.map((item) => (
              <li key={item.name}>
                <button
                  onClick={() => {
                    setActiveView(item.view)
                    setSidebarOpen(false)
                  }}
                  className={cn(
                    'w-full flex items-center px-3 py-2 text-sm font-medium rounded-md transition-colors',
                    activeView === item.view
                      ? 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-200'
                      : 'text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700'
                  )}
                >
                  <item.icon className="w-5 h-5 mr-3" />
                  {item.name}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* User section */}
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-200 dark:border-gray-700">
          <div className="flex items-center mb-3">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                <span className="text-sm font-medium text-white">
                  {defaultUser.username.charAt(0).toUpperCase()}
                </span>
              </div>
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-900 dark:text-white">
                {defaultUser.username}
              </p>
              <p className="text-xs text-gray-500 dark:text-gray-400">
                {defaultUser.email}
              </p>
            </div>
          </div>
          
          {/* Connection status */}
          <div className="flex items-center mb-3">
            <div className={cn(
              'w-2 h-2 rounded-full mr-2',
              isConnected ? 'bg-green-500' : 'bg-red-500'
            )} />
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {isConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>

          {connectionError && (
            <div className="mb-3 p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded">
              <p className="text-xs text-red-600 dark:text-red-400">
                {connectionError}
              </p>
            </div>
          )}

          <button
            onClick={handleLogout}
            className="flex items-center w-full px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700 rounded-md transition-colors"
          >
            <LogOut className="w-4 h-4 mr-3" />
            Refresh
          </button>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between h-16 px-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-700"
            >
              <Menu className="w-5 h-5" />
            </button>
            
            <div className="flex items-center space-x-4">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                {navigation.find(nav => nav.view === activeView)?.name || 'Dashboard'}
              </h2>
            </div>

            <div className="flex items-center space-x-4">
              {/* Add any header actions here */}
            </div>
          </div>
        </header>

        {/* Main content area */}
        <main className="flex-1 overflow-hidden">
          {activeView === 'trading' && <TradingDashboard />}

          {activeView === 'overview' && (
            <div className="p-6 overflow-auto h-full">
              <div className="max-w-7xl mx-auto">
                {/* Welcome message */}
                <div className="mb-8">
                  <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                    Welcome back, {defaultUser.username}!
                  </h1>
                  <p className="text-gray-600 dark:text-gray-400 mt-1">
                    Here&apos;s what&apos;s happening with your trading account today.
                  </p>
                </div>

                {/* Stats grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                  <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                    <div className="flex items-center">
                      <div className="flex-shrink-0">
                        <Wallet className="w-8 h-8 text-blue-500" />
                      </div>
                      <div className="ml-4">
                        <p className="text-sm font-medium text-gray-500 dark:text-gray-400">
                          Total Balance
                        </p>
                        <p className="text-2xl font-bold text-gray-900 dark:text-white">
                          $0.00
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                    <div className="flex items-center">
                      <div className="flex-shrink-0">
                        <TrendingUp className="w-8 h-8 text-green-500" />
                      </div>
                      <div className="ml-4">
                        <p className="text-sm font-medium text-gray-500 dark:text-gray-400">
                          P&L Today
                        </p>
                        <p className="text-2xl font-bold text-gray-900 dark:text-white">
                          $0.00
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                    <div className="flex items-center">
                      <div className="flex-shrink-0">
                        <BarChart3 className="w-8 h-8 text-purple-500" />
                      </div>
                      <div className="ml-4">
                        <p className="text-sm font-medium text-gray-500 dark:text-gray-400">
                          Open Positions
                        </p>
                        <p className="text-2xl font-bold text-gray-900 dark:text-white">
                          0
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                    <div className="flex items-center">
                      <div className="flex-shrink-0">
                        <Settings className="w-8 h-8 text-orange-500" />
                      </div>
                      <div className="ml-4">
                        <p className="text-sm font-medium text-gray-500 dark:text-gray-400">
                          Active Orders
                        </p>
                        <p className="text-2xl font-bold text-gray-900 dark:text-white">
                          0
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Placeholder for overview components */}
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                  <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4">
                    Account Overview
                  </h3>
                  <p className="text-gray-600 dark:text-gray-400">
                    Account overview and analytics will be displayed here.
                  </p>
                </div>
              </div>
            </div>
          )}

          {activeView === 'portfolio' && (
            <div className="p-6 overflow-auto h-full">
              <div className="max-w-7xl mx-auto">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-8">
                  Portfolio Management
                </h1>
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                  <p className="text-gray-600 dark:text-gray-400">
                    Portfolio management features will be implemented here.
                  </p>
                </div>
              </div>
            </div>
          )}

          {activeView === 'settings' && (
            <div className="p-6 overflow-auto h-full">
              <div className="max-w-7xl mx-auto">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-8">
                  Settings
                </h1>
                <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                  <p className="text-gray-600 dark:text-gray-400">
                    Application settings and preferences will be configured here.
                  </p>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Sidebar overlay for mobile */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black bg-opacity-50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* WebSocket Debug Component (only in development) */}
      {process.env.NODE_ENV === 'development' && <WebSocketDebug />}
    </div>
  )
}
