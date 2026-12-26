'use client'

import { FormEvent, useCallback, useEffect, useRef, useState } from 'react'
import Script from 'next/script'
import { useRouter } from 'next/navigation'
import type { AxiosError } from 'axios'
import { Eye, EyeOff } from 'lucide-react'
import api from '../../lib/api'

interface GoogleCredentialResponse {
  credential: string
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (options: {
            client_id: string
            callback: (response: GoogleCredentialResponse) => void
          }) => void
          renderButton: (
            element: HTMLElement,
            options: { theme: string; size: string; text: string; shape: string; width: number }
          ) => void
        }
      }
    }
  }
}

export default function LoginPage() {
  const router = useRouter()
  const googleButton = useRef<HTMLDivElement>(null)
  const [mode, setMode] = useState<'login' | 'signup'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirm, setPasswordConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false)
  const [googleClientId, setGoogleClientId] = useState('')
  const [googleReady, setGoogleReady] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [googleConfigError, setGoogleConfigError] = useState('')

  useEffect(() => {
    api.get('/auth/config')
      .then(({ data }) => setGoogleClientId(data.google_client_id || ''))
      .catch(() => setGoogleConfigError('Google sign-in configuration could not be loaded.'))
  }, [])

  useEffect(() => {
    let active = true
    api.get('/auth/me')
      .then(() => {
        if (active) router.replace('/')
      })
      .catch((requestError) => {
        if (active && requestError.response?.status !== 401) {
          setError('Could not connect to the authentication service. Try again shortly.')
        }
      })
    return () => {
      active = false
    }
  }, [router])

  const handleGoogleCredential = useCallback(async (response: GoogleCredentialResponse) => {
    setError('')
    setIsSubmitting(true)
    try {
      await api.post('/auth/google', { credential: response.credential })
      router.replace('/')
    } catch (requestError) {
      const axiosError = requestError as AxiosError<{ detail?: string }>
      setError(axiosError.response?.data?.detail || 'Google sign-in failed. Please try again.')
      setIsSubmitting(false)
    }
  }, [router])

  useEffect(() => {
    if (!googleReady || !googleClientId || !googleButton.current || !window.google) return
    googleButton.current.replaceChildren()
    window.google.accounts.id.initialize({
      client_id: googleClientId,
      callback: handleGoogleCredential,
    })
    window.google.accounts.id.renderButton(googleButton.current, {
      theme: 'outline',
      size: 'large',
      text: 'continue_with',
      shape: 'rectangular',
      width: 360,
    })
  }, [googleReady, googleClientId, handleGoogleCredential])

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    if (mode === 'signup' && password !== passwordConfirm) {
      setError('Passwords do not match.')
      return
    }

    setIsSubmitting(true)
    try {
      const path = mode === 'signup' ? '/auth/signup' : '/auth/login'
      const payload = mode === 'signup'
        ? { email, password, password_confirm: passwordConfirm }
        : { email, password }
      await api.post(path, payload)
      router.replace('/')
    } catch (requestError) {
      const axiosError = requestError as AxiosError<{ detail?: string }>
      setError(axiosError.response?.data?.detail || 'Authentication failed. Please try again.')
      setIsSubmitting(false)
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-slate-950 px-4 py-12 text-slate-100">
      {googleClientId && (
        <Script
          src="https://accounts.google.com/gsi/client"
          strategy="afterInteractive"
          onLoad={() => setGoogleReady(true)}
          onError={() => setGoogleConfigError('Google sign-in could not be loaded.')}
        />
      )}

      <section className="relative w-full max-w-md rounded-2xl border border-slate-700/70 bg-slate-900/90 p-8">
        <div className="mb-8 text-center">
          <h1 className="text-2xl font-bold">Personal Knowledge Assistant</h1>
          <p className="mt-2 text-sm text-slate-400">
            {mode === 'login' ? 'Sign in to continue to your workspace.' : 'Create an account to start your private workspace.'}
          </p>
        </div>

        <div className="mb-6 grid grid-cols-2 rounded-lg bg-slate-800 p-1">
          <button
            type="button"
            onClick={() => { setMode('login'); setError('') }}
            className={`rounded-md py-2 text-sm font-medium ${mode === 'login' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Sign in
          </button>
          <button
            type="button"
            onClick={() => { setMode('signup'); setError('') }}
            className={`rounded-md py-2 text-sm font-medium ${mode === 'signup' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
          >
            Create account
          </button>
        </div>

        <form onSubmit={submit} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-300">Email</label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              maxLength={254}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
            />
          </div>
          <div>
            <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-slate-300">Password</label>
            <div className="relative">
              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
                required
                minLength={mode === 'signup' ? 8 : 1}
                maxLength={128}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 pr-11 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
              />
              <button
                type="button"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                aria-controls="password"
                className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 transition hover:text-white"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            {mode === 'signup' && <p className="mt-1 text-xs text-slate-500">Use at least 8 characters.</p>}
          </div>
          {mode === 'signup' && (
            <div>
              <label htmlFor="password-confirm" className="mb-1.5 block text-sm font-medium text-slate-300">Confirm password</label>
              <div className="relative">
                <input
                  id="password-confirm"
                  type={showPasswordConfirm ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  minLength={8}
                  maxLength={128}
                  value={passwordConfirm}
                  onChange={(event) => setPasswordConfirm(event.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 pr-11 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPasswordConfirm((visible) => !visible)}
                  aria-label={showPasswordConfirm ? 'Hide password confirmation' : 'Show password confirmation'}
                  aria-controls="password-confirm"
                  className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 transition hover:text-white"
                >
                  {showPasswordConfirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
          )}
          {error && <p role="alert" className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-lg bg-blue-600 py-2.5 font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <div className="my-6 flex items-center gap-3 text-xs text-slate-500">
          <span className="h-px flex-1 bg-slate-700" />
          Or continue with
          <span className="h-px flex-1 bg-slate-700" />
        </div>
        {googleClientId ? (
          <div className="flex min-h-10 justify-center">
            {googleReady
              ? <div ref={googleButton} />
              : <p className="self-center text-sm text-slate-400">Loading Google sign-in...</p>}
          </div>
        ) : (
          <p className="rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-3 text-center text-sm text-slate-400">
            Google sign-in is not configured. Email sign-in is still available.
          </p>
        )}
        {googleConfigError && <p className="mt-3 text-center text-xs text-amber-300">{googleConfigError}</p>}
      </section>
    </main>
  )
}
