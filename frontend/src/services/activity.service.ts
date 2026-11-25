import { apiClient } from './api'
import { ActivityLog, ActivityFilterParams } from '../types/activity'

export const activityService = {
  async getActivity(
    params?: ActivityFilterParams & { sortOrder?: 'asc' | 'desc'; page?: number; pageSize?: number }
  ): Promise<{ items: ActivityLog[]; total: number }> {
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.entityType && params.entityType !== 'all') query.append('entity_type', params.entityType)
    if (params?.action) query.append('action', params.action)
    if (params?.sortOrder) query.append('sort_order', params.sortOrder)
    if (params?.page) query.append('page', params.page.toString())
    if (params?.pageSize) query.append('page_size', params.pageSize.toString())

    return apiClient<{ items: ActivityLog[]; total: number }>(`/api/activity?${query.toString()}`)
  },
}
