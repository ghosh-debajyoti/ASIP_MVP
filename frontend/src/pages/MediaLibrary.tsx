import React, { useState, useEffect } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { mediaService } from '../services/media.service'
import { driveService } from '../services/drive.service'
import { MediaFilterParams, MediaItem } from '../types/media'
import { DriveSyncJobStatus } from '../types/drive'
import { MediaFilters } from '../components/media/MediaFilters'
import { MediaCard } from '../components/media/MediaCard'
import { MediaRightsBadges, OriginalDriveLink } from '../components/media/MediaRightsAndSource'
import { AuthenticatedMediaImage } from '../components/media/AuthenticatedMediaImage'
import { Skeleton } from '../components/ui/Skeleton'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Modal } from '../components/ui/Modal'
import { Alert } from '../components/ui/Alert'
import { PersonalDriveBrowser } from '../components/drive/PersonalDriveBrowser'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import {
  ChevronLeft,
  ChevronRight,
  ImageOff,
  Lock,
  Cloud,
  Sparkles,
  FolderOpen,
  RefreshCw,
} from 'lucide-react'

export const MediaLibrary: React.FC = () => {
  const { isAuthenticated, isAuthLoading, user } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const [previewItem, setPreviewItem] = useState<MediaItem | null>(null)
  const [showIndexModal, setShowIndexModal] = useState(false)
  const [driveModalTab, setDriveModalTab] = useState<'personal' | 'public'>('personal')
  const [connectingDrive, setConnectingDrive] = useState(false)
  const [folderIdInput, setFolderIdInput] = useState('')
  const [runVisionOnIndex, setRunVisionOnIndex] = useState(true)
  const [startingIndex, setStartingIndex] = useState(false)
  const [activeSyncJobId, setActiveSyncJobId] = useState<string | null>(null)
  const [activeSyncJob, setActiveSyncJob] = useState<DriveSyncJobStatus | null>(null)

  const [filters, setFilters] = useState<MediaFilterParams>({
    search: searchParams.get('search') || '',
    category: searchParams.get('category') || 'all',
    species: searchParams.get('species') || 'all',
    location: searchParams.get('location') || 'all',
    photographer: searchParams.get('photographer') || 'all',
    programme: searchParams.get('programme') || 'all',
    mediaType: (searchParams.get('mediaType') as MediaFilterParams['mediaType']) || 'all',
    reviewStatus: (searchParams.get('reviewStatus') as MediaFilterParams['reviewStatus']) || 'all',
    usageRights: (searchParams.get('usageRights') as MediaFilterParams['usageRights']) || 'all',
    dateFrom: searchParams.get('dateFrom') || '',
    dateTo: searchParams.get('dateTo') || '',
    sortBy: (searchParams.get('sortBy') as MediaFilterParams['sortBy']) || 'recently_indexed',
    page: 1,
    pageSize: 12,
  })

  const [viewMode, setViewMode] = useState<'grid' | 'list'>(() => {
    const pref = localStorage.getItem('cws_pref_media_view')
    return pref === 'list' ? 'list' : 'grid'
  })

  useEffect(() => {
    const q = searchParams.get('search')
    if (q !== null && q !== filters.search) {
      setFilters(prev => ({ ...prev, search: q, page: 1 }))
    }
  }, [searchParams]) // eslint-disable-line react-hooks/exhaustive-deps

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['media', filters],
    queryFn: () => mediaService.getMedia(filters),
    enabled: isAuthenticated,
    refetchInterval: query => {
      const items = query.state.data?.items || []
      return items.some(item => item.ai_analysis_status === 'processing') ? 3000 : false
    },
  })

  const { data: filterOptions } = useQuery({
    queryKey: ['mediaFilterOptions'],
    queryFn: () => mediaService.getFilterOptions(),
    enabled: isAuthenticated,
  })

  const { data: driveStatus } = useQuery({
    queryKey: ['driveIntegrationStatus'],
    queryFn: () => driveService.getIntegrationStatus(),
    enabled: isAuthenticated,
  })

  const { data: driveConnection, refetch: refetchDriveConn } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
    enabled: isAuthenticated,
    staleTime: 0,
  })

  const { data: visionStatus, refetch: refetchVisionStatus } = useQuery({
    queryKey: ['cloudVisionStatus'],
    queryFn: () => driveService.getCloudVisionStatus(),
    enabled: isAuthenticated,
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
        message: `Your Google Drive account ${emailParam ? `(${emailParam}) ` : ''}is active.`,
      })
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      refetchDriveConn()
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
  }, [searchParams, setSearchParams, showToast, refetchDriveConn])

  const canIndexPublicDrive =
    isAuthenticated &&
    (user?.role === 'admin' || user?.role === 'editor' || user?.role === 'reviewer')

  useEffect(() => {
    if (!activeSyncJobId || !isAuthenticated) return
    let cancelled = false

    const poll = async () => {
      try {
        const job = await driveService.getSyncJobStatus(activeSyncJobId)
        if (cancelled) return
        setActiveSyncJob(job)
        if (job.status !== 'syncing') {
          setActiveSyncJobId(null)
          queryClient.invalidateQueries({ queryKey: ['media'] })
          queryClient.invalidateQueries({ queryKey: ['mediaFilterOptions'] })
          queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
          refetchVisionStatus()
        }
      } catch {
        if (!cancelled) setActiveSyncJobId(null)
      }
    }

    poll()
    const timer = setInterval(poll, 2500)
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [activeSyncJobId, isAuthenticated, queryClient, refetchVisionStatus])

  const pagedItems = data?.items || []
  const displayedTotal = data?.total ?? 0
  const pageSize = filters.pageSize || 12
  const currentPage = filters.page || 1
  const totalPages = Math.max(1, Math.ceil(displayedTotal / pageSize))

  const handleFilterChange = (newFilters: Partial<MediaFilterParams>) => {
    setFilters(prev => {
      const updated = { ...prev, ...newFilters }
      if ('search' in newFilters) {
        const nextParams = new URLSearchParams(searchParams)
        if (newFilters.search?.trim()) nextParams.set('search', newFilters.search.trim())
        else nextParams.delete('search')
        setSearchParams(nextParams, { replace: true })
      }
      return updated
    })
  }

  const handleResetFilters = () => {
    setSearchParams({}, { replace: true })
    setFilters({
      search: '',
      category: 'all',
      species: 'all',
      location: 'all',
      photographer: 'all',
      programme: 'all',
      mediaType: 'all',
      reviewStatus: 'all',
      usageRights: 'all',
      dateFrom: '',
      dateTo: '',
      sortBy: 'recently_indexed',
      page: 1,
      pageSize: 12,
    })
  }

  if (isAuthLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-28 rounded-2xl" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="aspect-4/3 rounded-2xl" />
          ))}
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center max-w-lg mx-auto my-12 space-y-4 shadow-subtle">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-600">
          <Lock className="w-5 h-5" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-semibold text-slate-900">Sign in to browse Media Library</h2>
          <p className="text-sm text-slate-500">
            Authentication is required to access indexed media records and AI classifications.
          </p>
        </div>
        <Link
          to="/profile"
          className="inline-flex items-center justify-center px-4 py-2 rounded-xl bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 transition-colors"
        >
          Go to Profile & Sign In
        </Link>
      </div>
    )
  }

  const hasFiltersActive = Boolean(
    filters.search?.trim() ||
      (filters.category && filters.category !== 'all') ||
      (filters.species && filters.species !== 'all') ||
      (filters.location && filters.location !== 'all') ||
      (filters.photographer && filters.photographer !== 'all') ||
      (filters.programme && filters.programme !== 'all') ||
      (filters.mediaType && filters.mediaType !== 'all') ||
      (filters.reviewStatus && filters.reviewStatus !== 'all') ||
      (filters.usageRights && filters.usageRights !== 'all') ||
      filters.dateFrom ||
      filters.dateTo
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Media Library</h1>
          <p className="text-sm text-slate-500 mt-1">
            Discover and inspect indexed images, natural-language descriptions, AI categories, and verified metadata.
          </p>
        </div>

        {canIndexPublicDrive && (
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              refetchDriveConn()
              setDriveModalTab(driveConnection?.connected || !driveStatus?.api_key_configured ? 'personal' : 'public')
              setShowIndexModal(true)
            }}
            leftIcon={<FolderOpen className="w-4 h-4" />}
          >
            Import / Index Google Drive
          </Button>
        )}
      </div>

      {/* Live Google Drive & Cloud Vision Connection / Processing Status Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-1.5">
            <Cloud className="w-4 h-4 text-slate-500" />
            <span className="text-slate-500">My Drive (OAuth):</span>
            <Badge
              variant={
                driveConnection?.connected
                  ? 'success'
                  : driveConnection?.connection_status === 'expired'
                  ? 'warning'
                  : 'neutral'
              }
              size="sm"
            >
              {driveConnection?.connected
                ? `Connected (${driveConnection.google_email || 'Active'})`
                : driveConnection?.connection_status === 'expired'
                ? `Expired (${driveConnection.google_email || 'Reconnect'})`
                : 'Not Connected'}
            </Badge>
            {driveConnection?.connected ? (
              <div className="inline-flex items-center gap-2 ml-1">
                {canIndexPublicDrive && (
                  <button
                    type="button"
                    onClick={() => {
                      refetchDriveConn()
                      setDriveModalTab('personal')
                      setShowIndexModal(true)
                    }}
                    className="text-xs font-medium text-cws-navy hover:underline"
                  >
                    Browse
                  </button>
                )}
                <Link to="/settings" className="text-xs text-slate-500 hover:text-cws-navy hover:underline">
                  Manage
                </Link>
              </div>
            ) : (
              <button
                type="button"
                disabled={connectingDrive}
                onClick={async () => {
                  setConnectingDrive(true)
                  try {
                    const res =
                      driveConnection?.connection_status === 'expired'
                        ? await driveService.reconnect({ returnTo: '/media' })
                        : await driveService.getConnectUrl({ returnTo: '/media' })
                    if (res.auth_url) {
                      window.location.href = res.auth_url
                    }
                  } catch (err: any) {
                    showToast({
                      type: 'error',
                      title: 'Google Drive Connection Error',
                      message: err?.message || 'Unable to initiate Google Drive sign-in.',
                    })
                    setConnectingDrive(false)
                  }
                }}
                className="text-xs font-medium text-cws-navy hover:underline ml-1 disabled:opacity-50"
              >
                {connectingDrive
                  ? 'Connecting...'
                  : driveConnection?.connection_status === 'expired'
                  ? 'Reconnect'
                  : 'Connect Google Drive'}
              </button>
            )}
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500">Public Drive:</span>
            <Badge variant={driveStatus?.api_key_configured ? 'success' : 'neutral'} size="sm">
              {driveStatus?.api_key_configured ? 'API Key Ready' : 'Not Configured'}
            </Badge>
          </div>
          <div className="flex items-center gap-1.5 flex-wrap">
            <Sparkles className="w-4 h-4 text-cws-navy" />
            <span className="text-slate-500">Cloud Vision v1:</span>
            <Badge
              variant={
                visionStatus?.enabled && visionStatus?.api_key_configured ? 'info' : 'neutral'
              }
              size="sm"
            >
              {visionStatus
                ? `${visionStatus.monthly_feature_units_used} / ${visionStatus.monthly_request_limit} units (${visionStatus.month})`
                : 'Checking...'}
            </Badge>
            {visionStatus?.gemini_configured && (
              <Badge variant="success" size="sm">
                Gemini ({visionStatus.ai_model || 'gemini-2.5-flash'}) Ready
              </Badge>
            )}
          </div>
        </div>

        {activeSyncJob && (
          <div className="flex items-center gap-2 text-slate-600">
            <RefreshCw
              className={`w-3.5 h-3.5 ${activeSyncJob.status === 'syncing' ? 'animate-spin text-cws-navy' : 'text-emerald-600'}`}
            />
            <span>
              Folder Job ({activeSyncJob.status}): scanned {activeSyncJob.files_scanned}, added{' '}
              {activeSyncJob.files_added}, skipped {activeSyncJob.files_skipped}
            </span>
          </div>
        )}
      </div>

      <MediaFilters
        filters={filters}
        filterOptions={filterOptions}
        onFilterChange={handleFilterChange}
        onReset={handleResetFilters}
        viewMode={viewMode}
        onViewModeChange={mode => {
          setViewMode(mode)
          localStorage.setItem('cws_pref_media_view', mode)
        }}
        totalResults={displayedTotal}
      />

      {isLoading ? (
        <div
          className={
            viewMode === 'grid'
              ? 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
              : 'space-y-3'
          }
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton
              key={i}
              className={viewMode === 'grid' ? 'aspect-4/3 rounded-2xl' : 'h-24 rounded-2xl'}
            />
          ))}
        </div>
      ) : isError ? (
        <div className="bg-white rounded-2xl border border-rose-200 p-10 text-center space-y-3">
          <p className="text-sm font-semibold text-rose-800">
            {(error as Error)?.message || 'Unable to load media records from backend'}
          </p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Retry Request
          </Button>
        </div>
      ) : pagedItems.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-400">
            <ImageOff className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-slate-900">
            {hasFiltersActive ? 'No matching media records' : 'No media has been indexed yet'}
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
            {hasFiltersActive
              ? 'No media records match your current search query or filter criteria. Try adjusting filters.'
              : 'Your indexed archive is currently empty. Indexed assets from connected sources will appear here once processed.'}
          </p>
          {hasFiltersActive && (
            <Button variant="outline" size="sm" onClick={handleResetFilters}>
              Clear All Filters
            </Button>
          )}
        </div>
      ) : (
        <div
          className={
            viewMode === 'grid'
              ? 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
              : 'space-y-3'
          }
        >
          {pagedItems.map(item => (
            <MediaCard
              key={item.id}
              item={item}
              viewMode={viewMode}
              onPreview={setPreviewItem}
            />
          ))}
        </div>
      )}

      {pagedItems.length > 0 && totalPages > 1 && (
        <div className="flex items-center justify-between bg-white px-4 py-3 rounded-2xl border border-slate-200 text-xs text-slate-600">
          <div>
            Page <strong className="text-slate-900">{currentPage}</strong> of{' '}
            <strong className="text-slate-900">{totalPages}</strong>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage <= 1}
              onClick={() => handleFilterChange({ page: currentPage - 1 })}
              leftIcon={<ChevronLeft className="w-4 h-4" />}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage >= totalPages}
              onClick={() => handleFilterChange({ page: currentPage + 1 })}
              rightIcon={<ChevronRight className="w-4 h-4" />}
            >
              Next
            </Button>
          </div>
        </div>
      )}

      {/* Lightbox Preview Modal */}
      {previewItem && (
        <Modal
          isOpen={Boolean(previewItem)}
          onClose={() => setPreviewItem(null)}
          title={previewItem.species_common || previewItem.file_name}
          description={previewItem.file_name}
          maxWidth="xl"
        >
          <div className="space-y-4">
            <div className="aspect-16/10 bg-slate-950 rounded-xl overflow-hidden flex items-center justify-center">
              <AuthenticatedMediaImage
                item={previewItem}
                variant="preview"
                alt={previewItem.file_name}
                priority="hero"
                className="max-h-full max-w-full object-contain"
              />
            </div>

            {(previewItem.ai_wildlife_metadata?.description || previewItem.description) && (
              <p className="text-sm text-slate-600 leading-relaxed">
                {previewItem.ai_wildlife_metadata?.description || previewItem.description}
              </p>
            )}

            {previewItem.ai_categories?.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {previewItem.ai_categories.map(cat => (
                  <Badge key={cat.name} variant="info" size="sm">
                    {cat.name} ({Math.round(cat.confidence * 100)}%)
                  </Badge>
                ))}
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
              <MediaRightsBadges
                usageRightsStatus={previewItem.usage_rights_status}
                externalUseStatus={previewItem.external_use_status}
                rightsVerified={previewItem.rights_verified}
                reviewStatus={previewItem.review_status}
              />
              <Badge
                variant={previewItem.review_status === 'verified' ? 'success' : 'warning'}
                size="sm"
              >
                {previewItem.review_status === 'verified' ? 'Verified' : 'Pending Review'}
              </Badge>
            </div>

            <div className="flex items-center justify-between gap-2 pt-3 border-t border-slate-100 flex-wrap">
              <OriginalDriveLink source={previewItem} variant="inline" />
              <Link
                to={`/media/${previewItem.id}`}
                className="px-3.5 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 ml-auto"
              >
                Open Full Details
              </Link>
            </div>
          </div>
        </Modal>
      )}

      {/* Import / Index Google Drive Modal (Personal OAuth & Public Folder Tabs) */}
      <Modal
        isOpen={showIndexModal}
        onClose={() => setShowIndexModal(false)}
        title="Import & Index from Google Drive"
        description="Browse and index images from your connected personal Google Drive (OAuth 2.0) or a publicly shared Drive folder without modifying original Drive files."
        maxWidth="xl"
      >
        <div className="space-y-4">
          <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs">
            <button
              type="button"
              onClick={() => setDriveModalTab('personal')}
              className={`px-3 py-1.5 rounded-lg font-medium transition-colors ${
                driveModalTab === 'personal'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              My Google Drive (OAuth 2.0)
            </button>
            <button
              type="button"
              onClick={() => setDriveModalTab('public')}
              className={`px-3 py-1.5 rounded-lg font-medium transition-colors ${
                driveModalTab === 'public'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Public Folder ID (API Key)
            </button>
          </div>

          {driveModalTab === 'personal' ? (
            driveConnection?.connected ? (
              <PersonalDriveBrowser
                canImport={canIndexPublicDrive}
                maxHeightClass="max-h-80"
                onImportSuccess={() => {
                  queryClient.invalidateQueries({ queryKey: ['media'] })
                  queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
                  refetchVisionStatus()
                }}
                onIndexJobStarted={job => {
                  setActiveSyncJobId(job.job_id)
                  setActiveSyncJob({
                    id: job.job_id,
                    started_at: new Date().toISOString(),
                    status: job.status,
                    files_scanned: 0,
                    files_added: 0,
                    files_updated: 0,
                    files_skipped: 0,
                    execution_mode: job.execution_mode,
                    durable: job.durable,
                    error_count: 0,
                    success: true,
                  })
                  setShowIndexModal(false)
                }}
                onConnectRequested={async () => {
                  const res = await driveService.getConnectUrl({ returnTo: '/media' })
                  if (res.auth_url) window.location.href = res.auth_url
                }}
                onReconnectRequested={async () => {
                  const res = await driveService.reconnect({ returnTo: '/media' })
                  if (res.auth_url) window.location.href = res.auth_url
                }}
              />
            ) : (
              <div className="p-6 rounded-xl border border-slate-200 bg-slate-50 text-center space-y-3 text-xs">
                <Cloud className="w-8 h-8 text-cws-navy mx-auto" />
                <div className="space-y-1">
                  <div className="font-semibold text-slate-900 text-sm">
                    {driveConnection?.connection_status === 'expired'
                      ? 'Google Drive Authorization Expired'
                      : 'Connect Your Google Drive Account'}
                  </div>
                  <p className="text-slate-500 max-w-md mx-auto">
                    Authorize read-only access (<code>drive.readonly</code>) to browse your private camera trap folders and import images into CWS SMART ARCHIVE. Original Drive files are never modified or deleted.
                  </p>
                </div>
                {!driveStatus?.oauth_configured && (
                  <div className="text-xs text-amber-800 bg-amber-50 rounded-lg p-2.5 border border-amber-200 max-w-md mx-auto text-left">
                    <span className="font-semibold">Backend Configuration Notice:</span> Ensure <code>GOOGLE_CLIENT_ID</code>, <code>GOOGLE_CLIENT_SECRET</code>, and <code>GOOGLE_DRIVE_REDIRECT_URI</code> are configured in your Render backend environment.
                  </div>
                )}
                <div className="flex items-center justify-center gap-2 pt-1">
                  <Button
                    type="button"
                    variant="primary"
                    size="sm"
                    disabled={connectingDrive}
                    onClick={async () => {
                      setConnectingDrive(true)
                      try {
                        const res =
                          driveConnection?.connection_status === 'expired'
                            ? await driveService.reconnect({ returnTo: '/media' })
                            : await driveService.getConnectUrl({ returnTo: '/media' })
                        if (res.auth_url) window.location.href = res.auth_url
                      } catch (err: any) {
                        showToast({
                          type: 'error',
                          title: 'Connection Error',
                          message: err?.message || 'Unable to start Google OAuth flow.',
                        })
                        setConnectingDrive(false)
                      }
                    }}
                    leftIcon={<Cloud className="w-3.5 h-3.5" />}
                  >
                    {connectingDrive
                      ? 'Connecting...'
                      : driveConnection?.connection_status === 'expired'
                      ? 'Reconnect Google Drive'
                      : 'Connect Google Drive'}
                  </Button>
                </div>
              </div>
            )
          ) : !driveStatus?.api_key_configured ? (
            <Alert variant="warning" title="Google Drive API Key Not Configured">
              Public folder indexing requires <code>GOOGLE_DRIVE_API_KEY</code> on the backend. Use the <strong>My Google Drive (OAuth 2.0)</strong> tab to access your authorized folders.
            </Alert>
          ) : (
            <form
              onSubmit={async e => {
                e.preventDefault()
                const fid = folderIdInput.trim()
                if (!fid) return
                setStartingIndex(true)
                try {
                  const job = await driveService.indexPublicFolder(fid, {
                    shareToCws: true,
                    runCloudVision: runVisionOnIndex,
                  })
                  setActiveSyncJobId(job.job_id)
                  setActiveSyncJob({
                    id: job.job_id,
                    started_at: new Date().toISOString(),
                    status: job.status,
                    files_scanned: 0,
                    files_added: 0,
                    files_updated: 0,
                    files_skipped: 0,
                    execution_mode: job.execution_mode,
                    durable: job.durable,
                    error_count: 0,
                    success: true,
                  })
                  showToast({
                    type: 'success',
                    title: 'Indexing Started',
                    message: job.message,
                  })
                  setShowIndexModal(false)
                  setFolderIdInput('')
                } catch (err: any) {
                  showToast({
                    type: 'error',
                    title: 'Folder Indexing Failed',
                    message: err?.message || 'Unable to access public Google Drive folder.',
                  })
                } finally {
                  setStartingIndex(false)
                }
              }}
              className="space-y-4 text-xs"
            >
              <Alert variant="info" title="In-Process Background Execution">
                Public folder indexing runs in-process on the backend and skips duplicate Drive file IDs. For private folders, switch to the <strong>My Google Drive (OAuth 2.0)</strong> tab.
              </Alert>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Public Google Drive Folder ID</label>
                <input
                  type="text"
                  required
                  value={folderIdInput}
                  onChange={e => setFolderIdInput(e.target.value)}
                  placeholder="e.g. 1AbCdEfGhIjKlMnOpQrStUvWxYz"
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
                />
              </div>
              <label className="flex items-center gap-2 text-slate-700">
                <input
                  type="checkbox"
                  checked={runVisionOnIndex}
                  onChange={e => setRunVisionOnIndex(e.target.checked)}
                  className="rounded border-slate-300"
                />
                <span>Run Cloud Vision (Label Detection & Object Localization) on newly imported images</span>
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setShowIndexModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" size="sm" isLoading={startingIndex}>
                  Start Background Index
                </Button>
              </div>
            </form>
          )}
        </div>
      </Modal>
    </div>
  )
}
