'use client'

import { useEffect } from 'react'
import { useWebSocketStore } from '@/lib/stores/websocket-store'
import { Dashboard } from '@/components/dashboard/dashboard'

export default function HomePage() {
  const { connect, isConnected } = useWebSocketStore()

  useEffect(() => {
    // Connect to WebSocket automatically on app load
    if (!isConnected) {
      connect()
    }
  }, [isConnected, connect])

  return <Dashboard />
}
