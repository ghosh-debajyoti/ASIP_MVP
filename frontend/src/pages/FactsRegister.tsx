import React, { useState, useEffect } from 'react'
import { useSearchParams, Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { factsService } from '../services/facts.service'
import { FactFilterParams, FactItem } from '../types/facts'
import { FactFilters } from '../components/facts/FactFilters'
import { FactCard } from '../components/facts/FactCard'
import { FactStatusBadge } from '../components/facts/FactStatusBadge'
import { Skeleton } from '../components/ui/Skeleton'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Badge } from '../components/ui/Badge'
import { ChevronLeft, ChevronRight, ExternalLink, AlertTriangle, FileText, CheckCircle2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export const FactsRegister: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const { permissions } = useAuth()

  const [filters, setFilters] = useState<FactFilterParams>({
    search: searchParams.get('search') || '',
    category: (searchParams.get('category') as any) || 'all',
    approvalStatus: (searchParams.get('approvalStatus') as any) || 'all',
    reportingPeriod: searchParams.get('reportingPeriod') || '',
    sortBy: 'recently_updated',
    page: 1,
    pageSize: 15,
  })

  const [viewMode, setViewMode] = useState<'table' | 'grid'>('table')

  useEffect(() => {
    const q = searchParams.get('search')
    const st = searchParams.get('approvalStatus')
    if (q !== null && q !== filters.search) {
      setFilters(prev => ({ ...prev, search: q }))
    }
    if (st !== null && st !== filters.approvalStatus) {
      setFilters(prev => ({ ...prev, approvalStatus: st as any }))
    }
  }, [searchParams])

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['facts', filters],
    queryFn: () => factsService.getFacts(filters),
  })

  const handleFilterChange = (newFilters: Partial<FactFilterParams>) => {
    setFilters(prev => {
      const updated = { ...prev, ...newFilters }
      if ('search' in newFilters) {
        if (newFilters.search) searchParams.set('search', newFilters.search)
        else searchParams.delete('search')
      }
      if ('approvalStatus' in newFilters) {
        if (newFilters.approvalStatus && newFilters.approvalStatus !== 'all') {
          searchParams.set('approvalStatus', newFilters.approvalStatus)
        } else {
          searchParams.delete('approvalStatus')
        }
      }
      setSearchParams(searchParams, { replace: true })
      return updated
    })
  }

  const handleResetFilters = () => {
    setSearchParams({}, { replace: true })
    setFilters({
      search: '',
      category: 'all',
      approvalStatus: 'all',
      reportingPeriod: '',
      sortBy: 'recently_updated',
      page: 1,
      pageSize: 15,
    })
  }

  const hasNonApprovedInView = data?.items.some(f => f.approval_status !== 'approved')

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-cws-navy tracking-tight">
            Approved Facts Register
          </h1>
          <p className="text-sm text-cws-text-secondary mt-1">
            Access source-linked institutional statistics with explicit approval status.
          </p>
        </div>

        {permissions.canAddFacts && (
          <Button
            variant="secondary"
            onClick={() => navigate('/facts/new')}
            size="sm"
          >
            Add New Fact
          </Button>
        )}
      </div>

      {/* Warning Notice about Approved vs Pending/Outdated information */}
      {hasNonApprovedInView && (
        <Alert variant="warning" title="Institutional Fact Verification Notice">
          <p>
            This register includes records flagged as <strong>Pending Review</strong> or{' '}
            <strong>Outdated</strong>. Only facts marked with the green <strong>Approved</strong> badge
            are authorised for scientific publication, public outreach, and official reporting.
          </p>
        </Alert>
      )}

      {/* Filter Component */}
      <FactFilters
        filters={filters}
        onFilterChange={handleFilterChange}
        onReset={handleResetFilters}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        totalResults={data?.total ?? 0}
      />

      {/* Table or Grid Content */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map(n => (
            <Skeleton key={n} className="h-16 rounded-xl" />
          ))}
        </div>
      ) : isError ? (
        <div className="bg-white rounded-xl border border-rose-200 p-8 text-center space-y-3">
          <p className="text-sm font-semibold text-rose-800">Error retrieving facts</p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Retry
          </Button>
        </div>
      ) : data?.items.length === 0 ? (
        <div className="bg-white rounded-xl border border-cws-border p-12 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-400">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-cws-navy">
            No verified approved information found
          </h3>
          <p className="text-xs text-cws-text-secondary max-w-md mx-auto leading-relaxed">
            Please consult the relevant source or authorised reviewer. No approved institutional
            records match your current search terms.
          </p>
          <Button variant="outline" size="sm" onClick={handleResetFilters}>
            Clear Filters
          </Button>
        </div>
      ) : viewMode === 'table' ? (
        /* Table View */
        <div className="bg-white rounded-xl border border-cws-border overflow-hidden shadow-subtle">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-cws-border text-slate-600 font-bold uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">Fact / Statistic Title</th>
                  <th className="py-3 px-4 max-w-xs">Value / Summary</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Reporting Period</th>
                  <th className="py-3 px-4">Approval Status</th>
                  <th className="py-3 px-4">Source Document</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-cws-borderSubtle">
                {data?.items.map(fact => (
                  <tr
                    key={fact.id}
                    className="hover:bg-slate-50/70 transition-colors group cursor-pointer"
                    onClick={() => navigate(`/facts/${fact.id}`)}
                  >
                    <td className="py-3 px-4 font-semibold text-cws-navy">
                      <Link
                        to={`/facts/${fact.id}`}
                        className="hover:underline hover:text-cws-green"
                        onClick={e => e.stopPropagation()}
                      >
                        {fact.title}
                      </Link>
                    </td>
                    <td className="py-3 px-4 text-cws-text-secondary max-w-xs truncate" title={fact.fact_value}>
                      {fact.fact_value}
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant="info" size="sm">
                        {fact.category}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-700 whitespace-nowrap">
                      {fact.reporting_period}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <FactStatusBadge status={fact.approval_status} size="sm" />
                    </td>
                    <td className="py-3 px-4 text-slate-600 max-w-[200px] truncate" title={fact.source_document_name}>
                      <span className="flex items-center gap-1 truncate">
                        <FileText className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                        <span className="truncate">{fact.source_document_name}</span>
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap" onClick={e => e.stopPropagation()}>
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/facts/${fact.id}`}
                          className="px-2.5 py-1 rounded bg-slate-50 hover:bg-slate-100 border border-slate-200 font-semibold text-cws-navy hover:text-cws-green"
                        >
                          View
                        </Link>
                        {fact.source_url && (
                          <a
                            href={fact.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1 text-slate-400 hover:text-cws-navy"
                            title="Open Source in Google Drive"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        /* Card Grid View */
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {data?.items.map(fact => (
            <FactCard key={fact.id} fact={fact} />
          ))}
        </div>
      )}
    </div>
  )
}
