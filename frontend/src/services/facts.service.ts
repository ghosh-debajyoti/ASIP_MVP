import { apiClient } from './api'
import {
  FactCreatePayload,
  FactExtractPayload,
  FactExtractResponse,
  FactFilterParams,
  FactItem,
  FactSourceDocumentsResponse,
  FactualAnswerResponse,
} from '../types/facts'

export function buildFactsListEndpoint(params?: FactFilterParams): string {
  const qs = new URLSearchParams()
  if (params?.search?.trim()) qs.append('search', params.search.trim())
  if (params?.category && params.category !== 'all') qs.append('category', params.category)
  if (params?.approvalStatus && params.approvalStatus !== 'all') {
    qs.append('approval_status', params.approvalStatus)
  }
  if (params?.reportingPeriod?.trim()) qs.append('reporting_period', params.reportingPeriod.trim())
  if (params?.sortBy) qs.append('sort_by', params.sortBy)
  if (params?.page) qs.append('page', String(params.page))
  if (params?.pageSize) qs.append('page_size', String(params.pageSize))
  const suffix = qs.toString()
  return suffix ? `/api/facts?${suffix}` : '/api/facts'
}

export const factsService = {
  async getFacts(
    params?: FactFilterParams
  ): Promise<{ items: FactItem[]; total: number; page: number; page_size: number; success: boolean }> {
    return apiClient(buildFactsListEndpoint(params))
  },

  async getSourceDocuments(): Promise<FactSourceDocumentsResponse> {
    return apiClient<FactSourceDocumentsResponse>('/api/facts/documents')
  },

  async getFactById(id: string): Promise<FactItem> {
    return apiClient<FactItem>(`/api/facts/${encodeURIComponent(id)}`)
  },

  async createFact(payload: FactCreatePayload): Promise<FactItem> {
    return apiClient<FactItem>('/api/facts', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async extractFacts(payload: FactExtractPayload): Promise<FactExtractResponse> {
    return apiClient<FactExtractResponse>('/api/facts/extract', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async approveFact(id: string, reviewer?: string): Promise<FactItem> {
    return apiClient<FactItem>(`/api/facts/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
      body: JSON.stringify(reviewer ? { reviewer } : {}),
    })
  },

  async markOutdated(id: string, reason?: string): Promise<FactItem> {
    return apiClient<FactItem>(`/api/facts/${encodeURIComponent(id)}/mark-outdated`, {
      method: 'POST',
      body: JSON.stringify(reason ? { reason } : {}),
    })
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
    return apiClient<FactualAnswerResponse>('/api/facts/ask', {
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
