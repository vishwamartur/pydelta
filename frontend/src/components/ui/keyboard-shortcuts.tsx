'use client'

import { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { Command, Keyboard } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface KeyboardShortcut {
  id: string
  keys: string[]
  description: string
  category: string
  action: () => void
  enabled?: boolean
  global?: boolean
}

interface KeyboardShortcutsContextType {
  shortcuts: KeyboardShortcut[]
  registerShortcut: (shortcut: KeyboardShortcut) => void
  unregisterShortcut: (id: string) => void
  enableShortcut: (id: string) => void
  disableShortcut: (id: string) => void
  isShortcutsVisible: boolean
  showShortcuts: () => void
  hideShortcuts: () => void
  toggleShortcuts: () => void
}

const KeyboardShortcutsContext = createContext<KeyboardShortcutsContextType | undefined>(undefined)

interface KeyboardShortcutsProviderProps {
  children: React.ReactNode
}

export function KeyboardShortcutsProvider({ children }: KeyboardShortcutsProviderProps) {
  const [shortcuts, setShortcuts] = useState<KeyboardShortcut[]>([])
  const [isShortcutsVisible, setIsShortcutsVisible] = useState(false)
  const [pressedKeys, setPressedKeys] = useState<Set<string>>(new Set())

  const registerShortcut = useCallback((shortcut: KeyboardShortcut) => {
    setShortcuts(prev => {
      const existing = prev.find(s => s.id === shortcut.id)
      if (existing) {
        return prev.map(s => s.id === shortcut.id ? shortcut : s)
      }
      return [...prev, shortcut]
    })
  }, [])

  const unregisterShortcut = useCallback((id: string) => {
    setShortcuts(prev => prev.filter(s => s.id !== id))
  }, [])

  const enableShortcut = useCallback((id: string) => {
    setShortcuts(prev => prev.map(s => s.id === id ? { ...s, enabled: true } : s))
  }, [])

  const disableShortcut = useCallback((id: string) => {
    setShortcuts(prev => prev.map(s => s.id === id ? { ...s, enabled: false } : s))
  }, [])

  const showShortcuts = useCallback(() => setIsShortcutsVisible(true), [])
  const hideShortcuts = useCallback(() => setIsShortcutsVisible(false), [])
  const toggleShortcuts = useCallback(() => setIsShortcutsVisible(prev => !prev), [])

  // Normalize key names
  const normalizeKey = (key: string): string => {
    const keyMap: Record<string, string> = {
      'Control': 'ctrl',
      'Meta': 'cmd',
      'Alt': 'alt',
      'Shift': 'shift',
      ' ': 'space',
      'ArrowUp': 'up',
      'ArrowDown': 'down',
      'ArrowLeft': 'left',
      'ArrowRight': 'right',
      'Escape': 'esc',
      'Enter': 'enter',
      'Backspace': 'backspace',
      'Delete': 'delete',
      'Tab': 'tab'
    }
    return keyMap[key] || key.toLowerCase()
  }

  // Check if shortcut matches pressed keys
  const matchesShortcut = (shortcut: KeyboardShortcut, pressedKeys: Set<string>): boolean => {
    if (shortcut.keys.length !== pressedKeys.size) return false
    return shortcut.keys.every(key => pressedKeys.has(key.toLowerCase()))
  }

  // Handle keydown events
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      // Don't trigger shortcuts when typing in inputs
      const target = event.target as HTMLElement
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.contentEditable === 'true') {
        return
      }

      const normalizedKey = normalizeKey(event.key)
      
      setPressedKeys(prev => {
        const newKeys = new Set(prev)
        newKeys.add(normalizedKey)
        
        // Check for matching shortcuts
        const matchingShortcut = shortcuts.find(shortcut => 
          shortcut.enabled !== false && matchesShortcut(shortcut, newKeys)
        )
        
        if (matchingShortcut) {
          event.preventDefault()
          event.stopPropagation()
          matchingShortcut.action()
        }
        
        return newKeys
      })
    }

    const handleKeyUp = (event: KeyboardEvent) => {
      const normalizedKey = normalizeKey(event.key)
      setPressedKeys(prev => {
        const newKeys = new Set(prev)
        newKeys.delete(normalizedKey)
        return newKeys
      })
    }

    // Clear pressed keys when window loses focus
    const handleBlur = () => {
      setPressedKeys(new Set())
    }

    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)
    window.addEventListener('blur', handleBlur)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
      window.removeEventListener('blur', handleBlur)
    }
  }, [shortcuts])

  // Register default shortcuts
  useEffect(() => {
    const defaultShortcuts: KeyboardShortcut[] = [
      {
        id: 'show-shortcuts',
        keys: ['ctrl', 'shift', '?'],
        description: 'Show keyboard shortcuts',
        category: 'General',
        action: toggleShortcuts,
        global: true
      },
      {
        id: 'hide-shortcuts',
        keys: ['esc'],
        description: 'Hide shortcuts panel',
        category: 'General',
        action: hideShortcuts,
        global: true
      }
    ]

    defaultShortcuts.forEach(registerShortcut)
  }, [registerShortcut, toggleShortcuts, hideShortcuts])

  const value: KeyboardShortcutsContextType = {
    shortcuts,
    registerShortcut,
    unregisterShortcut,
    enableShortcut,
    disableShortcut,
    isShortcutsVisible,
    showShortcuts,
    hideShortcuts,
    toggleShortcuts
  }

  return (
    <KeyboardShortcutsContext.Provider value={value}>
      {children}
      {isShortcutsVisible && <ShortcutsPanel />}
    </KeyboardShortcutsContext.Provider>
  )
}

