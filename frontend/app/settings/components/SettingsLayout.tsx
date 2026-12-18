'use client'

import type { ReactNode } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { ArrowLeft, CircleUserRound, Settings, Shield, Sun } from 'lucide-react'
import type { AuthUser } from '../../components/AuthGate'
import { getDisplayName } from '../../../lib/profile'

type SettingsSection = 'account' | 'general' | 'appearance' | 'safety'

interface SettingsLayoutProps {
  user: AuthUser
  activeSection: SettingsSection
  children: ReactNode
}

export default function SettingsLayout({
  user,
  activeSection,
  children,
}: SettingsLayoutProps) {
  const router = useRouter()
  const navClass = (section: SettingsSection) => `flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-colors ${
    activeSection === section
      ? 'bg-slate-200 font-medium text-slate-900'
      : 'text-slate-600 hover:bg-slate-100'
  }`

  return (
    <main className="flex min-h-screen bg-white text-slate-900">
      <aside className="flex w-64 flex-shrink-0 flex-col border-r border-slate-200 bg-slate-50 px-3 py-4">
        <button
          type="button"
          onClick={() => router.push('/')}
          className="mb-8 flex items-center gap-2 rounded-lg px-2 py-2 text-left text-sm text-slate-600 transition-colors hover:bg-slate-200"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to app
        </button>

        <p className="px-2 text-xs font-medium uppercase tracking-wide text-slate-400">Profile</p>
        <div className="mb-7 mt-2 flex items-center gap-3 rounded-lg px-2 py-2">
          <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-purple-100 text-sm font-semibold text-purple-700">
            {getDisplayName(user).charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">{getDisplayName(user)}</p>
            <p className="truncate text-xs text-slate-500">{user.email}</p>
          </div>
        </div>

        <p className="px-2 text-xs font-medium uppercase tracking-wide text-slate-400">Account</p>
        <nav className="mt-2" aria-label="Account settings">
          <Link href="/settings/account" className={navClass('account')}>
            <CircleUserRound className="h-4 w-4" />
            Account
          </Link>
          <Link href="/settings/safety" className={navClass('safety')}>
            <Shield className="h-4 w-4" />
            Safety &amp; wellbeing
          </Link>
        </nav>

        <p className="mt-7 px-2 text-xs font-medium uppercase tracking-wide text-slate-400">App</p>
        <nav className="mt-2" aria-label="App settings">
          <Link href="/settings/general" className={navClass('general')}>
            <Settings className="h-4 w-4" />
            General
          </Link>
          <Link href="/settings/appearance" className={navClass('appearance')}>
            <Sun className="h-4 w-4" />
            Appearance
          </Link>
        </nav>
      </aside>

      <section className="flex-1 overflow-y-auto px-6 py-10 sm:px-12">
        <div className="mx-auto max-w-3xl">{children}</div>
      </section>
    </main>
  )
}
