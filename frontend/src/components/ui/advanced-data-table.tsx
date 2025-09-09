'use client'

import { useState, useMemo, useCallback, useRef, useEffect } from 'react'
import { ChevronUp, ChevronDown, Search, Filter, MoreHorizontal, ArrowUpDown } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface Column<T = any> {
  id: string
  header: string
  accessor: keyof T | ((row: T) => any)
  sortable?: boolean
  filterable?: boolean
  width?: number
  minWidth?: number
  maxWidth?: number
  align?: 'left' | 'center' | 'right'
  render?: (value: any, row: T, index: number) => React.ReactNode
  filterType?: 'text' | 'number' | 'select' | 'date' | 'boolean'
  filterOptions?: Array<{ label: string; value: any }>
}

export interface DataTableProps<T = any> {
  data: T[]
  columns: Column<T>[]
  className?: string
  pageSize?: number
  virtualizeRows?: boolean
  rowHeight?: number
  maxHeight?: number
  selectable?: boolean
  onRowSelect?: (selectedRows: T[]) => void
  onRowClick?: (row: T, index: number) => void
  loading?: boolean
  emptyMessage?: string
  stickyHeader?: boolean
  resizableColumns?: boolean
}

type SortDirection = 'asc' | 'desc' | null
type FilterValue = string | number | boolean | null

interface SortState {
  column: string | null
  direction: SortDirection
}

interface FilterState {
  [columnId: string]: FilterValue
}

