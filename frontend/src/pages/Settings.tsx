import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  HardDrive,
  Cloud,
  Sparkles,
  Sliders,
  Search,
  User,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Lock,
  Key,
  Layers,
  Users,
  Shield,
  Tag,
  Building,
  Mail,
  ExternalLink,
  Plus,
} from 'lucide-react'
import { driveService } from '../services/drive.service'
import { authService, UserCreatePayload } from '../services/auth.service'
import { useAuth, KNOWN_PERSONAS } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { UserRole, User as UserType } from '../types/user'
import { AI_CATEGORIES, AICategory } from '../types/media'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'

type SettingsTab = 'storage' | 'ai' | 'categories' | 'search' | 'account'

export const Settings: React.FC = () => {
  const { user, permissions, switchUserPersona } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [activeTab, setActiveTab] = useState<SettingsTab>('storage')

  // AI Classification Preferences
  const [minConfidence, setMinConfidence] = useState(80)
  const [multiLabelEnabled, setMultiLabelEnabled] = useState(true)
  const [detectObjectsEnabled, setDetectObjectsEnabled] = useState(true)
  const [autoDescriptionEnabled, setAutoDescriptionEnabled] = useState(true)
  const [syncInterval, setSyncInterval] = useState('daily')

  // Search Preferences
  const [defaultSearchMode, setDefaultSearchMode] = useState<'keyword' | 'visual' | 'nlp'>('keyword')
  const [defaultGalleryView, setDefaultGalleryView] = useState<'grid' | 'masonry' | 'list'>('grid')
  const [includeUnclassifiedInSearch, setIncludeUnclassifiedInSearch] = useState(true)

  // Password State
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isChangingPassword, setIsChangingPassword] = useState(false)

  // User Management State (Admin)
  const [showAddUserModal, setShowAddUserModal] = useState(false)
  const [newFullName, setNewFullName] = useState('')
  const [newEmail, setNewEmail] = useState('')
  const [newRole, setNewRole] = useState<UserRole>('viewer')
  const [newOrg, setNewOrg] = useState('Centre for Wildlife Studies (CWS)')
  const [newTitle, setNewTitle] = useState('')
  const [newPasswordInit, setNewPasswordInit] = useState('')
  const [creatingUser, setCreatingUser] = useState(false)

  // Query Drive & Box connections
  const { data: driveConn, isLoading: driveLoading } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
  })

  const { data: boxConn, isLoading: boxLoading } = useQuery({
    queryKey: ['boxConnection'],
    queryFn: () => driveService.getBoxConnection(),
  })

  // Query workspace users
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

  const usersList: UserType[] = usersData || KNOWN_PERSONAS

  // Drive Mutations
  const driveConnectMutation = useMutation({
    mutationFn: (email: string) => driveService.connect(email),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Google Drive Connected',
        message: `Successfully connected ${data.connected_email}`,
      })
    },
  })

  const driveDisconnectMutation = useMutation({
    mutationFn: () => driveService.disconnect(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'info',
        title: 'Google Drive Disconnected',
        message: 'Google Drive storage unlinked.',
      })
    },
  })

  const driveSyncMutation = useMutation({
    mutationFn: () => driveService.triggerSync(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['activity'] })
      showToast({
        type: 'success',
        title: 'Google Drive Synchronized',
        message: 'Metadata index updated from connected Google Drive.',
      })
    },
  })

  // Box Mutations
  const boxConnectMutation = useMutation({
    mutationFn: (email: string) => driveService.connectBox(email),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['boxConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Box Cloud Connected',
        message: `Successfully connected ${data.connected_email}`,
      })
    },
  })

  const boxDisconnectMutation = useMutation({
    mutationFn: () => driveService.disconnectBox(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['boxConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'info',
        title: 'Box Cloud Disconnected',
        message: 'Box storage unlinked.',
      })
    },
  })

  // Password Handler
  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!currentPassword || !newPassword) {
      showToast({
        type: 'error',
        title: 'Error',
        message: 'Please provide current and new password.',
      })
      return
    }
    if (newPassword.length < 8) {
      showToast({
        type: 'error',
        title: 'Weak Password',
        message: 'New password must be at least 8 characters.',
      })
      return
    }
    if (newPassword !== confirmPassword) {
      showToast({
        type: 'error',
        title: 'Mismatch',
        message: 'Passwords do not match.',
      })
      return
    }

    setIsChangingPassword(true)
    try {
      await authService.changePassword(currentPassword, newPassword)
      showToast({
        type: 'success',
        title: 'Password Changed',
        message: 'Your account password has been updated.',
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Failed',
        message: err?.message || 'Could not update password.',
      })
    } finally {
      setIsChangingPassword(false)
    }
  }

  // Create User Handler
  const handleCreateUserSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newFullName.trim() || !newEmail.trim()) {
      showToast({
        type: 'error',
        title: 'Missing Fields',
        message: 'Please enter full name and email.',
      })
      return
    }
    setCreatingUser(true)
    try {
      const payload: UserCreatePayload = {
        full_name: newFullName.trim(),
        email: newEmail.trim().toLowerCase(),
        role: newRole,
        organisation: newOrg.trim(),
        title: newTitle.trim() || undefined,
        password: newPasswordInit.trim() || undefined,
      }
      await authService.registerUser(payload)
      showToast({
        type: 'success',
        title: 'User Registered',
        message: `Registered ${payload.full_name} (${payload.role.toUpperCase()})`,
      })
      setShowAddUserModal(false)
      setNewFullName('')
      setNewEmail('')
      setNewTitle('')
      setNewPasswordInit('')
      refetchUsers()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Registration Error',
        message: err?.message || 'Failed to create user.',
      })
    } finally {
      setCreatingUser(false)
    }
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5">
          <Sliders className="w-6 h-6 text-indigo-600" />
          <span>Platform Settings</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          Manage cloud storage connections, AI classification rules, taxonomy categories, and system preferences.
        </p>
      </div>

      {/* Settings Tab Navigation */}
      <div className="flex items-center gap-1.5 border-b border-slate-200 overflow-x-auto pb-px">
        <button
          onClick={() => setActiveTab('storage')}
          className={`px-4 py-2.5 text-xs font-semibold rounded-t-lg transition-colors border-b-2 flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'storage'
              ? 'border-indigo-600 text-indigo-600 bg-white'
              : 'border-transparent text-slate-500 hover:text-slate-900'
          }`}
        >
          <HardDrive className="w-4 h-4" />
          <span>Connected Storage</span>
        </button>

        <button
          onClick={() => setActiveTab('ai')}
          className={`px-4 py-2.5 text-xs font-semibold rounded-t-lg transition-colors border-b-2 flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'ai'
              ? 'border-indigo-600 text-indigo-600 bg-white'
              : 'border-transparent text-slate-500 hover:text-slate-900'
          }`}
        >
          <Sparkles className="w-4 h-4" />
          <span>AI Classification</span>
        </button>

        <button
          onClick={() => setActiveTab('categories')}
          className={`px-4 py-2.5 text-xs font-semibold rounded-t-lg transition-colors border-b-2 flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'categories'
              ? 'border-indigo-600 text-indigo-600 bg-white'
              : 'border-transparent text-slate-500 hover:text-slate-900'
          }`}
        >
          <Tag className="w-4 h-4" />
          <span>Categories</span>
        </button>

        <button
          onClick={() => setActiveTab('search')}
          className={`px-4 py-2.5 text-xs font-semibold rounded-t-lg transition-colors border-b-2 flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'search'
              ? 'border-indigo-600 text-indigo-600 bg-white'
              : 'border-transparent text-slate-500 hover:text-slate-900'
          }`}
        >
          <Search className="w-4 h-4" />
          <span>Search Preferences</span>
        </button>

        <button
          onClick={() => setActiveTab('account')}
          className={`px-4 py-2.5 text-xs font-semibold rounded-t-lg transition-colors border-b-2 flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'account'
              ? 'border-indigo-600 text-indigo-600 bg-white'
              : 'border-transparent text-slate-500 hover:text-slate-900'
          }`}
        >
          <User className="w-4 h-4" />
          <span>Account & Users</span>
        </button>
      </div>

      {/* TAB 1: Connected Storage (Google Drive & Box) */}
      {activeTab === 'storage' && (
        <div className="space-y-6">
          {/* Google Drive Connection */}
          <Card className="border border-slate-200 shadow-xs bg-white">
            <CardHeader className="p-5 pb-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-200 flex items-center justify-center text-blue-600">
                    <HardDrive className="w-5 h-5" />
                  </div>
                  <div>
                    <CardTitle className="text-base text-slate-900">Google Drive Connection</CardTitle>
                    <CardDescription className="text-xs text-slate-500">
                      Multi-user OAuth 2.0 indexing layer. Original files remain safely in Google Drive.
                    </CardDescription>
                  </div>
                </div>
                {driveConn?.connected ? (
                  <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
                    Active Connection
                  </Badge>
                ) : (
                  <Badge variant="neutral" size="sm">
                    Disconnected
                  </Badge>
                )}
              </div>
            </CardHeader>

            <CardContent className="p-5 pt-2 space-y-4">
              <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/80 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Connected Account</span>
                  <p className="font-bold text-slate-800 mt-0.5 truncate">
                    {driveConn?.connected ? driveConn.google_email || user.email : 'No account linked'}
                  </p>
                </div>
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Indexing Mode</span>
                  <p className="font-medium text-slate-700 mt-0.5">Read-Only Non-Destructive</p>
                </div>
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Last Synchronized</span>
                  <p className="font-medium text-slate-700 mt-0.5">
                    {driveConn?.last_synced_at ? new Date(driveConn.last_synced_at).toLocaleString() : 'Never'}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="text-xs text-slate-500">
                  {driveConn?.connected
                    ? 'Connected with full authorization to index media metadata.'
                    : 'Click connect to authorize your Google account.'}
                </div>

                <div className="flex items-center gap-2">
                  {driveConn?.connected ? (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={driveSyncMutation.isPending}
                        onClick={() => driveSyncMutation.mutate()}
                        className="text-xs"
                        leftIcon={<RefreshCw className={`w-3.5 h-3.5 ${driveSyncMutation.isPending ? 'animate-spin' : ''}`} />}
                      >
                        {driveSyncMutation.isPending ? 'Syncing...' : 'Sync Now'}
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={driveDisconnectMutation.isPending}
                        onClick={() => driveDisconnectMutation.mutate()}
                        className="text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50 border-rose-200"
                      >
                        Disconnect
                      </Button>
                    </>
                  ) : (
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={driveConnectMutation.isPending}
                      onClick={() => driveConnectMutation.mutate(user.email)}
                      className="text-xs bg-blue-600 hover:bg-blue-700"
                      leftIcon={<HardDrive className="w-3.5 h-3.5" />}
                    >
                      Connect Google Drive
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Box Cloud Storage Connection */}
          <Card className="border border-slate-200 shadow-xs bg-white">
            <CardHeader className="p-5 pb-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-sky-50 border border-sky-200 flex items-center justify-center text-sky-600">
                    <Cloud className="w-5 h-5" />
                  </div>
                  <div>
                    <CardTitle className="text-base text-slate-900">Box Cloud Connection</CardTitle>
                    <CardDescription className="text-xs text-slate-500">
                      Enterprise Box cloud storage connection for automated visual categorization.
                    </CardDescription>
                  </div>
                </div>
                {boxConn?.connected ? (
                  <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
                    Active Connection
                  </Badge>
                ) : (
                  <Badge variant="neutral" size="sm">
                    Disconnected
                  </Badge>
                )}
              </div>
            </CardHeader>

            <CardContent className="p-5 pt-2 space-y-4">
              <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/80 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Connected Account</span>
                  <p className="font-bold text-slate-800 mt-0.5 truncate">
                    {boxConn?.connected ? boxConn.box_email || user.email : 'No Box account linked'}
                  </p>
                </div>
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Indexing Mode</span>
                  <p className="font-medium text-slate-700 mt-0.5">Read-Only Non-Destructive</p>
                </div>
                <div>
                  <span className="text-slate-400 font-semibold uppercase text-[10px]">Last Synchronized</span>
                  <p className="font-medium text-slate-700 mt-0.5">
                    {boxConn?.last_synced_at ? new Date(boxConn.last_synced_at).toLocaleString() : 'Never'}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="text-xs text-slate-500">
                  {boxConn?.connected
                    ? 'Connected with Box Enterprise tokens for asset classification.'
                    : 'Connect your corporate or personal Box account.'}
                </div>

                <div className="flex items-center gap-2">
                  {boxConn?.connected ? (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={boxDisconnectMutation.isPending}
                      onClick={() => boxDisconnectMutation.mutate()}
                      className="text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50 border-rose-200"
                    >
                      Disconnect
                    </Button>
                  ) : (
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={boxConnectMutation.isPending}
                      onClick={() => boxConnectMutation.mutate(user.email)}
                      className="text-xs bg-sky-600 hover:bg-sky-700"
                      leftIcon={<Cloud className="w-3.5 h-3.5" />}
                    >
                      Connect Box
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 2: AI Classification Preferences */}
      {activeTab === 'ai' && (
        <Card className="border border-slate-200 shadow-xs bg-white">
          <CardHeader className="p-5 pb-3">
            <CardTitle className="text-base text-slate-900 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <span>AI Classification Rules & Automation</span>
            </CardTitle>
            <CardDescription className="text-xs text-slate-500">
              Configure automated visual categorization, confidence cutoffs, and feature extraction.
            </CardDescription>
          </CardHeader>

          <CardContent className="p-5 pt-2 space-y-5 text-xs">
            {/* Minimum Confidence Slider */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="font-semibold text-slate-800">
                  Minimum AI Confidence Threshold
                </label>
                <span className="font-bold text-indigo-600 text-sm">{minConfidence}%</span>
              </div>
              <input
                type="range"
                min="50"
                max="98"
                step="2"
                value={minConfidence}
                onChange={e => setMinConfidence(Number(e.target.value))}
                className="w-full accent-indigo-600 cursor-pointer"
              />
              <p className="text-[11px] text-slate-400">
                Visual classifications with confidence scores below this threshold require manual verification.
              </p>
            </div>

            {/* Toggle Multi-label classification */}
            <div className="flex items-center justify-between py-2 border-t border-slate-100">
              <div>
                <span className="font-semibold text-slate-800 block">Multi-Category Classification</span>
                <span className="text-[11px] text-slate-400">
                  Allow an image to belong to multiple categories (e.g. Nature & Wildlife + Research Friendly).
                </span>
              </div>
              <input
                type="checkbox"
                checked={multiLabelEnabled}
                onChange={e => setMultiLabelEnabled(e.target.checked)}
                className="w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>

            {/* Auto Object Detection */}
            <div className="flex items-center justify-between py-2 border-t border-slate-100">
              <div>
                <span className="font-semibold text-slate-800 block">Visual Object Detection</span>
                <span className="text-[11px] text-slate-400">
                  Identify wildlife species, terrain, habitat, flora, and equipment automatically.
                </span>
              </div>
              <input
                type="checkbox"
                checked={detectObjectsEnabled}
                onChange={e => setDetectObjectsEnabled(e.target.checked)}
                className="w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>

            {/* Auto-generate descriptions */}
            <div className="flex items-center justify-between py-2 border-t border-slate-100">
              <div>
                <span className="font-semibold text-slate-800 block">Auto-generate Visual Summaries</span>
                <span className="text-[11px] text-slate-400">
                  Synthesize natural language descriptions of visual content for semantic discovery.
                </span>
              </div>
              <input
                type="checkbox"
                checked={autoDescriptionEnabled}
                onChange={e => setAutoDescriptionEnabled(e.target.checked)}
                className="w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>

            {/* Auto Sync Frequency */}
            <div className="py-2 border-t border-slate-100 space-y-1.5">
              <label className="font-semibold text-slate-800 block">
                Automatic Storage Scan Schedule
              </label>
              <select
                value={syncInterval}
                onChange={e => setSyncInterval(e.target.value)}
                className="w-full sm:w-64 px-3 py-2 text-xs rounded-lg border border-slate-200 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="realtime">Continuous / On Cloud Webhook</option>
                <option value="hourly">Hourly Background Sync</option>
                <option value="daily">Daily Overnight Sync</option>
                <option value="manual">Manual Trigger Only</option>
              </select>
            </div>
          </CardContent>

          <CardFooter className="p-5 pt-0 flex justify-end">
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                showToast({
                  type: 'success',
                  title: 'Preferences Saved',
                  message: 'AI classification settings updated successfully.',
                })
              }}
              className="bg-indigo-600 hover:bg-indigo-700 text-xs"
            >
              Save AI Preferences
            </Button>
          </CardFooter>
        </Card>
      )}

      {/* TAB 3: Category Management */}
      {activeTab === 'categories' && (
        <Card className="border border-slate-200 shadow-xs bg-white">
          <CardHeader className="p-5 pb-3">
            <CardTitle className="text-base text-slate-900 flex items-center gap-2">
              <Tag className="w-4 h-4 text-indigo-600" />
              <span>Taxonomy & Category Management</span>
            </CardTitle>
            <CardDescription className="text-xs text-slate-500">
              CWS SMART ARCHIVE supports 10 standard institutional classification taxonomies.
            </CardDescription>
          </CardHeader>

          <CardContent className="p-5 pt-2 space-y-3">
            <div className="divide-y divide-slate-100">
              {AI_CATEGORIES.map((cat, idx) => (
                <div key={cat} className="py-3 flex items-center justify-between text-xs">
                  <div className="flex items-center gap-3">
                    <span className="w-6 h-6 rounded-lg bg-indigo-50 text-indigo-600 font-bold flex items-center justify-center text-[11px]">
                      {idx + 1}
                    </span>
                    <div>
                      <span className="font-bold text-slate-900">{cat}</span>
                      <p className="text-[11px] text-slate-400">
                        Institutional AI taxonomy category active for visual asset classification.
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                    <CheckCircle2 className="w-2.5 h-2.5" /> Active
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* TAB 4: Search Preferences */}
      {activeTab === 'search' && (
        <Card className="border border-slate-200 shadow-xs bg-white">
          <CardHeader className="p-5 pb-3">
            <CardTitle className="text-base text-slate-900 flex items-center gap-2">
              <Search className="w-4 h-4 text-indigo-600" />
              <span>Discovery & Search Preferences</span>
            </CardTitle>
            <CardDescription className="text-xs text-slate-500">
              Configure default search modes, indexing scopes, and gallery display styles.
            </CardDescription>
          </CardHeader>

          <CardContent className="p-5 pt-2 space-y-4 text-xs">
            <div className="space-y-1.5">
              <label className="font-semibold text-slate-800 block">Default Search Mode</label>
              <select
                value={defaultSearchMode}
                onChange={e => setDefaultSearchMode(e.target.value as any)}
                className="w-full sm:w-64 px-3 py-2 text-xs rounded-lg border border-slate-200 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="keyword">Conventional Keyword Search</option>
                <option value="visual">AI Visual Search</option>
                <option value="nlp">Natural Language Search</option>
              </select>
            </div>

            <div className="space-y-1.5 pt-2 border-t border-slate-100">
              <label className="font-semibold text-slate-800 block">Default Gallery Layout</label>
              <select
                value={defaultGalleryView}
                onChange={e => setDefaultGalleryView(e.target.value as any)}
                className="w-full sm:w-64 px-3 py-2 text-xs rounded-lg border border-slate-200 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="grid">Responsive Grid</option>
                <option value="masonry">Dynamic Masonry</option>
                <option value="list">Detailed List</option>
              </select>
            </div>

            <div className="flex items-center justify-between py-2 border-t border-slate-100">
              <div>
                <span className="font-semibold text-slate-800 block">Include Unclassified Media</span>
                <span className="text-[11px] text-slate-400">
                  Show media items that have not yet received verified AI classification in search results.
                </span>
              </div>
              <input
                type="checkbox"
                checked={includeUnclassifiedInSearch}
                onChange={e => setIncludeUnclassifiedInSearch(e.target.checked)}
                className="w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>
          </CardContent>

          <CardFooter className="p-5 pt-0 flex justify-end">
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                showToast({
                  type: 'success',
                  title: 'Search Settings Saved',
                  message: 'Discovery preferences saved successfully.',
                })
              }}
              className="bg-indigo-600 hover:bg-indigo-700 text-xs"
            >
              Save Search Preferences
            </Button>
          </CardFooter>
        </Card>
      )}

      {/* TAB 5: Account & Users */}
      {activeTab === 'account' && (
        <div className="space-y-6">
          {/* User Profile Overview */}
          <Card className="border border-slate-200 shadow-xs bg-white">
            <CardHeader className="p-5 pb-3">
              <CardTitle className="text-base text-slate-900 flex items-center gap-2">
                <User className="w-4 h-4 text-indigo-600" />
                <span>Account Credentials & Security</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="p-5 pt-0 space-y-4">
              <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/80 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs">
                <div>
                  <div className="font-bold text-slate-900 text-sm">{user.name}</div>
                  <div className="text-slate-500">{user.email}</div>
                  <div className="text-slate-400 mt-1">{user.organisation || 'Centre for Wildlife Studies (CWS)'}</div>
                </div>
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 text-xs font-semibold capitalize">
                  {user.role}
                </div>
              </div>

              {/* Password Change Form */}
              <form onSubmit={handlePasswordSubmit} className="space-y-3 pt-2">
                <h4 className="text-xs font-bold text-slate-800">Change Account Password</h4>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <input
                    type="password"
                    value={currentPassword}
                    onChange={e => setCurrentPassword(e.target.value)}
                    placeholder="Current Password"
                    className="px-3 py-2 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                  <input
                    type="password"
                    value={newPassword}
                    onChange={e => setNewPassword(e.target.value)}
                    placeholder="New Password (min 8 chars)"
                    className="px-3 py-2 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={e => setConfirmPassword(e.target.value)}
                    placeholder="Confirm New Password"
                    className="px-3 py-2 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                </div>
                <div className="flex justify-end">
                  <Button
                    type="submit"
                    variant="outline"
                    size="sm"
                    disabled={isChangingPassword}
                    className="text-xs"
                  >
                    {isChangingPassword ? 'Saving...' : 'Update Password'}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {/* User Management Section (Admin Only) */}
          <Card className="border border-slate-200 shadow-xs bg-white">
            <CardHeader className="p-5 pb-3 flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base text-slate-900 flex items-center gap-2">
                  <Users className="w-4 h-4 text-indigo-600" />
                  <span>User & Role Management</span>
                </CardTitle>
                <CardDescription className="text-xs text-slate-500">
                  Manage team access to CWS SMART ARCHIVE.
                </CardDescription>
              </div>
              <Button
                variant="primary"
                size="sm"
                onClick={() => setShowAddUserModal(true)}
                className="bg-indigo-600 hover:bg-indigo-700 text-xs"
                leftIcon={<Plus className="w-3.5 h-3.5" />}
              >
                Add User
              </Button>
            </CardHeader>

            <CardContent className="p-5 pt-0">
              <div className="divide-y divide-slate-100 text-xs">
                {usersList.map(u => (
                  <div key={u.id} className="py-2.5 flex items-center justify-between">
                    <div>
                      <span className="font-bold text-slate-900">{u.name}</span>
                      <span className="text-slate-400 ml-2">{u.email}</span>
                      <span className="block text-[11px] text-slate-500">{u.title || u.organisation}</span>
                    </div>
                    <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                      {u.role}
                    </span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Add User Modal */}
          {showAddUserModal && (
            <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
              <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl border border-slate-200">
                <h3 className="text-base font-bold text-slate-900">Add New Team Member</h3>
                <form onSubmit={handleCreateUserSubmit} className="space-y-3 text-xs">
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Full Name</label>
                    <input
                      type="text"
                      value={newFullName}
                      onChange={e => setNewFullName(e.target.value)}
                      placeholder="e.g. Ananya Rao"
                      className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Email</label>
                    <input
                      type="email"
                      value={newEmail}
                      onChange={e => setNewEmail(e.target.value)}
                      placeholder="e.g. ananya@cwsindia.org"
                      className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Role</label>
                    <select
                      value={newRole}
                      onChange={e => setNewRole(e.target.value as UserRole)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    >
                      <option value="viewer">Viewer (Read-only)</option>
                      <option value="editor">Editor (Metadata revision)</option>
                      <option value="reviewer">Reviewer (Fact and tag verification)</option>
                      <option value="admin">Administrator (Full access)</option>
                    </select>
                  </div>
                  <div className="flex justify-end gap-2 pt-2">
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => setShowAddUserModal(false)}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      variant="primary"
                      size="sm"
                      disabled={creatingUser}
                      className="bg-indigo-600 hover:bg-indigo-700"
                    >
                      {creatingUser ? 'Creating...' : 'Register User'}
                    </Button>
                  </div>
                </form>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
