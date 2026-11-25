import { apiClient } from './api'
import { MediaItem } from '../types/media'
import { FactItem } from '../types/facts'

export interface GlobalSearchResponse {
  media: MediaItem[]
  facts: FactItem[]
  total: number
  success: boolean
}

export const searchService = {
  async globalSearch(query: string, limit = 6): Promise<GlobalSearchResponse> {
    if (!query.trim()) {
      return { media: [], facts: [], total: 0, success: true }
    }
    const qs = new URLSearchParams({
      q: query.trim(),
      limit: limit.toString(),
    })
    return apiClient<GlobalSearchResponse>(`/api/search?${qs.toString()}`)
  },
}
