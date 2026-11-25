import { apiClient } from './api'
import { DashboardStats } from '../types/drive'
import { MediaItem } from '../types/media'

export const dashboardService = {
  async getStats(): Promise<DashboardStats> {
    return apiClient<DashboardStats>('/api/dashboard/stats')
  },

  async getRecentMedia(limit = 6): Promise<MediaItem[]> {
    return apiClient<MediaItem[]>(`/api/dashboard/recent-media?limit=${limit}`)
  },
}
