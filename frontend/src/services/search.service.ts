import { apiClient } from './api'
import { MediaItem } from '../types/media'
import { FactItem, FactualAnswerResponse } from '../types/facts'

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

  async askQuestion(
    question: string,
    options?: {
      includeVerifiedMedia?: boolean
      verifySources?: boolean
      selectedDocumentNames?: string[]
      selectedFactIds?: string[]
    }
  ): Promise<FactualAnswerResponse> {
    return apiClient<FactualAnswerResponse>('/api/search/ask', {
      method: 'POST',
      body: JSON.stringify({
        question: question.trim(),
        include_verified_media: options?.includeVerifiedMedia ?? true,
        verify_sources: options?.verifySources ?? false,
        selected_document_names:
          options?.selectedDocumentNames && options.selectedDocumentNames.length > 0
            ? options.selectedDocumentNames
            : undefined,
        selected_fact_ids:
          options?.selectedFactIds && options.selectedFactIds.length > 0
            ? options.selectedFactIds
            : undefined,
      }),
    })
  },
}
