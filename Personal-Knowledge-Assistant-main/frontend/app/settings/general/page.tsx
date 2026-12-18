'use client'

import { useEffect, useState } from 'react'
import AuthGate, { type AuthUser } from '../../components/AuthGate'
import SettingsLayout from '../components/SettingsLayout'
import { userPreferenceKey } from '../../../lib/profile'

type SendBehavior = 'enter' | 'ctrlEnter'

function GeneralSettings({ user }: { user: AuthUser }) {
  const [sendBehavior, setSendBehavior] = useState<SendBehavior>('enter')

  useEffect(() => {
    const savedBehavior = localStorage.getItem(userPreferenceKey(user.id, 'send_behavior'))
    if (savedBehavior === 'enter' || savedBehavior === 'ctrlEnter') {
      setSendBehavior(savedBehavior)
    }
  }, [user.id])

  const changeSendBehavior = (behavior: SendBehavior) => {
    setSendBehavior(behavior)
    localStorage.setItem(userPreferenceKey(user.id, 'send_behavior'), behavior)
  }

  return (
    <SettingsLayout user={user} activeSection="general">
      <h1 className="text-xl font-semibold">General</h1>
      <p className="mt-1 text-sm text-slate-500">Set your app preferences.</p>

      <section className="mt-10">
        <h2 className="mb-4 text-sm font-semibold">General</h2>
        <div className="border-y border-slate-200">
          <div className="flex items-center justify-between gap-6 border-b border-slate-200 py-4">
            <div>
              <h3 className="text-sm font-medium">App language</h3>
              <p className="mt-1 text-xs text-slate-500">
                The interface is currently available in English.
              </p>
            </div>
            <span className="rounded-full border border-slate-200 px-3 py-1.5 text-sm text-slate-600">
              English
            </span>
          </div>

          <div className="flex items-center justify-between gap-6 border-b border-slate-200 py-4">
            <div>
              <h3 className="text-sm font-medium">Send message</h3>
              <p className="mt-1 text-xs text-slate-500">
                Choose which key sends your prompt.
              </p>
            </div>
            <select
              aria-label="Send message shortcut"
              value={sendBehavior}
              onChange={(event) => changeSendBehavior(
                event.target.value === 'ctrlEnter' ? 'ctrlEnter' : 'enter'
              )}
              className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none focus:border-blue-500"
            >
              <option value="enter">Enter</option>
              <option value="ctrlEnter">Ctrl + Enter</option>
            </select>
          </div>

        </div>
      </section>
    </SettingsLayout>
  )
}

export default function GeneralSettingsPage() {
  return (
    <AuthGate>
      {(user) => <GeneralSettings user={user} />}
    </AuthGate>
  )
}
