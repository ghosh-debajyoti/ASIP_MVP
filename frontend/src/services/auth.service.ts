import { apiClient, buildApiUrl } from './api'
import { User, UserRole, UserPermissions } from '../types/user'

export interface UserCreatePayload {
  full_name: string
  email: string
  role: UserRole
  organisation?: string
  title?: string
}

export interface UserCreateResult {
  user: User
  message: string
  success: boolean
}

export interface CurrentSessionResponse {
  user: User
  permissions: UserPermissions
  success: boolean
}

export interface SystemHealthResponse {
  status: string
  app: string
  environment: string
  version: string
  success: boolean
}

export const authService = {
  async getHealth(): Promise<SystemHealthResponse> {
    const res = await fetch(buildApiUrl('/api/health'), {
      headers: { Accept: 'application/json' },
    })
    if (!res.ok) {
      throw new Error(`Health check failed with status ${res.status}`)
    }
    return res.json()
  },

  async syncFirebaseSession(explicitToken?: string): Promise<CurrentSessionResponse> {
    const headers: Record<string, string> = explicitToken
      ? { Authorization: `Bearer ${explicitToken}` }
      : {}
    return apiClient<CurrentSessionResponse>('/api/auth/firebase/sync', {
      method: 'POST',
      headers,
    })
  },

  async getCurrentUser(): Promise<CurrentSessionResponse> {
    return apiClient<CurrentSessionResponse>('/api/auth/me')
  },

  async listUsers(params?: {
    search?: string
    role?: string
    page?: number
    pageSize?: number
  }): Promise<{ items: User[]; total: number }> {
    const query = new URLSearchParams()
    if (params?.search) query.append('search', params.search)
    if (params?.role) query.append('role', params.role)
    if (params?.page) query.append('page', params.page.toString())
    if (params?.pageSize) query.append('page_size', params.pageSize.toString())
    const qs = query.toString()
    return apiClient<{ items: User[]; total: number }>(`/api/auth/users${qs ? `?${qs}` : ''}`)
  },

  async registerUser(payload: UserCreatePayload): Promise<UserCreateResult> {
    return apiClient<UserCreateResult>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async linkFirebaseAccount(userId: string): Promise<User> {
    return apiClient<User>('/api/auth/firebase/link', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId }),
    })
  },

  async updateProfile(payload: {
    full_name?: string
    title?: string
    organisation?: string
    profile_image?: string
  }): Promise<{ user: User; permissions: UserPermissions }> {
    return apiClient<{ user: User; permissions: UserPermissions }>('/api/auth/profile', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  async revokeAllSessions(): Promise<{ success: boolean; message: string }> {
    return apiClient<{ success: boolean; message: string }>('/api/auth/sessions/revoke-all', {
      method: 'POST',
    })
  },

  async updateUserRole(userId: string, role: UserRole): Promise<User> {
    return apiClient<User>(`/api/auth/users/${userId}/role`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    })
  },

  async updateUserStatus(userId: string, is_active: boolean): Promise<User> {
    return apiClient<User>(`/api/auth/users/${userId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active }),
    })
  },
}
