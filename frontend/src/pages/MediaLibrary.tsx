import React, { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { mediaService } from '../services/media.service'
import { MediaFilterParams } from '../types/media'
import { MediaFilters } from '../components/media/MediaFilters'
import { MediaCard } from '../components/media/MediaCard'
import { Skeleton } from '../components/ui/Skeleton'
import { Button } from '../components/ui/Button'
import { ChevronLeft, ChevronRight, ImageOff } from 'lucide-react'

export const MediaLibrary: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams()

  const [filters, setFilters] = useState<MediaFilterParams>({
    search: searchParams.get('search') || '',
    mediaType: (searchParams.get('mediaType') as any) || 'all',
    species: searchParams.get('species') || 'all',
    location: searchParams.get('location') || 'all',
    reviewStatus: (searchParams.get('reviewStatus') as any) || 'all',
    usageRights: (searchParams.get('usageRights') as any) || 'all',
    sortBy: (searchParams.get('sortBy') as any) || 'newest_capture',
    page: 1,
    pageSize: 12,
  })

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')

  // Keep searchParams synced
  useEffect(() => {
    const q = searchParams.get('search')
    if (q !== null && q !== filters.search) {
      setFilters(prev => ({ ...prev, search: q, page: 1 }))
    }
  }, [searchParams])

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['media', filters],
    queryFn: () => mediaService.getMedia(filters),
  })

  const handleFilterChange = (newFilters: Partial<MediaFilterParams>) => {
    setFilters(prev => {
      const updated = { ...prev, ...newFilters }
      // Update URL search query if search was changed
      if ('search' in newFilters) {
        if (newFilters.search) {
          searchParams.set('search', newFilters.search)
        } else {
          searchParams.delete('search')
        }
        setSearchParams(searchParams, { replace: true })
      }
      return updated
    })
  }

  const handleResetFilters = () => {
    setSearchParams({}, { replace: true })
    setFilters({
      search: '',
      mediaType: 'all',
      species: 'all',
      location: 'all',
      reviewStatus: 'all',
      usageRights: 'all',
      sortBy: 'newest_capture',
      page: 1,
      pageSize: 12,
    })
  }

  const totalPages = data ? Math.ceil(data.total / (filters.pageSize || 12)) : 1

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-cws-navy tracking-tight">Media Library</h1>
        <p className="text-sm text-cws-text-secondary mt-1">
          Search, filter, and discover wildlife photographs and video recordings from the CWS archive.
        </p>
      </div>

      {/* Filter Component */}
      <MediaFilters
        filters={filters}
        onFilterChange={handleFilterChange}
        onReset={handleResetFilters}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        totalResults={data?.total ?? 0}
      />

      {/* Media Grid / List */}
      {isLoading ? (
        <div
          className={
            viewMode === 'grid'
              ? 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
              : 'space-y-3'
          }
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton
              key={i}
              className={viewMode === 'grid' ? 'aspect-4/3 rounded-xl' : 'h-24 rounded-xl'}
            />
          ))}
        </div>
      ) : isError ? (
        <div className="bg-white rounded-xl border border-rose-200 p-8 text-center space-y-3">
          <p className="text-sm font-semibold text-rose-800">Error loading media records</p>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Retry Request
          </Button>
        </div>
      ) : data?.items.length === 0 ? (
        <div className="bg-white rounded-xl border border-cws-border p-12 text-center space-y-3">
          <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-400">
            <ImageOff className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-cws-navy">No matching media records</h3>
          <p className="text-xs text-cws-text-secondary max-w-md mx-auto">
            No photographs or videos match your current search and filter combination. Try clearing
            filters or using broader terms like "elephant" or "Bandipur".
          </p>
          <Button variant="outline" size="sm" onClick={handleResetFilters}>
            Clear All Filters
          </Button>
        </div>
      ) : (
        <div
          className={
            viewMode === 'grid'
              ? 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5'
              : 'space-y-3'
          }
        >
          {data?.items.map(item => (
            <MediaCard key={item.id} item={item} viewMode={viewMode} />
          ))}
        </div>
      )}

      {/* Pagination Controls */}
      {data && totalPages > 1 && (
        <div className="flex items-center justify-between bg-white px-4 py-3 rounded-xl border border-cws-border text-xs text-cws-text-secondary">
          <div>
            Page <strong className="text-cws-navy">{filters.page}</strong> of{' '}
            <strong className="text-cws-navy">{totalPages}</strong>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page === 1}
              onClick={() => handleFilterChange({ page: (filters.page || 1) - 1 })}
              leftIcon={<ChevronLeft className="w-4 h-4" />}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page === totalPages}
              onClick={() => handleFilterChange({ page: (filters.page || 1) + 1 })}
              rightIcon={<ChevronRight className="w-4 h-4" />}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
