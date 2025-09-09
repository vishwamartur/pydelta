/**
 * Responsive Layout Components for HFT Trading System
 * Adaptive layouts optimized for desktop workstations and mobile devices
 */

'use client';

import React, { useState, useEffect, useRef } from 'react';
import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import { Menu, X, ChevronDown, ChevronUp } from 'lucide-react';
import { cn } from '@/lib/utils';
import { ANIMATION_CONFIG } from '@/lib/animations/gsap';

interface ResponsiveContainerProps {
  children: React.ReactNode;
  className?: string;
  maxWidth?: 'sm' | 'md' | 'lg' | 'xl' | '2xl' | 'full';
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

export const ResponsiveContainer: React.FC<ResponsiveContainerProps> = ({
  children,
  className,
  maxWidth = 'full',
  padding = 'md',
}) => {
  const maxWidthClasses = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-lg',
    xl: 'max-w-xl',
    '2xl': 'max-w-2xl',
    full: 'max-w-full',
  };

  const paddingClasses = {
    none: '',
    sm: 'px-4 py-2',
    md: 'px-6 py-4',
    lg: 'px-8 py-6',
  };

  return (
    <div className={cn(
      'w-full mx-auto',
      maxWidthClasses[maxWidth],
      paddingClasses[padding],
      className
    )}>
      {children}
    </div>
  );
};

interface ResponsiveGridProps {
  children: React.ReactNode;
  className?: string;
  cols?: {
    default: number;
    sm?: number;
    md?: number;
    lg?: number;
    xl?: number;
  };
  gap?: 'sm' | 'md' | 'lg';
}

export const ResponsiveGrid: React.FC<ResponsiveGridProps> = ({
  children,
  className,
  cols = { default: 1 },
  gap = 'md',
}) => {
  const gridCols: Record<number, string> = {
    1: 'grid-cols-1',
    2: 'grid-cols-2',
    3: 'grid-cols-3',
    4: 'grid-cols-4',
    5: 'grid-cols-5',
    6: 'grid-cols-6',
  };

  const gapClasses: Record<string, string> = {
    sm: 'gap-2',
    md: 'gap-4',
    lg: 'gap-6',
  };

  const getGridClass = (colCount: number): string => gridCols[colCount] || 'grid-cols-1';

  const responsiveClasses = [
    getGridClass(cols.default),
    cols.sm && `sm:${getGridClass(cols.sm)}`,
    cols.md && `md:${getGridClass(cols.md)}`,
    cols.lg && `lg:${getGridClass(cols.lg)}`,
    cols.xl && `xl:${getGridClass(cols.xl)}`,
  ].filter(Boolean).join(' ');

  return (
    <div className={cn(
      'grid',
      responsiveClasses,
      gapClasses[gap],
      className
    )}>
      {children}
    </div>
  );
};

interface MobileSidebarProps {
  isOpen: boolean;
  onClose: () => void;
  children: React.ReactNode;
  title?: string;
}

export const MobileSidebar: React.FC<MobileSidebarProps> = ({
  isOpen,
  onClose,
  children,
  title,
}) => {
  const sidebarRef = useRef<HTMLDivElement>(null);
  const overlayRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (sidebarRef.current && overlayRef.current) {
      if (isOpen) {
        // Animate sidebar in
        gsap.fromTo(sidebarRef.current,
          { x: '-100%' },
          { 
            x: '0%', 
            duration: ANIMATION_CONFIG.STANDARD.duration,
            ease: ANIMATION_CONFIG.STANDARD.ease,
          }
        );
        
        // Animate overlay in
        gsap.fromTo(overlayRef.current,
          { opacity: 0 },
          { 
            opacity: 1, 
            duration: ANIMATION_CONFIG.STANDARD.duration,
          }
        );
      } else {
        // Animate sidebar out
        gsap.to(sidebarRef.current, {
          x: '-100%',
          duration: ANIMATION_CONFIG.FAST.duration,
          ease: ANIMATION_CONFIG.FAST.ease,
        });
        
        // Animate overlay out
        gsap.to(overlayRef.current, {
          opacity: 0,
          duration: ANIMATION_CONFIG.FAST.duration,
        });
      }
    }
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      {/* Overlay */}
      <div
        ref={overlayRef}
        className="fixed inset-0 bg-black bg-opacity-50"
        onClick={onClose}
      />
      
      {/* Sidebar */}
      <div
        ref={sidebarRef}
        className="fixed left-0 top-0 h-full w-80 bg-white dark:bg-gray-800 shadow-xl transform -translate-x-full"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
          {title && (
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              {title}
            </h2>
          )}
          <button
            onClick={onClose}
            className="p-2 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {children}
        </div>
      </div>
    </div>
  );
};

