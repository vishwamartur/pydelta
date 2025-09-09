'use client'

import { useState, useEffect } from 'react'
import { HFTDashboard } from './hft-dashboard'

export function Dashboard() {
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  if (!mounted) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-pulse text-slate-400">Loading HFT Dashboard...</div>
      </div>
    )
  }

  return <HFTDashboard />
}

export default Dashboard
