import React, { useState } from 'react'
import { MediaItem } from '../../types/media'
import { Link } from 'react-router-dom'
import {
  Check,
  X,
  Plus,
  ExternalLink,
  Sparkles,
  ShieldCheck,
  AlertCircle,
  Clock,
} from 'lucide-react'
import { aiReviewService } from '../../services/ai-review.service'
import { useToast } from '../../context/ToastContext'
import { useAuth } from '../../context/AuthContext'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'

interface ReviewCardProps {
  media: MediaItem
  onUpdated: (updated: MediaItem) => void
}

export const ReviewCard: React.FC<ReviewCardProps> = ({ media, onUpdated }) => {
  const { user, permissions } = useAuth()
  const { showToast } = useToast()
  const [manualTagInput, setManualTagInput] = useState('')
  const [isSubmittingManual, setIsSubmittingManual] = useState(false)
  const [isProcessingBulk, setIsProcessingBulk] = useState(false)

  const pendingTags = media.detailed_tags?.filter(t => t.status === 'suggested') || []
  const verifiedTags = media.detailed_tags?.filter(t => t.status === 'approved') || []
  const rejectedTags = media.detailed_tags?.filter(t => t.status === 'rejected') || []

  const handleApproveTag = async (tagId: string, tagName: string) => {
    try {
      const updated = await aiReviewService.approveTag(media.id, tagId, user.name)
      showToast({
        type: 'success',
        title: 'Tag Verified',
        message: `Approved tag "${tagName}" for ${media.file_name}`,
      })
      onUpdated(updated)
    } catch {
      showToast({ type: 'error', title: 'Approval Error', message: 'Unable to approve tag' })
    }
  }

  const handleRejectTag = async (tagId: string, tagName: string) => {
    try {
      const updated = await aiReviewService.rejectTag(media.id, tagId, user.name)
      showToast({
        type: 'info',
        title: 'Tag Rejected',
        message: `Rejected AI suggestion "${tagName}"`,
      })
      onUpdated(updated)
    } catch {
      showToast({ type: 'error', title: 'Rejection Error', message: 'Unable to reject tag' })
    }
  }

  const handleAddManualTag = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!manualTagInput.trim()) return

    setIsSubmittingManual(true)
    try {
      const updated = await aiReviewService.addManualTag(media.id, manualTagInput.trim(), user.name)
      showToast({
        type: 'success',
        title: 'Manual Tag Added',
        message: `Added verified tag "${manualTagInput.trim()}"`,
      })
      setManualTagInput('')
      onUpdated(updated)
    } catch {
      showToast({ type: 'error', title: 'Error', message: 'Failed to add manual tag' })
    } finally {
      setIsSubmittingManual(false)
    }
  }

  const handleApproveAll = async () => {
    setIsProcessingBulk(true)
    try {
      const updated = await aiReviewService.approveAllForMedia(media.id, user.name)
      showToast({
        type: 'success',
        title: 'All Suggestions Approved',
        message: `Approved ${pendingTags.length} tags for ${media.file_name}`,
      })
      onUpdated(updated)
    } finally {
      setIsProcessingBulk(false)
    }
  }

  const handleRejectAll = async () => {
    setIsProcessingBulk(true)
    try {
      const updated = await aiReviewService.rejectAllForMedia(media.id, user.name)
      showToast({
        type: 'info',
        title: 'All Suggestions Rejected',
        message: `Rejected ${pendingTags.length} tags for ${media.file_name}`,
      })
      onUpdated(updated)
    } finally {
      setIsProcessingBulk(false)
    }
  }

  return (
    <div className="bg-white rounded-xl border border-cws-border overflow-hidden shadow-subtle p-5 space-y-4">
      {/* Header Info */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-cws-borderSubtle">
        <div className="flex items-center gap-3">
          <img
            src={media.thumbnail_url}
            alt={media.file_name}
            className="w-14 h-14 rounded-lg object-cover bg-slate-100 shrink-0"
          />
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-sm font-bold text-cws-navy hover:underline">
                <Link to={`/media/${media.id}`}>{media.file_name}</Link>
              </h4>
              <a
                href={media.drive_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-slate-400 hover:text-cws-navy p-0.5"
                title="Open in Google Drive"
              >
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
            <p className="text-xs text-cws-text-secondary mt-0.5">
              {media.species_common ? (
                <span className="font-medium text-slate-800">{media.species_common} • </span>
              ) : null}
              {media.location || 'Location unrecorded'} • Captured: {media.capture_date || 'N/A'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto">
          {pendingTags.length > 0 ? (
            <Badge variant="warning" size="sm" icon={<Clock className="w-3 h-3" />}>
              {pendingTags.length} Suggestion{pendingTags.length > 1 ? 's' : ''} Pending
            </Badge>
          ) : (
            <Badge variant="success" size="sm" icon={<ShieldCheck className="w-3 h-3" />}>
              Fully Reviewed
            </Badge>
          )}
        </div>
      </div>

      {/* AI Suggestions Review Section */}
      <div className="space-y-2.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-bold text-cws-navy uppercase tracking-wider">
            <Sparkles className="w-4 h-4 text-cws-yellow-dark" />
            <span>AI Suggested Labels (Pending Human Verification)</span>
          </div>

          {permissions.canReviewTags && pendingTags.length > 1 && (
            <div className="flex items-center gap-2">
              <button
                onClick={handleApproveAll}
                disabled={isProcessingBulk}
                className="text-xs text-emerald-700 hover:underline font-medium"
              >
                Approve All
              </button>
              <span className="text-slate-300">|</span>
              <button
                onClick={handleRejectAll}
                disabled={isProcessingBulk}
                className="text-xs text-rose-600 hover:underline font-medium"
              >
                Reject All
              </button>
            </div>
          )}
        </div>

        {pendingTags.length === 0 ? (
          <div className="p-3 bg-slate-50 rounded-lg text-xs text-slate-500 italic">
            No pending AI suggestions for this file. All labels have been verified or rejected.
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {pendingTags.map(tag => (
              <div
                key={tag.id}
                className="flex items-center gap-2 pl-3 pr-1 py-1 rounded-lg bg-amber-50/70 border border-amber-200 text-xs font-medium text-amber-900 shadow-xs"
              >
                <span>{tag.name}</span>
                {tag.confidence && (
                  <span className="text-[10px] bg-amber-200/80 text-amber-900 px-1.5 py-0.2 rounded font-semibold">
                    {Math.round(tag.confidence * 100)}%
                  </span>
                )}
                {permissions.canReviewTags ? (
                  <div className="flex items-center gap-0.5 ml-1 pl-1 border-l border-amber-300">
                    <button
                      onClick={() => handleApproveTag(tag.id, tag.name)}
                      className="p-1 rounded text-emerald-700 hover:bg-emerald-100 transition-colors"
                      title={`Approve "${tag.name}"`}
                    >
                      <Check className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => handleRejectTag(tag.id, tag.name)}
                      className="p-1 rounded text-rose-600 hover:bg-rose-100 transition-colors"
                      title={`Reject "${tag.name}"`}
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ) : (
                  <span className="text-[10px] text-amber-700 italic pl-1">Reviewer only</span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Human-Verified Tags Section */}
      <div className="space-y-2 pt-2 border-t border-cws-borderSubtle">
        <div className="flex items-center gap-1.5 text-xs font-bold text-slate-600 uppercase tracking-wider">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
          <span>Verified Searchable Tags ({verifiedTags.length})</span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {verifiedTags.length === 0 ? (
            <span className="text-xs text-slate-400 italic">No verified tags yet.</span>
          ) : (
            verifiedTags.map(tag => (
              <span
                key={tag.id}
                className="inline-flex items-center gap-1 text-xs px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium"
              >
                <span>{tag.name}</span>
                {tag.source === 'manual' && (
                  <span className="text-[9px] text-emerald-600 uppercase tracking-wider">(manual)</span>
                )}
              </span>
            ))
          )}
        </div>
      </div>

      {/* Manual Tag Adding Form */}
      {permissions.canReviewTags && (
        <form
          onSubmit={handleAddManualTag}
          className="flex items-center gap-2 pt-2 border-t border-cws-borderSubtle"
        >
          <input
            type="text"
            value={manualTagInput}
            onChange={e => setManualTagInput(e.target.value)}
            placeholder="Add a verified tag manually (e.g. 'Nagarahole North', 'Male adult')..."
            className="flex-1 text-xs rounded-lg border border-cws-border px-3 py-1.5 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
          />
          <Button
            type="submit"
            variant="outline"
            size="sm"
            isLoading={isSubmittingManual}
            disabled={!manualTagInput.trim()}
            leftIcon={<Plus className="w-3.5 h-3.5" />}
          >
            Add Tag
          </Button>
        </form>
      )}
    </div>
  )
}