export function AdvancedDataTable<T = any>({
  data,
  columns,
  className,
  pageSize = 50,
  virtualizeRows = false,
  rowHeight = 48,
  maxHeight = 600,
  selectable = false,
  onRowSelect,
  onRowClick,
  loading = false,
  emptyMessage = 'No data available',
  stickyHeader = true,
  resizableColumns = false
}: DataTableProps<T>) {
  const [sortState, setSortState] = useState<SortState>({ column: null, direction: null })
  const [filterState, setFilterState] = useState<FilterState>({})
  const [selectedRows, setSelectedRows] = useState<Set<number>>(new Set())
  const [currentPage, setCurrentPage] = useState(0)
  const [columnWidths, setColumnWidths] = useState<Record<string, number>>({})
  
  const tableRef = useRef<HTMLDivElement>(null)
  const headerRef = useRef<HTMLDivElement>(null)

  // Filter data
  const filteredData = useMemo(() => {
    return data.filter(row => {
      return Object.entries(filterState).every(([columnId, filterValue]) => {
        if (!filterValue && filterValue !== 0) return true
        
        const column = columns.find(col => col.id === columnId)
        if (!column) return true
        
        const cellValue = typeof column.accessor === 'function' 
          ? column.accessor(row)
          : row[column.accessor as keyof T]
        
        if (column.filterType === 'text') {
          return String(cellValue).toLowerCase().includes(String(filterValue).toLowerCase())
        } else if (column.filterType === 'number') {
          return Number(cellValue) === Number(filterValue)
        } else if (column.filterType === 'boolean') {
          return Boolean(cellValue) === Boolean(filterValue)
        } else {
          return String(cellValue).toLowerCase().includes(String(filterValue).toLowerCase())
        }
      })
    })
  }, [data, filterState, columns])

  // Sort data
  const sortedData = useMemo(() => {
    if (!sortState.column || !sortState.direction) return filteredData
    
    const column = columns.find(col => col.id === sortState.column)
    if (!column) return filteredData
    
    return [...filteredData].sort((a, b) => {
      const aValue = typeof column.accessor === 'function' 
        ? column.accessor(a)
        : a[column.accessor as keyof T]
      const bValue = typeof column.accessor === 'function' 
        ? column.accessor(b)
        : b[column.accessor as keyof T]
      
      let comparison = 0
      if (aValue < bValue) comparison = -1
      if (aValue > bValue) comparison = 1
      
      return sortState.direction === 'desc' ? -comparison : comparison
    })
  }, [filteredData, sortState, columns])

  // Paginate data
  const paginatedData = useMemo(() => {
    if (virtualizeRows) return sortedData
    const start = currentPage * pageSize
    return sortedData.slice(start, start + pageSize)
  }, [sortedData, currentPage, pageSize, virtualizeRows])

  // Handle sorting
  const handleSort = useCallback((columnId: string) => {
    setSortState(prev => {
      if (prev.column === columnId) {
        if (prev.direction === 'asc') return { column: columnId, direction: 'desc' }
        if (prev.direction === 'desc') return { column: null, direction: null }
      }
      return { column: columnId, direction: 'asc' }
    })
  }, [])

  // Handle filtering
  const handleFilter = useCallback((columnId: string, value: FilterValue) => {
    setFilterState(prev => ({
      ...prev,
      [columnId]: value
    }))
    setCurrentPage(0)
  }, [])

  // Handle row selection
  const handleRowSelect = useCallback((index: number, selected: boolean) => {
    setSelectedRows(prev => {
      const newSet = new Set(prev)
      if (selected) {
        newSet.add(index)
      } else {
        newSet.delete(index)
      }
      
      if (onRowSelect) {
        const selectedData = Array.from(newSet).map(i => sortedData[i])
        onRowSelect(selectedData)
      }
      
      return newSet
    })
  }, [onRowSelect, sortedData])

  // Handle select all
  const handleSelectAll = useCallback((selected: boolean) => {
    if (selected) {
      const allIndices = new Set(sortedData.map((_, index) => index))
      setSelectedRows(allIndices)
      if (onRowSelect) {
        onRowSelect(sortedData)
      }
    } else {
      setSelectedRows(new Set())
      if (onRowSelect) {
        onRowSelect([])
      }
    }
  }, [sortedData, onRowSelect])

  // Get cell value
  const getCellValue = useCallback((row: T, column: Column<T>) => {
    return typeof column.accessor === 'function' 
      ? column.accessor(row)
      : row[column.accessor as keyof T]
  }, [])

  // Render cell content
  const renderCell = useCallback((row: T, column: Column<T>, index: number) => {
    const value = getCellValue(row, column)
    
    if (column.render) {
      return column.render(value, row, index)
    }
    
    return String(value ?? '')
  }, [getCellValue])

  if (loading) {
    return (
      <div className={cn('w-full', className)}>
        <div className="animate-pulse space-y-4">
          <div className="h-12 bg-muted rounded"></div>
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-12 bg-muted/50 rounded"></div>
          ))}
        </div>
      </div>
    )
  }

  if (data.length === 0) {
    return (
      <div className={cn('w-full flex items-center justify-center py-12', className)}>
        <p className="text-muted-foreground">{emptyMessage}</p>
      </div>
    )
  }

  return (
    <div className={cn('w-full border border-border rounded-xl overflow-hidden', className)}>
      {/* Header */}
      <div 
        ref={headerRef}
        className={cn(
          'bg-muted/30 border-b border-border',
          stickyHeader && 'sticky top-0 z-10'
        )}
      >
        <div className="flex">
          {selectable && (
            <div className="flex items-center justify-center w-12 px-3 py-3">
              <input
                type="checkbox"
                checked={selectedRows.size === sortedData.length && sortedData.length > 0}
                onChange={(e) => handleSelectAll(e.target.checked)}
                className="rounded border-border"
              />
            </div>
          )}
          
          {columns.map((column) => (
            <div
              key={column.id}
              className={cn(
                'flex items-center px-4 py-3 text-sm font-medium text-muted-foreground',
                column.align === 'center' && 'justify-center',
                column.align === 'right' && 'justify-end',
                column.sortable && 'cursor-pointer hover:text-foreground'
              )}
              style={{
                width: columnWidths[column.id] || column.width,
                minWidth: column.minWidth,
                maxWidth: column.maxWidth
              }}
              onClick={() => column.sortable && handleSort(column.id)}
            >
              <span>{column.header}</span>
              {column.sortable && (
                <div className="ml-2 flex flex-col">
                  {sortState.column === column.id ? (
                    sortState.direction === 'asc' ? (
                      <ChevronUp className="h-4 w-4" />
                    ) : (
                      <ChevronDown className="h-4 w-4" />
                    )
                  ) : (
                    <ArrowUpDown className="h-4 w-4 opacity-50" />
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
        
        {/* Filter Row */}
        {columns.some(col => col.filterable) && (
          <div className="flex border-t border-border">
            {selectable && <div className="w-12"></div>}
            {columns.map((column) => (
              <div
                key={`filter-${column.id}`}
                className="px-4 py-2"
                style={{
                  width: columnWidths[column.id] || column.width,
                  minWidth: column.minWidth,
                  maxWidth: column.maxWidth
                }}
              >
                {column.filterable && (
                  <input
                    type={column.filterType === 'number' ? 'number' : 'text'}
                    placeholder={`Filter ${column.header.toLowerCase()}...`}
                    value={String(filterState[column.id] || '')}
                    onChange={(e) => handleFilter(column.id, e.target.value)}
                    className="w-full px-2 py-1 text-xs bg-background border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                  />
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Body */}
      <div 
        ref={tableRef}
        className="overflow-auto"
        style={{ maxHeight: virtualizeRows ? maxHeight : undefined }}
      >
        {paginatedData.map((row, index) => (
          <div
            key={index}
            className={cn(
              'flex border-b border-border last:border-b-0 hover:bg-muted/30 transition-colors',
              onRowClick && 'cursor-pointer',
              selectedRows.has(index) && 'bg-primary/10'
            )}
            style={{ height: virtualizeRows ? rowHeight : undefined }}
            onClick={() => onRowClick?.(row, index)}
          >
            {selectable && (
              <div className="flex items-center justify-center w-12 px-3">
                <input
                  type="checkbox"
                  checked={selectedRows.has(index)}
                  onChange={(e) => handleRowSelect(index, e.target.checked)}
                  onClick={(e) => e.stopPropagation()}
                  className="rounded border-border"
                />
              </div>
            )}
            
            {columns.map((column) => (
              <div
                key={column.id}
                className={cn(
                  'flex items-center px-4 py-3 text-sm',
                  column.align === 'center' && 'justify-center',
                  column.align === 'right' && 'justify-end'
                )}
                style={{
                  width: columnWidths[column.id] || column.width,
                  minWidth: column.minWidth,
                  maxWidth: column.maxWidth
                }}
              >
                {renderCell(row, column, index)}
              </div>
            ))}
          </div>
        ))}
      </div>

      {/* Pagination */}
      {!virtualizeRows && Math.ceil(sortedData.length / pageSize) > 1 && (
        <div className="flex items-center justify-between px-4 py-3 border-t border-border bg-muted/30">
          <div className="text-sm text-muted-foreground">
            Showing {currentPage * pageSize + 1} to {Math.min((currentPage + 1) * pageSize, sortedData.length)} of {sortedData.length} results
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setCurrentPage(prev => Math.max(0, prev - 1))}
              disabled={currentPage === 0}
              className="px-3 py-1 text-sm border border-border rounded hover:bg-muted disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Previous
            </button>
            <button
              onClick={() => setCurrentPage(prev => Math.min(Math.ceil(sortedData.length / pageSize) - 1, prev + 1))}
              disabled={currentPage >= Math.ceil(sortedData.length / pageSize) - 1}
              className="px-3 py-1 text-sm border border-border rounded hover:bg-muted disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
