import React from 'react'
import { Search, X, LayoutGrid, List, RotateCcw, Info } from 'lucide-react'
import {
  MediaFilterOptions,
  MediaFilterParams,
  MediaType,
  ReviewStatus,
  UsageRightsStatus,
} from '../../types/media'

interface MediaFiltersProps {
  filters: MediaFilterParams
  filterOptions?: MediaFilterOptions
  onFilterChange: (newFilters: Partial<MediaFilterParams>) => void
  onReset: () => void
  viewMode: 'grid' | 'list'
  onViewModeChange: (mode: 'grid' | 'list') => void
  totalResults: number
}

function mergeRecordedOptions(recorded: string[] | undefined, currentValue: string | undefined): string[] {
  const seen = new Set<string>()
  const merged: string[] = []
  for (const val of recorded || []) {
    const clean = val.trim()
    if (clean && !seen.has(clean.toLowerCase())) {
      seen.add(clean.toLowerCase())
      merged.push(clean)
    }
  }
  const active = (currentValue || '').trim()
  if (active && active.toLowerCase() !== 'all' && !seen.has(active.toLowerCase())) {
    merged.push(active)
  }
  return merged
}

export const MediaFilters: React.FC<MediaFiltersProps> = ({
  filters,
  filterOptions,
  onFilterChange,
  onReset,
  viewMode,
  onViewModeChange,
  totalResults,
}) => {
  const isSet = (val?: string) => Boolean(val && val.trim() && val.trim().toLowerCase() !== 'all')

  const hasActiveFilters = Boolean(
    filters.search?.trim() ||
      isSet(filters.category) ||
      isSet(filters.species) ||
      isSet(filters.location) ||
      isSet(filters.photographer) ||
      isSet(filters.programme) ||
      isSet(filters.mediaType) ||
      isSet(filters.reviewStatus) ||
      isSet(filters.usageRights) ||
      filters.dateFrom ||
      filters.dateTo
  )

  const recordedSelectConfigs: Array<{
    key: 'species' | 'location' | 'photographer' | 'programme' | 'category'
    ariaLabel: string
    allLabel: string
    emptySuffix: string
    value: string
    options: string[]
  }> = [
    {
      key: 'species',
      ariaLabel: 'Filter by species',
      allLabel: 'Species: All',
      emptySuffix: 'none recorded',
      value: filters.species || 'all',
      options: mergeRecordedOptions(filterOptions?.species, filters.species),
    },
    {
      key: 'location',
      ariaLabel: 'Filter by location',
      allLabel: 'Location: All',
      emptySuffix: 'none recorded',
      value: filters.location || 'all',
      options: mergeRecordedOptions(filterOptions?.locations, filters.location),
    },
    {
      key: 'photographer',
      ariaLabel: 'Filter by photographer',
      allLabel: 'Photographer: All',
      emptySuffix: 'none recorded',
      value: filters.photographer || 'all',
      options: mergeRecordedOptions(filterOptions?.photographers, filters.photographer),
    },
    {
      key: 'programme',
      ariaLabel: 'Filter by programme',
      allLabel: 'Programme: All',
      emptySuffix: 'none recorded',
      value: filters.programme || 'all',
      options: mergeRecordedOptions(filterOptions?.programmes, filters.programme),
    },
    {
      key: 'category',
      ariaLabel: 'Filter by category',
      allLabel: 'Category: All',
      emptySuffix: 'none recorded',
      value: filters.category || 'all',
      options: mergeRecordedOptions(filterOptions?.categories, filters.category),
    },
  ]

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-subtle space-y-3.5">
      {/* Top Search & View Controls */}
      <div className="space-y-1.5">
        <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={filters.search || ''}
              onChange={e => onFilterChange({ search: e.target.value, page: 1 })}
              placeholder="Search with plain words across filenames, descriptions, species, locations, photographers, programmes, and tags..."
              className="w-full pl-10 pr-9 py-2.5 text-sm rounded-xl border border-slate-200 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy transition-colors"
            />
            {filters.search && (
              <button
                type="button"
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
              onChange={e =>
                onFilterChange({ sortBy: e.target.value as MediaFilterParams['sortBy'], page: 1 })
              }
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
                <LayoutGrid className="w-4 h-4" />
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

        <p className="text-[11px] text-slate-500 flex items-start gap-1.5 px-0.5">
          <Info className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
          <span>
            Plain-word search matches recorded metadata: filenames, descriptions, species, locations,
            photographers, programmes, keywords, AI categories, AI-suggested tags, and human-verified
            tags. It does not search raw image pixels or OCR text; AI-suggested tags and AI categories
            remain separate from verified metadata.
          </span>
        </p>
      </div>

      {/* Recorded Attribute Filters (Populated Strictly from Indexed Records) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 pt-3 border-t border-slate-100">
        {recordedSelectConfigs.map(cfg => (
          <select
            key={cfg.key}
            aria-label={cfg.ariaLabel}
            value={cfg.value}
            onChange={e => onFilterChange({ [cfg.key]: e.target.value, page: 1 })}
            className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
          >
            <option value="all">
              {cfg.options.length === 0 ? `${cfg.allLabel} (${cfg.emptySuffix})` : cfg.allLabel}
            </option>
            {cfg.options.map(opt => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        ))}
      </div>

      {/* Media Type, Review, Usage Rights, Date Range & Reset Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5 pt-2.5 border-t border-slate-100">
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

        <select
          aria-label="Filter by usage rights status"
          value={filters.usageRights || 'all'}
          onChange={e =>
            onFilterChange({ usageRights: e.target.value as UsageRightsStatus | 'all', page: 1 })
          }
          className="text-xs rounded-xl border border-slate-200 px-2.5 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
        >
          <option value="all">Rights: All</option>
          <option value="cleared">Rights cleared</option>
          <option value="pending_verification">Pending human verification</option>
          <option value="unclear">Rights unclear</option>
          <option value="unknown">Usage rights not recorded</option>
          <option value="restricted">Restricted</option>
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
            <span>Reset Filters</span>
          </button>
        ) : (
          <div className="flex items-center justify-end text-xs text-slate-500 px-1">
            <span>
              <strong className="text-slate-900">{totalResults}</strong> item{totalResults === 1 ? '' : 's'}
            </span>
          </div>
        )}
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
