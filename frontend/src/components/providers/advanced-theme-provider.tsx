'use client'

import { createContext, useContext, useEffect, useState } from 'react'

type Theme = 'light' | 'dark' | 'high-contrast' | 'trading-pro'
type ColorScheme = 'blue' | 'green' | 'purple' | 'orange' | 'red'

interface ThemeContextType {
  theme: Theme
  colorScheme: ColorScheme
  setTheme: (theme: Theme) => void
  setColorScheme: (scheme: ColorScheme) => void
  toggleTheme: () => void
  systemTheme: 'light' | 'dark'
  isSystemTheme: boolean
  setSystemTheme: (useSystem: boolean) => void
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined)

interface ThemeProviderProps {
  children: React.ReactNode
  defaultTheme?: Theme
  defaultColorScheme?: ColorScheme
  storageKey?: string
}

export function AdvancedThemeProvider({
  children,
  defaultTheme = 'dark',
  defaultColorScheme = 'blue',
  storageKey = 'hft-theme'
}: ThemeProviderProps) {
  const [theme, setThemeState] = useState<Theme>(defaultTheme)
  const [colorScheme, setColorSchemeState] = useState<ColorScheme>(defaultColorScheme)
  const [systemTheme, setSystemThemeState] = useState<'light' | 'dark'>('dark')
  const [isSystemTheme, setIsSystemTheme] = useState(false)
  const [mounted, setMounted] = useState(false)

  // Detect system theme preference
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
    setSystemThemeState(mediaQuery.matches ? 'dark' : 'light')

    const handleChange = (e: MediaQueryListEvent) => {
      setSystemThemeState(e.matches ? 'dark' : 'light')
      if (isSystemTheme) {
        applyTheme(e.matches ? 'dark' : 'light', colorScheme)
      }
    }

    mediaQuery.addEventListener('change', handleChange)
    return () => mediaQuery.removeEventListener('change', handleChange)
  }, [isSystemTheme, colorScheme])

  // Load saved preferences
  useEffect(() => {
    try {
      const savedTheme = localStorage.getItem(storageKey)
      const savedColorScheme = localStorage.getItem(`${storageKey}-color`)
      const savedSystemPref = localStorage.getItem(`${storageKey}-system`)

      if (savedTheme && ['light', 'dark', 'high-contrast', 'trading-pro'].includes(savedTheme)) {
        setThemeState(savedTheme as Theme)
      }

      if (savedColorScheme && ['blue', 'green', 'purple', 'orange', 'red'].includes(savedColorScheme)) {
        setColorSchemeState(savedColorScheme as ColorScheme)
      }

      if (savedSystemPref === 'true') {
        setIsSystemTheme(true)
        setThemeState(systemTheme)
      }
    } catch (error) {
      console.warn('Failed to load theme preferences:', error)
    }
    setMounted(true)
  }, [storageKey, systemTheme])

  // Apply theme to document
  const applyTheme = (newTheme: Theme, newColorScheme: ColorScheme) => {
    const root = document.documentElement
    
    // Remove existing theme classes
    root.classList.remove('light', 'dark', 'high-contrast', 'trading-pro')
    root.classList.remove('scheme-blue', 'scheme-green', 'scheme-purple', 'scheme-orange', 'scheme-red')
    
    // Apply new theme
    root.classList.add(newTheme)
    root.classList.add(`scheme-${newColorScheme}`)
    
    // Set CSS custom properties for dynamic theming
    root.style.setProperty('--current-theme', newTheme)
    root.style.setProperty('--current-color-scheme', newColorScheme)
    
    // Apply additional theme-specific configurations
    switch (newTheme) {
      case 'high-contrast':
        root.style.setProperty('--animation-duration', '0ms')
        break
      case 'trading-pro':
        root.style.setProperty('--font-size-base', '0.9rem')
        root.style.setProperty('--line-height-base', '1.4')
        break
      default:
        root.style.removeProperty('--animation-duration')
        root.style.removeProperty('--font-size-base')
        root.style.removeProperty('--line-height-base')
    }
  }

  // Theme setters
  const setTheme = (newTheme: Theme) => {
    setThemeState(newTheme)
    setIsSystemTheme(false)
    applyTheme(newTheme, colorScheme)
    
    try {
      localStorage.setItem(storageKey, newTheme)
      localStorage.setItem(`${storageKey}-system`, 'false')
    } catch (error) {
      console.warn('Failed to save theme preference:', error)
    }
  }

  const setColorScheme = (newColorScheme: ColorScheme) => {
    setColorSchemeState(newColorScheme)
    applyTheme(theme, newColorScheme)
    
    try {
      localStorage.setItem(`${storageKey}-color`, newColorScheme)
    } catch (error) {
      console.warn('Failed to save color scheme preference:', error)
    }
  }

  const toggleTheme = () => {
    const themes: Theme[] = ['light', 'dark', 'high-contrast', 'trading-pro']
    const currentIndex = themes.indexOf(theme)
    const nextTheme = themes[(currentIndex + 1) % themes.length]
    setTheme(nextTheme)
  }

  const setSystemTheme = (useSystem: boolean) => {
    setIsSystemTheme(useSystem)
    
    if (useSystem) {
      setThemeState(systemTheme)
      applyTheme(systemTheme, colorScheme)
    }
    
    try {
      localStorage.setItem(`${storageKey}-system`, useSystem.toString())
    } catch (error) {
      console.warn('Failed to save system theme preference:', error)
    }
  }

  // Apply theme on mount and changes
  useEffect(() => {
    if (mounted) {
      applyTheme(theme, colorScheme)
    }
  }, [theme, colorScheme, mounted])

  // Prevent hydration mismatch
  if (!mounted) {
    return <div className="animate-pulse bg-background">{children}</div>
  }

  const value: ThemeContextType = {
    theme,
    colorScheme,
    setTheme,
    setColorScheme,
    toggleTheme,
    systemTheme,
    isSystemTheme,
    setSystemTheme
  }

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  )
}

