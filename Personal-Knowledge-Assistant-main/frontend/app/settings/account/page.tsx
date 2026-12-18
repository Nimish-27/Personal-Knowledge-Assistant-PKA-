'use client'

import { useState, type FormEvent } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'
import { Pencil, Trash2, X } from 'lucide-react'
import AuthGate, { type AuthUser } from '../../components/AuthGate'
import SettingsLayout from '../components/SettingsLayout'
import { getDisplayName } from '../../../lib/profile'
import api from '../../../lib/api'

type EditableField = 'name' | 'email'

function AccountSettings({ user }: { user: AuthUser }) {
  const router = useRouter()
  const [name, setName] = useState(getDisplayName(user))
  const [email, setEmail] = useState(user.email)
  const [editingField, setEditingField] = useState<EditableField | null>(null)
  const [editValue, setEditValue] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [saveNotice, setSaveNotice] = useState('')
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  const [confirmationEmail, setConfirmationEmail] = useState('')
  const [deleteError, setDeleteError] = useState('')
  const [deleting, setDeleting] = useState(false)

  const currentUser = { ...user, name, email }

  const beginEditing = (field: EditableField) => {
    setEditingField(field)
    setEditValue(field === 'name' ? name : email)
    setSaveError('')
    setSaveNotice('')
  }

  const saveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!editingField) return

    const updatedName = editingField === 'name' ? editValue.trim() : name
    const updatedEmail = editingField === 'email' ? editValue.trim() : email
    setSaving(true)
    setSaveError('')
    try {
      const { data } = await api.put('/account', {
        name: updatedName,
        email: updatedEmail,
      })
      setName(data.user.name)
      setEmail(data.user.email)
      setEditingField(null)
      setSaveNotice('Account details updated.')
    } catch (error) {
      const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null
      setSaveError(detail || 'Could not update your account. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  const deleteAccount = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setDeleting(true)
    setDeleteError('')
    try {
      await api.delete('/account', {
        data: { confirmation_email: confirmationEmail },
      })
      router.replace('/login')
    } catch (error) {
      const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null
      setDeleteError(detail || 'Could not delete the account. Please try again.')
      setDeleting(false)
    }
  }

  const accountRow = (
    label: string,
    description: string,
    value: string,
    field?: EditableField,
  ) => (
    <div className="flex items-center justify-between gap-6 border-t border-slate-200 py-4">
      <div>
        <h3 className="text-sm font-medium">{label}</h3>
        <p className="mt-1 text-xs text-slate-500">{description}</p>
      </div>
      <div className="flex min-w-0 items-center gap-3">
        <span className="truncate text-sm text-slate-600">{value}</span>
        {field && (
          <button
            type="button"
            onClick={() => beginEditing(field)}
            aria-label={`Edit ${label.toLowerCase()}`}
            title={`Edit ${label.toLowerCase()}`}
            className="rounded-md p-1.5 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900"
          >
            <Pencil className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  )

  return (
    <SettingsLayout user={currentUser} activeSection="account">
      <h1 className="text-xl font-semibold">Account</h1>
      <p className="mt-1 text-sm text-slate-500">Review your account details.</p>

      <section className="mt-10">
        <h2 className="mb-4 text-sm font-semibold">Details</h2>
        {accountRow('Name', 'The name associated with your account', name, 'name')}
        {accountRow('Username', 'Your account username', `@${email.split('@')[0]}`)}
        {accountRow('Email', 'The email address linked to your account', email, 'email')}
        {accountRow('Plan', 'Your current workspace', 'Personal')}
        {saveNotice && <p role="status" className="mt-3 text-sm text-green-700">{saveNotice}</p>}
      </section>

      <section className="mt-12 border-t border-slate-200 pt-6">
        <div className="flex items-center justify-between gap-6">
          <div>
            <h2 className="text-sm font-medium">Delete account</h2>
            <p className="mt-1 text-xs text-slate-500">
              Permanently delete your account, chat history, and uploaded data.
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              setConfirmationEmail('')
              setDeleteError('')
              setDeleteDialogOpen(true)
            }}
            className="flex-shrink-0 rounded-full bg-red-100 px-4 py-2 text-sm font-medium text-red-700 transition-colors hover:bg-red-200"
          >
            Delete
          </button>
        </div>
      </section>

      {editingField && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !saving) setEditingField(null)
          }}
        >
          <form
            onSubmit={saveProfile}
            className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-2xl"
          >
            <div className="mb-5 flex items-center justify-between">
              <h2 className="text-lg font-semibold">Edit {editingField}</h2>
              <button
                type="button"
                onClick={() => setEditingField(null)}
                aria-label="Close"
                disabled={saving}
                className="rounded-md p-1 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <label htmlFor="account-edit-value" className="mb-2 block text-sm font-medium">
              {editingField === 'name' ? 'Name' : 'Email'}
            </label>
            <input
              id="account-edit-value"
              type={editingField === 'email' ? 'email' : 'text'}
              required
              maxLength={editingField === 'name' ? 80 : 254}
              value={editValue}
              onChange={(event) => setEditValue(event.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
            {saveError && <p role="alert" className="mt-3 text-sm text-red-600">{saveError}</p>}
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setEditingField(null)}
                disabled={saving}
                className="rounded-lg px-4 py-2 text-sm text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {saving ? 'Saving...' : 'Save'}
              </button>
            </div>
          </form>
        </div>
      )}

      {deleteDialogOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
          <form
            onSubmit={deleteAccount}
            className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-2xl"
          >
            <div className="mb-4 flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-red-100 text-red-700">
                <Trash2 className="h-5 w-5" />
              </div>
              <h2 className="text-lg font-semibold">Delete your account?</h2>
            </div>
            <p className="text-sm text-slate-600">
              This permanently removes your account, chat history, and uploaded knowledge. This cannot be undone.
            </p>
            <label htmlFor="delete-confirmation-email" className="mb-2 mt-5 block text-sm font-medium">
              Enter <span className="font-semibold">{email}</span> to confirm
            </label>
            <input
              id="delete-confirmation-email"
              type="email"
              required
              value={confirmationEmail}
              onChange={(event) => setConfirmationEmail(event.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
            />
            {deleteError && <p role="alert" className="mt-3 text-sm text-red-600">{deleteError}</p>}
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setDeleteDialogOpen(false)}
                disabled={deleting}
                className="rounded-lg px-4 py-2 text-sm text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={deleting || confirmationEmail.trim().toLowerCase() !== email.toLowerCase()}
                className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {deleting ? 'Deleting...' : 'Delete account'}
              </button>
            </div>
          </form>
        </div>
      )}
    </SettingsLayout>
  )
}

export default function AccountSettingsPage() {
  return (
    <AuthGate>
      {(user) => <AccountSettings user={user} />}
    </AuthGate>
  )
}
