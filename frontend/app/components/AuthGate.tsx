'use client'

import { ReactNode, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import api from '../../lib/api'

export interface AuthUser {
  id: string
  email: string
  name?: string
}

interface AuthGateProps {
  children: (user: AuthUser) => ReactNode
}

export default function AuthGate({ children }: AuthGateProps) {
  const router = useRouter()
  const [user, setUser] = useState<AuthUser | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api.get<{ user: AuthUser }>('/auth/me')
      .then(({ data }) => {
        if (active) setUser(data.user)
      })
      .catch((requestError) => {
        if (!active) return
        if (requestError.response?.status === 401) {
          router.replace('/login')
        } else {
          setError('Could not verify your session. Check your connection and try again.')
        }
      })
    return () => {
      active = false
    }
  }, [router])

  if (error) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-950 p-6 text-center text-slate-100">
        <div>
          <p role="alert" className="mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="rounded-lg bg-blue-600 px-4 py-2 font-medium hover:bg-blue-500"
          >
            Retry
          </button>
        </div>
      </main>
    )
  }

  if (!user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
        <div className="flex items-center gap-3" role="status">
          <span className="h-5 w-5 animate-spin rounded-full border-2 border-blue-400 border-t-transparent" />
          Checking your session...
        </div>
      </main>
    )
  }

  return children(user)
}
