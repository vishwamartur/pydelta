'use client'

import { useAutoConnect } from '@/hooks/use-auto-connect'
import { Dashboard } from '@/components/dashboard/dashboard'

// Disable static generation for this page
export const dynamic = 'force-dynamic'

export default function HomePage() {
  // Auto-connect to live trading services
  useAutoConnect()

  return <Dashboard />
}
