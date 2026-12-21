import { apiClient } from './api'
import { buildMediaListEndpoint } from '../utils/mediaQuery'
import {
  MediaItem,
  MediaFilterParams,
  MediaFilterOptions,
  MediaSourceDetails,
  MediaRightsUpdatePayload,
  MediaRightsHistoryResponse,
  ExternalMediaExportResponse,
} from '../types/media'

export const mediaService = {
  async getMedia(params?: MediaFilterParams): Promise<{ items: MediaItem[]; total: number; page: number; page_size: number }> {
    return apiClient<{ items: MediaItem[]; total: number; page: number; page_size: number }>(
      buildMediaListEndpoint(params)
    )
  },

  async getFilterOptions(): Promise<MediaFilterOptions> {
    return apiClient<MediaFilterOptions>('/api/media/filter-options')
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
