/**
 * Animated UI Components for HFT Trading System
 * GSAP-powered components optimized for trading interfaces
 */

'use client';

import React, { useRef, useEffect, forwardRef } from 'react';
import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import { 
  animateNumber, 
  animatePnLIndicator, 
  animateButton, 
  animateFormField,
  animateProgress,
  animateDataUpdate,
  ANIMATION_CONFIG,
  TRADING_COLORS
} from '@/lib/animations/gsap';
import { cn } from '@/lib/utils';

interface AnimatedNumberProps {
  value: number;
  previousValue?: number;
  className?: string;
  formatter?: (value: number) => string;
  duration?: number;
  showChange?: boolean;
}

export const AnimatedNumber = forwardRef<HTMLSpanElement, AnimatedNumberProps>(
  ({ value, previousValue = 0, className, formatter, duration, showChange = false }, ref) => {
    const numberRef = useRef<HTMLSpanElement>(null);
    const changeRef = useRef<HTMLSpanElement>(null);

    useGSAP(() => {
      if (numberRef.current && value !== previousValue) {
        animateNumber(numberRef.current, previousValue, value, {
          duration: duration || ANIMATION_CONFIG.FAST.duration,
          formatter: formatter || ((val) => val.toLocaleString()),
        });

        // Animate change indicator
        if (showChange && changeRef.current) {
          const change = value - previousValue;
          const isPositive = change > 0;
          
          changeRef.current.textContent = `${isPositive ? '+' : ''}${change.toFixed(2)}`;
          
          gsap.fromTo(changeRef.current,
            { opacity: 0, scale: 0.8 },
            { 
              opacity: 1, 
              scale: 1, 
              duration: 0.3,
              ease: 'back.out(1.7)',
              onComplete: () => {
                gsap.to(changeRef.current, {
                  opacity: 0,
                  delay: 2,
                  duration: 0.5,
                });
              }
            }
          );

          gsap.to(changeRef.current, {
            color: isPositive ? TRADING_COLORS.PROFIT : TRADING_COLORS.LOSS,
            duration: 0.2,
          });
        }
      }
    }, [value, previousValue, formatter, duration]);

    return (
      <div className="relative inline-flex items-center space-x-2">
        <span
          ref={ref || numberRef}
          className={cn("font-mono font-medium", className)}
        >
          {formatter ? formatter(value) : value.toLocaleString()}
        </span>
        {showChange && (
          <span
            ref={changeRef}
            className="text-xs font-medium opacity-0"
          />
        )}
      </div>
    );
  }
);

AnimatedNumber.displayName = 'AnimatedNumber';

interface AnimatedPnLProps {
  value: number;
  previousValue?: number;
  className?: string;
  currency?: string;
  showPrefix?: boolean;
}

export const AnimatedPnL = forwardRef<HTMLSpanElement, AnimatedPnLProps>(
  ({ value, previousValue = 0, className, currency = '$', showPrefix = true }, ref) => {
    const pnlRef = useRef<HTMLSpanElement>(null);

    useGSAP(() => {
      if (pnlRef.current && value !== previousValue) {
        animatePnLIndicator(pnlRef.current, value, previousValue, {
          currency,
          showPrefix,
          duration: ANIMATION_CONFIG.STANDARD.duration,
        });
      }
    }, [value, previousValue, currency, showPrefix]);

    return (
      <span
        ref={ref || pnlRef}
        className={cn("font-mono font-bold", className)}
      >
        {showPrefix && value > 0 ? '+' : ''}{currency}{Math.abs(value).toLocaleString()}
      </span>
    );
  }
);

AnimatedPnL.displayName = 'AnimatedPnL';

interface AnimatedButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'success' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  children: React.ReactNode;
}

export const AnimatedButton = forwardRef<HTMLButtonElement, AnimatedButtonProps>(
  ({ variant = 'primary', size = 'md', loading = false, className, children, ...props }, ref) => {
    const buttonRef = useRef<HTMLButtonElement>(null);

    const baseClasses = "relative inline-flex items-center justify-center font-medium rounded-md transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed";
    
    const variantClasses = {
      primary: "bg-blue-600 hover:bg-blue-700 text-white focus:ring-blue-500",
      secondary: "bg-gray-600 hover:bg-gray-700 text-white focus:ring-gray-500",
      success: "bg-green-600 hover:bg-green-700 text-white focus:ring-green-500",
      danger: "bg-red-600 hover:bg-red-700 text-white focus:ring-red-500",
    };

    const sizeClasses = {
      sm: "px-3 py-1.5 text-sm",
      md: "px-4 py-2 text-sm",
      lg: "px-6 py-3 text-base",
    };

    const handleMouseEnter = () => {
      if (buttonRef.current && !loading) {
        animateButton(buttonRef.current, 'hover');
      }
    };

    const handleMouseLeave = () => {
      if (buttonRef.current && !loading) {
        gsap.to(buttonRef.current, {
          scale: 1,
          duration: 0.2,
          ease: 'power2.out',
        });
      }
    };

    const handleClick = (e: React.MouseEvent<HTMLButtonElement>) => {
      if (buttonRef.current && !loading) {
        animateButton(buttonRef.current, 'click');
      }
      props.onClick?.(e);
    };

    return (
      <button
        ref={ref || buttonRef}
        className={cn(baseClasses, variantClasses[variant], sizeClasses[size], className)}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
        onClick={handleClick}
        disabled={loading || props.disabled}
        {...props}
      >
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
          </div>
        )}
        <span className={loading ? 'opacity-0' : 'opacity-100'}>
          {children}
        </span>
      </button>
    );
  }
);

