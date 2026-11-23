import React from 'react'
import { Search, X, RotateCcw, Plus, LayoutGrid, Table } from 'lucide-react'
import { FactFilterParams, FactCategory, FactStatus } from '../../types/facts'
import { Link } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

interface FactFiltersProps {
  filters: FactFilterParams
  onFilterChange: (newFilters: Partial<FactFilterParams>) => void
  onReset: () => void
  viewMode: 'grid' | 'table'
  onViewModeChange: (mode: 'grid' | 'table') => void
  totalResults: number
}

export const FactFilters: React.FC<FactFiltersProps> = ({
  filters,
  onFilterChange,
  onReset,
  viewMode,
  onViewModeChange,
  totalResults,
}) => {
  const { permissions } = useAuth()

  const categories: FactCategory[] = ['Programme', 'Statistics', 'Conservation', 'Organisation']

  const hasActiveFilters = Boolean(
    filters.search ||
    (filters.category && filters.category !== 'all') ||
    (filters.approvalStatus && filters.approvalStatus !== 'all') ||
    filters.reportingPeriod
  )

  return (
    <div className="bg-white rounded-xl border border-cws-border p-4 shadow-subtle space-y-4">
      {/* Top Search & Actions */}
      <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search || ''}
            onChange={e => onFilterChange({ search: e.target.value, page: 1 })}
            placeholder="Search institutional facts, statistics, reporting periods or sources..."
            className="w-full pl-10 pr-4 py-2 text-sm rounded-lg border border-cws-border bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy-500 focus:border-cws-navy-500 transition-colors"
          />
          {filters.search && (
            <button
              onClick={() => onFilterChange({ search: '', page: 1 })}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <div className="flex items-center gap-2 self-end md:self-auto">
          {/* View mode toggle */}
          <div className="flex items-center border border-cws-border rounded-lg overflow-hidden bg-slate-50">
            <button
              onClick={() => onViewModeChange('table')}
              className={`p-2 transition-colors ${viewMode === 'table' ? 'bg-white text-cws-navy font-bold shadow-xs' : 'text-slate-400 hover:text-cws-navy'}`}
              title="Table View"
            >
              <Table className="w-4 h-4" />
            </button>
            <button
              onClick={() => onViewModeChange('grid')}
              className={`p-2 transition-colors ${viewMode === 'grid' ? 'bg-white text-cws-navy font-bold shadow-xs' : 'text-slate-400 hover:text-cws-navy'}`}
              title="Card Grid View"
            >
              <LayoutGrid className="w-4 h-4" />
            </button>
          </div>

          {/* Add Fact Button (Only for Editor, Reviewer, Admin) */}
          {permissions.canAddFacts && (
            <Link
              to="/facts/new"
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-cws-green text-white text-xs font-semibold hover:bg-cws-green-700 transition-colors shadow-subtle shrink-0"
            >
              <Plus className="w-4 h-4" />
              <span>Add Fact</span>
            </Link>
          )}
        </div>
      </div>

      {/* Filter Row */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-2.5 pt-2 border-t border-cws-borderSubtle">
        {/* Category */}
        <select
          value={filters.category || 'all'}
          onChange={e => onFilterChange({ category: e.target.value as FactCategory | 'all', page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="all">All Categories</option>
          {categories.map(c => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        {/* Approval Status */}
        <select
          value={filters.approvalStatus || 'all'}
          onChange={e => onFilterChange({ approvalStatus: e.target.value as FactStatus | 'all', page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="all">All Approval Statuses</option>
          <option value="approved">Approved Only</option>
          <option value="pending">Pending Review</option>
          <option value="outdated">Outdated / Superseded</option>
        </select>

        {/* Sort */}
        <select
          value={filters.sortBy || 'recently_updated'}
          onChange={e => onFilterChange({ sortBy: e.target.value as any })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="recently_updated">Sort: Recently Updated</option>
          <option value="title_asc">Sort: Title (A-Z)</option>
          <option value="period_desc">Sort: Reporting Period</option>
        </select>

        {/* Reset */}
        {hasActiveFilters && (
          <button
            onClick={onReset}
            className="flex items-center justify-center gap-1.5 text-xs text-rose-600 hover:text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-lg px-2.5 py-1.5 transition-colors font-medium"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset Filters</span>
          </button>
        )}
      </div>

      <div className="flex items-center justify-between text-xs text-cws-text-secondary pt-1">
        <span>
          Showing <strong className="text-cws-navy">{totalResults}</strong> institutional facts
        </span>
      </div>
    </div>
  )
}
