import React, { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { mediaService } from '../services/media.service'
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
  User,
  Layers,
  FileText,
  Lock,
  Tag,
  AlertTriangle,
  Video,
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

  const { data: media, isLoading, isError } = useQuery({
    queryKey: ['mediaItem', id],
    queryFn: () => mediaService.getMediaById(id!),
    enabled: Boolean(id),
  })

  const aiTaggingMutation = useMutation({
    mutationFn: () => mediaService.triggerAITagging(id!),
    onSuccess: updated => {
      queryClient.setQueryData(['mediaItem', id], updated)
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'AI Analysis Complete',
        message: 'Google Cloud Vision labels generated. Awaiting human verification.',
      })
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'AI Tagging Failed',
        message: err instanceof Error ? err.message : 'Analysis service unreachable',
      })
    },
  })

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
      <div className="bg-white rounded-xl border border-cws-border p-12 text-center space-y-4">
        <h3 className="text-base font-semibold text-cws-navy">Media record not found</h3>
        <p className="text-xs text-cws-text-secondary">
          The requested media item does not exist or has been unindexed.
        </p>
        <Button variant="outline" size="sm" onClick={() => navigate('/media')}>
          Return to Media Library
        </Button>
      </div>
    )
  }

  const isVideo = media.media_type === 'video'

  return (
    <div className="space-y-6">
      {/* Breadcrumb & Navigation */}
      <div className="flex items-center justify-between">
        <Link
          to="/media"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-cws-navy hover:text-cws-green transition-colors"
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

          <a
            href={media.drive_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cws-navy text-white text-xs font-semibold hover:bg-cws-navy-700 transition-colors shadow-subtle"
          >
            <span>Open in Google Drive</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>

      {/* Main Two-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column (2 cols): Media Preview & File Details */}
        <div className="lg:col-span-2 space-y-6">
          {/* Large Preview */}
          <div className="bg-white rounded-2xl border border-cws-border overflow-hidden shadow-card">
            <div className="relative aspect-16/10 bg-slate-950 flex items-center justify-center">
              <img
                src={media.preview_url || media.thumbnail_url}
                alt={media.file_name}
                className="max-h-full max-w-full object-contain"
              />
              {isVideo && (
                <div className="absolute inset-0 bg-cws-navy-950/40 flex items-center justify-center">
                  <div className="w-16 h-16 rounded-full bg-white/20 backdrop-blur-md flex items-center justify-center text-white border border-white/30 shadow-elevated">
                    <Video className="w-8 h-8 text-cws-yellow" />
                  </div>
                </div>
              )}
            </div>

            <div className="p-5 flex items-center justify-between bg-slate-50 border-t border-cws-borderSubtle">
              <div className="truncate">
                <h2 className="text-base font-bold text-cws-navy truncate">{media.file_name}</h2>
                <p className="text-xs text-cws-text-secondary mt-0.5">
                  Drive ID: <span className="font-mono text-slate-500">{media.drive_file_id}</span> •{' '}
                  MIME: {media.mime_type}
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {media.review_status === 'verified' ? (
                  <Badge variant="success" size="md" icon={<CheckCircle2 className="w-3.5 h-3.5" />}>
                    Verified
                  </Badge>
                ) : (
                  <Badge variant="warning" size="md" icon={<Clock className="w-3.5 h-3.5" />}>
                    Review Pending
                  </Badge>
                )}
              </div>
            </div>
          </div>

          {/* Descriptive Metadata Card */}
          <Card>
            <CardHeader className="flex items-center justify-between">
              <CardTitle>Descriptive Metadata</CardTitle>
              {permissions.canEditMetadata && (
                <button
                  onClick={() => setIsEditModalOpen(true)}
                  className="text-xs text-cws-green hover:underline font-semibold"
                >
                  Edit Fields
                </button>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Common Species</span>
                  <p className="text-sm font-semibold text-cws-navy">
                    {media.species_common || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Scientific Name</span>
                  <p className="text-sm font-semibold text-cws-navy italic">
                    {media.species_scientific || 'Not confirmed'}
                  </p>
                </div>
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Capture Location</span>
                  <p className="text-sm font-semibold text-cws-navy flex items-center gap-1.5">
                    <MapPin className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.location || 'Location unrecorded'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Capture Date</span>
                  <p className="text-sm font-semibold text-cws-navy flex items-center gap-1.5">
                    <Calendar className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.capture_date || 'Date not recorded'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Photographer / Contributor</span>
                  <p className="text-sm font-semibold text-cws-navy flex items-center gap-1.5">
                    <User className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.photographer || 'CWS Field Team'}</span>
                  </p>
                </div>
                <div>
                  <span className="text-xs text-cws-text-muted font-medium">Programme / Study</span>
                  <p className="text-sm font-semibold text-cws-navy flex items-center gap-1.5">
                    <Layers className="w-4 h-4 text-slate-400 shrink-0" />
                    <span>{media.programme || 'General Media Archive'}</span>
                  </p>
                </div>
              </div>

              <div className="pt-3 border-t border-cws-borderSubtle">
                <span className="text-xs text-cws-text-muted font-medium">Description</span>
                <p className="text-sm text-cws-text-secondary mt-1 leading-relaxed">
                  {media.description}
                </p>
              </div>

              {media.keywords.length > 0 && (
                <div className="pt-3 border-t border-cws-borderSubtle">
                  <span className="text-xs text-cws-text-muted font-medium">Indexed Keywords</span>
                  <div className="flex flex-wrap gap-1.5 mt-1.5">
                    {media.keywords.map((kw, i) => (
                      <span
                        key={i}
                        className="text-xs px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 font-medium"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column (1 col): AI vs Verified Tags & Usage Rights */}
        <div className="space-y-6">
          {/* Verified Tags Section */}
          <Card>
            <CardHeader className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-600" />
                <CardTitle>Verified Tags</CardTitle>
              </div>
              <Badge variant="success" size="sm">
                Searchable
              </Badge>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-xs text-cws-text-secondary leading-relaxed">
                Human-verified labels actively used by the search index.
              </p>
              <div className="flex flex-wrap gap-1.5">
                {media.verified_tags.length === 0 ? (
                  <span className="text-xs text-slate-400 italic">No verified tags yet.</span>
                ) : (
                  media.verified_tags.map((tag, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium"
                    >
                      <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                      <span>{tag}</span>
                    </span>
                  ))
                )}
              </div>

              {permissions.canReviewTags && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate('/ai-review')}
                  className="w-full mt-2"
                >
                  Manage & Review Tags
                </Button>
              )}
            </CardContent>
          </Card>

          {/* AI Suggested Tags Section */}
          <Card>
            <CardHeader className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cws-yellow-dark" />
                <CardTitle>AI Label Suggestions</CardTitle>
              </div>
              <Badge variant="warning" size="sm">
                Unverified
              </Badge>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-xs text-cws-text-secondary leading-relaxed">
                Labels suggested by automated image analysis. Must be reviewed by authorized staff
                before inclusion in verified search.
              </p>

              <div className="flex flex-wrap gap-2">
                {media.ai_suggested_tags.map((tag, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg bg-amber-50/70 border border-amber-200 text-amber-900 font-medium"
                  >
                    <span>{tag}</span>
                  </span>
                ))}
              </div>

              {permissions.canEditMetadata && (
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={aiTaggingMutation.isPending}
                  onClick={() => aiTaggingMutation.mutate()}
                  className="w-full mt-2"
                  leftIcon={<Sparkles className="w-3.5 h-3.5 text-cws-yellow-dark" />}
                >
                  Re-analyze Image with AI Vision
                </Button>
              )}
            </CardContent>
          </Card>

          {/* Usage Rights & Permissions */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Lock className="w-4 h-4 text-cws-navy" />
                <CardTitle>Usage Rights & Clearance</CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div>
                <span className="text-cws-text-muted font-medium">Status</span>
                <div className="mt-1">
                  {media.usage_rights_status === 'known' ? (
                    <Badge variant="success" size="sm">
                      Known Rights
                    </Badge>
                  ) : media.usage_rights_status === 'restricted' ? (
                    <Badge variant="danger" size="sm">
                      Restricted Access
                    </Badge>
                  ) : (
                    <Badge variant="warning" size="sm">
                      Unknown / Unconfirmed
                    </Badge>
                  )}
                </div>
              </div>

              <div>
                <span className="text-cws-text-muted font-medium">License</span>
                <p className="font-semibold text-cws-navy mt-0.5">
                  {media.usage_license || 'No license specified'}
                </p>
              </div>

              <div>
                <span className="text-cws-text-muted font-medium">Attribution Requirement</span>
                <p className="text-cws-text-secondary mt-0.5">
                  {media.credit_requirements || 'Standard CWS attribution required.'}
                </p>
              </div>

              {media.consent_status && (
                <div>
                  <span className="text-cws-text-muted font-medium">Consent Clearance</span>
                  <p className="text-cws-text-secondary mt-0.5">{media.consent_status}</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Edit Modal */}
      {isEditModalOpen && (
        <MediaEditModal
          media={media}
          isOpen={isEditModalOpen}
          onClose={() => setIsEditModalOpen(false)}
          onSuccess={updated => queryClient.setQueryData(['mediaItem', id], updated)}
        />
      )}
    </div>
  )
}