interface CollapsibleSectionProps {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
  className?: string;
  icon?: React.ReactNode;
}

export const CollapsibleSection: React.FC<CollapsibleSectionProps> = ({
  title,
  children,
  defaultOpen = false,
  className,
  icon,
}) => {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const contentRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (contentRef.current) {
      if (isOpen) {
        gsap.fromTo(contentRef.current,
          { height: 0, opacity: 0 },
          { 
            height: 'auto', 
            opacity: 1,
            duration: ANIMATION_CONFIG.STANDARD.duration,
            ease: ANIMATION_CONFIG.STANDARD.ease,
          }
        );
      } else {
        gsap.to(contentRef.current, {
          height: 0,
          opacity: 0,
          duration: ANIMATION_CONFIG.FAST.duration,
          ease: ANIMATION_CONFIG.FAST.ease,
        });
      }
    }
  }, [isOpen]);

  return (
    <div className={cn('border border-gray-200 dark:border-gray-700 rounded-lg', className)}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between p-4 text-left hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
      >
        <div className="flex items-center space-x-2">
          {icon}
          <span className="font-medium text-gray-900 dark:text-white">
            {title}
          </span>
        </div>
        {isOpen ? (
          <ChevronUp className="h-4 w-4 text-gray-500" />
        ) : (
          <ChevronDown className="h-4 w-4 text-gray-500" />
        )}
      </button>
      
      <div
        ref={contentRef}
        className="overflow-hidden"
        style={{ height: isOpen ? 'auto' : 0 }}
      >
        <div className="p-4 pt-0 border-t border-gray-200 dark:border-gray-700">
          {children}
        </div>
      </div>
    </div>
  );
};

interface TouchFriendlyTableProps {
  headers: string[];
  data: Array<Record<string, any>>;
  className?: string;
  onRowClick?: (row: Record<string, any>, index: number) => void;
  mobileCardView?: boolean;
}

