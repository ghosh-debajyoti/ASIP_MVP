import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { authService, UserCreatePayload } from '../services/auth.service'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { UserRole, User } from '../types/user'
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
  Server,
  Cloud,
  Users,
  UserPlus,
  RefreshCw,
  CheckCircle2,
  Cpu,
  Sliders,
  X,
} from 'lucide-react'

export const Settings: React.FC = () => {
  const { user, permissions, isAuthenticated } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  // Client UI preferences (strictly interface display settings, not business data)
  const [defaultView, setDefaultView] = useState<'grid' | 'list'>(() => {
    return localStorage.getItem('cws_pref_media_view') === 'list' ? 'list' : 'grid'
  })

  // Create user modal state (Admin only — passwords managed by Firebase, never PostgreSQL)
  const [showAddUserModal, setShowAddUserModal] = useState(false)
  const [newFullName, setNewFullName] = useState('')
  const [newEmail, setNewEmail] = useState('')
  const [newRole, setNewRole] = useState<UserRole>('viewer')
  const [newOrg, setNewOrg] = useState('Centre for Wildlife Studies (CWS)')
  const [newTitle, setNewTitle] = useState('')
  const [creatingUser, setCreatingUser] = useState(false)

  // Admin-authorized server-verified Firebase account linking modal state
  const [linkingUser, setLinkingUser] = useState<User | null>(null)
  const [linkingSaving, setLinkingSaving] = useState(false)

  // Live backend health check
  const {
    data: healthData,
    isLoading: healthLoading,
    isError: healthError,
    error: healthErrObj,
    refetch: refetchHealth,
  } = useQuery({
    queryKey: ['backendHealth'],
    queryFn: () => authService.getHealth(),
  })

  // Admin workspace users list
  const isAdmin = isAuthenticated && (user?.role === 'admin' || permissions.canManageSettings)
  const {
    data: usersData,
    isLoading: usersLoading,
    isError: usersError,
    error: usersErrObj,
    refetch: refetchUsers,
  } = useQuery({
    queryKey: ['workspaceUsers'],
    queryFn: () => authService.listUsers(),
    enabled: Boolean(isAdmin),
  })

  const handleSaveViewPref = (mode: 'grid' | 'list') => {
    setDefaultView(mode)
    localStorage.setItem('cws_pref_media_view', mode)
    showToast({
      type: 'success',
      title: 'Preference Saved',
      message: `Default Media Library layout set to ${mode}.`,
    })
  }

  const handleCreateUserSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newFullName.trim() || !newEmail.trim()) return

    setCreatingUser(true)
    try {
      const payload: UserCreatePayload = {
        full_name: newFullName.trim(),
        email: newEmail.trim().toLowerCase(),
        role: newRole,
        organisation: newOrg.trim(),
        title: newTitle.trim() || undefined,
      }
      await authService.registerUser(payload)
      showToast({
        type: 'success',
        title: 'User Created',
        message: `${payload.full_name} created with role ${payload.role.toUpperCase()}.`,
      })
      setShowAddUserModal(false)
      setNewFullName('')
      setNewEmail('')
      setNewTitle('')
      queryClient.invalidateQueries({ queryKey: ['workspaceUsers'] })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'User Creation Failed',
        message: err?.message || 'Unable to create workspace user record.',
      })
    } finally {
      setCreatingUser(false)
    }
  }

  const handleLinkFirebaseSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!linkingUser) return
    setLinkingSaving(true)
    try {
      const linked = await authService.linkFirebaseAccount(linkingUser.id)
      showToast({
        type: 'success',
        title: 'Firebase Account Linked',
        message: `Linked ${linkingUser.email} to verified Firebase identity (${linked.firebase_uid ? `${linked.firebase_uid.slice(0, 12)}...` : 'verified'}).`,
      })
      setLinkingUser(null)
      refetchUsers()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Account Linking Failed',
        message: err?.message || 'Unable to verify and link Firebase account.',
      })
    } finally {
      setLinkingSaving(false)
    }
  }

  const handleRoleChange = async (target: User, role: UserRole) => {
    try {
      await authService.updateUserRole(target.id, role)
      showToast({
        type: 'success',
        title: 'Role Updated',
        message: `Updated ${target.full_name || target.name} to ${role.toUpperCase()}.`,
      })
      refetchUsers()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Role Update Failed',
        message: err?.message || 'Insufficient permissions to change role.',
      })
    }
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 mt-1">
          Application display preferences, backend & AI configuration status, storage integrations, and workspace roles.
        </p>
      </div>

      {/* 1. Application Display Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-slate-500" />
            <CardTitle>Application Preferences</CardTitle>
          </div>
          <CardDescription>Configure local browser interface defaults.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <div className="text-sm font-medium text-slate-900">Default Media Library Layout</div>
              <div className="text-xs text-slate-500">
                Choose between grid cards or compact list rows when opening Media Library.
              </div>
            </div>
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1">
              <button
                type="button"
                onClick={() => handleSaveViewPref('grid')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  defaultView === 'grid'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                Grid View
              </button>
              <button
                type="button"
                onClick={() => handleSaveViewPref('list')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  defaultView === 'list'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                List View
              </button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 2. Backend & AI Provider Configuration Status */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Server className="w-4 h-4 text-slate-500" />
              <CardTitle>Backend & AI Configuration</CardTitle>
            </div>
            <CardDescription>
              Live API health status and server-side AI provider architecture.
            </CardDescription>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => refetchHealth()}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Refresh
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          {healthLoading ? (
            <Skeleton className="h-14 rounded-xl" />
          ) : healthError ? (
            <Alert variant="error" title="Backend API unreachable">
              <div className="flex items-center justify-between gap-2">
                <span>{(healthErrObj as Error)?.message || 'Failed to query /api/health.'}</span>
                <Button variant="outline" size="sm" onClick={() => refetchHealth()}>
                  Retry
                </Button>
              </div>
            </Alert>
          ) : healthData ? (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-slate-400">API Service</div>
                <div className="font-semibold text-slate-900 mt-1 flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  <span>{healthData.app}</span>
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-slate-400">Environment</div>
                <div className="font-semibold text-slate-900 mt-1 capitalize">
                  {healthData.environment}
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-slate-400">API Version</div>
                <div className="font-semibold text-slate-900 mt-1">{healthData.version}</div>
              </div>
            </div>
          ) : null}

          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex items-start gap-3 text-xs text-slate-600">
            <Cpu className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <div className="font-semibold text-slate-800">AI Vision Processing Configuration</div>
              <p className="leading-relaxed">
                AI vision credentials and model selection (<code>AI_PROVIDER</code>,{' '}
                <code>AI_MODEL</code>, <code>GEMINI_API_KEY</code>) are managed securely on the
                backend server environment and are never exposed to client browsers. Triggering
                AI image analysis is available per asset from its Media Details view.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 3. Storage Integration (Inactive Phase Notice - zero fake connected data) */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Cloud className="w-4 h-4 text-slate-500" />
              <CardTitle>Cloud Storage Connection (Google Drive)</CardTitle>
            </div>
            <CardDescription>
              Non-destructive media indexing source configuration.
            </CardDescription>
          </div>
          <Badge variant="neutral" size="sm">
            Inactive
          </Badge>
        </CardHeader>
        <CardContent>
          <p className="text-xs text-slate-600 leading-relaxed">
            Google Drive OAuth connection management is currently inactive in the interface and
            reserved for its dedicated integration phase. Existing indexed media records remain
            discoverable in the Media Library.
          </p>
        </CardContent>
      </Card>

      {/* 4. User Management (Admin Only) */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Users className="w-4 h-4 text-slate-500" />
              <CardTitle>User & Role Management</CardTitle>
            </div>
            <CardDescription>
              Registered CWS SMART ARCHIVE workspace accounts and access roles.
            </CardDescription>
          </div>
          {isAdmin && (
            <Button
              variant="primary"
              size="sm"
              onClick={() => setShowAddUserModal(true)}
              leftIcon={<UserPlus className="w-3.5 h-3.5" />}
            >
              Create User
            </Button>
          )}
        </CardHeader>
        <CardContent>
          {!isAuthenticated ? (
            <div className="py-6 text-center text-xs text-slate-500 space-y-2">
              <p>Sign in with an administrator account to view and manage workspace users.</p>
              <Link to="/profile" className="text-cws-navy font-semibold hover:underline inline-block">
                Open Profile to Sign In
              </Link>
            </div>
          ) : !isAdmin ? (
            <div className="py-4 text-xs text-slate-500">
              User management is restricted to Administrator accounts. Your current role is{' '}
              <strong className="uppercase">{user?.role}</strong>.
            </div>
          ) : usersLoading ? (
            <div className="space-y-2">
              {[1, 2, 3].map(i => (
                <Skeleton key={i} className="h-10 rounded-lg" />
              ))}
            </div>
          ) : usersError ? (
            <Alert variant="error" title="Unable to load workspace users">
              <div className="flex items-center justify-between gap-2">
                <span>{(usersErrObj as Error)?.message || 'Failed to fetch users from backend.'}</span>
                <Button variant="outline" size="sm" onClick={() => refetchUsers()}>
                  Retry
                </Button>
              </div>
            </Alert>
          ) : !usersData?.items || usersData.items.length === 0 ? (
            <div className="py-6 text-center text-xs text-slate-400">No user accounts found.</div>
          ) : (
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                  <tr>
                    <th className="py-2.5 px-3.5">User</th>
                  <th className="py-2.5 px-3.5">Email</th>
                    <th className="py-2.5 px-3.5">Firebase Identity</th>
                    <th className="py-2.5 px-3.5">Status</th>
                    <th className="py-2.5 px-3.5 text-right">Role</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {usersData.items.map(u => (
                    <tr key={u.id} className="hover:bg-slate-50/70">
                      <td className="py-2.5 px-3.5 font-medium text-slate-900">
                        {u.full_name || u.name}
                      </td>
                      <td className="py-2.5 px-3.5 text-slate-500">{u.email}</td>
                      <td className="py-2.5 px-3.5">
                        {u.firebase_uid ? (
                          <span className="font-mono text-[11px] text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded">
                            {u.firebase_uid.slice(0, 12)}...
                          </span>
                        ) : u.is_active ? (
                          <button
                            type="button"
                            onClick={() => setLinkingUser(u)}
                            className="text-[11px] font-semibold text-cws-navy hover:underline"
                          >
                            Link Firebase Account
                          </button>
                        ) : (
                          <Badge variant="neutral" size="sm">
                            Unlinked (Inactive)
                          </Badge>
                        )}
                      </td>
                      <td className="py-2.5 px-3.5">
                        <Badge variant={u.is_active ? 'success' : 'neutral'} size="sm">
                          {u.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      </td>
                      <td className="py-2.5 px-3.5 text-right">
                        <select
                          value={u.role}
                          onChange={e => handleRoleChange(u, e.target.value as UserRole)}
                          className="text-xs font-medium bg-white border border-slate-200 rounded-lg px-2 py-1 focus:outline-none focus:border-cws-navy"
                        >
                          <option value="admin">Admin</option>
                          <option value="reviewer">Reviewer</option>
                          <option value="editor">Editor</option>
                          <option value="viewer">Viewer</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Admin Create User Modal */}
      {showAddUserModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-elevated border border-slate-200 space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <h3 className="font-semibold text-base text-slate-900">Provision Workspace User</h3>
              <button
                onClick={() => setShowAddUserModal(false)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateUserSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Full Name *</label>
                <input
                  type="text"
                  required
                  value={newFullName}
                  onChange={e => setNewFullName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Email *</label>
                <input
                  type="email"
                  required
                  value={newEmail}
                  onChange={e => setNewEmail(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Role *</label>
                  <select
                    value={newRole}
                    onChange={e => setNewRole(e.target.value as UserRole)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
                  >
                    <option value="admin">Admin</option>
                    <option value="reviewer">Reviewer</option>
                    <option value="editor">Editor</option>
                    <option value="viewer">Viewer</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Title</label>
                  <input
                    type="text"
                    value={newTitle}
                    onChange={e => setNewTitle(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                  />
                </div>
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Organisation</label>
                <input
                  type="text"
                  value={newOrg}
                  onChange={e => setNewOrg(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setShowAddUserModal(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" variant="primary" size="sm" isLoading={creatingUser}>
                  Create Record
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Admin-Authorized Server-Verified Firebase Account Linking Modal */}
      {linkingUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 backdrop-blur-xs p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-elevated border border-slate-200 space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <h3 className="font-semibold text-base text-slate-900">Link Firebase Account</h3>
              <button
                onClick={() => setLinkingUser(null)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2 text-xs text-slate-600">
              <p>
                Verify and link the Firebase Auth identity for{' '}
                <strong className="text-slate-900">{linkingUser.full_name || linkingUser.name}</strong> (
                <strong className="text-slate-900">{linkingUser.email}</strong>).
              </p>
              <p className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-[11px] leading-relaxed">
                The backend will look up the Firebase account by verified email through Firebase Admin
                SDK, confirm email ownership and verification status, and preserve the existing
                role (<strong className="uppercase">{linkingUser.role}</strong>) and records.
                Linking fails closed if backend Firebase Admin credentials are not configured.
              </p>
            </div>
            <form onSubmit={handleLinkFirebaseSubmit} className="space-y-3 text-xs">
              <div className="flex justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setLinkingUser(null)}
                >
                  Cancel
                </Button>
                <Button type="submit" variant="primary" size="sm" isLoading={linkingSaving}>
                  Verify &amp; Link Account
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
