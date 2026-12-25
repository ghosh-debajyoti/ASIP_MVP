import { auth, waitForFirebaseAuthReady } from '../lib/firebase'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  status: number
  errorCode?: string

  constructor(message: string, status: number, errorCode?: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.errorCode = errorCode
  }
}

export function buildApiUrl(endpoint: string): string {
  const cleanBase = API_BASE_URL.trim().replace(/\/$/, '')
  let cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`
  const isAbsoluteHttp = /^https?:\/\//i.test(cleanBase)
  if (isAbsoluteHttp && !cleanBase.endsWith('/api') && !cleanBase.endsWith('/api/v1')) {
    if (cleanEndpoint !== '/api' && !cleanEndpoint.startsWith('/api/')) {
      cleanEndpoint = `/api${cleanEndpoint}`
    }
  } else if (cleanBase.endsWith('/api') && (cleanEndpoint === '/api' || cleanEndpoint.startsWith('/api/'))) {
    cleanEndpoint = cleanEndpoint.slice(4) || '/'
  }
  return `${cleanBase}${cleanEndpoint}`
}

async function getFirebaseBearerToken(forceRefresh = false): Promise<string | null> {
  await waitForFirebaseAuthReady()
  if (!auth?.currentUser) {
    return null
  }
  return auth.currentUser.getIdToken(forceRefresh)
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const errorText = await response.text()
  let errorDetail = `Request failed with status ${response.status}`
  let errorCode: string | undefined
  try {
    const parsed = JSON.parse(errorText)
    errorDetail = parsed.message || parsed.detail?.message || parsed.detail || errorDetail
    errorCode = parsed.error_code || parsed.detail?.error_code
  } catch {
    const trimmed = errorText.trim()
    if (response.status >= 500 && !trimmed) {
      errorDetail = `Cannot reach backend API server (HTTP ${response.status}). Ensure FastAPI is running on port 8000.`
      errorCode = 'BACKEND_UNREACHABLE'
    } else if (trimmed && !trimmed.startsWith('<')) {
      errorDetail = trimmed.slice(0, 240)
    }
  }
  return new ApiError(errorDetail, response.status, errorCode)
}

async function executeAuthorizedFetch(
  endpoint: string,
  options: RequestInit = {},
  _retried = false
): Promise<Response> {
  const token = await getFirebaseBearerToken(false)

  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
  const headers: Record<string, string> = {
    Accept: 'application/json',
  }
  if (!isFormData) {
    headers['Content-Type'] = 'application/json'
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const url = buildApiUrl(endpoint)
  const response = await fetch(url, {
    ...options,
    headers: {
      ...headers,
      ...(options.headers as Record<string, string> | undefined),
    },
  })

  // Retry once on 401 by forcing Firebase ID token refresh if a user is active
  if (response.status === 401 && !_retried && auth?.currentUser) {
    try {
      const refreshedToken = await auth.currentUser.getIdToken(true)
      const retryHeaders: Record<string, string> = {
        ...headers,
        ...(options.headers as Record<string, string> | undefined),
        Authorization: `Bearer ${refreshedToken}`,
      }
      const retryResponse = await fetch(url, { ...options, headers: retryHeaders })
      if (retryResponse.ok) {
        return retryResponse
      }
      if (retryResponse.status === 401) {
        window.dispatchEvent(new CustomEvent('cws:unauthorized'))
      }
      throw await parseErrorResponse(retryResponse)
    } catch (err) {
      if (err instanceof ApiError) {
        throw err
      }
      window.dispatchEvent(new CustomEvent('cws:unauthorized'))
      throw err instanceof Error ? err : new ApiError('Unauthorized session.', 401, 'UNAUTHORIZED')
    }
  }

  if (!response.ok) {
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent('cws:unauthorized'))
    }
    throw await parseErrorResponse(response)
  }

  return response
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {},
  _retried = false
): Promise<T> {
  const response = await executeAuthorizedFetch(endpoint, options, _retried)
  return response.json()
}

export async function fetchAuthenticatedMediaBlob(
  endpoint: string,
  signal?: AbortSignal
): Promise<{ objectUrl: string; contentType: string }> {
  const response = await executeAuthorizedFetch(endpoint, {
    method: 'GET',
    headers: {
      Accept: 'image/*,*/*;q=0.8',
    },
    signal,
  })
  const contentType = (response.headers.get('content-type') || '').split(';', 1)[0].trim().toLowerCase()
  const blob = await response.blob()
  if (!blob || blob.size === 0) {
    throw new Error('Image response returned empty data.')
  }
  const resolvedType = contentType.startsWith('image/')
    ? contentType
    : blob.type && blob.type.startsWith('image/')
      ? blob.type
      : ''
  if (!resolvedType) {
    throw new Error(`Invalid image MIME type returned (${contentType || blob.type || 'unknown'}).`)
  }
  return {
    objectUrl: URL.createObjectURL(blob),
    contentType: resolvedType,
  }
}
