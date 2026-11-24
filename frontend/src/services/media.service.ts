import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { MediaItem, MediaFilterParams } from '../types/media'

export const mediaService = {
  async getMedia(params?: MediaFilterParams): Promise<{ items: MediaItem[]; total: number }> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 120))
      return mockStore.getMedia(params)
    }
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.searchMode) query.append('search_mode', params.searchMode)
    if (params?.category && params.category !== 'all') query.append('category', params.category)
    if (params?.storageSource && params.storageSource !== 'all') query.append('storage_source', params.storageSource)
    if (params?.favouriteOnly) query.append('favourite_only', 'true')
    if (params?.mediaType) query.append('media_type', params.mediaType)
    if (params?.species) query.append('species', params.species)
    if (params?.location) query.append('location', params.location)
    if (params?.dateFrom) query.append('date_from', params.dateFrom)
    if (params?.dateTo) query.append('date_to', params.dateTo)
    if (params?.photographer) query.append('photographer', params.photographer)
    if (params?.programme) query.append('programme', params.programme)
    if (params?.reviewStatus) query.append('review_status', params.reviewStatus)
    if (params?.usageRights) query.append('usage_rights', params.usageRights)
    if (params?.sortBy) query.append('sort_by', params.sortBy)
    if (params?.page) query.append('page', params.page.toString())
    if (params?.pageSize) query.append('page_size', params.pageSize.toString())

    return apiClient<{ items: MediaItem[]; total: number }>(`/api/media?${query.toString()}`)
  },

  async getMediaById(id: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 80))
      const item = mockStore.getMediaById(id)
      if (!item) throw new Error(`Media record not found for id: ${id}`)
      return item
    }
    return apiClient<MediaItem>(`/api/media/${id}`)
  },

  async updateMedia(id: string, updates: Partial<MediaItem>, user?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 150))
      const updated = mockStore.updateMediaMetadata(id, updates, user)
      if (!updated) throw new Error(`Failed to update media: ${id}`)
      return updated
    }
    return apiClient<MediaItem>(`/api/media/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  async triggerAITagging(id: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 600))
      const item = mockStore.triggerAITagging(id)
      if (!item) throw new Error(`Failed to trigger AI tagging: ${id}`)
      return item
    }
    return apiClient<MediaItem>(`/api/ai/tag/${id}`, {
      method: 'POST',
    })
  },
}