export const TouchFriendlyTable: React.FC<TouchFriendlyTableProps> = ({
  headers,
  data,
  className,
  onRowClick,
  mobileCardView = true,
}) => {
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768);
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  if (isMobile && mobileCardView) {
    return (
      <div className={cn('space-y-3', className)}>
        {data.map((row, index) => (
          <div
            key={index}
            className={cn(
              'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4',
              onRowClick && 'cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-700'
            )}
            onClick={() => onRowClick?.(row, index)}
          >
            {headers.map((header, headerIndex) => (
              <div key={headerIndex} className="flex justify-between items-center py-1">
                <span className="text-sm font-medium text-gray-500 dark:text-gray-400">
                  {header}
                </span>
                <span className="text-sm text-gray-900 dark:text-white">
                  {row[header.toLowerCase().replace(/\s+/g, '_')] || '-'}
                </span>
              </div>
            ))}
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className={cn('overflow-x-auto', className)}>
      <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-600">
        <thead className="bg-gray-50 dark:bg-gray-700">
          <tr>
            {headers.map((header, index) => (
              <th
                key={index}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider"
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-600">
          {data.map((row, rowIndex) => (
            <tr
              key={rowIndex}
              className={cn(
                'hover:bg-gray-50 dark:hover:bg-gray-700',
                onRowClick && 'cursor-pointer'
              )}
              onClick={() => onRowClick?.(row, rowIndex)}
            >
              {headers.map((header, cellIndex) => (
                <td
                  key={cellIndex}
                  className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white"
                >
                  {row[header.toLowerCase().replace(/\s+/g, '_')] || '-'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

interface AdaptiveChartContainerProps {
  children: React.ReactNode;
  className?: string;
  minHeight?: string;
  aspectRatio?: 'square' | 'video' | 'wide' | 'auto';
}

export const AdaptiveChartContainer: React.FC<AdaptiveChartContainerProps> = ({
  children,
  className,
  minHeight = '300px',
  aspectRatio = 'auto',
}) => {
  const aspectRatioClasses = {
    square: 'aspect-square',
    video: 'aspect-video',
    wide: 'aspect-[21/9]',
    auto: '',
  };

  return (
    <div 
      className={cn(
        'w-full relative',
        aspectRatio !== 'auto' && aspectRatioClasses[aspectRatio],
        className
      )}
      style={{ minHeight: aspectRatio === 'auto' ? minHeight : undefined }}
    >
      <div className="absolute inset-0 flex items-center justify-center">
        {children}
      </div>
    </div>
  );
};

interface MobileMenuTriggerProps {
  onToggle: () => void;
  isOpen: boolean;
  className?: string;
}

export const MobileMenuTrigger: React.FC<MobileMenuTriggerProps> = ({
  onToggle,
  isOpen,
  className,
}) => {
  const triggerRef = useRef<HTMLButtonElement>(null);

  useGSAP(() => {
    if (triggerRef.current) {
      gsap.to(triggerRef.current, {
        rotation: isOpen ? 90 : 0,
        duration: ANIMATION_CONFIG.FAST.duration,
        ease: ANIMATION_CONFIG.FAST.ease,
      });
    }
  }, [isOpen]);

  return (
    <button
      ref={triggerRef}
      onClick={onToggle}
      className={cn(
        'lg:hidden p-2 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors',
        className
      )}
      aria-label="Toggle mobile menu"
    >
      {isOpen ? (
        <X className="h-6 w-6" />
      ) : (
        <Menu className="h-6 w-6" />
      )}
    </button>
  );
};

// Hook for responsive breakpoints
export const useResponsive = () => {
  const [breakpoint, setBreakpoint] = useState<'sm' | 'md' | 'lg' | 'xl' | '2xl'>('lg');
  const [isMobile, setIsMobile] = useState(false);
  const [isTablet, setIsTablet] = useState(false);
  const [isDesktop, setIsDesktop] = useState(true);

  useEffect(() => {
    const updateBreakpoint = () => {
      const width = window.innerWidth;
      
      if (width < 640) {
        setBreakpoint('sm');
        setIsMobile(true);
        setIsTablet(false);
        setIsDesktop(false);
      } else if (width < 768) {
        setBreakpoint('md');
        setIsMobile(false);
        setIsTablet(true);
        setIsDesktop(false);
      } else if (width < 1024) {
        setBreakpoint('lg');
        setIsMobile(false);
        setIsTablet(true);
        setIsDesktop(false);
      } else if (width < 1280) {
        setBreakpoint('xl');
        setIsMobile(false);
        setIsTablet(false);
        setIsDesktop(true);
      } else {
        setBreakpoint('2xl');
        setIsMobile(false);
        setIsTablet(false);
        setIsDesktop(true);
      }
    };

    updateBreakpoint();
    window.addEventListener('resize', updateBreakpoint);
    return () => window.removeEventListener('resize', updateBreakpoint);
  }, []);

  return {
    breakpoint,
    isMobile,
    isTablet,
    isDesktop,
    isSmallScreen: isMobile || isTablet,
  };
};
