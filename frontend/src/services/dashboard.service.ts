import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { DashboardStats } from '../types/drive'
import { MediaItem } from '../types/media'
import { FactItem } from '../types/facts'

export const dashboardService = {
  async getStats(): Promise<DashboardStats> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 80))
      return mockStore.getDashboardStats()
    }
    return apiClient<DashboardStats>('/api/dashboard/stats')
  },

  async getRecentMedia(limit = 4): Promise<MediaItem[]> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 90))
      const { items } = mockStore.getMedia({ sortBy: 'recently_indexed', pageSize: limit })
      return items
    }
    return apiClient<MediaItem[]>(`/api/dashboard/recent-media?limit=${limit}`)
  },

  async getRecentFacts(limit = 3): Promise<FactItem[]> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 90))
      const { items } = mockStore.getFacts({ sortBy: 'recently_updated', pageSize: limit })
      return items
    }
    return apiClient<FactItem[]>(`/api/dashboard/recent-facts?limit=${limit}`)
  },
}
