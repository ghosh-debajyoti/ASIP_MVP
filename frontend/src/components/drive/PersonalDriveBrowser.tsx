import React, { useState, useEffect, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { driveService } from '../../services/drive.service'
import { DriveFileItem, DrivePublicFolderIndexResponse } from '../../types/drive'
import { useToast } from '../../context/ToastContext'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'
import { Alert } from '../ui/Alert'
import {
  Folder,
  FolderOpen,
  Image as ImageIcon,
  RefreshCw,
  ChevronRight,
  CheckSquare,
  Square,
  Download,
  ExternalLink,
  Sparkles,
} from 'lucide-react'

interface PersonalDriveBrowserProps {
  canImport: boolean
  onImportSuccess?: () => void
  onIndexJobStarted?: (job: DrivePublicFolderIndexResponse) => void
  onConnectRequested?: () => void
  onReconnectRequested?: () => void
  maxHeightClass?: string
}

export const PersonalDriveBrowser: React.FC<PersonalDriveBrowserProps> = ({
  canImport,
  onImportSuccess,
  onIndexJobStarted,
  onConnectRequested,
  onReconnectRequested,
  maxHeightClass = 'max-h-72',
}) => {
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [folderId, setFolderId] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [files, setFiles] = useState<DriveFileItem[]>([])
  const [nextPageToken, setNextPageToken] = useState<string | undefined>(undefined)
  const [breadcrumbs, setBreadcrumbs] = useState<Array<{ id: string; name: string }>>([])
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [isExpiredError, setIsExpiredError] = useState(false)
  const [isNotConnectedError, setIsNotConnectedError] = useState(false)
  const [connectingAction, setConnectingAction] = useState(false)
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [failedThumbIds, setFailedThumbIds] = useState<Record<string, boolean>>({})
  const [importing, setImporting] = useState(false)
  const [indexingFolder, setIndexingFolder] = useState(false)

  const [shareToCws, setShareToCws] = useState(true)
  const [runCloudVision, setRunCloudVision] = useState(true)
  const [photographer, setPhotographer] = useState('')
  const [location, setLocation] = useState('')
  const [programme, setProgramme] = useState('')

  const syncConnectionError = useCallback(
    (err: any) => {
      const expired = err?.errorCode === 'DRIVE_TOKEN_EXPIRED' || err?.status === 401
      const notConnected =
        err?.errorCode === 'GOOGLE_DRIVE_CONNECTION_NOT_FOUND' || err?.status === 404
      if (expired || notConnected) {
        queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      }
      return { expired, notConnected }
    },
    [queryClient]
  )

  const handleConnectOrReconnect = async () => {
    if (isExpiredError && onReconnectRequested) {
      onReconnectRequested()
      return
    }
    if (onConnectRequested) {
      onConnectRequested()
      return
    }
    if (onReconnectRequested) {
      onReconnectRequested()
      return
    }
    setConnectingAction(true)
    try {
      const returnTo = window.location.pathname || '/media'
      const res = isExpiredError
        ? await driveService.reconnect({ returnTo })
        : await driveService.getConnectUrl({ returnTo })
      if (res.auth_url) {
        window.location.href = res.auth_url
      }
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Google Drive Connection Error',
        message: err?.message || 'Unable to start Google Drive sign-in.',
      })
      setConnectingAction(false)
    }
  }

  const loadFiles = useCallback(
    async (targetFolderId?: string | null, query?: string, pageToken?: string) => {
      setLoading(true)
      setErrorMsg(null)
      setIsExpiredError(false)
      setIsNotConnectedError(false)
      try {
        const res = await driveService.listUserFiles({
          folderId: targetFolderId && targetFolderId !== 'root' ? targetFolderId : undefined,
          search: query?.trim() || undefined,
          mimeFilter: 'image',
          pageSize: 25,
          pageToken,
        })
        if (pageToken) {
          setFiles(prev => [...prev, ...res.files])
        } else {
          setFiles(res.files)
          setSelectedIds([])
        }
        setNextPageToken(res.next_page_token)
        setBreadcrumbs(res.breadcrumbs || [])
      } catch (err: any) {
        const msg = err?.message || 'Unable to load files from your Google Drive.'
        const { expired, notConnected } = syncConnectionError(err)
        setErrorMsg(msg)
        setIsExpiredError(expired)
        setIsNotConnectedError(notConnected)
        if (!pageToken) {
          setFiles([])
        }
      } finally {
        setLoading(false)
      }
    },
    [syncConnectionError]
  )

  useEffect(() => {
    loadFiles(null, '')
  }, [loadFiles])

  const selectableImageIds = files
    .filter(f => !f.is_folder && !f.already_imported)
    .map(f => f.id)

  const allSelected =
    selectableImageIds.length > 0 && selectableImageIds.every(id => selectedIds.includes(id))

  const handleToggleAll = () => {
    if (allSelected) {
      setSelectedIds([])
    } else {
      setSelectedIds(selectableImageIds)
    }
  }

  const handleImportSelected = async () => {
    if (selectedIds.length === 0) return
    setImporting(true)
    try {
      const res = await driveService.importUserFiles({
        file_ids: selectedIds,
        target_folder_id: folderId || undefined,
        share_to_cws: shareToCws,
        photographer: photographer.trim() || undefined,
        location: location.trim() || undefined,
        programme: programme.trim() || undefined,
        run_cloud_vision: runCloudVision,
      })
      showToast({
        type: 'success',
        title: 'Drive Import Complete',
        message: res.message,
      })
      setSelectedIds([])
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['mediaList'] })
      queryClient.invalidateQueries({ queryKey: ['cloudVisionStatus'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      onImportSuccess?.()
      await loadFiles(folderId, search)
    } catch (err: any) {
      syncConnectionError(err)
      showToast({
        type: 'error',
        title: 'Import Failed',
        message: err?.message || 'Failed to import selected Google Drive files.',
      })
    } finally {
      setImporting(false)
    }
  }

  const handleIndexCurrentFolder = async () => {
    setIndexingFolder(true)
    try {
      const job = await driveService.indexUserFolder(folderId || 'root', {
        shareToCws,
        runCloudVision,
        photographer: photographer.trim() || undefined,
        location: location.trim() || undefined,
        programme: programme.trim() || undefined,
      })
      showToast({
        type: 'success',
        title: 'Folder Indexing Started',
        message: job.message,
      })
      onIndexJobStarted?.(job)
    } catch (err: any) {
      syncConnectionError(err)
      showToast({
        type: 'error',
        title: 'Folder Indexing Failed',
        message: err?.message || 'Failed to start Drive folder indexing.',
      })
    } finally {
      setIndexingFolder(false)
    }
  }

  return (
    <div className="border border-slate-200 rounded-xl overflow-hidden bg-white">
      <div className="bg-slate-50 p-3 border-b border-slate-200 space-y-2">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
          {/* Breadcrumbs */}
          <div className="flex items-center gap-1 text-slate-600 overflow-x-auto">
            {breadcrumbs.length === 0 ? (
              <button
                type="button"
                onClick={() => {
                  setFolderId(null)
                  loadFiles(null, search)
                }}
                className="font-semibold hover:text-cws-navy transition-colors"
              >
                My Google Drive
              </button>
            ) : (
              breadcrumbs.map((crumb, idx) => (
                <React.Fragment key={crumb.id}>
                  {idx > 0 && <ChevronRight className="w-3 h-3 text-slate-400 shrink-0" />}
                  <button
                    type="button"
                    onClick={() => {
                      const target = crumb.id === 'root' ? null : crumb.id
                      setFolderId(target)
                      loadFiles(target, search)
                    }}
                    className={`hover:text-cws-navy truncate max-w-[140px] ${
                      idx === breadcrumbs.length - 1 ? 'font-semibold text-slate-900' : 'font-medium'
                    }`}
                  >
                    {crumb.name}
                  </button>
                </React.Fragment>
              ))
            )}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <form
              onSubmit={e => {
                e.preventDefault()
                loadFiles(folderId, search)
              }}
              className="flex items-center gap-1.5"
            >
              <input
                type="text"
                value={search}
                onChange={e => setSearch(e.target.value)}
                placeholder="Search images in Drive..."
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-900 focus:outline-none focus:ring-1 focus:ring-cws-navy"
              />
              <Button type="submit" variant="outline" size="sm" disabled={loading}>
                Search
              </Button>
            </form>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => loadFiles(folderId, search)}
              leftIcon={<RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />}
            >
              Refresh
            </Button>
          </div>
        </div>

        {canImport && (
          <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-slate-600">
            <div className="flex items-center gap-3">
              {selectableImageIds.length > 0 && (
                <button
                  type="button"
                  onClick={handleToggleAll}
                  className="inline-flex items-center gap-1 font-medium text-cws-navy hover:underline"
                >
                  {allSelected ? 'Deselect All' : `Select All (${selectableImageIds.length})`}
                </button>
              )}
              <label className="inline-flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={runCloudVision}
                  onChange={e => setRunCloudVision(e.target.checked)}
                  className="rounded border-slate-300"
                />
                <Sparkles className="w-3 h-3 text-cws-navy" />
                <span>Run Cloud Vision AI</span>
              </label>
            </div>

            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={indexingFolder || loading}
              onClick={handleIndexCurrentFolder}
              leftIcon={<FolderOpen className="w-3.5 h-3.5" />}
            >
              {indexingFolder ? 'Queueing...' : 'Index Entire Folder'}
            </Button>
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="p-3">
          <Alert
            variant={isExpiredError || isNotConnectedError ? 'warning' : 'error'}
            title={
              isExpiredError
                ? 'Google Drive Authorization Expired'
                : isNotConnectedError
                ? 'Google Drive Not Connected'
                : 'Google Drive Request Failed'
            }
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span>{errorMsg}</span>
              {(isExpiredError || isNotConnectedError) && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={connectingAction}
                  onClick={handleConnectOrReconnect}
                >
                  {connectingAction
                    ? 'Redirecting...'
                    : isExpiredError
                    ? 'Reconnect Drive'
                    : 'Connect Google Drive'}
                </Button>
              )}
            </div>
          </Alert>
        </div>
      )}

      {loading && files.length === 0 ? (
        <div className="p-8 text-center text-xs text-slate-400">
          <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-slate-400" />
          Loading files from your Google Drive...
        </div>
      ) : !errorMsg && files.length === 0 ? (
        <div className="p-8 text-center text-xs text-slate-400">
          No accessible image files or folders found here.
        </div>
      ) : files.length === 0 ? null : (
        <div className={`divide-y divide-slate-100 ${maxHeightClass} overflow-y-auto`}>
          {files.map(file => {
            const isSelected = selectedIds.includes(file.id)
            return (
              <div
                key={file.id}
                className={`flex items-center justify-between gap-2 p-2.5 text-xs transition-colors hover:bg-slate-50 ${
                  isSelected ? 'bg-cws-navy/5' : ''
                }`}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  {file.is_folder ? (
                    <button
                      type="button"
                      onClick={() => {
                        setFolderId(file.id)
                        loadFiles(file.id, '')
                      }}
                      className="text-amber-500 hover:text-amber-600 transition-colors shrink-0"
                      title="Open folder"
                    >
                      <Folder className="w-4 h-4" />
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={!canImport || file.already_imported}
                      onClick={() => {
                        if (!canImport || file.already_imported) return
                        setSelectedIds(prev =>
                          isSelected ? prev.filter(id => id !== file.id) : [...prev, file.id]
                        )
                      }}
                      className="text-slate-400 hover:text-cws-navy disabled:cursor-not-allowed disabled:opacity-40 shrink-0"
                    >
                      {isSelected ? (
                        <CheckSquare className="w-4 h-4 text-cws-navy" />
                      ) : (
                        <Square className="w-4 h-4 text-slate-400" />
                      )}
                    </button>
                  )}

                  {!file.is_folder && (
                    file.thumbnail_url && !failedThumbIds[file.id] ? (
                      <img
                        src={file.thumbnail_url}
                        alt=""
                        loading="lazy"
                        onError={() =>
                          setFailedThumbIds(prev => ({ ...prev, [file.id]: true }))
                        }
                        className="w-7 h-7 rounded object-cover border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div className="w-7 h-7 rounded bg-slate-100 text-slate-400 flex items-center justify-center shrink-0">
                        <ImageIcon className="w-3.5 h-3.5" />
                      </div>
                    )
                  )}

                  {file.is_folder ? (
                    <button
                      type="button"
                      onClick={() => {
                        setFolderId(file.id)
                        loadFiles(file.id, '')
                      }}
                      className="font-medium text-slate-800 hover:text-cws-navy text-left truncate"
                    >
                      {file.name}
                    </button>
                  ) : (
                    <span className="font-medium text-slate-800 truncate">{file.name}</span>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {file.already_imported && (
                    <Badge variant="success" size="sm">Imported</Badge>
                  )}
                  {file.size !== undefined && (
                    <span className="text-slate-400 text-[11px]">
                      {(file.size / (1024 * 1024)).toFixed(1)} MB
                    </span>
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

      {nextPageToken && (
        <div className="p-2.5 bg-slate-50 border-t border-slate-200 text-center">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={loading}
            onClick={() => loadFiles(folderId, search, nextPageToken)}
          >
            Load More
          </Button>
        </div>
      )}

      {canImport && selectedIds.length > 0 && (
        <div className="p-3 bg-slate-50 border-t border-slate-200 space-y-2 text-xs">
          <div className="font-semibold text-slate-800">
            Import Options ({selectedIds.length} files selected)
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              type="text"
              placeholder="Photographer (optional)"
              value={photographer}
              onChange={e => setPhotographer(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
            />
            <input
              type="text"
              placeholder="Location / Reserve (optional)"
              value={location}
              onChange={e => setLocation(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
            />
            <input
              type="text"
              placeholder="Programme (optional)"
              value={programme}
              onChange={e => setProgramme(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <label className="flex items-center gap-1.5 text-slate-700">
              <input
                type="checkbox"
                checked={shareToCws}
                onChange={e => setShareToCws(e.target.checked)}
                className="rounded border-slate-300"
              />
              <span>Share to CWS Institutional Archive (visible to team)</span>
            </label>
            <div className="flex items-center gap-2">
              <Button type="button" variant="ghost" size="sm" onClick={() => setSelectedIds([])}>
                Deselect All
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={importing}
                onClick={handleImportSelected}
                leftIcon={<Download className="w-3.5 h-3.5" />}
              >
                {importing ? 'Importing...' : `Import Selected (${selectedIds.length})`}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
