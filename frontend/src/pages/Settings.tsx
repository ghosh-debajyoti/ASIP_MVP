import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { driveService } from '../services/drive.service'
import { mockStore } from '../mocks/mockStore'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { UserRole } from '../types/user'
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
} from 'lucide-react'

export const Settings: React.FC = () => {
  const { user, setRole } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [mockMode, setMockModeState] = useState<boolean>(() => mockStore.getMockMode())
  const [backendHealth, setBackendHealth] = useState<{ status: string; app: string } | null>(null)
  const [testingHealth, setTestingHealth] = useState(false)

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
        message: 'Scanned 148 files. Separate metadata index updated.',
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

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-cws-navy tracking-tight">Application Settings</h1>
        <p className="text-sm text-cws-text-secondary mt-1">
          Manage Google Drive integration, test user roles, and inspect data index health.
        </p>
      </div>

      {/* User Profile & Role Switcher */}
      <Card>
        <CardHeader>
          <CardTitle>User Profile & Permissions</CardTitle>
          <CardDescription>
            Switch roles to test different permissions (Admin, Reviewer, Editor, Viewer).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-cws-green text-white font-bold text-lg flex items-center justify-center shadow-subtle">
              {user.avatarInitials}
            </div>
            <div>
              <h3 className="text-base font-bold text-cws-navy">{user.name}</h3>
              <p className="text-xs text-cws-text-secondary">{user.email}</p>
              <div className="flex items-center gap-2 mt-1">
                <Badge variant="info" size="sm">
                  Role: {user.role.toUpperCase()}
                </Badge>
                <span className="text-xs text-cws-text-muted">{user.title}</span>
              </div>
            </div>
          </div>

          <div className="pt-3 border-t border-cws-borderSubtle space-y-2">
            <label className="text-xs font-bold text-cws-navy uppercase tracking-wider block">
              Switch Persona for Evaluation:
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
                      ? 'bg-cws-green text-white border-cws-green shadow-xs'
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
          <Badge variant="success" size="md">
            Connected
          </Badge>
        </CardHeader>
        <CardContent className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border space-y-1">
              <span className="text-cws-text-muted font-medium">Authorised Google Account</span>
              <p className="font-semibold text-cws-navy text-sm">
                {syncStatus?.account_email || 'media-archive@cwsindia.org'}
              </p>
            </div>

            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border space-y-1">
              <span className="text-cws-text-muted font-medium">Target Archive Folder</span>
              <p className="font-semibold text-cws-navy text-sm truncate" title={syncStatus?.target_folder_name}>
                {syncStatus?.target_folder_name || 'CWS Master Wildlife Archive'}
              </p>
            </div>

            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border space-y-1">
              <span className="text-cws-text-muted font-medium">Last Synchronisation</span>
              <p className="font-semibold text-cws-navy text-sm">
                {syncStatus?.last_sync_timestamp
                  ? syncStatus.last_sync_timestamp.replace('T', ' ').substring(0, 19)
                  : 'Never'}
              </p>
            </div>

            <div className="p-3 bg-slate-50 rounded-xl border border-cws-border space-y-1">
              <span className="text-cws-text-muted font-medium">Drive Files Scanned</span>
              <p className="font-semibold text-cws-navy text-sm">
                {syncStatus?.files_scanned ?? 142} files verified
              </p>
            </div>
          </div>

          {/* Core Principle Callout */}
          <Alert variant="info" title="Core Product Principle">
            Google Drive remains the original storage system. The application stores metadata,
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
