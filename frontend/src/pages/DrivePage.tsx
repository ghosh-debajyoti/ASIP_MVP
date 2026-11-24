import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Cloud,
  Folder,
  FileText,
  Image as ImageIcon,
  Video,
  Search,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  LogOut,
  ExternalLink,
  ChevronRight,
  Shield,
  Layers,
  CheckSquare,
  Square,
  Download,
  Info,
  Key,
  FolderOpen,
} from 'lucide-react'
import { driveService } from '../services/drive.service'
import { mockStore } from '../mocks/mockStore'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'
import { DriveFileItem, DriveImportRequest } from '../types/drive'
import { isMockMode } from '../services/api'

export const DrivePage: React.FC = () => {
  const { user } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  // State
  const [currentFolderId, setCurrentFolderId] = useState<string>('root')
  const [searchTerm, setSearchTerm] = useState<string>('')
  const [mimeFilter, setMimeFilter] = useState<string>('all')
  const [selectedFileIds, setSelectedFileIds] = useState<Set<string>>(new Set())
  const [shareToCws, setShareToCws] = useState<boolean>(true)
  const [disconnectModalOpen, setDisconnectModalOpen] = useState<boolean>(false)
  const [isConnecting, setIsConnecting] = useState<boolean>(false)

  // 1. Fetch current user connection
  const {
    data: connection,
    isLoading: isConnectionLoading,
    refetch: refetchConnection,
  } = useQuery({
    queryKey: ['driveConnection', user.id],
    queryFn: () => driveService.getConnection(),
  })

  // 2. Fetch files & folders
  const {
    data: filesData,
    isLoading: isFilesLoading,
    refetch: refetchFiles,
  } = useQuery({
    queryKey: ['driveFiles', user.id, currentFolderId, searchTerm, mimeFilter],
    queryFn: () =>
      driveService.listFiles({
        folder_id: currentFolderId === 'root' ? undefined : currentFolderId,
        search: searchTerm ? searchTerm : undefined,
        mime_filter: mimeFilter === 'all' ? undefined : mimeFilter,
      }),
    enabled: !!connection?.connected,
  })

  // Connect mutation
  const handleConnect = async () => {
    setIsConnecting(true)
    try {
      if (isMockMode()) {
        mockStore.connectCurrentUserDrive(`${user.role}.drive@cwsindia.org`)
        queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
        queryClient.invalidateQueries({ queryKey: ['driveFiles'] })
        showToast({
          type: 'success',
          title: 'Google Drive Connected',
          message: `Connected ${user.role.toUpperCase()} Google account (${user.role}.drive@cwsindia.org).`,
        })
        setIsConnecting(false)
        return
      }

      const res = await driveService.getConnectUrl()
      if (res.auth_url) {
        window.location.href = res.auth_url
      }
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Connection Failed',
        message: err.message || 'Could not initiate Google OAuth flow.',
      })
      setIsConnecting(false)
    }
  }

  // Disconnect mutation
  const disconnectMutation = useMutation({
    mutationFn: () => driveService.disconnect(),
    onSuccess: () => {
      setSelectedFileIds(new Set())
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['driveFiles'] })
      setDisconnectModalOpen(false)
      showToast({
        type: 'info',
        title: 'Google Drive Disconnected',
        message: 'Account unlinked. Original files in Google Drive were not modified.',
      })
    },
    onError: (err: any) => {
      showToast({
        type: 'error',
        title: 'Disconnect Error',
        message: err.message || 'Failed to disconnect account.',
      })
    },
  })

  // Import mutation
  const importMutation = useMutation({
    mutationFn: (req: DriveImportRequest) => driveService.importFiles(req),
    onSuccess: (data) => {
      setSelectedFileIds(new Set())
      queryClient.invalidateQueries({ queryKey: ['driveFiles'] })
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Archive Import Completed',
        message: `Indexed ${data.imported_count} files (${data.skipped_count} skipped duplicates).`,
      })
    },
    onError: (err: any) => {
      showToast({
        type: 'error',
        title: 'Import Failed',
        message: err.message || 'Failed to import selected files into archive.',
      })
    },
  })

  // Selection toggles
  const handleToggleSelect = (id: string) => {
    setSelectedFileIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }

  const handleSelectAll = (files: DriveFileItem[]) => {
    const importable = files.filter((f) => !f.is_folder && !f.already_imported)
    if (selectedFileIds.size === importable.length && importable.length > 0) {
      setSelectedFileIds(new Set())
    } else {
      setSelectedFileIds(new Set(importable.map((f) => f.id)))
    }
  }

  const handleExecuteImport = () => {
    if (selectedFileIds.size === 0) return
    importMutation.mutate({
      file_ids: Array.from(selectedFileIds),
      share_to_cws: shareToCws,
      location: 'Western Ghats Field Station',
      photographer: user.name,
      programme: 'CWS Research Archive',
    })
  }

  // Format file size
  const formatSize = (bytes?: number) => {
    if (!bytes) return '—'
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  // Format date
  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '—'
    try {
      return new Date(dateStr).toLocaleDateString('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    } catch {
      return dateStr
    }
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-16">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-cws-navy tracking-tight">Google Drive Connection</h1>
            <Badge variant="neutral" size="sm">
              Multi-User System
            </Badge>
          </div>
          <p className="text-sm text-cws-text-secondary mt-1">
            Connect your personal or institutional Google account to browse, index, and discover wildlife assets.
          </p>
        </div>

        {connection?.connected && (
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleConnect}
              disabled={isConnecting}
              leftIcon={<RefreshCw className={`w-3.5 h-3.5 text-slate-500 ${isConnecting ? 'animate-spin' : ''}`} />}
            >
              Reconnect Account
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => setDisconnectModalOpen(true)}
              leftIcon={<LogOut className="w-3.5 h-3.5" />}
            >
              Disconnect
            </Button>
          </div>
        )}
      </div>

      {/* SECTION 1: CONNECTION STATUS */}
      {!connection?.connected ? (
        <Card className="border-cws-border overflow-hidden">
          <div className="bg-gradient-to-r from-cws-navy-900 to-cws-navy-800 p-8 text-white">
            <div className="max-w-2xl space-y-4">
              {/* Google Drive Tri-color Icon */}
              <div className="w-14 h-14 bg-white rounded-2xl flex items-center justify-center p-3 shadow-lg">
                <svg viewBox="0 0 87.3 78" className="w-full h-full">
                  <path d="m6.6 66.85 3.85 6.65c.8 1.4 1.95 2.5 3.3 3.3l13.75-23.8H0c0 1.55.4 3.1 1.2 4.5z" fill="#0066da"/>
                  <path d="M43.65 25 29.9 1.2c-1.35.8-2.5 1.9-3.3 3.3l-25.4 44A9.06 9.06 0 0 0 0 53h27.5z" fill="#00ac47"/>
                  <path d="M73.55 76.8c1.35-.8 2.5-1.9 3.3-3.3l1.6-2.75 7.65-13.25c.8-1.4 1.2-2.95 1.2-4.5H59.8l5.85 10.15z" fill="#ea4335"/>
                  <path d="M43.65 25 57.4 1.2c-1.35-.8-2.9-1.2-4.5-1.2H34.4c-1.6 0-3.15.45-4.5 1.2z" fill="#00832d"/>
                  <path d="M59.8 53h27.5c0-1.55-.4-3.1-1.2-4.5l-25.4-44c-.8-1.4-1.95-2.5-3.3-3.3z" fill="#ffba00"/>
                  <path d="m73.55 76.8-13.75-23.8H27.5L13.75 76.8c1.35.8 2.9 1.2 4.5 1.2h50.8c1.6 0 3.15-.4 4.5-1.2z" fill="#2684fc"/>
                </svg>
              </div>

              <div>
                <h2 className="text-xl font-bold tracking-tight">Connect Your Google Drive</h2>
                <p className="text-slate-300 text-xs sm:text-sm mt-1 leading-relaxed">
                  Authenticate your personal or team Google account to browse wildlife media, camera trap records,
                  and research documents directly within the CWS Smart Archive.
                </p>
              </div>

              <div className="pt-2">
                <Button
                  size="md"
                  onClick={handleConnect}
                  disabled={isConnecting}
                  className="bg-cws-yellow text-cws-navy hover:bg-cws-yellow-hover font-semibold px-6 py-2.5 shadow-md"
                  leftIcon={<Cloud className="w-4 h-4 text-cws-navy" />}
                >
                  {isConnecting ? 'Redirecting to Google...' : 'Connect Google Drive'}
                </Button>
              </div>
            </div>
          </div>

          <CardContent className="p-6 bg-slate-50 space-y-4 text-xs">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 bg-white rounded-xl border border-slate-200/80 space-y-2">
                <div className="w-8 h-8 rounded-lg bg-emerald-50 text-cws-green flex items-center justify-center font-bold">
                  <Shield className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-cws-navy text-sm">Non-Destructive Principle</h4>
                <p className="text-cws-text-secondary leading-relaxed">
                  Your Google Drive files are strictly read-only. The platform never copies, moves, modifies, or deletes original files.
                </p>
              </div>

              <div className="p-4 bg-white rounded-xl border border-slate-200/80 space-y-2">
                <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center font-bold">
                  <Key className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-cws-navy text-sm">Minimum Required Permissions</h4>
                <p className="text-cws-text-secondary leading-relaxed">
                  We request standard read-only access (<code>drive.readonly</code>) solely to browse and index permitted metadata.
                </p>
              </div>

              <div className="p-4 bg-white rounded-xl border border-slate-200/80 space-y-2">
                <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center font-bold">
                  <Layers className="w-4 h-4" />
                </div>
                <h4 className="font-bold text-cws-navy text-sm">Multi-User Privacy Isolation</h4>
                <p className="text-cws-text-secondary leading-relaxed">
                  Each user links their own Google account independently. Private personal files are never visible to other users unless explicitly shared.
                </p>
              </div>
            </div>

            {/* If Google Cloud credentials are not set */}
            {!connection?.configured && (
              <div className="p-4 bg-amber-50/80 border border-amber-200 rounded-xl space-y-2 text-amber-900">
                <div className="flex items-center gap-2 font-bold text-xs">
                  <Info className="w-4 h-4 text-amber-600 shrink-0" />
                  <span>Google Drive OAuth Setup Note</span>
                </div>
                <p className="text-amber-800 text-xs leading-relaxed">
                  Live Google OAuth credentials (<code>GOOGLE_CLIENT_ID</code> and <code>GOOGLE_CLIENT_SECRET</code>) are not yet configured in <code>backend/.env</code>.
                  You can click <strong>Connect Google Drive</strong> above to test the interactive <strong>Multi-User Simulation Flow</strong>, or follow the developer setup guide in <code>README.md</code>.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      ) : (
        /* CONNECTED STATUS CARD */
        <Card className="border-cws-border">
          <CardContent className="p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-center gap-4">
                {/* Profile Avatar */}
                {connection.profile_picture ? (
                  <img
                    src={connection.profile_picture}
                    alt={connection.google_email || 'Google User'}
                    className="w-14 h-14 rounded-full border-2 border-emerald-500 object-cover shadow-sm"
                  />
                ) : (
                  <div className="w-14 h-14 rounded-full bg-cws-green/10 text-cws-green border-2 border-emerald-500 flex items-center justify-center text-lg font-bold">
                    {connection.google_email ? connection.google_email.slice(0, 2).toUpperCase() : 'GD'}
                  </div>
                )}

                <div className="space-y-1">
                  <div className="flex items-center gap-2.5">
                    <h2 className="text-lg font-bold text-cws-navy">{connection.google_email}</h2>
                    <Badge variant="success" size="sm">
                      <CheckCircle2 className="w-3 h-3 mr-1" />
                      Active Google Drive
                    </Badge>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-cws-text-secondary">
                    <span>
                      Connected by: <strong className="text-cws-navy">{user.name}</strong> ({user.role.toUpperCase()})
                    </span>
                    <span>•</span>
                    <span>Linked on: {formatDate(connection.connected_at)}</span>
                    {connection.last_synced_at && (
                      <>
                        <span>•</span>
                        <span>Last sync: {formatDate(connection.last_synced_at)}</span>
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3 self-end md:self-center">
                <div className="text-right hidden lg:block text-[11px] text-slate-400">
                  <p>Read-Only Indexing Active</p>
                  <p className="text-emerald-700 font-medium">Non-destructive storage guaranteed</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* SECTION 2: DRIVE FILE BROWSER (When Connected) */}
      {connection?.connected && (
        <Card className="border-cws-border shadow-xs">
          <CardHeader className="border-b border-slate-100 bg-slate-50/60 pb-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <FolderOpen className="w-5 h-5 text-cws-green" />
                  <span>Google Drive File Browser</span>
                </CardTitle>
                <CardDescription>
                  Explore folders and select assets to index into the CWS Smart Archive.
                </CardDescription>
              </div>

              {/* Import Action Trigger in Header */}
              {selectedFileIds.size > 0 && (
                <div className="flex items-center gap-3 animate-in fade-in duration-200">
                  <div className="text-xs text-cws-text-secondary">
                    <strong className="text-cws-navy">{selectedFileIds.size}</strong> files selected
                  </div>
                  <Button
                    size="sm"
                    variant="primary"
                    onClick={handleExecuteImport}
                    isLoading={importMutation.isPending}
                    leftIcon={<Download className="w-3.5 h-3.5 text-cws-yellow" />}
                  >
                    Add Selected to Archive
                  </Button>
                </div>
              )}
            </div>

            {/* Folder Breadcrumbs */}
            <div className="flex items-center flex-wrap gap-1 text-xs pt-3 font-medium text-slate-600">
              {filesData?.breadcrumbs?.map((crumb, idx) => {
                const isLast = idx === (filesData.breadcrumbs.length - 1)
                return (
                  <React.Fragment key={crumb.id}>
                    {idx > 0 && <ChevronRight className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
                    <button
                      onClick={() => {
                        setCurrentFolderId(crumb.id)
                        setSearchTerm('')
                      }}
                      className={`px-2 py-1 rounded-md transition-colors ${
                        isLast
                          ? 'bg-cws-navy/10 text-cws-navy font-bold'
                          : 'hover:bg-slate-200/70 text-slate-600'
                      }`}
                    >
                      {crumb.name}
                    </button>
                  </React.Fragment>
                )
              })}
            </div>
          </CardHeader>

          <CardContent className="p-4 sm:p-6 space-y-4">
            {/* Search and Filter Bar */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
              <div className="relative w-full sm:w-80">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search filenames in this Drive..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 bg-white border border-cws-border rounded-xl text-xs focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy outline-none"
                />
              </div>

              {/* Type Filter Pills */}
              <div className="flex items-center gap-1 self-start sm:self-auto w-full sm:w-auto overflow-x-auto pb-1 sm:pb-0">
                {[
                  { id: 'all', label: 'All Files' },
                  { id: 'image', label: 'Photos' },
                  { id: 'video', label: 'Videos' },
                  { id: 'document', label: 'PDFs & Docs' },
                ].map((f) => (
                  <button
                    key={f.id}
                    onClick={() => setMimeFilter(f.id)}
                    className={`px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-all ${
                      mimeFilter === f.id
                        ? 'bg-cws-navy text-white shadow-xs'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Import Options Toolbar */}
            {selectedFileIds.size > 0 && (
              <div className="p-3 bg-emerald-50/80 border border-emerald-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-emerald-900">
                <div className="flex items-center gap-2">
                  <label className="flex items-center gap-2 cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={shareToCws}
                      onChange={(e) => setShareToCws(e.target.checked)}
                      className="rounded border-slate-300 text-cws-navy focus:ring-cws-navy"
                    />
                    <span className="font-semibold">
                      Share indexed records with CWS Organisational Archive
                    </span>
                  </label>
                  <span className="text-slate-400 hidden md:inline">|</span>
                  <span className="text-[11px] text-emerald-700 hidden md:inline">
                    Permits authorised CWS researchers to discover and search these assets.
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="primary"
                    onClick={handleExecuteImport}
                    isLoading={importMutation.isPending}
                    className="font-bold shadow-xs whitespace-nowrap"
                  >
                    Import {selectedFileIds.size} {selectedFileIds.size === 1 ? 'Asset' : 'Assets'}
                  </Button>
                </div>
              </div>
            )}

            {/* Files & Folders List/Grid */}
            {isFilesLoading ? (
              <div className="py-16 text-center text-slate-400 space-y-2">
                <RefreshCw className="w-6 h-6 animate-spin mx-auto text-cws-navy" />
                <p className="text-xs">Fetching Google Drive file contents...</p>
              </div>
            ) : !filesData?.files || filesData.files.length === 0 ? (
              <div className="py-16 text-center text-slate-400 space-y-3">
                <Folder className="w-10 h-10 mx-auto text-slate-300" />
                <p className="text-sm font-semibold text-slate-600">No files or folders found</p>
                <p className="text-xs text-slate-400">
                  {searchTerm
                    ? `No matching items found for "${searchTerm}".`
                    : 'This folder is currently empty in your connected Google Drive.'}
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {/* Select All Row */}
                <div className="flex items-center justify-between px-3 py-2 bg-slate-50 border border-slate-200/60 rounded-lg text-xs font-medium text-slate-600">
                  <button
                    onClick={() => handleSelectAll(filesData.files)}
                    className="flex items-center gap-2 hover:text-cws-navy transition-colors select-none"
                  >
                    {selectedFileIds.size > 0 ? (
                      <CheckSquare className="w-4 h-4 text-cws-navy" />
                    ) : (
                      <Square className="w-4 h-4 text-slate-400" />
                    )}
                    <span>
                      {selectedFileIds.size > 0
                        ? `Deselect All (${selectedFileIds.size} selected)`
                        : 'Select All Unimported Files'}
                    </span>
                  </button>

                  <span className="text-[11px] text-slate-400">
                    Showing {filesData.files.length} items in current view
                  </span>
                </div>

                {/* File Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                  {filesData.files.map((file) => {
                    const isSelected = selectedFileIds.has(file.id)
                    const isVideo = file.mime_type.startsWith('video/')
                    const isPdf = file.mime_type.includes('pdf')

                    if (file.is_folder) {
                      return (
                        <div
                          key={file.id}
                          onClick={() => {
                            setCurrentFolderId(file.id)
                            setSearchTerm('')
                          }}
                          className="p-3.5 bg-white border border-slate-200/90 rounded-xl hover:border-cws-navy/50 hover:shadow-card cursor-pointer transition-all flex items-center gap-3 group"
                        >
                          <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform">
                            <Folder className="w-5 h-5 fill-amber-400 text-amber-500" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <h4 className="text-xs font-bold text-cws-navy truncate group-hover:text-cws-navy-900" title={file.name}>
                              {file.name}
                            </h4>
                            <span className="text-[11px] text-slate-400">Folder</span>
                          </div>
                          <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-cws-navy group-hover:translate-x-0.5 transition-all shrink-0" />
                        </div>
                      )
                    }

                    return (
                      <div
                        key={file.id}
                        className={`p-3 bg-white border rounded-xl transition-all relative flex flex-col justify-between group ${
                          isSelected
                            ? 'border-cws-navy ring-2 ring-cws-navy/20 shadow-sm'
                            : file.already_imported
                            ? 'border-slate-200/60 bg-slate-50/60'
                            : 'border-slate-200 hover:border-slate-300 hover:shadow-card'
                        }`}
                      >
                        {/* Thumbnail / Preview Area */}
                        <div
                          className="h-28 rounded-lg bg-slate-100 overflow-hidden relative mb-2.5 cursor-pointer flex items-center justify-center"
                          onClick={() => {
                            if (!file.already_imported) handleToggleSelect(file.id)
                          }}
                        >
                          {file.thumbnail_url ? (
                            <img
                              src={file.thumbnail_url}
                              alt={file.name}
                              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-200"
                            />
                          ) : isVideo ? (
                            <div className="w-10 h-10 rounded-full bg-slate-800/80 text-white flex items-center justify-center">
                              <Video className="w-5 h-5" />
                            </div>
                          ) : isPdf ? (
                            <div className="w-10 h-10 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center">
                              <FileText className="w-5 h-5" />
                            </div>
                          ) : (
                            <ImageIcon className="w-8 h-8 text-slate-300" />
                          )}

                          {/* Checkbox overlay */}
                          {!file.already_imported && (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation()
                                handleToggleSelect(file.id)
                              }}
                              className="absolute top-2 left-2 w-5 h-5 rounded bg-white/90 backdrop-blur-xs shadow-sm flex items-center justify-center"
                            >
                              {isSelected ? (
                                <CheckSquare className="w-4 h-4 text-cws-navy" />
                              ) : (
                                <Square className="w-4 h-4 text-slate-400" />
                              )}
                            </button>
                          )}

                          {/* Already Imported Badge */}
                          {file.already_imported && (
                            <div className="absolute top-2 right-2">
                              <Badge variant="success" size="sm">
                                <CheckCircle2 className="w-3 h-3 mr-1" />
                                In Archive
                              </Badge>
                            </div>
                          )}
                        </div>

                        {/* File Details */}
                        <div className="space-y-1">
                          <h4
                            className="text-xs font-semibold text-cws-navy truncate leading-snug cursor-pointer"
                            title={file.name}
                            onClick={() => {
                              if (!file.already_imported) handleToggleSelect(file.id)
                            }}
                          >
                            {file.name}
                          </h4>

                          <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1">
                            <span>{formatSize(file.size)}</span>
                            <span>{formatDate(file.modified_time)}</span>
                          </div>
                        </div>

                        {/* Footer Action Links */}
                        <div className="pt-2 mt-2 border-t border-slate-100 flex items-center justify-between text-[11px]">
                          {file.web_view_link ? (
                            <a
                              href={file.web_view_link}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-slate-500 hover:text-cws-navy font-medium"
                            >
                              <span>View in Drive</span>
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          ) : (
                            <span className="text-slate-300">Protected Drive file</span>
                          )}

                          {!file.already_imported ? (
                            <button
                              onClick={() => handleToggleSelect(file.id)}
                              className={`font-semibold hover:underline ${
                                isSelected ? 'text-rose-600' : 'text-cws-navy'
                              }`}
                            >
                              {isSelected ? 'Deselect' : 'Select'}
                            </button>
                          ) : (
                            <span className="text-emerald-700 font-medium">Synced</span>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Disconnect Confirmation Modal */}
      {disconnectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs animate-in fade-in duration-150">
          <Card className="w-full max-w-md shadow-2xl border-slate-200">
            <CardHeader>
              <CardTitle className="text-rose-700 flex items-center gap-2">
                <AlertCircle className="w-5 h-5 text-rose-600" />
                <span>Disconnect Google Drive?</span>
              </CardTitle>
              <CardDescription>
                Unlinking your account will remove access to browse live Google Drive files from this profile.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs text-cws-text-secondary leading-relaxed">
              <div className="p-3 bg-emerald-50 text-emerald-800 rounded-lg border border-emerald-200 flex items-center gap-2 font-medium">
                <Shield className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>Non-Destructive Principle: Original Google Drive files and previously imported records in CWS Smart Archive will not be deleted or modified.</span>
              </div>
            </CardContent>
            <CardFooter className="flex justify-end gap-2 border-t border-slate-100 bg-slate-50/50">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setDisconnectModalOpen(false)}
                disabled={disconnectMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="danger"
                size="sm"
                onClick={() => disconnectMutation.mutate()}
                isLoading={disconnectMutation.isPending}
              >
                Disconnect Account
              </Button>
            </CardFooter>
          </Card>
        </div>
      )}
    </div>
  )
}
export default DrivePage