export const useKeyboardShortcuts = () => {
  const context = useContext(KeyboardShortcutsContext)
  if (context === undefined) {
    throw new Error('useKeyboardShortcuts must be used within a KeyboardShortcutsProvider')
  }
  return context
}

// Hook for registering shortcuts with cleanup
export const useShortcut = (shortcut: KeyboardShortcut) => {
  const { registerShortcut, unregisterShortcut } = useKeyboardShortcuts()

  useEffect(() => {
    registerShortcut(shortcut)
    return () => unregisterShortcut(shortcut.id)
  }, [shortcut, registerShortcut, unregisterShortcut])
}

// Shortcuts Panel Component
function ShortcutsPanel() {
  const { shortcuts, hideShortcuts } = useKeyboardShortcuts()

  // Group shortcuts by category
  const groupedShortcuts = shortcuts.reduce((acc, shortcut) => {
    if (!acc[shortcut.category]) {
      acc[shortcut.category] = []
    }
    acc[shortcut.category].push(shortcut)
    return acc
  }, {} as Record<string, KeyboardShortcut[]>)

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-card border border-border rounded-xl shadow-2xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-hidden">
        <div className="flex items-center justify-between p-6 border-b border-border">
          <div className="flex items-center space-x-3">
            <Keyboard className="h-6 w-6 text-primary" />
            <h2 className="text-xl font-semibold">Keyboard Shortcuts</h2>
          </div>
          <button
            onClick={hideShortcuts}
            className="p-2 hover:bg-muted rounded-lg transition-colors"
          >
            <Command className="h-5 w-5" />
          </button>
        </div>
        
        <div className="p-6 overflow-y-auto max-h-[60vh]">
          {Object.entries(groupedShortcuts).map(([category, categoryShortcuts]) => (
            <div key={category} className="mb-6 last:mb-0">
              <h3 className="text-lg font-medium mb-3 text-primary">{category}</h3>
              <div className="space-y-2">
                {categoryShortcuts.map(shortcut => (
                  <div
                    key={shortcut.id}
                    className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-muted/50 transition-colors"
                  >
                    <span className="text-sm text-muted-foreground">{shortcut.description}</span>
                    <div className="flex items-center space-x-1">
                      {shortcut.keys.map((key, index) => (
                        <div key={index} className="flex items-center">
                          <kbd className="px-2 py-1 text-xs font-mono bg-muted border border-border rounded">
                            {key}
                          </kbd>
                          {index < shortcut.keys.length - 1 && (
                            <span className="mx-1 text-muted-foreground">+</span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
        
        <div className="p-4 border-t border-border bg-muted/30">
          <p className="text-xs text-muted-foreground text-center">
            Press <kbd className="px-1 py-0.5 bg-muted border border-border rounded text-xs">Esc</kbd> to close
          </p>
        </div>
      </div>
    </div>
  )
}

// Trading-specific shortcuts hook
export const useTradingShortcuts = () => {
  const { registerShortcut } = useKeyboardShortcuts()

  const registerTradingShortcuts = useCallback((actions: {
    quickBuy?: () => void
    quickSell?: () => void
    cancelAllOrders?: () => void
    toggleOrderBook?: () => void
    focusSymbolSearch?: () => void
    switchToChart?: () => void
    switchToOrderBook?: () => void
    emergencyStop?: () => void
  }) => {
    const shortcuts: KeyboardShortcut[] = [
      actions.quickBuy && {
        id: 'quick-buy',
        keys: ['ctrl', 'b'],
        description: 'Quick buy at market price',
        category: 'Trading',
        action: actions.quickBuy
      },
      actions.quickSell && {
        id: 'quick-sell',
        keys: ['ctrl', 's'],
        description: 'Quick sell at market price',
        category: 'Trading',
        action: actions.quickSell
      },
      actions.cancelAllOrders && {
        id: 'cancel-all',
        keys: ['ctrl', 'shift', 'c'],
        description: 'Cancel all open orders',
        category: 'Trading',
        action: actions.cancelAllOrders
      },
      actions.toggleOrderBook && {
        id: 'toggle-orderbook',
        keys: ['ctrl', 'o'],
        description: 'Toggle order book visibility',
        category: 'Interface',
        action: actions.toggleOrderBook
      },
      actions.focusSymbolSearch && {
        id: 'focus-symbol-search',
        keys: ['ctrl', 'k'],
        description: 'Focus symbol search',
        category: 'Navigation',
        action: actions.focusSymbolSearch
      },
      actions.switchToChart && {
        id: 'switch-chart',
        keys: ['ctrl', '1'],
        description: 'Switch to chart view',
        category: 'Navigation',
        action: actions.switchToChart
      },
      actions.switchToOrderBook && {
        id: 'switch-orderbook',
        keys: ['ctrl', '2'],
        description: 'Switch to order book view',
        category: 'Navigation',
        action: actions.switchToOrderBook
      },
      actions.emergencyStop && {
        id: 'emergency-stop',
        keys: ['ctrl', 'shift', 'x'],
        description: 'Emergency stop all trading',
        category: 'Safety',
        action: actions.emergencyStop
      }
    ].filter(Boolean) as KeyboardShortcut[]

    shortcuts.forEach(registerShortcut)
  }, [registerShortcut])

  return { registerTradingShortcuts }
}
