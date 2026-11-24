import React, { useState, useEffect } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  ImageOff,
  Sparkles,
  HardDrive,
  Cloud,
  ChevronLeft,
  ChevronRight,
  Heart,
  Tag,
  CheckSquare,
  Square,
  Sliders,
  Filter,
} from 'lucide-react'
import { mediaService } from '../services/media.service'
import { driveService } from '../services/drive.service'
import { MediaItem, MediaFilterParams, AICategory } from '../types/media'
import { MediaFilters } from '../components/media/MediaFilters'
import { MediaCard } from '../components/media/MediaCard'
import { MediaClassificationModal } from '../components/media/MediaClassificationModal'
import { Skeleton } from '../components/ui/Skeleton'
import { Button } from '../components/ui/Button'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export const MediaLibrary: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { showToast } = useToast()
  const { user } = useAuth()

  // Selected Category from URL if present
  const categoryParam = searchParams.get('category') || 'all'
  const searchParam = searchParams.get('search') || ''

  const [filters, setFilters] = useState<MediaFilterParams>({
    search: searchParam,
    category: categoryParam,
    searchMode: 'keyword',
    storageSource: 'all',
    favouriteOnly: false,
    sortBy: 'newest_capture',
    page: 1,
    pageSize: 12,
  })

  const [viewMode, setViewMode] = useState<'grid' | 'masonry' | 'list'>('grid')
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [previewMedia, setPreviewMedia] = useState<MediaItem | null>(null)

  // Keep query params synced
  useEffect(() => {
    const cat = searchParams.get('category') || 'all'
    const q = searchParams.get('search') || ''
    setFilters(prev => ({ ...prev, category: cat, search: q, page: 1 }))
  }, [searchParams])

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['media', filters],
    queryFn: () => mediaService.getMedia(filters),
  })

  // Check storage connections for empty states
  const { data: driveConn } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
  })
  const { data: boxConn } = useQuery({
    queryKey: ['boxConnection'],
    queryFn: () => driveService.getBoxConnection(),
  })

  const items = data?.items || []
  const total = data?.total || 0

  const handleFilterChange = (newFilters: Partial<MediaFilterParams>) => {
    setFilters(prev => {
      const updated = { ...prev, ...newFilters }
      if ('search' in newFilters) {
        if (newFilters.search) {
          searchParams.set('search', newFilters.search)
        } else {
          searchParams.delete('search')
        }
      }
      if ('category' in newFilters) {
        if (newFilters.category && newFilters.category !== 'all') {
          searchParams.set('category', newFilters.category)
        } else {
          searchParams.delete('category')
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
      searchMode: 'keyword',
      storageSource: 'all',
      favouriteOnly: false,
      sortBy: 'newest_capture',
      page: 1,
      pageSize: 12,
    })
  }

  // Multi-selection handlers
  const handleToggleSelect = (id: string) => {
    setSelectedIds(prev =>
      prev.includes(id) ? prev.filter(i => i !== id) : [...prev, id]
    )
  }

  const handleSelectAll = () => {
    if (selectedIds.length === items.length) {
      setSelectedIds([])
    } else {
      setSelectedIds(items.map(i => i.id))
    }
  }

  // Batch favourite mutation
  const handleBatchFavourite = async () => {
    if (selectedIds.length === 0) return
    try {
      await Promise.all(
        selectedIds.map(id => mediaService.updateMedia(id, { is_favourite: true }, user.name))
      )
      queryClient.invalidateQueries({ queryKey: ['media'] })
      showToast({
        type: 'success',
        title: 'Favourites Updated',
        message: `Marked ${selectedIds.length} items as favourites.`,
      })
      setSelectedIds([])
    } catch {
      showToast({
        type: 'error',
        title: 'Action Failed',
        message: 'Could not update favourites.',
      })
    }
  }

  // Toggle single favourite
  const handleToggleFavourite = async (item: MediaItem) => {
    try {
      const updated = await mediaService.updateMedia(
        item.id,
        { is_favourite: !item.is_favourite },
        user.name
      )
      queryClient.invalidateQueries({ queryKey: ['media'] })
      showToast({
        type: 'info',
        title: updated.is_favourite ? 'Added to Favourites' : 'Removed from Favourites',
        message: `${item.file_name}`,
      })
    } catch {
      showToast({
        type: 'error',
        title: 'Error',
        message: 'Could not update favourite status.',
      })
    }
  }

  const totalPages = Math.ceil(total / (filters.pageSize || 12)) || 1

  const isAnyFilterActive =
    Boolean(filters.search) ||
    filters.category !== 'all' ||
    (filters.storageSource && filters.storageSource !== 'all') ||
    filters.favouriteOnly

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
          <span>Media Gallery & Discovery</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Intelligent visual classification, category filtering, and semantic search across connected cloud storage.
        </p>
      </div>

      {/* Filter Toolbar */}
      <MediaFilters
        filters={filters}
        onFilterChange={handleFilterChange}
        onReset={handleResetFilters}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        totalResults={total}
      />

      {/* Batch Selection Bar (Appears when items are selected) */}
      {selectedIds.length > 0 && (
        <div className="bg-indigo-900 text-white px-4 py-2.5 rounded-xl shadow-md flex items-center justify-between text-xs animate-in fade-in slide-in-from-top-2">
          <div className="flex items-center gap-3">
            <span className="font-semibold">{selectedIds.length} images selected</span>
            <button
              onClick={handleSelectAll}
              className="text-indigo-200 hover:text-white underline"
            >
              {selectedIds.length === items.length ? 'Deselect all' : 'Select all visible'}
            </button>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleBatchFavourite}
              className="bg-white/10 text-white border-white/20 hover:bg-white/20 text-xs py-1 h-8"
              leftIcon={<Heart className="w-3.5 h-3.5" />}
            >
              Add to Favourites
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setSelectedIds([])}
              className="text-indigo-200 hover:text-white text-xs py-1 h-8"
            >
              Cancel
            </Button>
          </div>
        </div>
      )}

      {/* Media Grid / List / Empty State */}
      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 overflow-hidden p-3 space-y-3">
              <Skeleton className="aspect-4/3 w-full rounded-lg" />
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-3 w-1/2" />
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        isAnyFilterActive ? (
          /* Empty Search / Filter State */
          <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3 max-w-lg mx-auto">
            <div className="w-12 h-12 rounded-2xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600 mx-auto">
              <Filter className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900">No Matching Images Found</h3>
            <p className="text-xs text-slate-500 max-w-xs mx-auto">
              No images matched your current search query or category filters. Try adjusting your search term.
            </p>
            <div className="pt-2">
              <Button variant="outline" size="sm" onClick={handleResetFilters} className="text-xs">
                Reset All Filters
              </Button>
            </div>
          </div>
        ) : (
          /* Genuine Cloud Storage Disconnected / Empty Archive State */
          <div className="bg-white rounded-2xl border border-slate-200 p-10 sm:p-14 text-center space-y-4 max-w-xl mx-auto shadow-xs">
            <div className="w-16 h-16 rounded-2xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600 mx-auto">
              <ImageOff className="w-8 h-8" />
            </div>
            <div className="space-y-1.5">
              <h3 className="text-lg font-bold text-slate-900">No Images in Archive</h3>
              <p className="text-xs sm:text-sm text-slate-500 max-w-md mx-auto leading-relaxed">
                Connect your Google Drive or Box storage to automatically index and classify images with AI.
                Original files remain safe in your cloud storage.
              </p>
            </div>

            <div className="pt-3 flex flex-wrap items-center justify-center gap-3">
              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate('/settings')}
                className="bg-blue-600 hover:bg-blue-700 text-xs"
                leftIcon={<HardDrive className="w-3.5 h-3.5" />}
              >
                Connect Google Drive
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => navigate('/settings')}
                className="text-xs border-sky-300 text-sky-700 hover:bg-sky-50"
                leftIcon={<Cloud className="w-3.5 h-3.5 text-sky-600" />}
              >
                Connect Box Storage
              </Button>
            </div>
          </div>
        )
      ) : (
        /* Image Gallery */
        <div
          className={
            viewMode === 'list'
              ? 'space-y-3'
              : 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
          }
        >
          {items.map(item => (
            <MediaCard
              key={item.id}
              item={item}
              viewMode={viewMode}
              isSelected={selectedIds.includes(item.id)}
              onToggleSelect={() => handleToggleSelect(item.id)}
              onToggleFavourite={() => handleToggleFavourite(item)}
              onOpenPreview={() => setPreviewMedia(item)}
            />
          ))}
        </div>
      )}

      {/* Pagination Bar */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between border-t border-slate-200 pt-4 text-xs">
          <span className="text-slate-500">
            Page {filters.page} of {totalPages}
          </span>
          <div className="flex items-center gap-1.5">
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page === 1}
              onClick={() => handleFilterChange({ page: (filters.page || 1) - 1 })}
              className="text-xs"
            >
              <ChevronLeft className="w-4 h-4 mr-1" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page === totalPages}
              onClick={() => handleFilterChange({ page: (filters.page || 1) + 1 })}
              className="text-xs"
            >
              Next
              <ChevronRight className="w-4 h-4 ml-1" />
            </Button>
          </div>
        </div>
      )}

      {/* AI Classification & Preview Modal */}
      {previewMedia && (
        <MediaClassificationModal
          media={previewMedia}
          isOpen={Boolean(previewMedia)}
          onClose={() => setPreviewMedia(null)}
          onSuccess={updated => {
            setPreviewMedia(null)
            refetch()
          }}
        />
      )}
    </div>
  )
}
