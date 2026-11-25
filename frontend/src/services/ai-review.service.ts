import { apiClient } from './api'
import { MediaItem } from '../types/media'

export const aiReviewService = {
  async getPendingReviewMedia(): Promise<MediaItem[]> {
    return apiClient<MediaItem[]>('/api/ai/reviews')
  },

  async approveTag(mediaId: string, tagId: string, reviewer?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/${tagId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async rejectTag(mediaId: string, tagId: string, reviewer?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/${tagId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async addManualTag(mediaId: string, tagName: string, reviewer?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/manual`, {
      method: 'POST',
      body: JSON.stringify({ tag_name: tagName, reviewer }),
    })
  },

  async approveAllForMedia(mediaId: string, reviewer?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/approve-all`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async rejectAllForMedia(mediaId: string, reviewer?: string): Promise<MediaItem> {
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/reject-all`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },
}
