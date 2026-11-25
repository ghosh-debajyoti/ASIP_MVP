import React, { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { authService } from '../services/auth.service'
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardDescription,
} from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'
import { Skeleton } from '../components/ui/Skeleton'
import {
  User as UserIcon,
  Mail,
  Building,
  ShieldCheck,
  Key,
  LogOut,
  Check,
  X,
  Clock,
} from 'lucide-react'

export const Profile: React.FC = () => {
  const {
    firebaseUser,
    user,
    permissions,
    isAuthLoading,
    sendPasswordReset,
    logout,
    setAuthenticatedUser,
  } = useAuth()
  const { showToast } = useToast()

  const [fullName, setFullName] = useState('')
  const [title, setTitle] = useState('')
  const [organisation, setOrganisation] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [sendingReset, setSendingReset] = useState(false)

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || user.name || '')
      setTitle(user.title || '')
      setOrganisation(user.organisation || '')
    }
  }, [user])

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fullName.trim()) return
    setSavingProfile(true)
    try {
      const res = await authService.updateProfile({
        full_name: fullName.trim(),
        title: title.trim(),
        organisation: organisation.trim(),
      })
      setAuthenticatedUser(res.user, res.permissions)
      showToast({
        type: 'success',
        title: 'Profile Updated',
        message: 'Account details saved to backend.',
      })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Could not update profile.',
      })
    } finally {
      setSavingProfile(false)
    }
  }

  const handleSendPasswordReset = async () => {
    const targetEmail = user?.email || firebaseUser?.email
    if (!targetEmail) return
    setSendingReset(true)
    try {
      await sendPasswordReset(targetEmail)
      showToast({
        type: 'success',
        title: 'Password Reset Email Sent',
        message: `Firebase sent a password reset link to ${targetEmail}.`,
      })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Reset Request Failed',
        message: err?.message || 'Could not send password reset email.',
      })
    } finally {
      setSendingReset(false)
    }
  }

  if (isAuthLoading) {
    return (
      <div className="space-y-6 max-w-3xl">
        <Skeleton className="h-8 w-44" />
        <Skeleton className="h-44 rounded-2xl" />
        <Skeleton className="h-64 rounded-2xl" />
      </div>
    )
  }

  if (!user) {
    return (
      <div className="max-w-lg py-6">
        <Alert variant="warning" title="Profile Unavailable">
          Your workspace account profile could not be loaded from the backend. Please sign out and sign in again.
        </Alert>
      </div>
    )
  }

  const displayName = user.full_name || user.name
  const initials =
    user.avatarInitials ||
    displayName
      .split(' ')
      .map(p => p[0])
      .join('')
      .slice(0, 2)
      .toUpperCase()

  const permissionItems = [
    { label: 'Edit Media Metadata', allowed: permissions.canEditMetadata },
    { label: 'Approve / Reject AI Tags', allowed: permissions.canReviewTags },
    { label: 'Manage Workspace Settings', allowed: permissions.canManageSettings },
    { label: 'Manage Users & Roles', allowed: Boolean(permissions.canManageUsers) },
  ]

  const isGoogleProvider = firebaseUser?.providerData?.some(p => p.providerId === 'google.com')

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Profile</h1>
          <p className="text-sm text-slate-500 mt-1">
            Verified Firebase identity synchronized with your CWS SMART ARCHIVE workspace role.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => logout()}
          leftIcon={<LogOut className="w-3.5 h-3.5" />}
        >
          Sign Out
        </Button>
      </div>

      {/* Account Summary Card */}
      <Card>
        <CardContent className="pt-6 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              {user.profile_image ? (
                <img
                  src={user.profile_image}
                  alt={displayName}
                  className="w-16 h-16 rounded-2xl object-cover border border-slate-200 shrink-0"
                />
              ) : (
                <div className="w-16 h-16 rounded-2xl bg-cws-navy text-white font-bold text-xl flex items-center justify-center shrink-0">
                  {initials}
                </div>
              )}
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="text-lg font-bold text-slate-900">{displayName}</h2>
                  <Badge variant="info" size="sm">
                    {user.role.toUpperCase()}
                  </Badge>
                  <Badge variant={user.email_verified ? 'success' : 'warning'} size="sm">
                    {user.email_verified ? 'Email Verified' : 'Unverified'}
                  </Badge>
                </div>
                <div className="text-xs text-slate-600 flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-slate-400" />
                  <span>{user.email}</span>
                </div>
                <div className="text-xs text-slate-500 flex items-center gap-1.5">
                  <Building className="w-3.5 h-3.5 text-slate-400" />
                  <span>{user.organisation || 'Organisation not specified'}</span>
                  {user.title && <span>• {user.title}</span>}
                </div>
              </div>
            </div>

            <Badge variant={user.is_active ? 'success' : 'neutral'} size="md">
              <ShieldCheck className="w-3.5 h-3.5 mr-1 inline" />
              {user.is_active ? 'Active Account' : 'Inactive'}
            </Badge>
          </div>

          <div className="pt-3 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs text-slate-500">
            <div>
              <span className="text-slate-400">Firebase UID: </span>
              <code className="font-mono text-[11px] text-slate-700 bg-slate-100 px-1.5 py-0.5 rounded">
                {user.firebase_uid || firebaseUser?.uid || '—'}
              </code>
            </div>
            <div className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-slate-400" />
              <span>
                Last sign-in:{' '}
                {user.last_login
                  ? new Date(user.last_login).toLocaleString()
                  : 'Current session'}
              </span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Resolved Role Permissions */}
      <Card>
        <CardHeader>
          <CardTitle>Assigned Role Permissions</CardTitle>
          <CardDescription>Enforced by FastAPI RBAC from PostgreSQL.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
            {permissionItems.map(p => (
              <div
                key={p.label}
                className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-100"
              >
                <span className="font-medium text-slate-700">{p.label}</span>
                {p.allowed ? (
                  <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                    <Check className="w-3.5 h-3.5" /> Allowed
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-slate-400">
                    <X className="w-3.5 h-3.5" /> Restricted
                  </span>
                )}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Edit Account Profile */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <UserIcon className="w-4 h-4 text-slate-500" />
            <CardTitle>Edit Workspace Details</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveProfile} className="space-y-4 text-xs max-w-lg">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={e => setFullName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Title / Role Label</label>
                <input
                  type="text"
                  value={title}
                  onChange={e => setTitle(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Organisation</label>
                <input
                  type="text"
                  value={organisation}
                  onChange={e => setOrganisation(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
              </div>
            </div>
            <Button type="submit" variant="primary" size="sm" isLoading={savingProfile}>
              Save Profile Changes
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Authentication & Password Reset (managed by Firebase) */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-slate-500" />
            <CardTitle>Authentication Security</CardTitle>
          </div>
          <CardDescription>
            Credentials and password resets are managed securely by Firebase Authentication.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-xs">
          <p className="text-slate-600">
            {isGoogleProvider
              ? 'You signed in via Google Sign-In. Manage your Google password directly in your Google Account settings.'
              : 'Request a Firebase password reset email if you need to update your sign-in password.'}
          </p>
          {!isGoogleProvider && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              isLoading={sendingReset}
              onClick={handleSendPasswordReset}
            >
              Send Password Reset Email
            </Button>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