AnimatedButton.displayName = 'AnimatedButton';

interface AnimatedProgressProps {
  progress: number;
  className?: string;
  showLabel?: boolean;
  color?: string;
  height?: string;
}

export const AnimatedProgress: React.FC<AnimatedProgressProps> = ({
  progress,
  className,
  showLabel = true,
  color,
  height = 'h-2',
}) => {
  const progressRef = useRef<HTMLDivElement>(null);
  const labelRef = useRef<HTMLSpanElement>(null);

  useGSAP(() => {
    if (progressRef.current) {
      animateProgress(progressRef.current, progress, {
        color,
        duration: ANIMATION_CONFIG.SMOOTH.duration,
      });
    }

    if (labelRef.current && showLabel) {
      animateNumber(labelRef.current, 0, progress, {
        duration: ANIMATION_CONFIG.SMOOTH.duration,
        formatter: (val) => `${Math.round(val)}%`,
      });
    }
  }, [progress, color]);

  return (
    <div className={cn("w-full", className)}>
      {showLabel && (
        <div className="flex justify-between items-center mb-1">
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Progress
          </span>
          <span
            ref={labelRef}
            className="text-sm font-medium text-gray-900 dark:text-white"
          >
            0%
          </span>
        </div>
      )}
      <div className={cn("w-full bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden", height)}>
        <div
          ref={progressRef}
          className="h-full bg-blue-600 rounded-full transition-all duration-300"
          style={{ width: '0%' }}
        />
      </div>
    </div>
  );
};

interface AnimatedCardProps {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  delay?: number;
}

export const AnimatedCard: React.FC<AnimatedCardProps> = ({
  children,
  className,
  hover = true,
  delay = 0,
}) => {
  const cardRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (cardRef.current) {
      // Initial animation
      gsap.fromTo(cardRef.current,
        { 
          opacity: 0, 
          y: 20,
          scale: 0.95
        },
        {
          opacity: 1,
          y: 0,
          scale: 1,
          duration: ANIMATION_CONFIG.SMOOTH.duration,
          ease: ANIMATION_CONFIG.SMOOTH.ease,
          delay,
        }
      );
    }
  }, [delay]);

  const handleMouseEnter = () => {
    if (cardRef.current && hover) {
      gsap.to(cardRef.current, {
        y: -2,
        scale: 1.02,
        duration: 0.3,
        ease: 'power2.out',
      });
    }
  };

  const handleMouseLeave = () => {
    if (cardRef.current && hover) {
      gsap.to(cardRef.current, {
        y: 0,
        scale: 1,
        duration: 0.3,
        ease: 'power2.out',
      });
    }
  };

  return (
    <div
      ref={cardRef}
      className={cn(
        "bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6",
        hover && "cursor-pointer",
        className
      )}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      {children}
    </div>
  );
};

interface AnimatedInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  error?: boolean;
  success?: boolean;
}

export const AnimatedInput = forwardRef<HTMLInputElement, AnimatedInputProps>(
  ({ error, success, className, onFocus, onBlur, ...props }, ref) => {
    const inputRef = useRef<HTMLInputElement>(null);

    const handleFocus = (e: React.FocusEvent<HTMLInputElement>) => {
      if (inputRef.current) {
        animateFormField(inputRef.current, 'focus');
      }
      onFocus?.(e);
    };

    const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
      if (inputRef.current) {
        const state = error ? 'invalid' : success ? 'valid' : 'blur';
        animateFormField(inputRef.current, state);
      }
      onBlur?.(e);
    };

    useEffect(() => {
      if (inputRef.current) {
        if (error) {
          animateFormField(inputRef.current, 'invalid');
        } else if (success) {
          animateFormField(inputRef.current, 'valid');
        }
      }
    }, [error, success]);

    return (
      <input
        ref={ref || inputRef}
        className={cn(
          "w-full px-3 py-2 border rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors",
          "border-gray-300 dark:border-gray-600 dark:bg-gray-700 dark:text-white",
          error && "border-red-500 focus:ring-red-500",
          success && "border-green-500 focus:ring-green-500",
          className
        )}
        onFocus={handleFocus}
        onBlur={handleBlur}
        {...props}
      />
    );
  }
);

AnimatedInput.displayName = 'AnimatedInput';

interface LiveDataIndicatorProps {
  isLive: boolean;
  className?: string;
}

export const LiveDataIndicator: React.FC<LiveDataIndicatorProps> = ({
  isLive,
  className,
}) => {
  const indicatorRef = useRef<HTMLDivElement>(null);

  useGSAP(() => {
    if (indicatorRef.current) {
      if (isLive) {
        // Pulsing animation for live data
        gsap.to(indicatorRef.current, {
          scale: 1.2,
          duration: 0.8,
          yoyo: true,
          repeat: -1,
          ease: 'power2.inOut',
        });
      } else {
        gsap.killTweensOf(indicatorRef.current);
        gsap.set(indicatorRef.current, { scale: 1 });
      }
    }
  }, [isLive]);

  return (
    <div className={cn("flex items-center space-x-2", className)}>
      <div
        ref={indicatorRef}
        className={cn(
          "w-2 h-2 rounded-full",
          isLive ? "bg-green-500" : "bg-gray-400"
        )}
      />
      <span className={cn(
        "text-xs font-medium",
        isLive ? "text-green-600" : "text-gray-500"
      )}>
        {isLive ? 'LIVE' : 'OFFLINE'}
      </span>
    </div>
  );
};
