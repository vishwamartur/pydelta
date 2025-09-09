/**
 * HFT Trading System Layout
 * Main layout for HFT trading interface with responsive design and animations
 */
'use client';

import React, { useEffect, useState, useRef } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import {
  Activity,
  BarChart3,
  Brain,
  Shield,
  TrendingUp,
  Zap,
  Settings,
  AlertTriangle,
  Wifi,
  WifiOff
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { initializeHFTWebSocket, useHFTWebSocket } from '@/lib/websocket/hft';
import { useHFTStore, usePerformanceState } from '@/lib/stores/hft';
import { ThemeProvider, ThemeToggle } from '@/components/providers/theme-provider';
import {
  MobileSidebar,
  MobileMenuTrigger,
  useResponsive
} from '@/components/ui/responsive-layout';
import { AnimatedNumber, LiveDataIndicator } from '@/components/ui/animated-components';
import { ANIMATION_CONFIG } from '@/lib/animations/gsap';

const navigation = [
  {
    name: 'Overview',
    href: '/hft',
    icon: Activity,
    description: 'System overview and status'
  },
  {
    name: 'Backtesting',
    href: '/hft/backtesting',
    icon: BarChart3,
    description: 'Strategy backtesting and analysis'
  },
  {
    name: 'Optimization',
    href: '/hft/optimization',
    icon: Brain,
    description: 'Genetic algorithm optimization'
  },
  {
    name: 'Live Trading',
    href: '/hft/live-trading',
    icon: TrendingUp,
    description: 'Real-time trading interface'
  },
  {
    name: 'Risk Management',
    href: '/hft/risk-management',
    icon: Shield,
    description: 'Risk monitoring and controls'
  },
  {
    name: 'Performance',
    href: '/hft/performance',
    icon: Zap,
    description: 'System performance monitoring'
  },
];

interface HFTLayoutProps {
  children: React.ReactNode;
}

export default function HFTLayout({ children }: HFTLayoutProps) {
  const pathname = usePathname();
  const [isWebSocketConnected, setIsWebSocketConnected] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const { client, isConnected } = useHFTWebSocket();
  const performanceState = usePerformanceState();
  const updateRealTimeData = useHFTStore((state) => state.updateRealTimeData);
  const { isMobile, isTablet, isDesktop } = useResponsive();

  // Animation refs
  const headerRef = useRef<HTMLElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const mainRef = useRef<HTMLElement>(null);

  // Page entrance animations
  useGSAP(() => {
    const tl = gsap.timeline();

    if (headerRef.current) {
      tl.fromTo(headerRef.current,
        { y: -50, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: ANIMATION_CONFIG.SMOOTH.duration,
          ease: ANIMATION_CONFIG.SMOOTH.ease
        }
      );
    }

    if (sidebarRef.current && isDesktop) {
      tl.fromTo(sidebarRef.current,
        { x: -50, opacity: 0 },
        {
          x: 0,
          opacity: 1,
          duration: ANIMATION_CONFIG.SMOOTH.duration,
          ease: ANIMATION_CONFIG.SMOOTH.ease
        },
        '-=0.3'
      );
    }

    if (mainRef.current) {
      tl.fromTo(mainRef.current,
        { y: 30, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: ANIMATION_CONFIG.SMOOTH.duration,
          ease: ANIMATION_CONFIG.SMOOTH.ease
        },
        '-=0.2'
      );
    }
  }, [isDesktop]);

  // Initialize WebSocket connection
  useEffect(() => {
    const initWebSocket = async () => {
      try {
        const wsClient = await initializeHFTWebSocket({
          url: process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000',
          namespace: 'hft',
          autoConnect: true,
          reconnection: true,
          reconnectionAttempts: 5,
          reconnectionDelay: 1000,
        });

        setIsWebSocketConnected(true);

        // Subscribe to system-wide updates
        wsClient.subscribe('system_status');
        wsClient.subscribe('risk_alerts');
        wsClient.subscribe('performance_metrics');

      } catch (error) {
        console.error('Failed to initialize HFT WebSocket:', error);
        setIsWebSocketConnected(false);
      }
    };

    initWebSocket();
  }, []);

  // Update connection status
  useEffect(() => {
    setIsWebSocketConnected(isConnected);
  }, [isConnected]);

  const getSystemHealthStatus = () => {
    if (!performanceState.systemStatus) return 'unknown';
    
    const { systemStatus } = performanceState;
    const allEnginesRunning = 
      systemStatus.market_data_engine?.is_running &&
      systemStatus.execution_engine?.is_running &&
      systemStatus.strategy_engine?.is_running;
    
    return allEnginesRunning ? 'healthy' : 'degraded';
  };

  const systemHealth = getSystemHealthStatus();

  return (
    <ThemeProvider defaultTheme="dark" enableSystemPreference>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        {/* Header */}
        <header
          ref={headerRef}
          className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700 sticky top-0 z-40"
        >
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center h-16">
              <div className="flex items-center space-x-4">
                {/* Mobile menu trigger */}
                {(isMobile || isTablet) && (
                  <MobileMenuTrigger
                    onToggle={() => setIsMobileSidebarOpen(!isMobileSidebarOpen)}
                    isOpen={isMobileSidebarOpen}
                  />
                )}

                <div className="flex items-center space-x-2">
                  <Zap className="h-8 w-8 text-blue-600" />
                  <h1 className={cn(
                    "font-bold text-gray-900 dark:text-white",
                    isMobile ? "text-lg" : "text-xl"
                  )}>
                    {isMobile ? "HFT" : "HFT Trading System"}
                  </h1>
                </div>

                {/* System Status Indicators - Hidden on mobile */}
                {!isMobile && (
                  <div className="flex items-center space-x-3 ml-8">
                    {/* WebSocket Status */}
                    <LiveDataIndicator
                      isLive={isWebSocketConnected}
                      className="text-xs"
                    />

                    {/* System Health */}
                    <div className="flex items-center space-x-1">
                      <div className={cn(
                        "h-2 w-2 rounded-full",
                        systemHealth === 'healthy' ? 'bg-green-500' :
                        systemHealth === 'degraded' ? 'bg-yellow-500' : 'bg-gray-400'
                      )} />
                      <span className={cn(
                        "text-xs font-medium",
                        systemHealth === 'healthy' ? 'text-green-600' :
                        systemHealth === 'degraded' ? 'text-yellow-600' : 'text-gray-500'
                      )}>
                        {systemHealth === 'healthy' ? 'Healthy' :
                         systemHealth === 'degraded' ? 'Degraded' : 'Unknown'}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              <div className="flex items-center space-x-2">
                {/* Theme Toggle */}
                <ThemeToggle />

                {/* Quick Actions - Hidden on mobile */}
                {!isMobile && (
                  <button className="p-2 text-gray-400 hover:text-gray-500 dark:hover:text-gray-300 transition-colors">
                    <Settings className="h-5 w-5" />
                  </button>
                )}

                {/* Emergency Stop */}
                <button className={cn(
                  "bg-red-600 hover:bg-red-700 text-white font-medium rounded-md flex items-center space-x-1 transition-colors",
                  isMobile ? "px-2 py-1 text-xs" : "px-3 py-1 text-sm"
                )}>
                  <AlertTriangle className="h-4 w-4" />
                  {!isMobile && <span>Emergency Stop</span>}
                </button>
              </div>
          </div>
        </div>
      </header>

        <div className="flex">
          {/* Desktop Sidebar Navigation */}
          {isDesktop && (
            <nav
              ref={sidebarRef}
              className="w-64 bg-white dark:bg-gray-800 shadow-sm border-r border-gray-200 dark:border-gray-700 min-h-screen"
            >
              <div className="p-4">
                <div className="space-y-1">
                  {navigation.map((item, index) => {
                    const isActive = pathname === item.href ||
                      (item.href !== '/hft' && pathname.startsWith(item.href));

                    return (
                      <Link
                        key={item.name}
                        href={item.href}
                        className={cn(
                          "group flex items-center px-3 py-2 text-sm font-medium rounded-md transition-all duration-200",
                          isActive
                            ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 shadow-sm"
                            : "text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 hover:text-gray-900 dark:hover:text-white hover:shadow-sm"
                        )}
                        style={{
                          animationDelay: `${index * 0.1}s`,
                        }}
                      >
                        <item.icon
                          className={cn(
                            "mr-3 h-5 w-5 flex-shrink-0 transition-colors",
                            isActive
                              ? "text-blue-500 dark:text-blue-400"
                              : "text-gray-400 group-hover:text-gray-500 dark:group-hover:text-gray-300"
                          )}
                        />
                        <div>
                          <div>{item.name}</div>
                          <div className="text-xs text-gray-500 dark:text-gray-400">
                            {item.description}
                          </div>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              </div>

              {/* System Metrics Sidebar */}
              <div className="p-4 border-t border-gray-200 dark:border-gray-700">
                <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-3">
                  System Metrics
                </h3>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">Latency</span>
                    <AnimatedNumber
                      value={performanceState.latencyStats?.avg_latency_ms || 0}
                      formatter={(val) => `${val.toFixed(2)} ms`}
                      className="font-medium text-gray-900 dark:text-white"
                    />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">Throughput</span>
                    <AnimatedNumber
                      value={performanceState.performanceMetrics?.ticks_per_second || 0}
                      formatter={(val) => `${val.toLocaleString()} tps`}
                      className="font-medium text-gray-900 dark:text-white"
                    />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">CPU Usage</span>
                    <AnimatedNumber
                      value={performanceState.performanceMetrics?.cpu_usage || 0}
                      formatter={(val) => `${val.toFixed(1)}%`}
                      className="font-medium text-gray-900 dark:text-white"
                    />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">Memory</span>
                    <AnimatedNumber
                      value={performanceState.performanceMetrics?.memory_usage || 0}
                      formatter={(val) => `${val.toFixed(1)}%`}
                      className="font-medium text-gray-900 dark:text-white"
                    />
                  </div>
                </div>
              </div>
            </nav>
          )}

          {/* Mobile Sidebar */}
          <MobileSidebar
            isOpen={isMobileSidebarOpen}
            onClose={() => setIsMobileSidebarOpen(false)}
            title="HFT Navigation"
          >
            <div className="space-y-1">
              {navigation.map((item) => {
                const isActive = pathname === item.href ||
                  (item.href !== '/hft' && pathname.startsWith(item.href));

                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    onClick={() => setIsMobileSidebarOpen(false)}
                    className={cn(
                      "group flex items-center px-3 py-3 text-sm font-medium rounded-md transition-colors",
                      isActive
                        ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300"
                        : "text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 hover:text-gray-900 dark:hover:text-white"
                    )}
                  >
                    <item.icon
                      className={cn(
                        "mr-3 h-5 w-5 flex-shrink-0",
                        isActive
                          ? "text-blue-500 dark:text-blue-400"
                          : "text-gray-400 group-hover:text-gray-500 dark:group-hover:text-gray-300"
                      )}
                    />
                    <div>
                      <div>{item.name}</div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">
                        {item.description}
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>

            {/* Mobile System Status */}
            <div className="mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
              <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-3">
                System Status
              </h3>
              <div className="space-y-2">
                <LiveDataIndicator
                  isLive={isWebSocketConnected}
                  className="text-sm"
                />
                <div className="flex items-center space-x-2">
                  <div className={cn(
                    "h-2 w-2 rounded-full",
                    systemHealth === 'healthy' ? 'bg-green-500' :
                    systemHealth === 'degraded' ? 'bg-yellow-500' : 'bg-gray-400'
                  )} />
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    System {systemHealth === 'healthy' ? 'Healthy' :
                             systemHealth === 'degraded' ? 'Degraded' : 'Unknown'}
                  </span>
                </div>
              </div>
            </div>
          </MobileSidebar>

          {/* Main Content */}
          <main
            ref={mainRef}
            className={cn(
              "flex-1 transition-all duration-300",
              isMobile ? "p-4" : "p-6"
            )}
          >
            {children}
          </main>
        </div>
      </div>
    </ThemeProvider>
  );
}
