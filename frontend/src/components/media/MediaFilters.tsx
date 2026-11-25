import React from 'react'
import { Search, X, LayoutGrid, List, RotateCcw } from 'lucide-react'
import {
  MediaFilterParams,
  MediaType,
  ReviewStatus,
  CLASSIFICATION_CATEGORIES,
} from '../../types/media'

interface MediaFiltersProps {
  filters: MediaFilterParams
  onFilterChange: (newFilters: Partial<MediaFilterParams>) => void
  onReset: () => void
  viewMode: 'grid' | 'masonry' | 'list'
  onViewModeChange: (mode: 'grid' | 'masonry' | 'list') => void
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
  const hasActiveFilters = Boolean(
    filters.search ||
      (filters.category && filters.category !== 'all') ||
      (filters.mediaType && filters.mediaType !== 'all') ||
      (filters.reviewStatus && filters.reviewStatus !== 'all') ||
      filters.dateFrom ||
      filters.dateTo
  )

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-subtle space-y-3.5">
      {/* Top Search & View Controls */}
      <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search || ''}
            onChange={e => onFilterChange({ search: e.target.value, page: 1 })}
            placeholder="Search naturally (e.g. 'Bengal tiger in forest trail') or filter by filename, species, habitat..."
            className="w-full pl-10 pr-9 py-2.5 text-sm rounded-xl border border-slate-200 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy transition-colors"
          />
          {filters.search && (
            <button
              onClick={() => onFilterChange({ search: '', page: 1 })}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              aria-label="Clear search query"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <div className="flex items-center gap-2 self-end md:self-auto">
          <select
            aria-label="Sort media"
            value={filters.sortBy || 'recently_indexed'}
            onChange={e => onFilterChange({ sortBy: e.target.value as MediaFilterParams['sortBy'], page: 1 })}
            className="text-xs font-medium rounded-xl border border-slate-200 px-3 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
          >
            <option value="recently_indexed">Recently Indexed</option>
            <option value="recently_updated">Recently Updated</option>
            <option value="newest_capture">Capture Date: Newest</option>
            <option value="oldest_capture">Capture Date: Oldest</option>
            <option value="name_asc">Filename: A to Z</option>
          </select>

          <div className="flex items-center border border-slate-200 rounded-xl overflow-hidden bg-slate-50 p-0.5">
            <button
              type="button"
              onClick={() => onViewModeChange('grid')}
              className={`p-1.5 rounded-lg transition-colors ${
                viewMode === 'grid'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-400 hover:text-slate-700'
              }`}
              title="Grid View"
            >
              <span>{cat}</span>
            </button>
            <button
              type="button"
              onClick={() => onViewModeChange('list')}
              className={`p-1.5 rounded-lg transition-colors ${
                viewMode === 'list'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-400 hover:text-slate-700'
              }`}
              title="List View"
            >
              <List className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Category, Date & Status Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5 pt-3 border-t border-slate-100">
        <select
          aria-label="Filter by AI category"
          value={filters.category || 'all'}
          onChange={e => onFilterChange({ category: e.target.value, page: 1 })}
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        >
          <option value="all">Category: All</option>
          {CLASSIFICATION_CATEGORIES.map(cat => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by media type"
          value={filters.mediaType || 'all'}
          onChange={e => onFilterChange({ mediaType: e.target.value as MediaType | 'all', page: 1 })}
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        >
          <option value="all">Type: All Media</option>
          <option value="image">Images</option>
          <option value="video">Videos</option>
        </select>

        <select
          aria-label="Filter by review status"
          value={filters.reviewStatus || 'all'}
          onChange={e =>
            onFilterChange({ reviewStatus: e.target.value as ReviewStatus | 'all', page: 1 })
          }
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        >
          <option value="all">Review: All</option>
          <option value="verified">Verified</option>
          <option value="pending">Pending Review</option>
        </select>

        <input
          type="date"
          aria-label="Capture date from"
          value={filters.dateFrom || ''}
          onChange={e => onFilterChange({ dateFrom: e.target.value, page: 1 })}
          title="Capture date from"
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        />

        <input
          type="date"
          aria-label="Capture date to"
          value={filters.dateTo || ''}
          onChange={e => onFilterChange({ dateTo: e.target.value, page: 1 })}
          title="Capture date to"
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        />

        {hasActiveFilters ? (
          <button
            type="button"
            onClick={onReset}
            className="flex items-center justify-center gap-1.5 text-xs font-medium text-slate-700 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 rounded-xl px-3 py-2 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
        ) : (
          <div className="flex items-center justify-end text-xs text-slate-500 px-1">
            <span>
              <strong className="text-slate-900">{totalResults}</strong> item{totalResults === 1 ? '' : 's'}
            </span>
          </div>

          {/* Search Mode Toggle Buttons */}
          <div className="flex items-center gap-1 p-1 rounded-lg bg-slate-100 border border-slate-200 text-xs shrink-0 self-start md:self-auto">
            <button
              onClick={() => onFilterChange({ searchMode: 'keyword' })}
              className={`px-2.5 py-1 rounded-md transition-all font-medium ${
                currentSearchMode === 'keyword'
                  ? 'bg-white text-slate-900 shadow-xs font-semibold'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Keyword
            </button>
            <button
              onClick={() => onFilterChange({ searchMode: 'visual' })}
              className={`px-2.5 py-1 rounded-md transition-all font-medium flex items-center gap-1 ${
                currentSearchMode === 'visual'
                  ? 'bg-white text-indigo-700 shadow-xs font-semibold'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Sparkles className="w-3 h-3 text-indigo-600" />
              <span>AI Visual</span>
            </button>
            <button
              onClick={() => onFilterChange({ searchMode: 'nlp' })}
              className={`px-2.5 py-1 rounded-md transition-all font-medium ${
                currentSearchMode === 'nlp'
                  ? 'bg-white text-indigo-700 shadow-xs font-semibold'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Natural Language
            </button>
          </div>
        </div>

        {/* Second Row: Storage Source, Date Range, Favourites & View Modes */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            {/* Storage Source Filter */}
            <select
              value={filters.storageSource || 'all'}
              onChange={e => onFilterChange({ storageSource: e.target.value as any, page: 1 })}
              className="text-xs rounded-lg border border-slate-200 px-2.5 py-1.5 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-medium"
            >
              <option value="all">All Storage Sources</option>
              <option value="google_drive">Google Drive</option>
              <option value="box">Box Cloud</option>
            </select>

            {/* Sort Selector */}
            <select
              value={filters.sortBy || 'newest_capture'}
              onChange={e => onFilterChange({ sortBy: e.target.value as any })}
              className="text-xs rounded-lg border border-slate-200 px-2.5 py-1.5 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-medium"
            >
              <option value="newest_capture">Newest Capture</option>
              <option value="oldest_capture">Oldest Capture</option>
              <option value="recently_indexed">Recently Indexed</option>
              <option value="name_asc">Filename: A to Z</option>
            </select>

            {/* Favourites Only Filter */}
            <button
              onClick={() => onFilterChange({ favouriteOnly: !filters.favouriteOnly, page: 1 })}
              className={`px-2.5 py-1.5 rounded-lg border flex items-center gap-1.5 font-medium transition-colors ${
                filters.favouriteOnly
                  ? 'bg-rose-50 border-rose-200 text-rose-700 font-semibold'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Heart className={`w-3.5 h-3.5 ${filters.favouriteOnly ? 'fill-current text-rose-600' : 'text-slate-400'}`} />
              <span>Favourites Only</span>
            </button>

            {/* Reset Filters */}
            {(filters.search || filters.category !== 'all' || (filters.storageSource && filters.storageSource !== 'all') || filters.favouriteOnly) && (
              <button
                onClick={onReset}
                className="text-slate-500 hover:text-indigo-600 px-2 py-1 rounded hover:bg-slate-50 transition-colors"
              >
                Clear all
              </button>
            )}
          </div>

          {/* Right: Results Count & View Toggle */}
          <div className="flex items-center gap-3">
            <span className="text-slate-400 text-xs">
              Showing <strong className="text-slate-700">{totalResults}</strong> {totalResults === 1 ? 'image' : 'images'}
            </span>

            <div className="flex items-center border border-slate-200 rounded-lg overflow-hidden bg-slate-50 p-0.5">
              <button
                onClick={() => onViewModeChange('grid')}
                className={`p-1.5 rounded transition-colors ${
                  viewMode === 'grid'
                    ? 'bg-white text-slate-900 font-bold shadow-xs'
                    : 'text-slate-400 hover:text-slate-700'
                }`}
                title="Grid View"
              >
                <LayoutGrid className="w-4 h-4" />
              </button>
              <button
                onClick={() => onViewModeChange('list')}
                className={`p-1.5 rounded transition-colors ${
                  viewMode === 'list'
                    ? 'bg-white text-slate-900 font-bold shadow-xs'
                    : 'text-slate-400 hover:text-slate-700'
                }`}
                title="List View"
              >
                <List className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {hasActiveFilters && (
        <div className="flex items-center justify-between text-xs text-slate-500 pt-1">
          <span>
            Showing <strong className="text-slate-900">{totalResults}</strong> matching record
            {totalResults === 1 ? '' : 's'}
          </span>
        </div>
      )}
    </div>
  )
}
