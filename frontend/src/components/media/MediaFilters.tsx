import React from 'react'
import { Search, Filter, X, LayoutGrid, List, RotateCcw } from 'lucide-react'
import { MediaFilterParams, MediaType, ReviewStatus, UsageRightsStatus } from '../../types/media'
import { Button } from '../ui/Button'

interface MediaFiltersProps {
  filters: MediaFilterParams
  onFilterChange: (newFilters: Partial<MediaFilterParams>) => void
  onReset: () => void
  viewMode: 'grid' | 'list'
  onViewModeChange: (mode: 'grid' | 'list') => void
  totalResults: number
}

export const MediaFilters: React.FC<MediaFiltersProps> = ({
  filters,
  onFilterChange,
  onReset,
  viewMode,
  onViewModeChange,
  totalResults,
}) => {
  const speciesOptions = [
    { value: 'all', label: 'All Species' },
    { value: 'elephant', label: 'Asian Elephant' },
    { value: 'tiger', label: 'Bengal Tiger' },
    { value: 'leopard', label: 'Indian Leopard' },
    { value: 'dhole', label: 'Dhole / Wild Dog' },
    { value: 'gaur', label: 'Gaur / Bison' },
    { value: 'hornbill', label: 'Great Hornbill' },
    { value: 'macaque', label: 'Lion-tailed Macaque' },
  ]

  const locationOptions = [
    { value: 'all', label: 'All Locations' },
    { value: 'bandipur', label: 'Bandipur' },
    { value: 'nagarahole', label: 'Nagarahole' },
    { value: 'kabini', label: 'Kabini' },
    { value: 'bhadra', label: 'Bhadra' },
    { value: 'valparai', label: 'Valparai / Anamalai' },
    { value: 'agumbe', label: 'Agumbe' },
  ]

  const hasActiveFilters = Boolean(
    filters.search ||
    (filters.mediaType && filters.mediaType !== 'all') ||
    (filters.species && filters.species !== 'all') ||
    (filters.location && filters.location !== 'all') ||
    (filters.reviewStatus && filters.reviewStatus !== 'all') ||
    (filters.usageRights && filters.usageRights !== 'all') ||
    filters.dateFrom ||
    filters.dateTo
  )

  return (
    <div className="bg-white rounded-xl border border-cws-border p-4 shadow-subtle space-y-4">
      {/* Top Search Bar & View Toggle */}
      <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search || ''}
            onChange={e => onFilterChange({ search: e.target.value, page: 1 })}
            placeholder="Search by species, filename, location, photographer, description..."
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
          {/* Sort Selector */}
          <select
            value={filters.sortBy || 'newest_capture'}
            onChange={e => onFilterChange({ sortBy: e.target.value as any })}
            className="text-xs font-medium rounded-lg border border-cws-border px-3 py-2 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
          >
            <option value="newest_capture">Capture: Newest First</option>
            <option value="oldest_capture">Capture: Oldest First</option>
            <option value="recently_indexed">Recently Indexed</option>
            <option value="name_asc">Filename: A to Z</option>
          </select>

          {/* Grid / List View Toggle */}
          <div className="flex items-center border border-cws-border rounded-lg overflow-hidden bg-slate-50">
            <button
              onClick={() => onViewModeChange('grid')}
              className={`p-2 transition-colors ${viewMode === 'grid' ? 'bg-white text-cws-navy font-bold shadow-xs' : 'text-slate-400 hover:text-cws-navy'}`}
              title="Grid View"
            >
              <LayoutGrid className="w-4 h-4" />
            </button>
            <button
              onClick={() => onViewModeChange('list')}
              className={`p-2 transition-colors ${viewMode === 'list' ? 'bg-white text-cws-navy font-bold shadow-xs' : 'text-slate-400 hover:text-cws-navy'}`}
              title="List View"
            >
              <List className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Filter Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 pt-2 border-t border-cws-borderSubtle">
        {/* Media Type */}
        <select
          value={filters.mediaType || 'all'}
          onChange={e => onFilterChange({ mediaType: e.target.value as MediaType | 'all', page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="all">Type: All Media</option>
          <option value="image">Photographs</option>
          <option value="video">Videos</option>
        </select>

        {/* Species */}
        <select
          value={filters.species || 'all'}
          onChange={e => onFilterChange({ species: e.target.value, page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          {speciesOptions.map(opt => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>

        {/* Location */}
        <select
          value={filters.location || 'all'}
          onChange={e => onFilterChange({ location: e.target.value, page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          {locationOptions.map(opt => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>

        {/* Review Status */}
        <select
          value={filters.reviewStatus || 'all'}
          onChange={e => onFilterChange({ reviewStatus: e.target.value as ReviewStatus | 'all', page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="all">Status: All</option>
          <option value="verified">Verified Only</option>
          <option value="pending">Review Pending</option>
        </select>

        {/* Usage Rights */}
        <select
          value={filters.usageRights || 'all'}
          onChange={e => onFilterChange({ usageRights: e.target.value as UsageRightsStatus | 'all', page: 1 })}
          className="text-xs rounded-lg border border-cws-border px-2.5 py-1.5 bg-white text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500"
        >
          <option value="all">Rights: All</option>
          <option value="known">Known Rights</option>
          <option value="restricted">Restricted</option>
          <option value="unknown">Unknown</option>
        </select>

        {/* Clear Filters Button */}
        {hasActiveFilters && (
          <button
            onClick={onReset}
            className="flex items-center justify-center gap-1.5 text-xs text-rose-600 hover:text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-lg px-2.5 py-1.5 transition-colors font-medium"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset All</span>
          </button>
        )}
      </div>

      {/* Active Filter Chips & Results Count */}
      <div className="flex items-center justify-between text-xs text-cws-text-secondary pt-1 flex-wrap gap-2">
        <span>
          Showing <strong className="text-cws-navy">{totalResults}</strong> media records
        </span>

        {hasActiveFilters && (
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-[11px] text-cws-text-muted">Active:</span>
            {filters.search && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-[11px]">
                "{filters.search}"
                <X className="w-3 h-3 cursor-pointer" onClick={() => onFilterChange({ search: '' })} />
              </span>
            )}
            {filters.mediaType && filters.mediaType !== 'all' && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-[11px]">
                Type: {filters.mediaType}
                <X className="w-3 h-3 cursor-pointer" onClick={() => onFilterChange({ mediaType: 'all' })} />
              </span>
            )}
            {filters.species && filters.species !== 'all' && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-[11px]">
                Species: {filters.species}
                <X className="w-3 h-3 cursor-pointer" onClick={() => onFilterChange({ species: 'all' })} />
              </span>
            )}
            {filters.reviewStatus && filters.reviewStatus !== 'all' && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-[11px]">
                Status: {filters.reviewStatus}
                <X className="w-3 h-3 cursor-pointer" onClick={() => onFilterChange({ reviewStatus: 'all' })} />
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
