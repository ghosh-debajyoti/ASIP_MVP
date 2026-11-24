import { mockStore } from '../mocks/mockStore'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

export const isMockMode = (): boolean => {
  return mockStore.getMockMode()
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  if (isMockMode()) {
    throw new Error(`In mock mode: delegate endpoint ${endpoint} directly to mockStore service`)
  }

  const currentRole = localStorage.getItem('cws_current_role') || 'admin'
  const token = localStorage.getItem('cws_access_token')

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
    'X-User-Role': currentRole,
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const url = `${API_BASE_URL.replace(/\/$/, '')}/${endpoint.replace(/^\//, '')}`
  const response = await fetch(url, {
    ...options,
    headers: {
      ...headers,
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