export const useAdvancedTheme = () => {
  const context = useContext(ThemeContext)
  if (context === undefined) {
    throw new Error('useAdvancedTheme must be used within an AdvancedThemeProvider')
  }
  return context
}

// Theme configuration constants
export const THEMES = {
  light: {
    name: 'Light',
    description: 'Clean and bright interface',
    icon: '☀️'
  },
  dark: {
    name: 'Dark',
    description: 'Professional dark theme',
    icon: '🌙'
  },
  'high-contrast': {
    name: 'High Contrast',
    description: 'Maximum accessibility',
    icon: '⚡'
  },
  'trading-pro': {
    name: 'Trading Pro',
    description: 'Optimized for trading',
    icon: '📈'
  }
} as const

export const COLOR_SCHEMES = {
  blue: {
    name: 'Ocean Blue',
    primary: '#3b82f6',
    description: 'Professional and trustworthy'
  },
  green: {
    name: 'Forest Green',
    primary: '#10b981',
    description: 'Growth and prosperity'
  },
  purple: {
    name: 'Royal Purple',
    primary: '#8b5cf6',
    description: 'Creative and innovative'
  },
  orange: {
    name: 'Sunset Orange',
    primary: '#f97316',
    description: 'Energetic and dynamic'
  },
  red: {
    name: 'Crimson Red',
    primary: '#ef4444',
    description: 'Bold and powerful'
  }
} as const

// Utility functions
export const getThemeConfig = (theme: Theme) => THEMES[theme]
export const getColorSchemeConfig = (scheme: ColorScheme) => COLOR_SCHEMES[scheme]

// Theme detection utilities
export const detectSystemTheme = (): 'light' | 'dark' => {
  if (typeof window === 'undefined') return 'dark'
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export const detectReducedMotion = (): boolean => {
  if (typeof window === 'undefined') return false
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

export const detectHighContrast = (): boolean => {
  if (typeof window === 'undefined') return false
  return window.matchMedia('(prefers-contrast: high)').matches
}
