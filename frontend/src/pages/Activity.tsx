import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { activityService } from '../services/activity.service'
import { ActivityFilterParams } from '../types/activity'
import { Skeleton } from '../components/ui/Skeleton'
import { Badge } from '../components/ui/Badge'
import {
  Activity as ActivityIcon,
  Search,
  Filter,
  CheckCircle,
  Edit,
  Clock,
  Archive,
  RefreshCw,
  Sparkles,
  FileText,
  User,
} from 'lucide-react'

export const Activity: React.FC = () => {
  const [filters, setFilters] = useState<ActivityFilterParams>({
    entityType: 'all',
    search: '',
  })

  const { data, isLoading } = useQuery({
    queryKey: ['activity', filters],
    queryFn: () => activityService.getActivity(filters),
    refetchInterval: 6000,
  })

  const getActionIcon = (action: string) => {
    switch (action) {
      case 'fact_approved':
      case 'tag_approved':
        return <CheckCircle className="w-4 h-4 text-emerald-600" />
      case 'fact_marked_outdated':
      case 'tag_rejected':
        return <Archive className="w-4 h-4 text-slate-500" />
      case 'drive_synced':
        return <RefreshCw className="w-4 h-4 text-cws-navy" />
      case 'ai_tagging_triggered':
        return <Sparkles className="w-4 h-4 text-cws-yellow-dark" />
      case 'media_updated':
      case 'fact_created':
      case 'fact_updated':
      default:
        return <Edit className="w-4 h-4 text-cws-green" />
    }
  }

  const getEntityBadge = (type: string) => {
    switch (type) {
      case 'media':
        return <Badge variant="info" size="sm">Media</Badge>
      case 'fact':
        return <Badge variant="accent" size="sm">Fact</Badge>
      case 'ai_review':
        return <Badge variant="warning" size="sm">AI Tag</Badge>
      case 'drive':
        return <Badge variant="neutral" size="sm">Drive Sync</Badge>
      default:
        return <Badge variant="neutral" size="sm">{type}</Badge>
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-cws-navy tracking-tight flex items-center gap-2">
          <ActivityIcon className="w-6 h-6 text-cws-green" />
          <span>Audit & Activity Log</span>
        </h1>
        <p className="text-sm text-cws-text-secondary mt-1">
          Traceable record of metadata revisions, tag verifications, fact sign-offs, and Drive synchronisations.
        </p>
      </div>

      {/* Filter Row */}
      <div className="bg-white rounded-xl border border-cws-border p-4 shadow-subtle flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search || ''}
            onChange={e => setFilters({ ...filters, search: e.target.value })}
            placeholder="Search by user, action label, or affected record..."
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-lg border border-cws-border bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
          />
        </div>

        <div className="flex items-center gap-2 self-end sm:self-auto">
          <span className="text-xs text-cws-text-muted">Entity:</span>
          <select
            value={filters.entityType || 'all'}
            onChange={e => setFilters({ ...filters, entityType: e.target.value as any })}
            className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
          >
            <option value="all">All Entities</option>
            <option value="media">Media Records</option>
            <option value="fact">Approved Facts</option>
            <option value="ai_review">AI Tag Reviews</option>
            <option value="drive">Drive Sync</option>
          </select>
        </div>
      </div>

      {/* Activity Timeline Table */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map(n => (
            <Skeleton key={n} className="h-16 rounded-xl" />
          ))}
        </div>
      ) : data?.items.length === 0 ? (
        <div className="bg-white rounded-xl border border-cws-border p-12 text-center text-sm text-slate-400">
          No activity logs match your filter criteria.
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-cws-border overflow-hidden shadow-subtle">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-cws-border text-slate-600 font-bold uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">Action</th>
                  <th className="py-3 px-4">Entity</th>
                  <th className="py-3 px-4">Record Affected</th>
                  <th className="py-3 px-4">User</th>
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-4">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-cws-borderSubtle">
                {data?.items.map(log => (
                  <tr key={log.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-4 whitespace-nowrap">
                      <div className="flex items-center gap-2 font-semibold text-cws-navy">
                        {getActionIcon(log.action)}
                        <span>{log.action_label}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      {getEntityBadge(log.entity_type)}
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-800 max-w-xs truncate" title={log.entity_title}>
                      {log.entity_title}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <div className="flex items-center gap-1.5 text-slate-700">
                        <User className="w-3.5 h-3.5 text-slate-400" />
                        <span>{log.user_name}</span>
                        <span className="text-[10px] text-slate-400 font-mono">({log.user_role})</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap text-slate-500">
                      {log.timestamp ? log.timestamp.replace('T', ' ').substring(0, 16) : 'Just now'}
                    </td>
                    <td className="py-3 px-4 text-cws-text-secondary max-w-sm truncate" title={log.details}>
                      {log.details || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
