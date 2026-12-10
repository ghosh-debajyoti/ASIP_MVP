import { apiClient } from './api'
import {
  MediaItem,
  MediaFilterParams,
  MediaSourceDetails,
  MediaRightsUpdatePayload,
  MediaRightsHistoryResponse,
  ExternalMediaExportResponse,
} from '../types/media'

export const mediaService = {
  async getMedia(params?: MediaFilterParams): Promise<{ items: MediaItem[]; total: number; page: number; page_size: number }> {
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.mediaType && params.mediaType !== 'all') query.append('media_type', params.mediaType)
    if (params?.species && params.species !== 'all') query.append('species', params.species)
    if (params?.location && params.location !== 'all') query.append('location', params.location)
    if (params?.dateFrom) query.append('date_from', params.dateFrom)
    if (params?.dateTo) query.append('date_to', params.dateTo)
    if (params?.photographer) query.append('photographer', params.photographer)
    if (params?.programme) query.append('programme', params.programme)
    if (params?.reviewStatus && params.reviewStatus !== 'all') query.append('review_status', params.reviewStatus)
    if (params?.usageRights && params.usageRights !== 'all') query.append('usage_rights', params.usageRights)
    if (params?.sortBy) query.append('sort_by', params.sortBy)
    if (params?.page) query.append('page', params.page.toString())
    if (params?.pageSize) query.append('page_size', params.pageSize.toString())

    return apiClient<{ items: MediaItem[]; total: number; page: number; page_size: number }>(
      `/api/media?${query.toString()}`
    )
  },

  async getMediaById(id: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/media/${id}`)
  },

  async getMediaSource(id: string, verify = false): Promise<MediaSourceDetails> {
    const qs = verify ? '?verify=true' : ''
    return apiClient<MediaSourceDetails>(`/api/media/${encodeURIComponent(id)}/source${qs}`)
  },

  async updateMedia(
    id: string,
    updates: Partial<MediaItem> & { rights_change_reason?: string }
  ): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/media/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  async updateMediaRights(id: string, payload: MediaRightsUpdatePayload): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/media/${encodeURIComponent(id)}/rights`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async getRightsHistory(id: string): Promise<MediaRightsHistoryResponse> {
    return apiClient<MediaRightsHistoryResponse>(`/api/media/${encodeURIComponent(id)}/rights/history`)
  },

  async decideExternalUse(id: string, approved: boolean, reason?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/media/${encodeURIComponent(id)}/external-use`, {
      method: 'POST',
      body: JSON.stringify({ approved, reason }),
    })
  },

  async getExternalExport(id: string): Promise<ExternalMediaExportResponse> {
    return apiClient<ExternalMediaExportResponse>(`/api/media/${encodeURIComponent(id)}/external-export`)
  },

  async triggerAITagging(id: string, force = false): Promise<MediaItem> {
    const qs = force ? '?force=true' : ''
    return apiClient<MediaItem>(`/api/ai/tag/${id}${qs}`, {
      method: 'POST',
    })
  },
}
