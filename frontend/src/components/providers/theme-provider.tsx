/**
 * Advanced Theme Provider for HFT Trading System
 * Provides theme context with accessibility features and user preferences
 */

'use client';

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { 
  TradingTheme, 
  ThemeMode, 
  tradingThemes, 
  generateThemeCSS,
  validateThemeContrast,
  getAccessibilityFeatures
} from '@/lib/themes/trading-themes';

interface ThemeContextType {
  theme: TradingTheme;
  themeMode: ThemeMode;
  setThemeMode: (mode: ThemeMode) => void;
  toggleTheme: () => void;
  isHighContrast: boolean;
  isReducedMotion: boolean;
  isColorBlindFriendly: boolean;
  applyTheme: (theme: TradingTheme) => void;
  resetToSystemPreference: () => void;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

interface ThemeProviderProps {
  children: React.ReactNode;
  defaultTheme?: ThemeMode;
  storageKey?: string;
  enableSystemPreference?: boolean;
}

export const ThemeProvider: React.FC<ThemeProviderProps> = ({
  children,
  defaultTheme = 'dark',
  storageKey = 'hft-theme-mode',
  enableSystemPreference = true,
}) => {
  const [themeMode, setThemeModeState] = useState<ThemeMode>(defaultTheme);
  const [theme, setTheme] = useState<TradingTheme>(tradingThemes[defaultTheme]);
  const [isReducedMotion, setIsReducedMotion] = useState(false);
  const [isHighContrast, setIsHighContrast] = useState(false);

  // Detect system preferences
  const detectSystemPreferences = useCallback(() => {
    if (typeof window === 'undefined') return;

    // Detect reduced motion preference
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    setIsReducedMotion(prefersReducedMotion);

    // Detect high contrast preference
    const prefersHighContrast = window.matchMedia('(prefers-contrast: high)').matches;
    setIsHighContrast(prefersHighContrast);

    // Detect color scheme preference
    if (enableSystemPreference) {
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
      const systemTheme = prefersDark ? 'dark' : 'light';
      
      // Only apply system preference if no stored preference exists
      const storedTheme = localStorage.getItem(storageKey);
      if (!storedTheme) {
        setThemeModeState(systemTheme);
      }
    }
  }, [enableSystemPreference, storageKey]);

  // Apply theme to document
  const applyTheme = useCallback((newTheme: TradingTheme) => {
    if (typeof document === 'undefined') return;

    // Validate theme contrast
    if (!validateThemeContrast(newTheme)) {
      console.warn('Theme does not meet accessibility contrast requirements');
    }

    // Generate and apply CSS custom properties
    const themeCSS = generateThemeCSS(newTheme);
    
    // Remove existing theme style
    const existingStyle = document.getElementById('hft-theme-style');
    if (existingStyle) {
      existingStyle.remove();
    }

    // Add new theme style
    const styleElement = document.createElement('style');
    styleElement.id = 'hft-theme-style';
    styleElement.textContent = themeCSS;
    document.head.appendChild(styleElement);

    // Apply theme class to body
    document.body.className = document.body.className
      .replace(/theme-\w+/g, '')
      .concat(` theme-${newTheme.mode}`);

    // Apply accessibility attributes
    const accessibilityFeatures = getAccessibilityFeatures(newTheme);
    Object.entries(accessibilityFeatures).forEach(([key, value]) => {
      document.documentElement.setAttribute(`data-${key}`, String(value));
    });

    setTheme(newTheme);
  }, []);

  // Set theme mode and persist to storage
  const setThemeMode = useCallback((mode: ThemeMode) => {
    setThemeModeState(mode);
    localStorage.setItem(storageKey, mode);
    
    let selectedTheme = tradingThemes[mode];
    
    // Apply accessibility overrides
    if (isHighContrast && mode !== 'high-contrast') {
      selectedTheme = tradingThemes['high-contrast'];
    }
    
    if (isReducedMotion) {
      selectedTheme = {
        ...selectedTheme,
        animations: {
          ...selectedTheme.animations,
          reducedMotion: true,
          duration: {
            fast: 0,
            normal: 0,
            slow: 0,
          },
        },
      };
    }
    
    applyTheme(selectedTheme);
  }, [storageKey, isHighContrast, isReducedMotion, applyTheme]);

  // Toggle between light and dark themes
  const toggleTheme = useCallback(() => {
    const newMode = themeMode === 'light' ? 'dark' : 'light';
    setThemeMode(newMode);
  }, [themeMode, setThemeMode]);

  // Reset to system preference
  const resetToSystemPreference = useCallback(() => {
    localStorage.removeItem(storageKey);
    detectSystemPreferences();
  }, [storageKey, detectSystemPreferences]);

  // Initialize theme on mount
  useEffect(() => {
    // Load stored theme preference
    const storedTheme = localStorage.getItem(storageKey) as ThemeMode;
    if (storedTheme && tradingThemes[storedTheme]) {
      setThemeModeState(storedTheme);
    }

    // Detect system preferences
    detectSystemPreferences();
  }, [storageKey, detectSystemPreferences]);

  // Apply theme when theme mode changes
  useEffect(() => {
    let selectedTheme = tradingThemes[themeMode];
    
    // Override with high contrast if system preference is set
    if (isHighContrast && themeMode !== 'high-contrast') {
      selectedTheme = tradingThemes['high-contrast'];
    }
    
    // Apply reduced motion if system preference is set
    if (isReducedMotion) {
      selectedTheme = {
        ...selectedTheme,
        accessibility: {
          ...selectedTheme.accessibility,
          reducedMotion: true,
        },
        animations: {
          ...selectedTheme.animations,
          reducedMotion: true,
          duration: {
            fast: 0.05,
            normal: 0.1,
            slow: 0.15,
          },
        },
      };
    }
    
    applyTheme(selectedTheme);
  }, [themeMode, isHighContrast, isReducedMotion, applyTheme]);

  // Listen for system preference changes
  useEffect(() => {
    if (typeof window === 'undefined') return;

    const mediaQueries = [
      window.matchMedia('(prefers-color-scheme: dark)'),
      window.matchMedia('(prefers-reduced-motion: reduce)'),
      window.matchMedia('(prefers-contrast: high)'),
    ];

    const handleChange = () => {
      detectSystemPreferences();
    };

    mediaQueries.forEach(mq => {
      mq.addEventListener('change', handleChange);
    });

    return () => {
      mediaQueries.forEach(mq => {
        mq.removeEventListener('change', handleChange);
      });
    };
  }, [detectSystemPreferences]);

  const contextValue: ThemeContextType = {
    theme,
    themeMode,
    setThemeMode,
    toggleTheme,
    isHighContrast,
    isReducedMotion,
    isColorBlindFriendly: theme.accessibility.colorBlindFriendly,
    applyTheme,
    resetToSystemPreference,
  };

  return (
    <ThemeContext.Provider value={contextValue}>
      {children}
    </ThemeContext.Provider>
  );
};

// Hook to use theme context
export const useTheme = (): ThemeContextType => {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};

// Theme selector component
interface ThemeSelectorProps {
  className?: string;
}

export const ThemeSelector: React.FC<ThemeSelectorProps> = ({ className }) => {
  const { themeMode, setThemeMode, isHighContrast, isReducedMotion } = useTheme();

  const themeOptions: { value: ThemeMode; label: string; description: string }[] = [
    { value: 'light', label: 'Light', description: 'Professional day trading' },
    { value: 'dark', label: 'Dark', description: 'Professional night trading' },
    { value: 'night-trading', label: 'Night Trading', description: 'Optimized for low light' },
    { value: 'high-contrast', label: 'High Contrast', description: 'Maximum accessibility' },
    { value: 'colorblind-friendly', label: 'Colorblind Friendly', description: 'Alternative color palette' },
  ];

  return (
    <div className={className}>
      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
        Theme
      </label>
      <select
        value={themeMode}
        onChange={(e) => setThemeMode(e.target.value as ThemeMode)}
        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
      >
        {themeOptions.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label} - {option.description}
          </option>
        ))}
      </select>
      
      {/* Accessibility indicators */}
      <div className="mt-2 space-y-1">
        {isHighContrast && (
          <div className="text-xs text-blue-600 dark:text-blue-400">
            ✓ High contrast mode active
          </div>
        )}
        {isReducedMotion && (
          <div className="text-xs text-blue-600 dark:text-blue-400">
            ✓ Reduced motion active
          </div>
        )}
      </div>
    </div>
  );
};

// Quick theme toggle button
interface ThemeToggleProps {
  className?: string;
}

export const ThemeToggle: React.FC<ThemeToggleProps> = ({ className }) => {
  const { themeMode, toggleTheme } = useTheme();

  return (
    <button
      onClick={toggleTheme}
      className={`p-2 rounded-md border border-gray-300 dark:border-gray-600 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors ${className}`}
      aria-label={`Switch to ${themeMode === 'light' ? 'dark' : 'light'} theme`}
    >
      {themeMode === 'light' ? (
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
        </svg>
      ) : (
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
        </svg>
      )}
    </button>
  );
};
