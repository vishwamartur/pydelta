/**
 * Loading State Components for HFT Trading System
 * Comprehensive loading indicators with animations
 */

'use client';

import React, { useRef } from 'react';
import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import { 
  Loader2, 
  Activity, 
  BarChart3, 
  Brain, 
  Shield, 
  TrendingUp, 
  Zap,
  Clock,
  Database,
  Wifi
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  className?: string;
  color?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = 'md',
  className,
  color = 'text-blue-600'
}) => {
  const spinnerRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (spinnerRef.current) {
      gsap.to(spinnerRef.current, {
        rotation: 360,
        duration: 1,
        repeat: -1,
        ease: 'none',
      });
    }
  }, []);

  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-6 w-6',
    lg: 'h-8 w-8',
    xl: 'h-12 w-12',
  };

  return (
    <div ref={spinnerRef} className={cn(sizeClasses[size], color, className)}>
      <Loader2 className="h-full w-full" />
    </div>
  );
};

interface LoadingCardProps {
  title?: string;
  description?: string;
  className?: string;
}

export const LoadingCard: React.FC<LoadingCardProps> = ({
  title = 'Loading...',
  description,
  className
}) => {
  const cardRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (cardRef.current) {
      gsap.fromTo(cardRef.current, 
        { opacity: 0, y: 20 },
        { opacity: 1, y: 0, duration: 0.3 }
      );
    }
  }, []);

  return (
    <div 
      ref={cardRef}
      className={cn(
        'bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6',
        className
      )}
    >
      <div className="flex items-center space-x-3">
        <LoadingSpinner size="md" />
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            {title}
          </h3>
          {description && (
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              {description}
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

interface HFTLoadingScreenProps {
  message?: string;
  progress?: number;
  showProgress?: boolean;
  className?: string;
}

export const HFTLoadingScreen: React.FC<HFTLoadingScreenProps> = ({
  message = 'Initializing HFT Trading System...',
  progress = 0,
  showProgress = false,
  className
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const progressRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (containerRef.current) {
      gsap.fromTo(containerRef.current,
        { opacity: 0, scale: 0.9 },
        { opacity: 1, scale: 1, duration: 0.5 }
      );
    }
  }, []);

  useGSAP(() => {
    if (progressRef.current && showProgress) {
      gsap.to(progressRef.current, {
        width: `${progress}%`,
        duration: 0.3,
        ease: 'power2.out',
      });
    }
  }, [progress, showProgress]);

  return (
    <div className={cn(
      'min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900',
      className
    )}>
      <div ref={containerRef} className="text-center max-w-md w-full px-6">
        <div className="mb-8">
          <div className="flex justify-center mb-6">
            <div className="relative">
              <Activity className="h-16 w-16 text-blue-600 dark:text-blue-400" />
              <div className="absolute -top-2 -right-2">
                <LoadingSpinner size="sm" color="text-green-500" />
              </div>
            </div>
          </div>
          
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            HFT Trading System
          </h1>
          
          <p className="text-gray-600 dark:text-gray-400">
            {message}
          </p>
        </div>

        {showProgress && (
          <div className="mb-6">
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-2">
              <span>Loading</span>
              <span>{Math.round(progress)}%</span>
            </div>
            <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
              <div 
                ref={progressRef}
                className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                style={{ width: '0%' }}
              />
            </div>
          </div>
        )}

        <div className="grid grid-cols-3 gap-4 text-center">
          <div className="flex flex-col items-center space-y-2">
            <Database className="h-6 w-6 text-gray-400" />
            <span className="text-xs text-gray-500">Data</span>
          </div>
          <div className="flex flex-col items-center space-y-2">
            <Wifi className="h-6 w-6 text-gray-400" />
            <span className="text-xs text-gray-500">Connection</span>
          </div>
          <div className="flex flex-col items-center space-y-2">
            <Zap className="h-6 w-6 text-gray-400" />
            <span className="text-xs text-gray-500">Engine</span>
          </div>
        </div>
      </div>
    </div>
  );
};

interface ModuleLoadingProps {
  module: 'backtesting' | 'optimization' | 'live-trading' | 'risk-management' | 'performance';
  message?: string;
  className?: string;
}

export const ModuleLoading: React.FC<ModuleLoadingProps> = ({
  module,
  message,
  className
}) => {
  const moduleConfig = {
    backtesting: {
      icon: BarChart3,
      title: 'Backtesting Engine',
      defaultMessage: 'Initializing backtesting engine...',
      color: 'text-blue-600'
    },
    optimization: {
      icon: Brain,
      title: 'Optimization Engine',
      defaultMessage: 'Loading genetic algorithm optimizer...',
      color: 'text-purple-600'
    },
    'live-trading': {
      icon: TrendingUp,
      title: 'Live Trading',
      defaultMessage: 'Connecting to exchanges...',
      color: 'text-green-600'
    },
    'risk-management': {
      icon: Shield,
      title: 'Risk Management',
      defaultMessage: 'Initializing risk monitoring...',
      color: 'text-red-600'
    },
    performance: {
      icon: Zap,
      title: 'Performance Monitor',
      defaultMessage: 'Loading performance metrics...',
      color: 'text-yellow-600'
    }
  };

  const config = moduleConfig[module];
  const Icon = config.icon;

  return (
    <div className={cn(
      'flex items-center justify-center min-h-[400px] bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700',
      className
    )}>
      <div className="text-center">
        <div className="flex justify-center mb-4">
          <div className="relative">
            <Icon className={cn('h-12 w-12', config.color)} />
            <div className="absolute -bottom-1 -right-1">
              <LoadingSpinner size="sm" />
            </div>
          </div>
        </div>
        
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          {config.title}
        </h3>
        
        <p className="text-sm text-gray-600 dark:text-gray-400">
          {message || config.defaultMessage}
        </p>
      </div>
    </div>
  );
};

interface SkeletonProps {
  className?: string;
  variant?: 'text' | 'rectangular' | 'circular';
  width?: string | number;
  height?: string | number;
}

export const Skeleton: React.FC<SkeletonProps> = ({
  className,
  variant = 'rectangular',
  width,
  height
}) => {
  const skeletonRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (skeletonRef.current) {
      gsap.to(skeletonRef.current, {
        opacity: 0.5,
        duration: 1,
        repeat: -1,
        yoyo: true,
        ease: 'power2.inOut',
      });
    }
  }, []);

  const variantClasses = {
    text: 'h-4 rounded',
    rectangular: 'rounded',
    circular: 'rounded-full',
  };

  const style: React.CSSProperties = {};
  if (width) style.width = typeof width === 'number' ? `${width}px` : width;
  if (height) style.height = typeof height === 'number' ? `${height}px` : height;

  return (
    <div
      ref={skeletonRef}
      className={cn(
        'bg-gray-200 dark:bg-gray-700 animate-pulse',
        variantClasses[variant],
        className
      )}
      style={style}
    />
  );
};

const LoadingComponents = {
  LoadingSpinner,
  LoadingCard,
  HFTLoadingScreen,
  ModuleLoading,
  Skeleton,
};

export default LoadingComponents;
