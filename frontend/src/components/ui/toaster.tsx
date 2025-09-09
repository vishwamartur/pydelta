'use client'

import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface Toast {
  id: string
  title?: string
  description?: string
  type?: 'success' | 'error' | 'warning' | 'info'
  duration?: number
}

interface ToasterProps {
  className?: string
}

const toasts: Toast[] = []
const listeners: Array<(toasts: Toast[]) => void> = []

function addToast(toast: Omit<Toast, 'id'>) {
  const id = Math.random().toString(36).substr(2, 9)
  const newToast = { ...toast, id }
  toasts.push(newToast)
  
  listeners.forEach((listener) => listener([...toasts]))
  
  // Auto remove after duration
  const duration = toast.duration ?? 5000
  if (duration > 0) {
    setTimeout(() => {
      removeToast(id)
    }, duration)
  }
  
  return id
}

function removeToast(id: string) {
  const index = toasts.findIndex((toast) => toast.id === id)
  if (index > -1) {
    toasts.splice(index, 1)
    listeners.forEach((listener) => listener([...toasts]))
  }
}

export function toast(toast: Omit<Toast, 'id'>) {
  return addToast(toast)
}

toast.success = (title: string, description?: string) =>
  addToast({ type: 'success', title, description })

toast.error = (title: string, description?: string) =>
  addToast({ type: 'error', title, description })

toast.warning = (title: string, description?: string) =>
  addToast({ type: 'warning', title, description })

toast.info = (title: string, description?: string) =>
  addToast({ type: 'info', title, description })

export function Toaster({ className }: ToasterProps) {
  const [toastList, setToastList] = useState<Toast[]>([])

  useEffect(() => {
    const listener = (toasts: Toast[]) => setToastList(toasts)
    listeners.push(listener)
    
    return () => {
      const index = listeners.indexOf(listener)
      if (index > -1) {
        listeners.splice(index, 1)
      }
    }
  }, [])

  return (
    <div
      className={cn(
        'fixed top-0 right-0 z-50 flex flex-col gap-2 p-4 max-w-sm w-full',
        className
      )}
    >
      {toastList.map((toast) => (
        <ToastComponent
          key={toast.id}
          toast={toast}
          onClose={() => removeToast(toast.id)}
        />
      ))}
    </div>
  )
}

interface ToastComponentProps {
  toast: Toast
  onClose: () => void
}

function ToastComponent({ toast, onClose }: ToastComponentProps) {
  const typeStyles = {
    success: 'bg-green-50 border-green-200 text-green-800',
    error: 'bg-red-50 border-red-200 text-red-800',
    warning: 'bg-yellow-50 border-yellow-200 text-yellow-800',
    info: 'bg-blue-50 border-blue-200 text-blue-800',
  }

  return (
    <div
      className={cn(
        'relative rounded-lg border p-4 shadow-lg animate-in slide-in-from-top-2',
        typeStyles[toast.type || 'info']
      )}
    >
      <button
        onClick={onClose}
        className="absolute top-2 right-2 p-1 rounded-full hover:bg-black/10"
      >
        <X className="w-4 h-4" />
      </button>
      
      {toast.title && (
        <div className="font-semibold pr-8">{toast.title}</div>
      )}
      
      {toast.description && (
        <div className="text-sm mt-1 pr-8">{toast.description}</div>
      )}
    </div>
  )
}
