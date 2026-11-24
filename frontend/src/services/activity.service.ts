import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { ActivityLog, ActivityFilterParams } from '../types/activity'

export const activityService = {
  async getActivity(params?: ActivityFilterParams): Promise<{ items: ActivityLog[]; total: number }> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 100))
      return mockStore.getActivity(params)
    }
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.entityType) query.append('entity_type', params.entityType)
    if (params?.action) query.append('action', params.action)

    return apiClient<{ items: ActivityLog[]; total: number }>(`/api/activity?${query.toString()}`)
  },
}
