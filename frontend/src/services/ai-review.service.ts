import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { MediaItem } from '../types/media'

export const aiReviewService = {
  async getPendingReviewMedia(): Promise<MediaItem[]> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 100))
      const { items } = mockStore.getMedia()
      // Filter for items with pending review status or items with unreviewed tag suggestions
      return items.filter(
        item => item.review_status === 'pending' || item.detailed_tags?.some(t => t.status === 'suggested')
      )
    }
    return apiClient<MediaItem[]>('/api/ai/reviews')
  },

  async approveTag(mediaId: string, tagId: string, reviewer?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 120))
      const item = mockStore.approveMediaTag(mediaId, tagId, reviewer)
      if (!item) throw new Error('Failed to approve tag')
      return item
    }
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/${tagId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async rejectTag(mediaId: string, tagId: string, reviewer?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 120))
      const item = mockStore.rejectMediaTag(mediaId, tagId, reviewer)
      if (!item) throw new Error('Failed to reject tag')
      return item
    }
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/${tagId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async addManualTag(mediaId: string, tagName: string, reviewer?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 120))
      const item = mockStore.addManualMediaTag(mediaId, tagName, reviewer)
      if (!item) throw new Error('Failed to add manual tag')
      return item
    }
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/tags/manual`, {
      method: 'POST',
      body: JSON.stringify({ tag_name: tagName, reviewer }),
    })
  },

  async approveAllForMedia(mediaId: string, reviewer?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 180))
      const item = mockStore.getMediaById(mediaId)
      if (!item) throw new Error('Media not found')
      const pendingTags = item.detailed_tags?.filter(t => t.status === 'suggested') || []
      let lastItem = item
      for (const t of pendingTags) {
        lastItem = mockStore.approveMediaTag(mediaId, t.id, reviewer) || lastItem
      }
      return lastItem
    }
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/approve-all`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async rejectAllForMedia(mediaId: string, reviewer?: string): Promise<MediaItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 180))
      const item = mockStore.getMediaById(mediaId)
      if (!item) throw new Error('Media not found')
      const pendingTags = item.detailed_tags?.filter(t => t.status === 'suggested') || []
      let lastItem = item
      for (const t of pendingTags) {
        lastItem = mockStore.rejectMediaTag(mediaId, t.id, reviewer) || lastItem
      }
      return lastItem
    }
    return apiClient<MediaItem>(`/api/ai/reviews/${mediaId}/reject-all`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },
}
