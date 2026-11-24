import { apiClient, isMockMode } from './api'
import { User, UserRole } from '../types/user'
import { KNOWN_PERSONAS } from '../context/AuthContext'

export interface UserCreatePayload {
  full_name: string
  email: string
  role: UserRole
  organisation?: string
  title?: string
  password?: string
  auto_activate?: boolean
}

export interface UserCreateResult {
  user: User
  activation_token?: string
  activation_url?: string
  message: string
  success: boolean
}

export interface AuthSessionResponse {
  access_token: string
  token_type: string
  user: User
  permissions: any
  success: boolean
  message?: string
}

export const authService = {
  async getCurrentUser(): Promise<{ user: User; permissions: any }> {
    if (isMockMode()) {
      const email = localStorage.getItem('cws_current_user_email') || 'debajyoti0607@gmail.com'
      const found = KNOWN_PERSONAS.find(p => p.email === email) || KNOWN_PERSONAS[0]
      return { user: found, permissions: { canManageSettings: true } }
    }
    return apiClient<{ user: User; permissions: any }>('/api/auth/me')
  },

  async listUsers(): Promise<{ items: User[]; total: number }> {
    if (isMockMode()) {
      return { items: KNOWN_PERSONAS, total: KNOWN_PERSONAS.length }
    }
    return apiClient<{ items: User[]; total: number }>('/api/auth/users')
  },

  async registerUser(payload: UserCreatePayload): Promise<UserCreateResult> {
    if (isMockMode()) {
      const newUser: User = {
        id: `usr-${Date.now()}`,
        name: payload.full_name,
        full_name: payload.full_name,
        email: payload.email,
        role: payload.role,
        title: payload.title || 'Team Member',
        organisation: payload.organisation || 'Centre for Wildlife Studies (CWS)',
        avatarInitials: payload.full_name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase() || 'CW',
        is_active: true,
        is_activated: true,
      }
      return {
        user: newUser,
        activation_token: 'mock-act-token-12345',
        activation_url: `/activate?token=mock-act-token-12345`,
        message: 'Account created successfully in CWS SMART ARCHIVE.',
        success: true,
      }
    }
    return apiClient<UserCreateResult>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async login(email: string, password: string): Promise<AuthSessionResponse> {
    if (isMockMode()) {
      const found = KNOWN_PERSONAS.find(p => p.email.toLowerCase() === email.toLowerCase()) || KNOWN_PERSONAS[0]
      return {
        access_token: 'mock-jwt-token-12345',
        token_type: 'bearer',
        user: found,
        permissions: {},
        success: true,
      }
    }
    return apiClient<AuthSessionResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },

  async activateAccount(token: string, password: string): Promise<AuthSessionResponse> {
    if (isMockMode()) {
      return {
        access_token: 'mock-jwt-token-12345',
        token_type: 'bearer',
        user: KNOWN_PERSONAS[0],
        permissions: {},
        success: true,
      }
    }
    return apiClient<AuthSessionResponse>('/api/auth/activate', {
      method: 'POST',
      body: JSON.stringify({ token, password }),
    })
  },

  async changePassword(current_password: string, new_password: string): Promise<{ success: boolean; message: string }> {
    if (isMockMode()) {
      return { success: true, message: 'Password updated successfully in demo session.' }
    }
    return apiClient<{ success: boolean; message: string }>('/api/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
    })
  },

  async updateProfile(payload: { full_name?: string; title?: string; organisation?: string }): Promise<{ user: User }> {
    if (isMockMode()) {
      return { user: { ...KNOWN_PERSONAS[0], ...payload } }
    }
    return apiClient<{ user: User }>('/api/auth/profile', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  async updateUserRole(userId: string, role: UserRole): Promise<User> {
    if (isMockMode()) {
      const match = KNOWN_PERSONAS.find(p => p.id === userId) || KNOWN_PERSONAS[0]
      return { ...match, role }
    }
    return apiClient<User>(`/api/auth/users/${userId}/role`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    })
  },
}
