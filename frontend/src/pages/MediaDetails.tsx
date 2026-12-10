import React, { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { mediaService } from '../services/media.service'
import { driveService } from '../services/drive.service'
import { aiReviewService } from '../services/ai-review.service'
import {
  ChevronLeft,
  ExternalLink,
  Edit3,
  Sparkles,
  ShieldCheck,
  CheckCircle2,
  Clock,
  MapPin,
  Calendar,
  User as UserIcon,
  Layers,
  Lock,
  AlertTriangle,
  Video,
  Check,
  X,
  Plus,
  ImageOff,
  RefreshCw,
  Shield,
  Download,
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Select } from '../components/ui/Select'
import { Input } from '../components/ui/Input'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Skeleton } from '../components/ui/Skeleton'
import { MediaEditModal } from '../components/media/MediaEditModal'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'
import { MediaSourceDetails, UsageRightsStatus } from '../types/media'
import { getOriginalDriveSource } from '../utils/driveSource'
import { getRightsDisplayMeta, normalizeRightsStatus } from '../utils/rights'

export const MediaDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user, permissions } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [manualTagInput, setManualTagInput] = useState('')
  const [addingManualTag, setAddingManualTag] = useState(false)
  const [imgError, setImgError] = useState(false)
  const [sourceStatus, setSourceStatus] = useState<MediaSourceDetails | null>(null)
  const [verifyingSource, setVerifyingSource] = useState(false)
  const [showRightsEditor, setShowRightsEditor] = useState(false)
  const [showRightsHistory, setShowRightsHistory] = useState(false)
  const [savingRights, setSavingRights] = useState(false)
  const [decidingExternal, setDecidingExternal] = useState(false)
  const [exportingBundle, setExportingBundle] = useState(false)
  const [rightsForm, setRightsForm] = useState({
    usage_rights_status: 'unknown' as Exclude<UsageRightsStatus, 'known'>,
    copyright_holder: '',
    usage_license: '',
    usage_restrictions: '',
    credit_requirements: '',
    consent_status: '',
    rights_source: '',
    rights_notes: '',
    reason: '',
  })

  const { data: media, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['mediaItem', id],
    queryFn: () => mediaService.getMediaById(id!),
    enabled: Boolean(id),
    refetchInterval: query =>
      query.state.data?.ai_analysis_status === 'processing' ? 2500 : false,
  })

  const { data: rightsHistory } = useQuery({
    queryKey: ['mediaRightsHistory', id],
    queryFn: () => mediaService.getRightsHistory(id!),
    enabled: Boolean(id),
  })

  const aiTaggingMutation = useMutation({
    mutationFn: () => {
      const shouldForce = Boolean(
        media?.ai_analysis_status && media.ai_analysis_status !== 'not_analyzed'
      )
      return driveService.analyzeMediaWithAI(id!, {
        background: true,
        force: shouldForce,
      })
    },
    onSuccess: result => {
      queryClient.invalidateQueries({ queryKey: ['mediaItem', id] })
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['cloudVisionStatus'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      const isQueued = 'queued' in result && result.queued
      showToast({
        type: 'success',
        title: isQueued ? 'AI Analysis Queued' : 'AI Analysis Complete',
        message: isQueued
          ? 'Processing image with backend AI Vision in the background.'
          : 'Structured AI suggestions generated for review.',
      })
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'AI Analysis Failed',
        message: err instanceof Error ? err.message : 'Unable to run AI vision analysis',
      })
    },
  })

  const handleTagAction = async (action: () => Promise<any>, successTitle: string) => {
    try {
      const updated = await action()
      queryClient.setQueryData(['mediaItem', id], updated)
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({ type: 'success', title: successTitle })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Review Action Failed',
        message: err?.message || 'Permission or network error',
      })
    }
  }

  const handleAddManualTag = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!manualTagInput.trim() || !id) return
    setAddingManualTag(true)
    try {
      const updated = await aiReviewService.addManualTag(
        id,
        manualTagInput.trim(),
        user?.full_name || user?.name
      )
      queryClient.setQueryData(['mediaItem', id], updated)
      queryClient.invalidateQueries({ queryKey: ['media'] })
      setManualTagInput('')
      showToast({ type: 'success', title: 'Manual Tag Added' })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Failed to Add Tag',
        message: err?.message || 'Unable to save manual tag',
      })
    } finally {
      setAddingManualTag(false)
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Skeleton className="h-96 lg:col-span-2 rounded-2xl" />
          <Skeleton className="h-96 rounded-2xl" />
        </div>
      </div>
    )
  }

  if (isError || !media) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-4">
        <h3 className="text-base font-semibold text-slate-900">Unable to load media record</h3>
        <p className="text-xs text-slate-500">
          {(error as Error)?.message || 'The requested media item does not exist or access is restricted.'}
        </p>
        <div className="flex items-center justify-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Retry
          </Button>
          <Button variant="primary" size="sm" onClick={() => navigate('/media')}>
            Back to Media Library
          </Button>
        </div>
      </div>
    )
  }

  const isVideo = media.media_type === 'video'
  const pendingTags = media.detailed_tags?.filter(t => t.status === 'suggested') || []
  const verifiedTags = media.detailed_tags?.filter(t => t.status === 'approved') || []
  const wildlife = media.ai_wildlife_metadata?.wildlife_metadata
  const quality = media.ai_wildlife_metadata?.image_quality
  const originalSource = getOriginalDriveSource(
    sourceStatus
      ? {
          ...media,
          original_url: sourceStatus.original_url,
          source_available: sourceStatus.source_available,
          drive_file_id: sourceStatus.drive_file_id || media.drive_file_id,
          source_provider: sourceStatus.source_provider,
        }
      : media
  )
  const isSourceInaccessible = Boolean(
    sourceStatus &&
      ['not_found', 'permission_denied', 'expired', 'connection_missing', 'missing_reference'].includes(
        sourceStatus.accessibility_status
      )
  )

  const handleVerifySource = async () => {
    if (!id) return
    setVerifyingSource(true)
    try {
      const res = await mediaService.getMediaSource(id, true)
      setSourceStatus(res)
      if (res.accessibility_status === 'verified') {
        showToast({
          type: 'success',
          title: 'Original Source Verified',
          message: res.status_message,
        })
      } else if (
        ['not_found', 'permission_denied', 'expired', 'connection_missing', 'missing_reference'].includes(
          res.accessibility_status
        )
      ) {
        showToast({
          type: 'warning',
          title: 'Original Source Issue',
          message: res.status_message,
        })
      } else {
        showToast({
          type: 'info',
          title: 'Source Check',
          message: res.status_message,
        })
      }
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Verification Failed',
        message: err?.message || 'Unable to verify original Google Drive file accessibility.',
      })
    } finally {
      setVerifyingSource(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <Link
          to="/media"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900 transition-colors"
        >
          <ChevronLeft className="w-4 h-4" />
          <span>Back to Media Library</span>
        </Link>

        <div className="flex items-center gap-2">
          {permissions.canEditMetadata && (
            <Button
              variant="outline"
              size="sm"
              leftIcon={<Edit3 className="w-3.5 h-3.5" />}
              onClick={() => setIsEditModalOpen(true)}
            >
              Edit Metadata
            </Button>
          )}

          {originalSource.available && originalSource.url ? (
            <>
              <Button
                variant="outline"
                size="sm"
                isLoading={verifyingSource}
                leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
                onClick={handleVerifySource}
              >
                Verify Source
              </Button>
              <a
                href={originalSource.url}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold transition-colors ${
                  isSourceInaccessible
                    ? 'bg-amber-100 text-amber-900 border border-amber-300 hover:bg-amber-200'
                    : 'bg-slate-900 text-white hover:bg-slate-800'
                }`}
              >
                <span>Open Original in Google Drive</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </>
          ) : (
            <span
              title={originalSource.reason || 'Original Drive link unavailable'}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 border border-slate-200 text-slate-500 text-xs font-medium cursor-not-allowed"
            >
              <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
              <span>Original File Unavailable</span>
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-subtle">
            <div className="relative aspect-16/10 bg-slate-950 flex items-center justify-center">
              {!imgError && (media.preview_url || media.thumbnail_url) ? (
                <img
                  src={media.preview_url || media.thumbnail_url}
                  alt={media.file_name}
                  onError={() => setImgError(true)}
                  className="max-h-full max-w-full object-contain"
                />
              ) : (
                <div className="flex flex-col items-center gap-2 text-slate-400">
                  <ImageOff className="w-8 h-8" />
                  <span className="text-xs">Image preview unavailable</span>
                </div>
              )}
              {isVideo && (
                <div className="absolute top-3 left-3 px-2.5 py-1 rounded-lg bg-slate-900/80 text-white text-xs font-medium flex items-center gap-1.5">
                  <Video className="w-3.5 h-3.5 text-amber-300" />
                  <span>Video</span>
                </div>
              )}
            </div>

            <div className="p-5 flex items-center justify-between gap-4 bg-slate-50/70 border-t border-slate-100">
              <div className="min-w-0">
                <h2 className="text-base font-bold text-slate-900 truncate">{media.file_name}</h2>
                <p className="text-xs text-slate-500 mt-0.5 truncate">
                  {media.mime_type}
                  {media.file_size_bytes ? ` • ${(media.file_size_bytes / 1024 / 1024).toFixed(2)} MB` : ''}
                </p>
              </div>
              {media.review_status === 'verified' ? (
                <Badge variant="success" size="md" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
                  Verified
                </Badge>
              ) : (
                <Badge variant="warning" size="md" icon={<Clock className="w-3.5 h-3.5" />}>
                  Pending Review
                </Badge>
              )}
            </div>
          </div>

          {/* Descriptive Metadata */}
          <Card>
            <CardHeader className="flex items-center justify-between">
              <CardTitle>Descriptive Metadata</CardTitle>
              {permissions.canEditMetadata && (
                <button
                  onClick={() => setIsEditModalOpen(true)}
                  className="text-xs text-cws-navy hover:underline font-semibold"
                >
                  Edit Fields
                </button>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <span className="text-xs text-slate-400 font-medium">Common Species</span>
                  <p className="text-sm font-semibold text-slate-900">
                    {media.species_common || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-medium">Scientific Name</span>
                  <p className="text-sm font-semibold text-slate-900 italic">
                    {media.species_scientific || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-medium">Location</span>
                  <p className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                    <MapPin className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.location || 'Not specified'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-medium">Capture Date</span>
                  <p className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                    <Calendar className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.capture_date || 'Not recorded'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-medium">Contributor</span>
                  <p className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                    <UserIcon className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.photographer || 'Not specified'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-medium">Programme</span>
                  <p className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
                    <Layers className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.programme || 'Not specified'}</span>
                  </p>
                </div>
              </div>

              {(media.ai_wildlife_metadata?.description || media.description) && (
                <div className="pt-3 border-t border-slate-100">
                  <span className="text-xs text-slate-400 font-medium">Description</span>
                  <p className="text-sm text-slate-700 mt-1 leading-relaxed">
                    {media.ai_wildlife_metadata?.description || media.description}
                  </p>
                </div>
              )}

              <div className="pt-3 border-t border-slate-100 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs text-slate-400 font-medium">
                    Original Archive Source Reference
                  </span>
                  {originalSource.available ? (
                    <Badge
                      variant={
                        sourceStatus?.accessibility_status === 'verified'
                          ? 'success'
                          : isSourceInaccessible
                          ? 'warning'
                          : 'info'
                      }
                      size="sm"
                    >
                      {sourceStatus?.accessibility_status === 'verified'
                        ? 'Verified Accessible'
                        : isSourceInaccessible
                        ? 'Access Issue Detected'
                        : 'Linked (Read-Only)'}
                    </Badge>
                  ) : (
                    <Badge variant="warning" size="sm">
                      Reference Unavailable
                    </Badge>
                  )}
                </div>

                {!originalSource.available ? (
                  <Alert variant="warning" title="Original File Reference Unavailable">
                    Original Google Drive file ID or link is missing or invalid for this record. No fabricated Drive link was generated.
                  </Alert>
                ) : sourceStatus ? (
                  <Alert
                    variant={
                      sourceStatus.accessibility_status === 'verified'
                        ? 'info'
                        : isSourceInaccessible
                        ? 'warning'
                        : 'info'
                    }
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span>{sourceStatus.status_message}</span>
                      {sourceStatus.accessibility_status === 'expired' && (
                        <Link
                          to="/settings"
                          className="font-semibold underline hover:text-slate-900 shrink-0"
                        >
                          Reconnect in Settings
                        </Link>
                      )}
                    </div>
                  </Alert>
                ) : null}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div>
                    <span className="text-slate-400">Source Provider</span>
                    <p className="font-medium text-slate-800 mt-0.5">
                      {media.source_provider === 'google_drive'
                        ? 'Google Drive'
                        : media.source_provider || 'Not recorded'}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Drive File ID</span>
                    <p className="font-mono text-slate-800 mt-0.5 truncate" title={media.drive_file_id || ''}>
                      {media.drive_file_id || 'Missing'}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Parent Folder ID</span>
                    <p className="font-mono text-slate-800 mt-0.5 truncate">
                      {sourceStatus?.parent_folder_id || media.parent_folder_id || 'Not recorded'}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Last Indexed</span>
                    <p className="font-medium text-slate-800 mt-0.5">
                      {media.last_synced_at
                        ? media.last_synced_at.replace('T', ' ').slice(0, 19)
                        : media.created_at
                        ? media.created_at.replace('T', ' ').slice(0, 19)
                        : 'Not recorded'}
                    </p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* AI Tag Review & Verification */}
          <Card>
            <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cws-navy" />
                <CardTitle>AI Tags & Verification</CardTitle>
              </div>
              {permissions.canReviewTags && pendingTags.length > 0 && (
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      handleTagAction(
                        () => aiReviewService.approveAllForMedia(media.id, user?.full_name),
                        'Approved All Pending Tags'
                      )
                    }
                  >
                    Approve All ({pendingTags.length})
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      handleTagAction(
                        () => aiReviewService.rejectAllForMedia(media.id, user?.full_name),
                        'Rejected All Pending Tags'
                      )
                    }
                  >
                    Reject All
                  </Button>
                </div>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              {pendingTags.length > 0 ? (
                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    Pending AI Suggestions
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {pendingTags.map(tag => (
                      <div
                        key={tag.id}
                        className="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900"
                      >
                        <span className="font-medium">{tag.name}</span>
                        {tag.confidence !== undefined && tag.confidence !== null && (
                          <span className="text-[11px] text-amber-700 font-semibold">
                            {Math.round(tag.confidence * 100)}%
                          </span>
                        )}
                        {permissions.canReviewTags && (
                          <div className="flex items-center gap-1 ml-1 pl-1.5 border-l border-amber-200">
                            <button
                              onClick={() =>
                                handleTagAction(
                                  () => aiReviewService.approveTag(media.id, tag.id, user?.full_name),
                                  `Approved "${tag.name}"`
                                )
                              }
                              className="p-0.5 rounded hover:bg-emerald-100 text-emerald-700"
                              title="Approve tag"
                            >
                              <Check className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() =>
                                handleTagAction(
                                  () => aiReviewService.rejectTag(media.id, tag.id, user?.full_name),
                                  `Rejected "${tag.name}"`
                                )
                              }
                              className="p-0.5 rounded hover:bg-rose-100 text-rose-700"
                              title="Reject tag"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-400">No pending AI tag suggestions for this record.</p>
              )}

              <div className="space-y-2 pt-3 border-t border-slate-100">
                <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Verified Tags ({verifiedTags.length})</span>
                </div>
                {verifiedTags.length === 0 ? (
                  <p className="text-xs text-slate-400 italic">No verified tags yet.</p>
                ) : (
                  <div className="flex flex-wrap gap-1.5">
                    {verifiedTags.map(tag => (
                      <Badge key={tag.id} variant="success" size="sm">
                        {tag.name}
                      </Badge>
                    ))}
                  </div>
                )}
              </div>

              {(permissions.canEditMetadata || permissions.canReviewTags) && (
                <form
                  onSubmit={handleAddManualTag}
                  className="flex items-center gap-2 pt-3 border-t border-slate-100"
                >
                  <input
                    type="text"
                    value={manualTagInput}
                    onChange={e => setManualTagInput(e.target.value)}
                    placeholder="Add verified manual tag or category..."
                    className="flex-1 text-xs px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
                  />
                  <Button
                    type="submit"
                    variant="outline"
                    size="sm"
                    isLoading={addingManualTag}
                    leftIcon={<Plus className="w-3.5 h-3.5" />}
                  >
                    Add Tag
                  </Button>
                </form>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          {/* Structured AI Categories & Model Tracking */}
          <Card>
            <CardHeader className="flex items-center justify-between">
              <CardTitle>AI Classification</CardTitle>
              <Badge
                variant={
                  media.ai_analysis_status === 'completed'
                    ? 'success'
                    : media.ai_analysis_status === 'processing'
                    ? 'info'
                    : media.ai_analysis_status === 'failed'
                    ? 'danger'
                    : media.ai_analysis_status === 'uncertain'
                    ? 'warning'
                    : 'neutral'
                }
                size="sm"
              >
                {media.ai_analysis_status.replace('_', ' ')}
              </Badge>
            </CardHeader>
            <CardContent className="space-y-4">
              {media.ai_wildlife_metadata?.uncertain && (
                <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>
                    <strong>Uncertain classification:</strong>{' '}
                    {media.ai_wildlife_metadata.uncertainty_reason ||
                      'Insufficient visual detail for confident identification.'}
                  </span>
                </div>
              )}

              {media.ai_error_message && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
                  {media.ai_error_message}
                </div>
              )}

              <div className="space-y-2">
                <span className="text-xs text-slate-400 font-medium">Categories & Confidence</span>
                {media.ai_categories?.length > 0 ? (
                  <div className="space-y-2">
                    {media.ai_categories.map(cat => (
                      <div key={cat.name} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-slate-800">{cat.name}</span>
                          <span className="text-slate-500 font-semibold">
                            {Math.round(cat.confidence * 100)}%
                          </span>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                          <div
                            className="h-full bg-cws-navy rounded-full"
                            style={{ width: `${Math.round(cat.confidence * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 italic">No AI categories recorded yet.</p>
                )}
              </div>

              {(wildlife?.behaviour || wildlife?.habitat || quality?.quality) && (
                <div className="pt-3 border-t border-slate-100 space-y-2 text-xs">
                  {wildlife?.behaviour && (
                    <div>
                      <span className="text-slate-400">Behaviour: </span>
                      <span className="text-slate-800 font-medium">{wildlife.behaviour}</span>
                    </div>
                  )}
                  {wildlife?.habitat && (
                    <div>
                      <span className="text-slate-400">Habitat: </span>
                      <span className="text-slate-800 font-medium">{wildlife.habitat}</span>
                    </div>
                  )}
                  {quality?.quality && (
                    <div>
                      <span className="text-slate-400">Image Quality: </span>
                      <span className="text-slate-800 font-medium capitalize">
                        {quality.quality}
                        {quality.clarity_score ? ` (${Math.round(quality.clarity_score * 100)}% clarity)` : ''}
                      </span>
                    </div>
                  )}
                </div>
              )}

              {media.ai_wildlife_metadata?.cloud_vision?.objects &&
                media.ai_wildlife_metadata.cloud_vision.objects.length > 0 && (
                  <div className="pt-3 border-t border-slate-100 space-y-2">
                    <span className="text-xs text-slate-400 font-medium">
                      Localized Objects (Cloud Vision)
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {media.ai_wildlife_metadata.cloud_vision.objects.map((obj, idx) => (
                        <Badge key={`${obj.name}-${idx}`} variant="neutral" size="sm">
                          {obj.name} · {Math.round(obj.confidence * 100)}%
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

              {media.ai_model && (
                <div className="pt-2 border-t border-slate-100 text-[11px] text-slate-400">
                  Model: <span className="font-mono text-slate-600">{media.ai_model}</span>
                  {media.ai_processing_ms !== null && media.ai_processing_ms !== undefined
                    ? ` • ${media.ai_processing_ms} ms`
                    : ''}
                </div>
              )}

              {permissions.canEditMetadata && (
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={aiTaggingMutation.isPending}
                  onClick={() => aiTaggingMutation.mutate()}
                  className="w-full"
                  leftIcon={<Sparkles className="w-3.5 h-3.5 text-cws-navy" />}
                >
                  Run AI Image Analysis
                </Button>
              )}
            </CardContent>
          </Card>

          {/* Usage Rights */}
          {(() => {
            const rightsMeta = getRightsDisplayMeta(media.usage_rights_status)
            const isRightsReviewer = Boolean(
              permissions.canVerifyRights || user?.role === 'admin' || user?.role === 'reviewer'
            )
            const canApproveExternal = Boolean(
              permissions.canApproveExternalUse || user?.role === 'admin' || user?.role === 'reviewer'
            )
            const extStatus = media.external_use_status || 'blocked'
            const auditItems = rightsHistory?.items || []

            const openRightsEditor = () => {
              setRightsForm({
                usage_rights_status: normalizeRightsStatus(media.usage_rights_status),
                copyright_holder: media.copyright_holder || '',
                usage_license: media.usage_license || '',
                usage_restrictions: media.usage_restrictions || '',
                credit_requirements: media.credit_requirements || '',
                consent_status: media.consent_status || '',
                rights_source: media.rights_source || '',
                rights_notes: media.rights_notes || '',
                reason: '',
              })
              setShowRightsEditor(prev => !prev)
            }

            const handleSaveRights = async (e: React.FormEvent) => {
              e.preventDefault()
              if (!id) return
              setSavingRights(true)
              try {
                const updated = await mediaService.updateMediaRights(id, rightsForm)
                queryClient.setQueryData(['mediaItem', id], updated)
                queryClient.invalidateQueries({ queryKey: ['media'] })
                queryClient.invalidateQueries({ queryKey: ['mediaRightsHistory', id] })
                setShowRightsEditor(false)
                showToast({
                  type: 'success',
                  title: 'Usage Rights Updated',
                  message: `Rights status set to ${getRightsDisplayMeta(updated.usage_rights_status).label}.`,
                })
              } catch (err: any) {
                showToast({
                  type: 'error',
                  title: 'Rights Update Failed',
                  message: err?.message || 'Unable to update usage rights.',
                })
              } finally {
                setSavingRights(false)
              }
            }

            const handleExternalDecision = async (approved: boolean) => {
              if (!id) return
              setDecidingExternal(true)
              try {
                const updated = await mediaService.decideExternalUse(id, approved)
                queryClient.setQueryData(['mediaItem', id], updated)
                queryClient.invalidateQueries({ queryKey: ['media'] })
                queryClient.invalidateQueries({ queryKey: ['mediaRightsHistory', id] })
                showToast({
                  type: 'success',
                  title: approved ? 'Approved for External Use' : 'External-Use Approval Revoked',
                })
              } catch (err: any) {
                showToast({
                  type: 'error',
                  title: 'External Use Action Blocked',
                  message: err?.message || 'Unable to change external-use status.',
                })
              } finally {
                setDecidingExternal(false)
              }
            }

            const handleExternalExport = async () => {
              if (!id) return
              setExportingBundle(true)
              try {
                const bundle = await mediaService.getExternalExport(id)
                const blob = new Blob([JSON.stringify(bundle, null, 2)], {
                  type: 'application/json',
                })
                const url = URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url
                a.download = `${media.file_name.replace(/\s+/g, '_')}_rights_clearance.json`
                document.body.appendChild(a)
                a.click()
                document.body.removeChild(a)
                URL.revokeObjectURL(url)
                showToast({
                  type: 'success',
                  title: 'External Citation Bundle Exported',
                  message: 'Verified rights and attribution metadata downloaded.',
                })
              } catch (err: any) {
                showToast({
                  type: 'error',
                  title: 'Export Blocked',
                  message: err?.message || 'External export is blocked by usage-rights policy.',
                })
              } finally {
                setExportingBundle(false)
              }
            }

            return (
              <Card>
                <CardHeader className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Lock className="w-4 h-4 text-slate-600" />
                    <CardTitle>Usage Rights & Protection</CardTitle>
                  </div>
                  {isRightsReviewer && (
                    <button
                      type="button"
                      onClick={openRightsEditor}
                      className="text-xs font-semibold text-cws-navy hover:underline"
                    >
                      {showRightsEditor ? 'Close' : 'Review Rights'}
                    </button>
                  )}
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={rightsMeta.badgeVariant} size="sm">
                      {rightsMeta.label}
                    </Badge>
                    <Badge
                      variant={
                        extStatus === 'approved'
                          ? 'success'
                          : extStatus === 'not_approved'
                          ? 'info'
                          : 'danger'
                      }
                      size="sm"
                    >
                      {extStatus === 'approved'
                        ? 'External Use Approved'
                        : extStatus === 'not_approved'
                        ? 'Eligible — Awaiting Approval'
                        : 'External Use Blocked'}
                    </Badge>
                  </div>

                  {extStatus !== 'approved' && (
                    <Alert
                      variant={
                        rightsMeta.status === 'restricted'
                          ? 'error'
                          : rightsMeta.status === 'cleared'
                          ? 'info'
                          : 'warning'
                      }
                    >
                      {media.external_use_block_reason || rightsMeta.summary}
                    </Alert>
                  )}

                  <div className="space-y-2.5">
                    <div>
                      <span className="text-slate-400">Copyright Holder</span>
                      <p className="font-medium text-slate-800 mt-0.5">
                        {media.copyright_holder || 'Not provided'}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">License Type</span>
                      <p className="font-medium text-slate-800 mt-0.5">
                        {media.usage_license || 'Unknown / Not provided'}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Usage Restrictions</span>
                      <p className="text-slate-700 mt-0.5">
                        {media.usage_restrictions ||
                          (rightsMeta.status === 'restricted'
                            ? 'Restricted — documented conditions apply'
                            : 'None documented')}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Attribution Requirements</span>
                      <p className="text-slate-700 mt-0.5">
                        {media.credit_requirements || 'Not specified'}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Source of Rights Information</span>
                      <p className="text-slate-700 mt-0.5 break-words">
                        {media.rights_source || 'Not provided'}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Verification Status</span>
                      <p className="font-medium text-slate-800 mt-0.5">
                        {media.rights_verified && media.rights_verified_at
                          ? `Verified by ${media.rights_verified_by || 'Reviewer'} on ${media.rights_verified_at
                              .replace('T', ' ')
                              .slice(0, 16)}`
                          : 'Unverified — external distribution blocked'}
                      </p>
                    </div>
                    {media.external_use_status === 'approved' && media.external_use_approved_at && (
                      <div>
                        <span className="text-slate-400">External-Use Approval</span>
                        <p className="font-medium text-emerald-800 mt-0.5">
                          Approved by {media.external_use_approved_by || 'Reviewer'} on{' '}
                          {media.external_use_approved_at.replace('T', ' ').slice(0, 16)}
                        </p>
                      </div>
                    )}
                    {media.rights_notes && (
                      <div>
                        <span className="text-slate-400">Rights Notes</span>
                        <p className="text-slate-600 mt-0.5">{media.rights_notes}</p>
                      </div>
                    )}
                  </div>

                  {isRightsReviewer && showRightsEditor && (
                    <form
                      onSubmit={handleSaveRights}
                      className="pt-3 border-t border-slate-200 space-y-2.5"
                    >
                      <Select
                        label="Rights Status Decision"
                        value={rightsForm.usage_rights_status}
                        onChange={e =>
                          setRightsForm({
                            ...rightsForm,
                            usage_rights_status: e.target.value as Exclude<UsageRightsStatus, 'known'>,
                          })
                        }
                        options={[
                          { value: 'unknown', label: 'Unknown' },
                          { value: 'pending_verification', label: 'Pending Verification' },
                          { value: 'unclear', label: 'Unclear' },
                          { value: 'restricted', label: 'Restricted' },
                          { value: 'cleared', label: 'Cleared (Verified)' },
                        ]}
                      />
                      <Input
                        label="Copyright Holder"
                        value={rightsForm.copyright_holder}
                        onChange={e =>
                          setRightsForm({ ...rightsForm, copyright_holder: e.target.value })
                        }
                        placeholder="e.g. CWS / Photographer Name"
                      />
                      <Input
                        label="License Type"
                        value={rightsForm.usage_license}
                        onChange={e =>
                          setRightsForm({ ...rightsForm, usage_license: e.target.value })
                        }
                        placeholder="e.g. CC-BY-NC 4.0"
                      />
                      <Input
                        label="Source of Rights Info"
                        value={rightsForm.rights_source}
                        onChange={e =>
                          setRightsForm({ ...rightsForm, rights_source: e.target.value })
                        }
                        placeholder="Release form / donor agreement"
                      />
                      <Input
                        label="Usage Restrictions"
                        value={rightsForm.usage_restrictions}
                        onChange={e =>
                          setRightsForm({ ...rightsForm, usage_restrictions: e.target.value })
                        }
                        placeholder="Restrictions if any"
                      />
                      <Input
                        label="Attribution Requirements"
                        value={rightsForm.credit_requirements}
                        onChange={e =>
                          setRightsForm({ ...rightsForm, credit_requirements: e.target.value })
                        }
                        placeholder="Required photo credit"
                      />
                      <Input
                        label="Notes / Audit Reason"
                        value={rightsForm.reason}
                        onChange={e => setRightsForm({ ...rightsForm, reason: e.target.value })}
                        placeholder="Why this status is set"
                      />
                      <Button
                        type="submit"
                        variant="primary"
                        size="sm"
                        isLoading={savingRights}
                        className="w-full"
                      >
                        Save Rights Verification
                      </Button>
                    </form>
                  )}

                  {canApproveExternal && (
                    <div className="pt-3 border-t border-slate-100 space-y-2">
                      {media.external_use_status === 'approved' ? (
                        <Button
                          variant="outline"
                          size="sm"
                          isLoading={decidingExternal}
                          onClick={() => handleExternalDecision(false)}
                          className="w-full"
                        >
                          Revoke External-Use Approval
                        </Button>
                      ) : (
                        <Button
                          variant="primary"
                          size="sm"
                          isLoading={decidingExternal}
                          disabled={!media.external_use_eligible}
                          onClick={() => handleExternalDecision(true)}
                          className="w-full"
                          leftIcon={<Shield className="w-3.5 h-3.5" />}
                        >
                          Approve for External Use
                        </Button>
                      )}
                      {!media.external_use_eligible && (
                        <p className="text-[11px] text-slate-400">
                          Requires both <strong>Cleared</strong> rights and{' '}
                          <strong>Verified</strong> human content review.
                        </p>
                      )}
                    </div>
                  )}

                  {media.external_use_status === 'approved' && (
                    <Button
                      variant="outline"
                      size="sm"
                      isLoading={exportingBundle}
                      onClick={handleExternalExport}
                      className="w-full"
                      leftIcon={<Download className="w-3.5 h-3.5" />}
                    >
                      Export Rights & Citation Bundle
                    </Button>
                  )}

                  <div className="pt-2 border-t border-slate-100">
                    <button
                      type="button"
                      onClick={() => setShowRightsHistory(prev => !prev)}
                      className="text-[11px] font-semibold text-slate-500 hover:text-cws-navy"
                    >
                      {showRightsHistory
                        ? 'Hide Rights Audit Trail'
                        : `View Rights Audit Trail (${auditItems.length})`}
                    </button>
                    {showRightsHistory && (
                      <div className="mt-2 space-y-2 max-h-48 overflow-y-auto">
                        {auditItems.length === 0 ? (
                          <p className="text-[11px] text-slate-400 italic">
                            No rights changes logged yet.
                          </p>
                        ) : (
                          auditItems.map(entry => (
                            <div
                              key={entry.id}
                              className="p-2 rounded-lg bg-slate-50 border border-slate-200 space-y-0.5 text-[11px]"
                            >
                              <div className="font-semibold text-slate-800">{entry.action_label}</div>
                              <div className="text-slate-600">{entry.details}</div>
                              <div className="text-slate-400">
                                {entry.changed_by} ({entry.changed_by_role}) •{' '}
                                {entry.timestamp ? entry.timestamp.replace('T', ' ').slice(0, 16) : ''}
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            )
          })()}
        </div>
      </div>

      {isEditModalOpen && (
        <MediaEditModal
          media={media}
          isOpen={isEditModalOpen}
          onClose={() => setIsEditModalOpen(false)}
          onSuccess={updated => {
            queryClient.setQueryData(['mediaItem', id], updated)
            queryClient.invalidateQueries({ queryKey: ['media'] })
          }}
        />
      )}
    </div>
  )
}
