import { mockStore } from '../mocks/mockStore'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export const isMockMode = (): boolean => {
  // If API_BASE_URL is not provided, mock mode is active
  if (!API_BASE_URL) return true
  return mockStore.getMockMode()
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  if (isMockMode()) {
    throw new Error(`In mock mode: delegate endpoint ${endpoint} directly to mockStore service`)
  }

  const url = `${API_BASE_URL.replace(/\/$/, '')}/${endpoint.replace(/^\//, '')}`
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...options.headers,
    },
  })

  if (!response.ok) {
    const errorText = await response.text()
    let errorDetail = `Request failed with status ${response.status}`
    try {
      const parsed = JSON.parse(errorText)
      errorDetail = parsed.detail || parsed.message || errorDetail
    } catch {
      // ignore
    }
    throw new Error(errorDetail)
  }

  return response.json()
}
