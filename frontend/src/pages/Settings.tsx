import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { driveService } from '../services/drive.service'
import { authService, UserCreatePayload } from '../services/auth.service'
import { mockStore } from '../mocks/mockStore'
import { useAuth, KNOWN_PERSONAS } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { UserRole, User } from '../types/user'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'
import {
  Cloud,
  RefreshCw,
  FolderCheck,
  Shield,
  RotateCcw,
  CheckCircle2,
  HardDrive,
  Info,
  Layers,
  Key,
  Server,
  ExternalLink,
  Users,
  UserPlus,
  Lock,
  ShieldCheck,
  Check,
  Mail,
  Building,
} from 'lucide-react'

export const Settings: React.FC = () => {
  const { user, permissions, setRole, switchUserPersona } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [mockMode, setMockModeState] = useState<boolean>(() => mockStore.getMockMode())
  const [backendHealth, setBackendHealth] = useState<{ status: string; app: string } | null>(null)
  const [testingHealth, setTestingHealth] = useState(false)

  // Password Change State
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [changingPassword, setChangingPassword] = useState(false)

  // New User Creation State
  const [showAddUserModal, setShowAddUserModal] = useState(false)
  const [newFullName, setNewFullName] = useState('')
  const [newEmail, setNewEmail] = useState('')
  const [newRole, setNewRole] = useState<UserRole>('viewer')
  const [newOrg, setNewOrg] = useState('Centre for Wildlife Studies (CWS)')
  const [newTitle, setNewTitle] = useState('')
  const [newPasswordInit, setNewPasswordInit] = useState('')
  const [creatingUser, setCreatingUser] = useState(false)
  const [createdActivationUrl, setCreatedActivationUrl] = useState<string | null>(null)

  // Fetch registered users list for User Management
  const { data: usersData, refetch: refetchUsers } = useQuery({
    queryKey: ['workspaceUsers'],
    queryFn: async () => {
      try {
        const res = await authService.listUsers()
        return res?.items && res.items.length > 0 ? res.items : KNOWN_PERSONAS
      } catch {
        return KNOWN_PERSONAS
      }
    },
  })

  const usersList: User[] = usersData || KNOWN_PERSONAS

  const handleToggleMockMode = (enabled: boolean) => {
    mockStore.setMockMode(enabled)
    setMockModeState(enabled)
    queryClient.invalidateQueries()
    showToast({
      type: 'info',
      title: enabled ? 'Demo Mock Store Activated' : 'Live FastAPI Backend Activated',
      message: enabled
        ? 'Now using local in-browser demonstration mock dataset.'
        : 'Now routing all requests to FastAPI backend at /api.',
    })
  }

  const checkBackendHealth = async () => {
    setTestingHealth(true)
    try {
      const res = await fetch('/api/health')
      if (res.ok) {
        const json = await res.json()
        setBackendHealth(json)
        showToast({
          type: 'success',
          title: 'FastAPI Backend Connected',
          message: `${json.app} (${json.environment}) responded successfully.`,
        })
      } else {
        throw new Error(`HTTP ${res.status}`)
      }
    } catch {
      showToast({
        type: 'error',
        title: 'Backend Unreachable',
        message: 'Could not connect to FastAPI server on /api/health. Start backend with uvicorn.',
      })
    } finally {
      setTestingHealth(false)
    }
  }

  const { data: syncStatus, isLoading: syncLoading } = useQuery({
    queryKey: ['driveSyncStatus'],
    queryFn: () => driveService.getSyncStatus(),
  })

  const syncMutation = useMutation({
    mutationFn: () => driveService.triggerSync(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['driveSyncStatus'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['activity'] })
      showToast({
        type: 'success',
        title: 'Google Drive Synchronised',
        message: 'Scanned CWS archive. Separate metadata index updated.',
      })
    },
  })

  const handleResetData = () => {
    if (confirm('Reset all demonstration data to default state? Custom edits will be re-seeded.')) {
      mockStore.resetToDefaults()
      queryClient.invalidateQueries()
      showToast({
        type: 'info',
        title: 'Demo Data Reset',
        message: 'All media, facts, and activity records restored to original demonstration baseline.',
      })
    }
  }

  // Handle Password Change Submit
  const handleChangePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newPassword || newPassword.length < 6) {
      showToast({
        type: 'error',
        title: 'Password Too Short',
        message: 'New password must be at least 6 characters.',
      })
      return
    }
    if (newPassword !== confirmPassword) {
      showToast({
        type: 'error',
        title: 'Passwords Do Not Match',
        message: 'Please ensure new password and confirmation match.',
      })
      return
    }

    setChangingPassword(true)
    try {
      const res = await authService.changePassword(currentPassword, newPassword)
      showToast({
        type: 'success',
        title: 'Password Updated',
        message: res.message || 'Account password changed successfully.',
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Password Change Failed',
        message: err?.message || 'Unable to update password. Please check your current password.',
      })
    } finally {
      setChangingPassword(false)
    }
  }

  // Handle User Registration / Invite Submit
  const handleCreateUserSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newFullName.trim() || !newEmail.trim()) {
      showToast({
        type: 'error',
        title: 'Missing Fields',
        message: 'Please provide full name and valid email address.',
      })
      return
    }

    setCreatingUser(true)
    setCreatedActivationUrl(null)
    try {
      const payload: UserCreatePayload = {
        full_name: newFullName.trim(),
        email: newEmail.trim().toLowerCase(),
        role: newRole,
        organisation: newOrg.trim(),
        title: newTitle.trim() || undefined,
        password: newPasswordInit.trim() || undefined,
      }

      const res = await authService.registerUser(payload)
      showToast({
        type: 'success',
        title: 'Account Created',
        message: `${payload.full_name} registered as ${payload.role.toUpperCase()} in CWS SMART ARCHIVE.`,
      })

      if (res.activation_url) {
        setCreatedActivationUrl(res.activation_url)
      } else {
        setShowAddUserModal(false)
        setNewFullName('')
        setNewEmail('')
        setNewTitle('')
        setNewPasswordInit('')
      }
      refetchUsers()
      queryClient.invalidateQueries({ queryKey: ['workspaceUsers'] })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Registration Failed',
        message: err?.message || 'Failed to create user account.',
      })
    } finally {
      setCreatingUser(false)
    }
  }

  // Handle Role Change by Admin
  const handleRoleChange = async (targetUser: User, role: UserRole) => {
    try {
      await authService.updateUserRole(targetUser.id, role)
      showToast({
        type: 'success',
        title: 'Role Updated',
        message: `${targetUser.name}'s role updated to ${role.toUpperCase()}.`,
      })
      refetchUsers()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Insufficient permissions to update role.',
      })
    }
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-cws-navy tracking-tight">Application Settings</h1>
        <p className="text-sm text-cws-text-secondary mt-1">
          Manage user profiles, administrator permissions, Google Drive integration, and data index health.
        </p>
      </div>

      {/* User Profile Card */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>User Profile & Workspace Account</CardTitle>
              <CardDescription>
                Currently authenticated administrator profile and workspace permissions.
              </CardDescription>
            </div>
            <Badge variant="success" size="sm">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5 inline-block" />
              Active Account
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-2xl bg-cws-navy text-white font-bold text-xl flex items-center justify-center shadow-subtle shrink-0">
                {user.avatarInitials}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-lg font-bold text-cws-navy">{user.name}</h3>
                  <Badge variant="info" size="sm">
                    {user.role.toUpperCase()}
                  </Badge>
                </div>
                <div className="flex flex-col gap-0.5 mt-1 text-xs text-cws-text-secondary">
                  <span className="flex items-center gap-1.5 font-medium text-slate-700">
                    <Mail className="w-3.5 h-3.5 text-slate-400" />
                    {user.email}
                  </span>
                  <span className="flex items-center gap-1.5 text-slate-500">
                    <Building className="w-3.5 h-3.5 text-slate-400" />
                    {user.organisation || 'Centre for Wildlife Studies (CWS)'}
                  </span>
                  {user.title && <span className="text-slate-400 italic">{user.title}</span>}
                </div>
              </div>
            </div>

            <div className="flex sm:flex-col items-center sm:items-end gap-1.5 text-xs text-slate-500">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Access Status</span>
              <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                Active & Verified
              </span>
            </div>
          </div>

          {/* Quick Persona Switcher for Evaluation */}
          <div className="pt-2 border-t border-cws-borderSubtle space-y-2">
            <label className="text-xs font-bold text-cws-navy uppercase tracking-wider block">
              Switch Persona for Evaluation & Testing:
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {(['admin', 'reviewer', 'editor', 'viewer'] as UserRole[]).map(r => (
                <button
                  key={r}
                  onClick={() => {
                    setRole(r)
                    showToast({
                      type: 'info',
                      title: 'Role Switched',
                      message: `Now acting as ${r.toUpperCase()}`,
                    })
                  }}
                  className={`p-2.5 rounded-xl border text-xs font-semibold text-center capitalize transition-all ${
                    user.role === r
                      ? 'bg-cws-navy text-white border-cws-navy shadow-xs'
                      : 'bg-white border-cws-border text-slate-700 hover:border-cws-navy-300'
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Account Security & Password Management */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Lock className="w-5 h-5 text-cws-navy" />
            <CardTitle>Account Security & Password</CardTitle>
          </div>
          <CardDescription>
            Change your account password securely using cryptographically salted PBKDF2 hashing.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleChangePasswordSubmit} className="space-y-4 max-w-lg">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Current Password</label>
              <input
                type="password"
                value={currentPassword}
                onChange={e => setCurrentPassword(e.target.value)}
                placeholder="Enter current password (if configured)"
                className="w-full text-xs px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">New Password</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={e => setNewPassword(e.target.value)}
                  placeholder="At least 6 characters"
                  className="w-full text-xs px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Confirm New Password</label>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={e => setConfirmPassword(e.target.value)}
                  placeholder="Repeat new password"
                  className="w-full text-xs px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
                  required
                />
              </div>
            </div>
            <Button
              type="submit"
              variant="primary"
              size="sm"
              isLoading={changingPassword}
              leftIcon={<Key className="w-3.5 h-3.5" />}
            >
              Update Password
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* User Management Section (Admin Only) */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Users className="w-5 h-5 text-cws-green" />
              <CardTitle>User Management & Permissions</CardTitle>
            </div>
            <CardDescription>
              Registered accounts and role-based permissions in the CWS SMART ARCHIVE organisation.
            </CardDescription>
          </div>
          {permissions.canManageSettings && (
            <Button
              variant="primary"
              size="sm"
              onClick={() => setShowAddUserModal(true)}
              leftIcon={<UserPlus className="w-3.5 h-3.5" />}
            >
              Create User Account
            </Button>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-3.5">User</th>
                  <th className="py-2.5 px-3.5">Email</th>
                  <th className="py-2.5 px-3.5">Role</th>
                  <th className="py-2.5 px-3.5">Organisation</th>
                  <th className="py-2.5 px-3.5">Status</th>
                  {permissions.canManageSettings && <th className="py-2.5 px-3.5 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {usersList.map(u => (
                  <tr key={u.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-2.5 px-3.5 font-bold text-slate-900 flex items-center gap-2">
                      <span className="w-6 h-6 rounded-full bg-cws-navy text-white text-[10px] font-bold flex items-center justify-center shrink-0">
                        {u.avatarInitials || u.name?.slice(0, 2).toUpperCase()}
                      </span>
                      <span>{u.name}</span>
                    </td>
                    <td className="py-2.5 px-3.5 text-slate-600">{u.email}</td>
                    <td className="py-2.5 px-3.5">
                      <Badge
                        variant={
                          u.role === 'admin'
                            ? 'info'
                            : u.role === 'reviewer'
                            ? 'warning'
                            : u.role === 'editor'
                            ? 'neutral'
                            : 'neutral'
                        }
                        size="sm"
                      >
                        {u.role.toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-2.5 px-3.5 text-slate-500">{u.organisation || 'Centre for Wildlife Studies (CWS)'}</td>
                    <td className="py-2.5 px-3.5">
                      <span className="inline-flex items-center gap-1 text-[11px] text-emerald-700 font-semibold bg-emerald-50 px-2 py-0.5 rounded-full">
                        <Check className="w-3 h-3 text-emerald-600" />
                        Active
                      </span>
                    </td>
                    {permissions.canManageSettings && (
                      <td className="py-2.5 px-3.5 text-right">
                        <select
                          value={u.role}
                          onChange={e => handleRoleChange(u, e.target.value as UserRole)}
                          className="text-[11px] font-semibold bg-white border border-slate-200 rounded-lg px-2 py-1 focus:outline-none focus:border-cws-navy"
                        >
                          <option value="admin">Admin</option>
                          <option value="reviewer">Reviewer</option>
                          <option value="editor">Editor</option>
                          <option value="viewer">Viewer</option>
                        </select>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Modal / Form for Account Creation */}
      {showAddUserModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 animate-in fade-in duration-150">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-elevated border border-slate-200 space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <h3 className="font-bold text-base text-cws-navy flex items-center gap-2">
                <UserPlus className="w-5 h-5 text-cws-green" />
                <span>Create User Account</span>
              </h3>
              <button
                onClick={() => {
                  setShowAddUserModal(false)
                  setCreatedActivationUrl(null)
                }}
                className="text-slate-400 hover:text-slate-600 text-sm font-bold"
              >
                ✕
              </button>
            </div>

            {createdActivationUrl ? (
              <div className="space-y-3 py-2">
                <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-900 space-y-2">
                  <div className="font-bold flex items-center gap-1.5 text-emerald-800">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>Account Successfully Created!</span>
                  </div>
                  <p>
                    Provide this secure activation link to the user to complete password configuration:
                  </p>
                  <div className="p-2 bg-white rounded border border-emerald-300 font-mono text-[11px] break-all select-all">
                    {window.location.origin}{createdActivationUrl}
                  </div>
                </div>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => {
                    setShowAddUserModal(false)
                    setCreatedActivationUrl(null)
                    setNewFullName('')
                    setNewEmail('')
                    setNewTitle('')
                    setNewPasswordInit('')
                  }}
                  className="w-full"
                >
                  Done
                </Button>
              </div>
            ) : (
              <form onSubmit={handleCreateUserSubmit} className="space-y-3 text-xs">
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Full Name *</label>
                  <input
                    type="text"
                    required
                    value={newFullName}
                    onChange={e => setNewFullName(e.target.value)}
                    placeholder="e.g. Debajyoti Ghosh"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-700 mb-1">Email Address *</label>
                  <input
                    type="email"
                    required
                    value={newEmail}
                    onChange={e => setNewEmail(e.target.value)}
                    placeholder="e.g. user@cwsindia.org"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Role *</label>
                    <select
                      value={newRole}
                      onChange={e => setNewRole(e.target.value as UserRole)}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy bg-white font-medium"
                    >
                      <option value="admin">Admin</option>
                      <option value="reviewer">Reviewer</option>
                      <option value="editor">Editor</option>
                      <option value="viewer">Viewer</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Title / Designation</label>
                    <input
                      type="text"
                      value={newTitle}
                      onChange={e => setNewTitle(e.target.value)}
                      placeholder="e.g. Administrator"
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-bold text-slate-700 mb-1">Organisation</label>
                  <input
                    type="text"
                    value={newOrg}
                    onChange={e => setNewOrg(e.target.value)}
                    placeholder="Centre for Wildlife Studies (CWS)"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-700 mb-1">
                    Initial Password (Optional)
                  </label>
                  <input
                    type="password"
                    value={newPasswordInit}
                    onChange={e => setNewPasswordInit(e.target.value)}
                    placeholder="Leave blank to generate an activation link"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                  />
                  <span className="text-[10px] text-slate-400 mt-0.5 block">
                    If left blank, a one-time password setup invitation link will be generated.
                  </span>
                </div>

                <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setShowAddUserModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    isLoading={creatingUser}
                    leftIcon={<UserPlus className="w-3.5 h-3.5" />}
                  >
                    Create Account
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Google Drive Integration Panel */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Cloud className="w-5 h-5 text-cws-green" />
              <CardTitle>Google Drive Integration</CardTitle>
            </div>
            <CardDescription>
              Connects to CWS archive in Google Drive and maintains an index layer without moving original files.
            </CardDescription>
          </div>
          <Badge variant={syncStatus?.connected ? 'success' : 'neutral'}>
            {syncStatus?.connected ? 'Drive Connected' : 'Disconnected'}
          </Badge>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border">
              <span className="text-cws-text-muted block text-[11px]">Connected Google Account</span>
              <span className="font-semibold text-cws-navy truncate block mt-0.5">
                {syncStatus?.account_email || 'debajyoti0607@gmail.com'}
              </span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border">
              <span className="text-cws-text-muted block text-[11px]">Target Storage Folder</span>
              <span className="font-semibold text-cws-navy truncate block mt-0.5">
                {syncStatus?.target_folder_name || 'CWS Master Wildlife Archive'}
              </span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border">
              <span className="text-cws-text-muted block text-[11px]">Last Synchronised</span>
              <span className="font-semibold text-cws-navy block mt-0.5">
                {syncStatus?.last_sync_timestamp
                  ? new Date(syncStatus.last_sync_timestamp).toLocaleDateString('en-GB', {
                      day: 'numeric',
                      month: 'short',
                      year: 'numeric',
                    })
                  : '12 Apr 2024'}
              </span>
            </div>
          </div>

          <Alert variant="info" title="Non-Destructive Storage Guarantee">
            CWS SMART ARCHIVE is purely an indexing and discoverability platform. It creates metadata,
            searchable records, and references. It never automatically moves, renames, edits, or
            deletes original CWS files.
          </Alert>

          <div className="pt-2 flex justify-end">
            <a
              href="/drive"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cws-navy text-white text-xs font-semibold hover:bg-cws-navy-900 transition-colors shadow-xs"
            >
              <span>Manage & Browse Google Drive</span>
              <ExternalLink className="w-3.5 h-3.5 text-cws-yellow" />
            </a>
          </div>
        </CardContent>
        <CardFooter className="flex items-center justify-between">
          <span className="text-xs text-cws-text-muted">
            Manual synchronisation triggers a delta scan over authorized Drive folders.
          </span>
          <Button
            variant="primary"
            size="sm"
            isLoading={syncMutation.isPending}
            onClick={() => syncMutation.mutate()}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            {syncMutation.isPending ? 'Syncing Drive Index...' : 'Sync Drive Index Now'}
          </Button>
        </CardFooter>
      </Card>

      {/* Demonstration Data & Diagnostics */}
      <Card>
        <CardHeader>
          <CardTitle>Demonstration Mode & Environment Diagnostics</CardTitle>
          <CardDescription>
            Configuration controls for development and evaluation.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-xs">
          <div className="p-4 bg-slate-50 rounded-xl border border-cws-border space-y-2">
            <h4 className="font-bold text-cws-navy flex items-center gap-1.5">
              <Layers className="w-4 h-4 text-slate-500" />
              <span>Demonstration Data Reset</span>
            </h4>
            <p className="text-cws-text-secondary leading-relaxed">
              If you have added test facts, approved tags, or modified media during workflow
              testing, you can reset the in-browser database back to the realistic demonstration
              baseline.
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={handleResetData}
              leftIcon={<RotateCcw className="w-3.5 h-3.5 text-rose-600" />}
            >
              Reset All Demo Data
            </Button>
          </div>

          <div className="p-4 bg-slate-50 rounded-xl border border-cws-border space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <h4 className="font-bold text-cws-navy flex items-center gap-1.5">
                <Server className="w-4 h-4 text-slate-500" />
                <span>Backend Connection & Data Source</span>
              </h4>
              <Badge variant={mockMode ? 'warning' : 'success'} size="sm">
                {mockMode ? 'Demo Mock Store Active' : 'Live FastAPI Backend Active'}
              </Badge>
            </div>
            <p className="text-cws-text-secondary leading-relaxed">
              Toggle between the built-in demonstration mock store and the live Python FastAPI metadata archive server running on <code className="bg-slate-200 px-1 py-0.5 rounded font-mono">http://localhost:8000</code>.
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Button
                variant={mockMode ? 'primary' : 'outline'}
                size="sm"
                onClick={() => handleToggleMockMode(true)}
              >
                Use Demo Mock Store
              </Button>
              <Button
                variant={!mockMode ? 'primary' : 'outline'}
                size="sm"
                onClick={() => handleToggleMockMode(false)}
              >
                Use Live FastAPI Backend
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={checkBackendHealth}
                isLoading={testingHealth}
                leftIcon={<RefreshCw className="w-3.5 h-3.5 text-cws-green" />}
              >
                Test /api/health
              </Button>
            </div>
            {backendHealth && (
              <div className="p-2.5 bg-emerald-50 border border-emerald-200 rounded-lg text-emerald-800 text-[11px] flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
                <span>Backend OK: <strong>{backendHealth.app}</strong> (Status: {backendHealth.status})</span>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Application Information */}
      <div className="text-center text-xs text-cws-text-muted space-y-1 pb-4">
        <p className="font-semibold text-slate-600">
          CWS SMART ARCHIVE — Drive-Connected Intelligent Media & Information Discovery Platform
        </p>
        <p>Built for Centre for Wildlife Studies (CWS) • Version 1.0.0-MVP</p>
      </div>
    </div>
  )
}
