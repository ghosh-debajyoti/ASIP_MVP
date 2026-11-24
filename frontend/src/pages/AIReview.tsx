import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { aiReviewService } from '../services/ai-review.service'
import { ReviewCard } from '../components/reviews/ReviewCard'
import { Skeleton } from '../components/ui/Skeleton'
import { Alert } from '../components/ui/Alert'
import { useAuth } from '../context/AuthContext'
import { CheckSquare, Sparkles, Filter, Search, UserCheck } from 'lucide-react'

export const AIReview: React.FC = () => {
  const { user, permissions, setRole } = useAuth()
  const queryClient = useQueryClient()
  const [filterMode, setFilterMode] = useState<'pending' | 'all'>('pending')
  const [searchQuery, setSearchQuery] = useState('')

  const { data: mediaItems, isLoading, refetch } = useQuery({
    queryKey: ['aiReviews'],
    queryFn: () => aiReviewService.getPendingReviewMedia(),
  })

  const filteredItems = (mediaItems || []).filter(item => {
    if (filterMode === 'pending') {
      const hasPending = item.detailed_tags?.some(t => t.status === 'suggested')
      if (!hasPending && item.review_status !== 'pending') return false
    }

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase()
      const matchFile = item.file_name.toLowerCase().includes(q)
      const matchSpecies = item.species_common?.toLowerCase().includes(q)
      const matchTag = item.ai_suggested_tags.some(t => t.toLowerCase().includes(q))
      if (!matchFile && !matchSpecies && !matchTag) return false
    }

    return true
  })

  const pendingCount = (mediaItems || []).filter(
    item => item.detailed_tags?.some(t => t.status === 'suggested') || item.review_status === 'pending'
  ).length

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-cws-navy tracking-tight flex items-center gap-2">
            <span>AI Tag Review Queue</span>
            {pendingCount > 0 && (
              <span className="text-xs bg-amber-100 text-amber-900 border border-amber-300 px-2.5 py-0.5 rounded-full font-semibold">
                {pendingCount} Pending
              </span>
            )}
          </h1>
          <p className="text-sm text-cws-text-secondary mt-1">
            Review and verify AI-generated labels from Google Cloud Vision before they become searchable metadata.
          </p>
        </div>
      </div>

      {/* Role Permission Alert */}
      {!permissions.canReviewTags && (
        <Alert variant="warning" title="Read-Only Review Mode">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <span>
              You are currently signed in with the <strong>{user.role}</strong> role. Review actions
              (approving/rejecting tags) are restricted to Reviewers and Administrators.
            </span>
            <button
              onClick={() => setRole('reviewer')}
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-amber-600 text-white text-xs font-semibold hover:bg-amber-700 transition-colors shrink-0"
            >
              <UserCheck className="w-3.5 h-3.5" />
              <span>Switch to Reviewer Role</span>
            </button>
          </div>
        </Alert>
      )}

      {/* Controls & Filter Bar */}
      <div className="bg-white rounded-xl border border-cws-border p-4 shadow-subtle flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Filter by filename, species or suggested tag..."
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-lg border border-cws-border bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
          />
        </div>

        <div className="flex items-center gap-2 self-end sm:self-auto">
          <span className="text-xs text-cws-text-muted">Show:</span>
          <div className="flex items-center rounded-lg border border-cws-border overflow-hidden bg-slate-50 text-xs">
            <button
              onClick={() => setFilterMode('pending')}
              className={`px-3 py-1.5 transition-colors font-medium ${
                filterMode === 'pending'
                  ? 'bg-white text-cws-navy font-bold shadow-xs'
                  : 'text-slate-500 hover:text-cws-navy'
              }`}
            >
              Pending ({pendingCount})
            </button>
            <button
              onClick={() => setFilterMode('all')}
              className={`px-3 py-1.5 transition-colors font-medium ${
                filterMode === 'all'
                  ? 'bg-white text-cws-navy font-bold shadow-xs'
                  : 'text-slate-500 hover:text-cws-navy'
              }`}
            >
              All Records ({mediaItems?.length ?? 0})
            </button>
          </div>
        </div>
      </div>

      {/* Review Queue List */}
      {isLoading ? (
        <div className="space-y-4">
          {[1, 2, 3].map(n => (
            <Skeleton key={n} className="h-44 rounded-xl" />
          ))}
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="bg-white rounded-xl border border-cws-border p-12 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-emerald-50 flex items-center justify-center mx-auto text-emerald-600">
            <CheckSquare className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-cws-navy">All caught up!</h3>
          <p className="text-xs text-cws-text-secondary max-w-md mx-auto">
            {filterMode === 'pending'
              ? 'There are currently no AI label suggestions awaiting human verification.'
              : 'No media records match your filter query.'}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredItems.map(item => (
            <ReviewCard
              key={item.id}
              media={item}
              onUpdated={updated => {
                queryClient.setQueryData(['aiReviews'], (old: any) =>
                  old ? old.map((m: any) => (m.id === updated.id ? updated : m)) : [updated]
                )
                queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
                queryClient.invalidateQueries({ queryKey: ['mediaItem', updated.id] })
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}
