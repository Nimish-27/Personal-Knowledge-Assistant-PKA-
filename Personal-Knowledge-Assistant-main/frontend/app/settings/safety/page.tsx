'use client'

import { useEffect, useState } from 'react'
import { Shield } from 'lucide-react'
import AuthGate, { type AuthUser } from '../../components/AuthGate'
import SettingsLayout from '../components/SettingsLayout'
import { userPreferenceKey } from '../../../lib/profile'

function SafetySettings({ user }: { user: AuthUser }) {
  const [guardrailsEnabled, setGuardrailsEnabled] = useState(true)

  useEffect(() => {
    const savedGuardrails = localStorage.getItem(userPreferenceKey(user.id, 'guardrails_enabled'))
    if (savedGuardrails !== null) {
      setGuardrailsEnabled(savedGuardrails !== 'false')
    }
  }, [user.id])

  const changeGuardrails = (enabled: boolean) => {
    setGuardrailsEnabled(enabled)
    localStorage.setItem(userPreferenceKey(user.id, 'guardrails_enabled'), String(enabled))
  }

  return (
    <SettingsLayout user={user} activeSection="safety">
      <h1 className="text-xl font-semibold">Safety &amp; wellbeing</h1>
      <p className="mt-1 text-sm text-slate-500">Choose how answer sources are displayed.</p>

      <section className="mt-10">
        <h2 className="mb-4 text-sm font-semibold">Safety &amp; wellbeing</h2>
        <div className="border-y border-slate-200">
          <div className="flex items-center justify-between gap-6 py-4">
            <div>
              <h3 className="flex items-center gap-2 text-sm font-medium">
                <Shield className="h-4 w-4 text-slate-500" />
                Guardrails
              </h3>
              <p className="mt-1 max-w-xl text-xs text-slate-500">
                Show whether an answer came from your knowledge base or general knowledge.
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={guardrailsEnabled}
              aria-label="Guardrails"
              onClick={() => changeGuardrails(!guardrailsEnabled)}
              className={`relative h-6 w-11 flex-shrink-0 rounded-full transition-colors ${
                guardrailsEnabled ? 'bg-blue-600' : 'bg-slate-300'
              }`}
            >
              <span className={`absolute top-1 h-4 w-4 rounded-full bg-white shadow transition-transform ${
                guardrailsEnabled ? 'translate-x-6' : 'translate-x-1'
              }`} />
            </button>
          </div>
        </div>
      </section>
    </SettingsLayout>
  )
}

export default function SafetySettingsPage() {
  return (
    <AuthGate>
      {(user) => <SafetySettings user={user} />}
    </AuthGate>
  )
}
