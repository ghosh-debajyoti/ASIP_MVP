import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { FactItem, FactFilterParams } from '../types/facts'

export const factsService = {
  async getFacts(params?: FactFilterParams): Promise<{ items: FactItem[]; total: number }> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 120))
      return mockStore.getFacts(params)
    }
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.category) query.append('category', params.category)
    if (params?.approvalStatus) query.append('approval_status', params.approvalStatus)
    if (params?.reportingPeriod) query.append('reporting_period', params.reportingPeriod)
    if (params?.sortBy) query.append('sort_by', params.sortBy)
    if (params?.page) query.append('page', params.page.toString())
    if (params?.pageSize) query.append('page_size', params.pageSize.toString())

    return apiClient<{ items: FactItem[]; total: number }>(`/api/facts?${query.toString()}`)
  },

  async getFactById(id: string): Promise<FactItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 80))
      const fact = mockStore.getFactById(id)
      if (!fact) throw new Error(`Institutional fact not found for id: ${id}`)
      return fact
    }
    return apiClient<FactItem>(`/api/facts/${id}`)
  },

  async createFact(data: Omit<FactItem, 'id' | 'approval_status' | 'created_at' | 'updated_at'>, user?: string): Promise<FactItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 150))
      return mockStore.createFact(data, user)
    }
    return apiClient<FactItem>('/api/facts', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  async updateFact(id: string, updates: Partial<FactItem>, user?: string): Promise<FactItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 150))
      const updated = mockStore.updateFact(id, updates, user)
      if (!updated) throw new Error(`Failed to update fact: ${id}`)
      return updated
    }
    return apiClient<FactItem>(`/api/facts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  async approveFact(id: string, reviewer?: string): Promise<FactItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 150))
      const approved = mockStore.approveFact(id, reviewer)
      if (!approved) throw new Error(`Failed to approve fact: ${id}`)
      return approved
    }
    return apiClient<FactItem>(`/api/facts/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },

  async markFactOutdated(id: string, reviewer?: string): Promise<FactItem> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 150))
      const outdated = mockStore.markFactOutdated(id, reviewer)
      if (!outdated) throw new Error(`Failed to mark fact outdated: ${id}`)
      return outdated
    }
    return apiClient<FactItem>(`/api/facts/${id}/mark-outdated`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })
  },
}
