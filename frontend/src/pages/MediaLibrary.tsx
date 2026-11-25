import React, { useState, useEffect, useMemo } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { mediaService } from '../services/media.service'
import { MediaFilterParams, MediaItem } from '../types/media'
import { MediaFilters } from '../components/media/MediaFilters'
import { MediaCard } from '../components/media/MediaCard'
import { MediaClassificationModal } from '../components/media/MediaClassificationModal'
import { Skeleton } from '../components/ui/Skeleton'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Modal } from '../components/ui/Modal'
import { useAuth } from '../context/AuthContext'
import { ChevronLeft, ChevronRight, ImageOff, Lock, ExternalLink } from 'lucide-react'

export const MediaLibrary: React.FC = () => {
  const { isAuthenticated, isAuthLoading } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const [previewItem, setPreviewItem] = useState<MediaItem | null>(null)

  const [filters, setFilters] = useState<MediaFilterParams>({
    search: searchParams.get('search') || '',
    category: searchParams.get('category') || 'all',
    mediaType: (searchParams.get('mediaType') as MediaFilterParams['mediaType']) || 'all',
    reviewStatus: (searchParams.get('reviewStatus') as MediaFilterParams['reviewStatus']) || 'all',
    dateFrom: searchParams.get('dateFrom') || '',
    dateTo: searchParams.get('dateTo') || '',
    sortBy: (searchParams.get('sortBy') as MediaFilterParams['sortBy']) || 'recently_indexed',
    page: 1,
    pageSize: 12,
  })

  const [viewMode, setViewMode] = useState<'grid' | 'list'>(() => {
    const pref = localStorage.getItem('cws_pref_media_view')
    return pref === 'list' ? 'list' : 'grid'
  })

  useEffect(() => {
    const q = searchParams.get('search')
    if (q !== null && q !== filters.search) {
      setFilters(prev => ({ ...prev, search: q, page: 1 }))
    }
  }, [searchParams]) // eslint-disable-line react-hooks/exhaustive-deps

  const isCategoryFiltered = Boolean(filters.category && filters.category !== 'all')

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['media', filters, isCategoryFiltered],
    queryFn: () =>
      mediaService.getMedia({
        ...filters,
        pageSize: isCategoryFiltered ? 100 : filters.pageSize,
        page: isCategoryFiltered ? 1 : filters.page,
      }),
    enabled: isAuthenticated,
  })

  const filteredItems = useMemo(() => {
    const raw = data?.items || []
    if (!isCategoryFiltered) return raw
    const target = filters.category!.toLowerCase()
    return raw.filter(
      item =>
        item.ai_categories?.some(c => c.name.toLowerCase() === target) ||
        item.verified_tags?.some(t => t.toLowerCase() === target) ||
        item.ai_suggested_tags?.some(t => t.toLowerCase() === target)
    )
  }, [data, filters.category, isCategoryFiltered])

  const displayedTotal = isCategoryFiltered ? filteredItems.length : data?.total ?? 0
  const pageSize = filters.pageSize || 12
  const currentPage = filters.page || 1
  const totalPages = Math.max(1, Math.ceil(displayedTotal / pageSize))

  const pagedItems = isCategoryFiltered
    ? filteredItems.slice((currentPage - 1) * pageSize, currentPage * pageSize)
    : filteredItems

  const handleFilterChange = (newFilters: Partial<MediaFilterParams>) => {
    setFilters(prev => {
      const updated = { ...prev, ...newFilters }
      if ('search' in newFilters) {
        if (newFilters.search) searchParams.set('search', newFilters.search)
        else searchParams.delete('search')
        setSearchParams(searchParams, { replace: true })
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
      mediaType: 'all',
      reviewStatus: 'all',
      dateFrom: '',
      dateTo: '',
      sortBy: 'recently_indexed',
      page: 1,
      pageSize: 12,
    })
  }

  if (isAuthLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-28 rounded-2xl" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="aspect-4/3 rounded-2xl" />
          ))}
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center max-w-lg mx-auto my-12 space-y-4 shadow-subtle">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-600">
          <Lock className="w-5 h-5" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-semibold text-slate-900">Sign in to browse Media Library</h2>
          <p className="text-sm text-slate-500">
            Authentication is required to access indexed media records and AI classifications.
          </p>
        </div>
        <Link
          to="/profile"
          className="inline-flex items-center justify-center px-4 py-2 rounded-xl bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 transition-colors"
        >
          Go to Profile & Sign In
        </Link>
      </div>
    )
  }

  const hasFiltersActive = Boolean(
    filters.search ||
      isCategoryFiltered ||
      (filters.mediaType && filters.mediaType !== 'all') ||
      (filters.reviewStatus && filters.reviewStatus !== 'all') ||
      filters.dateFrom ||
      filters.dateTo
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Media Library</h1>
        <p className="text-sm text-slate-500 mt-1">
          Discover and inspect indexed images, natural-language descriptions, AI categories, and verified metadata.
        </p>
      </div>

      <MediaFilters
        filters={filters}
        onFilterChange={handleFilterChange}
        onReset={handleResetFilters}
        viewMode={viewMode}
        onViewModeChange={mode => {
          setViewMode(mode)
          localStorage.setItem('cws_pref_media_view', mode)
        }}
        totalResults={displayedTotal}
      />

      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton
              key={i}
              className={viewMode === 'grid' ? 'aspect-4/3 rounded-2xl' : 'h-24 rounded-2xl'}
            />
          ))}
        </div>
      ) : isError ? (
        <div className="bg-white rounded-2xl border border-rose-200 p-10 text-center space-y-3">
          <p className="text-sm font-semibold text-rose-800">
            {(error as Error)?.message || 'Unable to load media records from backend'}
          </p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Retry Request
          </Button>
        </div>
      ) : pagedItems.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-400">
            <ImageOff className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-slate-900">
            {hasFiltersActive ? 'No matching media records' : 'No media has been indexed yet'}
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
            {hasFiltersActive
              ? 'No media records match your current search query or filter criteria. Try adjusting filters.'
              : 'Your indexed archive is currently empty. Indexed assets from connected sources will appear here once processed.'}
          </p>
          {hasFiltersActive && (
            <Button variant="outline" size="sm" onClick={handleResetFilters}>
              Clear All Filters
            </Button>
          )}
        </div>
      ) : (
        /* Image Gallery */
        <div
          className={
            viewMode === 'list'
              ? 'space-y-3'
              : 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
          }
        >
          {pagedItems.map(item => (
            <MediaCard
              key={item.id}
              item={item}
              viewMode={viewMode}
              onPreview={setPreviewItem}
            />
          ))}
        </div>
      )}

      {pagedItems.length > 0 && totalPages > 1 && (
        <div className="flex items-center justify-between bg-white px-4 py-3 rounded-2xl border border-slate-200 text-xs text-slate-600">
          <div>
            Page <strong className="text-slate-900">{currentPage}</strong> of{' '}
            <strong className="text-slate-900">{totalPages}</strong>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage <= 1}
              onClick={() => handleFilterChange({ page: currentPage - 1 })}
              leftIcon={<ChevronLeft className="w-4 h-4" />}
            >
              <ChevronLeft className="w-4 h-4 mr-1" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage >= totalPages}
              onClick={() => handleFilterChange({ page: currentPage + 1 })}
              rightIcon={<ChevronRight className="w-4 h-4" />}
            >
              Next
              <ChevronRight className="w-4 h-4 ml-1" />
            </Button>
          </div>
        </div>
      )}

      {/* Lightbox Preview Modal */}
      {previewItem && (
        <Modal
          isOpen={Boolean(previewItem)}
          onClose={() => setPreviewItem(null)}
          title={previewItem.species_common || previewItem.file_name}
          description={previewItem.file_name}
          maxWidth="xl"
        >
          <div className="space-y-4">
            <div className="aspect-16/10 bg-slate-950 rounded-xl overflow-hidden flex items-center justify-center">
              <img
                src={previewItem.preview_url || previewItem.thumbnail_url}
                alt={previewItem.file_name}
                className="max-h-full max-w-full object-contain"
              />
            </div>

            {(previewItem.ai_wildlife_metadata?.description || previewItem.description) && (
              <p className="text-sm text-slate-600 leading-relaxed">
                {previewItem.ai_wildlife_metadata?.description || previewItem.description}
              </p>
            )}

            {previewItem.ai_categories?.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {previewItem.ai_categories.map(cat => (
                  <Badge key={cat.name} variant="info" size="sm">
                    {cat.name} ({Math.round(cat.confidence * 100)}%)
                  </Badge>
                ))}
              </div>
            )}

            <div className="flex items-center justify-between pt-3 border-t border-slate-100">
              <a
                href={previewItem.drive_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900"
              >
                <span>Open original link</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
              <Link
                to={`/media/${previewItem.id}`}
                className="px-3.5 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
              >
                Open Full Details
              </Link>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}
