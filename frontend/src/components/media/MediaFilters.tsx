import React from 'react'
import {
  Search,
  Filter,
  X,
  LayoutGrid,
  List,
  Sparkles,
  Heart,
  HardDrive,
  Cloud,
  Layers,
  Calendar,
} from 'lucide-react'
import { MediaFilterParams, AI_CATEGORIES, AICategory, StorageSource } from '../../types/media'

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
  const currentCategory = filters.category || 'all'
  const currentSearchMode = filters.searchMode || 'keyword'

  return (
    <div className="space-y-4">
      {/* Category Pills Bar (All + 10 Initial Categories) */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-thin">
        <button
          onClick={() => onFilterChange({ category: 'all', page: 1 })}
          className={`text-xs px-3.5 py-1.5 rounded-full font-semibold transition-all whitespace-nowrap shrink-0 ${
            currentCategory === 'all'
              ? 'bg-slate-900 text-white shadow-xs'
              : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
          }`}
        >
          All Categories
        </button>

        {AI_CATEGORIES.map(cat => {
          const isActive = currentCategory === cat
          return (
            <button
              key={cat}
              onClick={() => onFilterChange({ category: cat, page: 1 })}
              className={`text-xs px-3 py-1.5 rounded-full font-medium transition-all whitespace-nowrap shrink-0 flex items-center gap-1.5 ${
                isActive
                  ? 'bg-indigo-600 text-white font-semibold shadow-xs'
                  : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
              }`}
            >
              <span>{cat}</span>
            </button>
          )
        })}
      </div>

      {/* Main Filter & Search Control Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-3">
        {/* Search Input & Search Mode Selector */}
        <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={filters.search || ''}
              onChange={e => onFilterChange({ search: e.target.value, page: 1 })}
              placeholder={
                currentSearchMode === 'visual'
                  ? 'AI Visual Search: e.g. "aerial canopy, high contrast lighting, macro lens"...'
                  : currentSearchMode === 'nlp'
                  ? 'Natural Language: e.g. "photographs suitable for educational outreach with wildlife"...'
                  : 'Search by filename, tag, detected objects, description...'
              }
              className="w-full pl-10 pr-20 py-2 text-xs sm:text-sm rounded-lg border border-slate-200 bg-slate-50/60 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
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
    </div>
  )
}
