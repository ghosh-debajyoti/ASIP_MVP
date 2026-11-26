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
} from 'lucide-react'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Skeleton } from '../components/ui/Skeleton'
import { MediaEditModal } from '../components/media/MediaEditModal'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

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

  const { data: media, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['mediaItem', id],
    queryFn: () => mediaService.getMediaById(id!),
    enabled: Boolean(id),
    refetchInterval: query =>
      query.state.data?.ai_analysis_status === 'processing' ? 2500 : false,
  })

  const aiTaggingMutation = useMutation({
    mutationFn: () => {
      const alreadyAnalyzed =
        media?.ai_model === 'google-cloud-vision-v1' &&
        (media?.ai_analysis_status === 'completed' || media?.ai_analysis_status === 'uncertain')
      return driveService.analyzeMediaWithCloudVision(id!, {
        background: true,
        force: alreadyAnalyzed,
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
        title: isQueued ? 'Cloud Vision Analysis Queued' : 'Cloud Vision Analysis Complete',
        message: isQueued
          ? 'Processing with Google Cloud Vision v1 in the background.'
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

          {media.drive_url && (
            <a
              href={media.drive_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors"
            >
              <span>Open Source Link</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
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
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Lock className="w-4 h-4 text-slate-600" />
                <CardTitle>Usage Rights</CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div>
                <Badge
                  variant={
                    media.usage_rights_status === 'known'
                      ? 'success'
                      : media.usage_rights_status === 'restricted'
                      ? 'danger'
                      : 'warning'
                  }
                  size="sm"
                >
                  {media.usage_rights_status}
                </Badge>
              </div>
              <div>
                <span className="text-slate-400">License</span>
                <p className="font-medium text-slate-800 mt-0.5">
                  {media.usage_license || 'Not specified'}
                </p>
              </div>
              {media.credit_requirements && (
                <div>
                  <span className="text-slate-400">Attribution</span>
                  <p className="text-slate-600 mt-0.5">{media.credit_requirements}</p>
                </div>
              )}
            </CardContent>
          </Card>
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
