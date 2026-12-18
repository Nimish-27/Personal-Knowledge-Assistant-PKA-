'use client'

import { useEffect, useState } from 'react'
import { Check, Monitor, Moon, Sun } from 'lucide-react'
import AuthGate, { type AuthUser } from '../../components/AuthGate'
import SettingsLayout from '../components/SettingsLayout'

type ThemeMode = 'system' | 'light' | 'dark'

const appearanceModes: Array<{
  id: ThemeMode
  label: string
  description: string
  Icon: typeof Monitor
}> = [
  { id: 'system', label: 'System', description: 'Follow your device setting', Icon: Monitor },
  { id: 'light', label: 'Light', description: 'Use a light appearance', Icon: Sun },
  { id: 'dark', label: 'Dark', description: 'Use a dark appearance', Icon: Moon },
]

function AppearanceSettings({ user }: { user: AuthUser }) {
  const [themeMode, setThemeMode] = useState<ThemeMode>('dark')

  useEffect(() => {
    const savedTheme = localStorage.getItem('theme')
    if (savedTheme === 'system' || savedTheme === 'light' || savedTheme === 'dark') {
      setThemeMode(savedTheme)
    }
  }, [])

  const selectTheme = (mode: ThemeMode) => {
    setThemeMode(mode)
    localStorage.setItem('theme', mode)
  }

  return (
    <SettingsLayout user={user} activeSection="appearance">
          <h1 className="text-xl font-semibold">Appearance</h1>
          <p className="mt-1 text-sm text-slate-500">Choose the colors you see in the app.</p>

          <section className="mt-10">
            <h2 className="text-sm font-semibold">Visual style</h2>
            <div className="mt-4 border-y border-slate-200">
              <div className="flex flex-col gap-5 py-5 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="text-sm font-medium">Color mode</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Use light or dark colors, or follow your system setting.
                  </p>
                </div>
                <div className="grid grid-cols-3 gap-2">
                  {appearanceModes.map(({ id, label, description, Icon }) => {
                    const selected = themeMode === id
                    return (
                      <button
                        key={id}
                        type="button"
                        onClick={() => selectTheme(id)}
                        aria-pressed={selected}
                        title={description}
                        className={`flex min-w-20 flex-col items-center gap-2 rounded-lg border p-2 text-xs transition-colors ${
                          selected
                            ? 'border-blue-500 bg-blue-50 text-blue-700'
                            : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                        }`}
                      >
                        <span className={`flex h-12 w-16 items-center justify-center rounded-md border ${
                          id === 'dark'
                            ? 'border-slate-700 bg-slate-900 text-slate-100'
                            : 'border-slate-200 bg-white text-slate-600'
                        }`}>
                          <Icon className="h-5 w-5" />
                        </span>
                        <span className="flex items-center gap-1">
                          {selected && <Check className="h-3 w-3" />}
                          {label}
                        </span>
                      </button>
                    )
                  })}
                </div>
              </div>
            </div>
          </section>
    </SettingsLayout>
  )
}

export default function AppearanceSettingsPage() {
  return (
    <AuthGate>
      {(user) => <AppearanceSettings user={user} />}
    </AuthGate>
  )
}
