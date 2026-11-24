import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Clock,
  Search,
  Filter,
  CheckCircle2,
  Edit,
  Sparkles,
  RefreshCw,
  HardDrive,
  Cloud,
  Sliders,
  Archive,
  User,
  History,
} from 'lucide-react'
import { activityService } from '../services/activity.service'
import { ActivityFilterParams } from '../types/activity'
import { Skeleton } from '../components/ui/Skeleton'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'

export const Activity: React.FC = () => {
  const [filters, setFilters] = useState<ActivityFilterParams>({
    entityType: 'all',
    search: '',
  })

  const { data, isLoading } = useQuery({
    queryKey: ['activity', filters],
    queryFn: () => activityService.getActivity(filters),
    refetchInterval: 8000,
  })

  const getActionIcon = (action: string) => {
    switch (action) {
      case 'tag_approved':
      case 'fact_approved':
        return <CheckCircle2 className="w-4 h-4 text-emerald-600" />
      case 'ai_tagging_triggered':
        return <Sparkles className="w-4 h-4 text-indigo-600" />
      case 'drive_synced':
      case 'box_synced':
        return <RefreshCw className="w-4 h-4 text-blue-600" />
      case 'category_changed':
      case 'media_updated':
        return <Sliders className="w-4 h-4 text-violet-600" />
      default:
        return <Edit className="w-4 h-4 text-slate-600" />
    }
  }

  const getActionBadge = (action: string) => {
    switch (action) {
      case 'ai_tagging_triggered':
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">AI Classification</span>
      case 'tag_approved':
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">Verified</span>
      case 'drive_synced':
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">Drive Sync</span>
      case 'box_synced':
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-sky-50 text-sky-700 border border-sky-200">Box Sync</span>
      case 'category_changed':
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-purple-50 text-purple-700 border border-purple-200">Category Updated</span>
      default:
        return <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200">Update</span>
    }
  }

  const items = data?.items || []

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5">
          <History className="w-6 h-6 text-indigo-600" />
          <span>History & Activity</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          Chronological timeline of automated AI classifications, category changes, metadata reviews, and cloud storage synchronizations.
        </p>
      </div>

      {/* Filter Row */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search || ''}
            onChange={e => setFilters({ ...filters, search: e.target.value })}
            placeholder="Search activity by user, action label, or affected file..."
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex items-center gap-2 self-end sm:self-auto text-xs">
          <span className="text-slate-400">Filter:</span>
          <select
            value={filters.entityType || 'all'}
            onChange={e => setFilters({ ...filters, entityType: e.target.value as any })}
            className="text-xs rounded-lg border border-slate-200 px-2.5 py-1.5 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-medium"
          >
            <option value="all">All Event Types</option>
            <option value="media">Image Classification & Edits</option>
            <option value="ai_review">AI Tag Reviews</option>
            <option value="drive">Cloud Storage Synchronizations</option>
          </select>

          {filters.search && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setFilters({ entityType: 'all', search: '' })}
              className="text-xs text-slate-400 hover:text-slate-700"
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      {/* Chronological Timeline */}
      {isLoading ? (
        <div className="space-y-4 py-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="flex gap-4">
              <Skeleton className="w-8 h-8 rounded-full shrink-0" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-4 w-1/3" />
                <Skeleton className="h-3 w-2/3" />
              </div>
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        /* Genuine Clean Empty State */
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3 shadow-xs">
          <div className="w-14 h-14 rounded-2xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600 mx-auto">
            <Clock className="w-7 h-7" />
          </div>
          <h3 className="text-base font-bold text-slate-900">No Activity Recorded Yet</h3>
          <p className="text-xs sm:text-sm text-slate-500 max-w-sm mx-auto leading-relaxed">
            As images are indexed from Google Drive or Box, automatically classified by AI, or revised by your team, events will appear here in chronological order.
          </p>
        </div>
      ) : (
        /* Timeline View */
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs relative">
          {/* Vertical line */}
          <div className="absolute left-[39px] top-8 bottom-8 w-0.5 bg-slate-100" />

          <div className="space-y-6 relative">
            {items.map(item => (
              <div key={item.id} className="flex items-start gap-4 group">
                {/* Timeline node */}
                <div className="w-8 h-8 rounded-full bg-white border-2 border-slate-200 group-hover:border-indigo-500 flex items-center justify-center shrink-0 z-10 transition-colors shadow-xs">
                  {getActionIcon(item.action)}
                </div>

                {/* Content card */}
                <div className="flex-1 bg-slate-50/60 hover:bg-slate-50 rounded-xl border border-slate-100 p-3.5 transition-all">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-xs font-bold text-slate-900">
                        {item.action_label}
                      </span>
                      {getActionBadge(item.action)}
                    </div>
                    <span className="text-[11px] text-slate-400 shrink-0">
                      {new Date(item.timestamp).toLocaleString([], {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>

                  <p className="text-xs font-medium text-slate-700 mt-1">
                    {item.entity_title}
                  </p>

                  {item.details && (
                    <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">
                      {item.details}
                    </p>
                  )}

                  <div className="flex items-center gap-1.5 text-[10px] text-slate-400 mt-2 pt-2 border-t border-slate-200/60">
                    <User className="w-3 h-3 text-slate-400" />
                    <span>Actor: {item.user_name}</span>
                    <span>({item.user_role})</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
