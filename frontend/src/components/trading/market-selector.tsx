'use client'

import { useState, useEffect } from 'react'
import { ChevronDown, Search } from 'lucide-react'
import { useQuery } from 'react-query'
import { marketDataApi } from '@/lib/api'
import { cn } from '@/lib/utils'

interface MarketSelectorProps {
  selectedSymbol: string
  onSymbolChange: (symbol: string) => void
  className?: string
}

interface Product {
  id: number
  symbol: string
  description: string
  underlying_asset: string
  quote_asset: string
  tick_size: number
  lot_size: number
  is_active: boolean
}

export function MarketSelector({ 
  selectedSymbol, 
  onSymbolChange, 
  className 
}: MarketSelectorProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')

  const { data: products = [], isLoading } = useQuery<Product[]>(
    'products',
    () => marketDataApi.getProducts().then(res => res.data),
    {
      staleTime: 5 * 60 * 1000, // 5 minutes
      cacheTime: 10 * 60 * 1000, // 10 minutes
    }
  )

  // Filter products based on search term
  const filteredProducts = products.filter(product =>
    product.symbol.toLowerCase().includes(searchTerm.toLowerCase()) ||
    product.description.toLowerCase().includes(searchTerm.toLowerCase())
  )

  // Popular symbols to show at the top
  const popularSymbols = ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'SOLUSDT', 'DOTUSDT']
  const popularProducts = products.filter(p => popularSymbols.includes(p.symbol))
  const otherProducts = filteredProducts.filter(p => !popularSymbols.includes(p.symbol))

  const selectedProduct = products.find(p => p.symbol === selectedSymbol)

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as Element
      if (!target.closest('[data-market-selector]')) {
        setIsOpen(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const handleSymbolSelect = (symbol: string) => {
    onSymbolChange(symbol)
    setIsOpen(false)
    setSearchTerm('')
  }

  return (
    <div className={cn('relative', className)} data-market-selector>
      {/* Trigger Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={cn(
          'flex items-center space-x-2 px-3 py-2 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors',
          isOpen && 'ring-2 ring-blue-500 border-blue-500'
        )}
      >
        <div className="flex flex-col items-start">
          <span className="font-medium text-gray-900 dark:text-white">
            {selectedProduct?.symbol || selectedSymbol}
          </span>
          {selectedProduct && (
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {selectedProduct.description}
            </span>
          )}
        </div>
        <ChevronDown className={cn(
          'w-4 h-4 text-gray-400 transition-transform',
          isOpen && 'rotate-180'
        )} />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-1 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-md shadow-lg z-50 max-h-96 overflow-hidden">
          {/* Search */}
          <div className="p-3 border-b border-gray-200 dark:border-gray-700">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search markets..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          {/* Loading State */}
          {isLoading && (
            <div className="p-4 text-center text-gray-500 dark:text-gray-400">
              Loading markets...
            </div>
          )}

          {/* Products List */}
          {!isLoading && (
            <div className="max-h-80 overflow-y-auto">
              {/* Popular Markets */}
              {!searchTerm && popularProducts.length > 0 && (
                <div>
                  <div className="px-3 py-2 text-xs font-medium text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-700">
                    Popular Markets
                  </div>
                  {popularProducts.map((product) => (
                    <ProductItem
                      key={product.id}
                      product={product}
                      isSelected={product.symbol === selectedSymbol}
                      onSelect={handleSymbolSelect}
                    />
                  ))}
                </div>
              )}

              {/* Other Markets */}
              {otherProducts.length > 0 && (
                <div>
                  {!searchTerm && popularProducts.length > 0 && (
                    <div className="px-3 py-2 text-xs font-medium text-gray-500 dark:text-gray-400 bg-gray-50 dark:bg-gray-700">
                      All Markets
                    </div>
                  )}
                  {otherProducts.map((product) => (
                    <ProductItem
                      key={product.id}
                      product={product}
                      isSelected={product.symbol === selectedSymbol}
                      onSelect={handleSymbolSelect}
                    />
                  ))}
                </div>
              )}

              {/* No Results */}
              {filteredProducts.length === 0 && !isLoading && (
                <div className="p-4 text-center text-gray-500 dark:text-gray-400">
                  No markets found
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

interface ProductItemProps {
  product: Product
  isSelected: boolean
  onSelect: (symbol: string) => void
}

function ProductItem({ product, isSelected, onSelect }: ProductItemProps) {
  return (
    <button
      onClick={() => onSelect(product.symbol)}
      className={cn(
        'w-full px-3 py-2 text-left hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors',
        isSelected && 'bg-blue-50 dark:bg-blue-900/20'
      )}
    >
      <div className="flex items-center justify-between">
        <div>
          <div className={cn(
            'font-medium',
            isSelected ? 'text-blue-600 dark:text-blue-400' : 'text-gray-900 dark:text-white'
          )}>
            {product.symbol}
          </div>
          <div className="text-xs text-gray-500 dark:text-gray-400">
            {product.description}
          </div>
        </div>
        
        {!product.is_active && (
          <span className="text-xs text-red-500 bg-red-100 dark:bg-red-900/20 px-2 py-1 rounded">
            Inactive
          </span>
        )}
      </div>
    </button>
  )
}
