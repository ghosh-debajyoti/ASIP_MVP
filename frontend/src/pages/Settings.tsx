import React, { useState, useEffect } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { authService, UserCreatePayload } from '../services/auth.service'
import { driveService } from '../services/drive.service'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { UserRole, User } from '../types/user'
import { DriveFileItem } from '../types/drive'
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
  FolderOpen,
  Image as ImageIcon,
  Download,
  ExternalLink,
  LogOut,
  Shield,
} from 'lucide-react'
import { PersonalDriveBrowser } from '../components/drive/PersonalDriveBrowser'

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

  // Public Google Drive API v3 browser & import state
  const [driveFolderInput, setDriveFolderInput] = useState('')
  const [activeFolderId, setActiveFolderId] = useState<string | null>(null)
  const [driveFiles, setDriveFiles] = useState<DriveFileItem[]>([])
  const [driveNextPageToken, setDriveNextPageToken] = useState<string | undefined>(undefined)
  const [driveFolderName, setDriveFolderName] = useState<string | null>(null)
  const [driveLoading, setDriveLoading] = useState(false)
  const [driveError, setDriveError] = useState<string | null>(null)
  const [selectedDriveIds, setSelectedDriveIds] = useState<string[]>([])
  const [importingDrive, setImportingDrive] = useState(false)
  const [runCloudVisionOnImport, setRunCloudVisionOnImport] = useState(true)

  // URL search params handling for OAuth callback redirects
  const [searchParams, setSearchParams] = useSearchParams()

  // Google Drive OAuth 2.0 User Connection Query
  const {
    data: driveConnection,
    isLoading: driveConnLoading,
    refetch: refetchDriveConn,
  } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
    enabled: Boolean(isAuthenticated),
    staleTime: 0,
  })

  // Personal Google Drive Browser toggle & OAuth actions state
  const [showPersonalDrive, setShowPersonalDrive] = useState(false)
  const [connectingDrive, setConnectingDrive] = useState(false)
  const [disconnectingDrive, setDisconnectingDrive] = useState(false)

  const {
    data: driveStatus,
    isLoading: driveStatusLoading,
    refetch: refetchDriveStatus,
  } = useQuery({
    queryKey: ['driveIntegrationStatus'],
    queryFn: () => driveService.getIntegrationStatus(),
    enabled: Boolean(isAuthenticated),
  })

  // Handle URL return query params from Google OAuth redirect
  useEffect(() => {
    const connected = searchParams.get('drive_connected')
    const emailParam = searchParams.get('email')
    const errorParam = searchParams.get('drive_error')

    if (connected === 'true') {
      showToast({
        type: 'success',
        title: 'Google Drive Connected',
        message: `Your Google Drive account ${emailParam ? `(${emailParam}) ` : ''}has been successfully linked.`,
      })
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      refetchDriveConn()
      refetchDriveStatus()
      setShowPersonalDrive(true)
      const newParams = new URLSearchParams(searchParams)
      newParams.delete('drive_connected')
      newParams.delete('email')
      setSearchParams(newParams, { replace: true })
    } else if (errorParam) {
      showToast({
        type: 'error',
        title: 'Google Drive Connection Failed',
        message: `Unable to link Google Drive: ${errorParam}`,
      })
      const newParams = new URLSearchParams(searchParams)
      newParams.delete('drive_error')
      setSearchParams(newParams, { replace: true })
    }
  }, [searchParams, setSearchParams, showToast, refetchDriveConn, refetchDriveStatus])

  const { data: visionStatus } = useQuery({
    queryKey: ['cloudVisionStatus'],
    queryFn: () => driveService.getCloudVisionStatus(),
    enabled: Boolean(isAuthenticated),
  })

  const canImportDrive =
    isAuthenticated &&
    (user?.role === 'admin' || user?.role === 'editor' || user?.role === 'reviewer')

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

  const handleConnectDrive = async () => {
    setConnectingDrive(true)
    try {
      const res = await driveService.getConnectUrl({ returnTo: '/settings' })
      if (res.auth_url) {
        window.location.href = res.auth_url
      }
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Connection Error',
        message: err?.message || 'Failed to initiate Google sign-in flow.',
      })
      setConnectingDrive(false)
    }
  }

  const handleReconnectDrive = async () => {
    setConnectingDrive(true)
    try {
      const res = await driveService.reconnect({ returnTo: '/settings' })
      if (res.auth_url) {
        window.location.href = res.auth_url
      }
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Reconnection Error',
        message: err?.message || 'Failed to initiate Google reconnection.',
      })
      setConnectingDrive(false)
    }
  }

  const handleDisconnectDrive = async () => {
    if (!window.confirm('Disconnect your Google Drive account? Original files in Google Drive will remain untouched.')) return
    setDisconnectingDrive(true)
    try {
      await driveService.disconnect()
      showToast({
        type: 'success',
        title: 'Google Drive Disconnected',
        message: 'Your Google Drive account was disconnected. Original files and archive records were preserved.',
      })
      await queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      refetchDriveStatus()
      setShowPersonalDrive(false)
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Disconnect Failed',
        message: err?.message || 'Failed to disconnect Google Drive.',
      })
    } finally {
      setDisconnectingDrive(false)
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
              <div className="font-semibold text-slate-800 flex items-center gap-2 flex-wrap">
                <span>AI Vision Processing Configuration</span>
                {visionStatus && (
                  <Badge
                    variant={
                      visionStatus.gemini_configured ||
                      (visionStatus.enabled && visionStatus.api_key_configured)
                        ? 'info'
                        : 'neutral'
                    }
                    size="sm"
                  >
                    {visionStatus.ai_provider === 'gemini' ||
                    (visionStatus.gemini_configured &&
                      (!visionStatus.enabled || !visionStatus.api_key_configured))
                      ? `Gemini (${visionStatus.ai_model || 'gemini-2.5-flash'})`
                      : visionStatus.gemini_configured
                      ? 'Cloud Vision v1 + Gemini Fallback'
                      : `Provider: ${visionStatus.ai_provider}`}
                  </Badge>
                )}
              </div>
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

      {/* 3. Cloud Storage Integration (Google Drive API v3 & OAuth 2.0) */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Cloud className="w-4 h-4 text-slate-500" />
              <CardTitle>Cloud Storage Connection (Google Drive)</CardTitle>
            </div>
            <CardDescription>
              Google Drive OAuth 2.0 user storage access and API v3 public-resource indexing.
            </CardDescription>
          </div>
          {driveStatusLoading || driveConnLoading ? (
            <Badge variant="neutral" size="sm">Checking...</Badge>
          ) : driveConnection?.connected ? (
            <Badge variant="success" size="sm">OAuth Connected</Badge>
          ) : driveStatus?.api_key_configured ? (
            <Badge variant="info" size="sm">API Key Ready (Public Only)</Badge>
          ) : (
            <Badge variant="neutral" size="sm">Not Configured</Badge>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="text-slate-400">Personal Drive OAuth 2.0</div>
              <div className="font-semibold text-slate-900 mt-1">
                {driveConnection?.connected && driveConnection.google_email
                  ? `Connected (${driveConnection.google_email})`
                  : 'Not Connected'}
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="text-slate-400">Google Drive API v3 (Public Resources)</div>
              <div className="font-semibold text-slate-900 mt-1">
                {driveStatus?.api_key_configured ? 'Configured on Backend' : 'Not Configured'}
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="text-slate-400">Cloud Vision v1 Monthly Cap</div>
              <div className="font-semibold text-slate-900 mt-1">
                {visionStatus
                  ? `${visionStatus.monthly_feature_units_used} / ${visionStatus.monthly_request_limit} units`
                  : 'Checking...'}
              </div>
            </div>
          </div>

          {/* Personal Google Drive Account Card */}
          <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                {driveConnection?.profile_picture ? (
                  <img
                    src={driveConnection.profile_picture}
                    alt={driveConnection.google_email || 'Google User'}
                    className="w-10 h-10 rounded-full border border-slate-200 object-cover"
                  />
                ) : (
                  <div className="w-10 h-10 rounded-full bg-cws-navy/10 text-cws-navy flex items-center justify-center font-bold text-sm">
                    {driveConnection?.google_email ? driveConnection.google_email[0].toUpperCase() : 'G'}
                  </div>
                )}
                <div>
                  <div className="text-xs font-semibold text-slate-900 flex items-center gap-2">
                    <span>Personal Google Drive Account</span>
                    {driveConnection?.connected ? (
                      <Badge variant="success" size="sm">Active</Badge>
                    ) : driveConnection?.connection_status === 'expired' ? (
                      <Badge variant="warning" size="sm">Expired</Badge>
                    ) : (
                      <Badge variant="neutral" size="sm">Disconnected</Badge>
                    )}
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {driveConnection?.connected && driveConnection.google_email
                      ? driveConnection.google_email
                      : driveConnection?.connection_status === 'expired' && driveConnection.google_email
                      ? `Authorization expired (${driveConnection.google_email}) — please reconnect`
                      : 'No personal Google Drive connected.'}
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {driveConnection?.connected ? (
                  <>
                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      onClick={() => {
                        setShowPersonalDrive(prev => {
                          const next = !prev
                          if (next) refetchDriveConn()
                          return next
                        })
                      }}
                      leftIcon={<FolderOpen className="w-3.5 h-3.5" />}
                    >
                      {showPersonalDrive ? 'Hide File Browser' : 'Browse My Drive'}
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={handleReconnectDrive}
                      disabled={connectingDrive}
                      leftIcon={<RefreshCw className={`w-3.5 h-3.5 ${connectingDrive ? 'animate-spin' : ''}`} />}
                    >
                      Switch Account
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={handleDisconnectDrive}
                      disabled={disconnectingDrive}
                      className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                      leftIcon={<LogOut className="w-3.5 h-3.5" />}
                    >
                      {disconnectingDrive ? 'Disconnecting...' : 'Disconnect Google Drive'}
                    </Button>
                  </>
                ) : driveConnection?.connection_status === 'expired' ? (
                  <>
                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      onClick={handleReconnectDrive}
                      disabled={connectingDrive}
                      leftIcon={<RefreshCw className={`w-3.5 h-3.5 ${connectingDrive ? 'animate-spin' : ''}`} />}
                    >
                      {connectingDrive ? 'Reconnecting...' : 'Reconnect Google Drive'}
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={handleDisconnectDrive}
                      disabled={disconnectingDrive}
                      className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                      leftIcon={<LogOut className="w-3.5 h-3.5" />}
                    >
                      Disconnect
                    </Button>
                  </>
                ) : (
                  <Button
                    type="button"
                    variant="primary"
                    size="sm"
                    onClick={handleConnectDrive}
                    disabled={connectingDrive}
                    leftIcon={<Cloud className="w-3.5 h-3.5" />}
                  >
                    {connectingDrive ? 'Connecting...' : 'Connect Google Drive'}
                  </Button>
                )}
              </div>
            </div>

            <div className="text-xs text-slate-500 bg-slate-50 rounded-lg p-2.5 flex items-start gap-2 border border-slate-100">
              <Shield className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
              <div className="leading-relaxed">
                <span className="font-semibold text-slate-700">Read-Only Safety Guarantee:</span> Requests minimum read-only permissions (<code>drive.readonly</code>) to browse folders and read images for wildlife metadata indexing and Cloud Vision analysis. Original files in your Google Drive will never be modified, renamed, deleted, or relocated.
              </div>
            </div>

            {!driveStatus?.oauth_configured && !driveConnection?.connected && (
              <div className="text-xs text-amber-800 bg-amber-50 rounded-lg p-2.5 border border-amber-200">
                <span className="font-semibold">Backend Configuration Notice:</span> Google Cloud OAuth credentials (<code>GOOGLE_CLIENT_ID</code>, <code>GOOGLE_CLIENT_SECRET</code>, <code>GOOGLE_DRIVE_REDIRECT_URI</code>) must be configured in your Render backend environment before authorizing live Google accounts.
              </div>
            )}
          </div>

          {/* Personal Google Drive File Explorer */}
          {showPersonalDrive && driveConnection?.connected && (
            <PersonalDriveBrowser
              canImport={canImportDrive}
              onConnectRequested={handleConnectDrive}
              onReconnectRequested={handleReconnectDrive}
            />
          )}

          {driveStatus?.api_key_configured && (
            <div className="space-y-3 pt-2 border-t border-slate-100">
              <div className="text-xs font-semibold text-slate-800">
                Browse & Import Public Google Drive Folder (API Key Mode)
              </div>
              <form
                onSubmit={async e => {
                  e.preventDefault()
                  const fid = driveFolderInput.trim()
                  if (!fid) return
                  setDriveLoading(true)
                  setDriveError(null)
                  setSelectedDriveIds([])
                  try {
                    const res = await driveService.listPublicFolder(fid, { mimeFilter: 'image', pageSize: 25 })
                    setActiveFolderId(fid)
                    setDriveFiles(res.files)
                    setDriveNextPageToken(res.next_page_token)
                    setDriveFolderName(res.current_folder?.name || fid)
                  } catch (err: any) {
                    setDriveFiles([])
                    setDriveNextPageToken(undefined)
                    setDriveFolderName(null)
                    setDriveError(err?.message || 'Unable to access the specified Google Drive folder.')
                  } finally {
                    setDriveLoading(false)
                  }
                }}
                className="flex flex-col sm:flex-row gap-2"
              >
                <input
                  type="text"
                  value={driveFolderInput}
                  onChange={e => setDriveFolderInput(e.target.value)}
                  placeholder="Enter public Google Drive Folder ID"
                  className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
                />
                <Button
                  type="submit"
                  variant="outline"
                  size="sm"
                  disabled={driveLoading || !driveFolderInput.trim()}
                  leftIcon={<FolderOpen className="w-3.5 h-3.5" />}
                >
                  {driveLoading ? 'Loading...' : 'Browse Folder'}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => refetchDriveStatus()}
                  leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
                >
                  Status
                </Button>
              </form>

              {driveError && (
                <Alert variant="error" title="Google Drive Request Failed">
                  {driveError}
                </Alert>
              )}

              {activeFolderId && !driveError && (
                <div className="border border-slate-200 rounded-xl overflow-hidden">
                  <div className="bg-slate-50 px-3.5 py-2.5 border-b border-slate-200 flex items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-slate-700 truncate">
                      Folder: {driveFolderName || activeFolderId}
                    </span>
                    {canImportDrive && selectedDriveIds.length > 0 && (
                      <div className="flex items-center gap-3">
                        <label className="flex items-center gap-1.5 text-slate-600">
                          <input
                            type="checkbox"
                            checked={runCloudVisionOnImport}
                            onChange={e => setRunCloudVisionOnImport(e.target.checked)}
                            className="rounded border-slate-300"
                          />
                          <span>Run Cloud Vision</span>
                        </label>
                        <Button
                          type="button"
                          variant="primary"
                          size="sm"
                          disabled={importingDrive}
                          leftIcon={<Download className="w-3.5 h-3.5" />}
                          onClick={async () => {
                            setImportingDrive(true)
                            try {
                              const res = await driveService.importPublicFiles({
                                file_ids: selectedDriveIds,
                                share_to_cws: true,
                                run_cloud_vision: runCloudVisionOnImport,
                              })
                              showToast({
                                type: 'success',
                                title: 'Drive Import Complete',
                                message: res.message,
                              })
                              setSelectedDriveIds([])
                              queryClient.invalidateQueries({ queryKey: ['media'] })
                              queryClient.invalidateQueries({ queryKey: ['mediaList'] })
                              queryClient.invalidateQueries({ queryKey: ['cloudVisionStatus'] })
                              queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
                            // Refresh folder listing to reflect already_imported flags
                            const refreshed = await driveService.listPublicFolder(activeFolderId, {
                              mimeFilter: 'image',
                              pageSize: 25,
                            })
                            setDriveFiles(refreshed.files)
                            setDriveNextPageToken(refreshed.next_page_token)
                          } catch (err: any) {
                            showToast({
                              type: 'error',
                              title: 'Drive Import Failed',
                              message: err?.message || 'Failed to import selected Drive files.',
                            })
                          } finally {
                            setImportingDrive(false)
                          }
                        }}
                        >
                          {importingDrive
                            ? 'Importing...'
                            : `Import Selected (${selectedDriveIds.length})`}
                        </Button>
                      </div>
                    )}
                  </div>

                  {driveFiles.length === 0 ? (
                    <div className="p-4 text-center text-xs text-slate-400">
                      No accessible image files or subfolders found in this folder.
                    </div>
                  ) : (
                    <div className="divide-y divide-slate-100 max-h-64 overflow-y-auto">
                      {driveFiles.map(file => {
                        const isSelected = selectedDriveIds.includes(file.id)
                        return (
                          <div
                            key={file.id}
                            className="px-3.5 py-2 flex items-center justify-between gap-2 text-xs hover:bg-slate-50"
                          >
                            <div className="flex items-center gap-2.5 min-w-0">
                              {file.is_folder ? (
                                <button
                                  type="button"
                                  onClick={async () => {
                                    setDriveFolderInput(file.id)
                                    setDriveLoading(true)
                                    setDriveError(null)
                                    setSelectedDriveIds([])
                                    try {
                                      const res = await driveService.listPublicFolder(file.id, {
                                        mimeFilter: 'image',
                                        pageSize: 25,
                                      })
                                      setActiveFolderId(file.id)
                                      setDriveFiles(res.files)
                                      setDriveNextPageToken(res.next_page_token)
                                      setDriveFolderName(res.current_folder?.name || file.name)
                                    } catch (err: any) {
                                      setDriveError(err?.message || 'Unable to open subfolder.')
                                    } finally {
                                      setDriveLoading(false)
                                    }
                                  }}
                                  className="flex items-center gap-2 text-cws-navy font-medium hover:underline truncate"
                                >
                                  <FolderOpen className="w-4 h-4 shrink-0" />
                                  <span className="truncate">{file.name}</span>
                                </button>
                              ) : (
                                <>
                                  {canImportDrive && (
                                    <input
                                      type="checkbox"
                                      disabled={Boolean(file.already_imported)}
                                      checked={isSelected}
                                      onChange={e => {
                                        setSelectedDriveIds(prev =>
                                          e.target.checked
                                            ? [...prev, file.id]
                                            : prev.filter(id => id !== file.id)
                                        )
                                      }}
                                      className="rounded border-slate-300"
                                    />
                                  )}
                                  <ImageIcon className="w-4 h-4 text-slate-400 shrink-0" />
                                  <span className="truncate text-slate-800">{file.name}</span>
                                  <span className="text-[11px] text-slate-400 shrink-0">
                                    {file.mime_type}
                                  </span>
                                </>
                              )}
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                              {file.already_imported && (
                                <Badge variant="success" size="sm">Imported</Badge>
                              )}
                              {file.web_view_link && (
                                <a
                                  href={file.web_view_link}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-slate-400 hover:text-slate-700"
                                  title="Open in Google Drive"
                                >
                                  <ExternalLink className="w-3.5 h-3.5" />
                                </a>
                              )}
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  )}

                  {driveNextPageToken && (
                    <div className="p-2.5 bg-slate-50 border-t border-slate-200 text-center">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={driveLoading}
                        onClick={async () => {
                          setDriveLoading(true)
                          try {
                            const res = await driveService.listPublicFolder(activeFolderId, {
                              mimeFilter: 'image',
                              pageSize: 25,
                              pageToken: driveNextPageToken,
                            })
                            setDriveFiles(prev => [...prev, ...res.files])
                            setDriveNextPageToken(res.next_page_token)
                          } catch (err: any) {
                            setDriveError(err?.message || 'Failed to load next page.')
                          } finally {
                            setDriveLoading(false)
                          }
                        }}
                      >
                        Load More
                      </Button>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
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
