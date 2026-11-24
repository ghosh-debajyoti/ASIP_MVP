import React, { createContext, useContext, useState, useEffect } from 'react'
import { User, UserRole, UserPermissions } from '../types/user'
import { authService } from '../services/auth.service'

interface AuthContextType {
  user: User
  permissions: UserPermissions
  setRole: (role: UserRole) => void
  switchUserPersona: (user: User) => void
  logout: () => void
  refreshProfile: () => Promise<void>
}

export const KNOWN_PERSONAS: User[] = [
  {
    id: 'usr-debajyoti',
    name: 'Debajyoti Ghosh',
    full_name: 'Debajyoti Ghosh',
    email: 'debajyoti0607@gmail.com',
    role: 'admin',
    title: 'Administrator & Systems Lead',
    organisation: 'Centre for Wildlife Studies (CWS)',
    avatarInitials: 'DG',
    is_active: true,
    is_activated: true,
  },
  {
    id: 'usr-admin',
    name: 'Dr. Krithi K. Karanth',
    full_name: 'Dr. Krithi K. Karanth',
    email: 'krithi.karanth@cwsindia.org',
    role: 'admin',
    title: 'Chief Conservation Scientist & Admin',
    organisation: 'Centre for Wildlife Studies (CWS)',
    avatarInitials: 'KK',
    is_active: true,
    is_activated: true,
  },
  {
    id: 'usr-reviewer',
    name: 'Dr. V. Menon',
    full_name: 'Dr. V. Menon',
    email: 'v.menon@cwsindia.org',
    role: 'reviewer',
    title: 'Lead Ecologist & Fact Reviewer',
    organisation: 'Centre for Wildlife Studies (CWS)',
    avatarInitials: 'VM',
    is_active: true,
    is_activated: true,
  },
  {
    id: 'usr-editor',
    name: 'M. Sharma',
    full_name: 'M. Sharma',
    email: 'm.sharma@cwsindia.org',
    role: 'editor',
    title: 'Media & Outreach Coordinator',
    organisation: 'Centre for Wildlife Studies (CWS)',
    avatarInitials: 'MS',
    is_active: true,
    is_activated: true,
  },
  {
    id: 'usr-viewer',
    name: 'Authorised CWS Staff',
    full_name: 'Authorised CWS Staff',
    email: 'outreach.staff@cwsindia.org',
    role: 'viewer',
    title: 'Media Outreach Team',
    organisation: 'Centre for Wildlife Studies (CWS)',
    avatarInitials: 'AS',
    is_active: true,
    is_activated: true,
  },
]

const DEFAULT_USERS: Record<UserRole, User> = {
  admin: KNOWN_PERSONAS[0], // Debajyoti Ghosh
  reviewer: KNOWN_PERSONAS[2],
  editor: KNOWN_PERSONAS[3],
  viewer: KNOWN_PERSONAS[4],
}

function calculatePermissions(role: UserRole): UserPermissions {
  switch (role) {
    case 'admin':
      return {
        canEditMetadata: true,
        canReviewTags: true,
        canAddFacts: true,
        canApproveFacts: true,
        canSyncDrive: true,
        canManageSettings: true,
      }
    case 'reviewer':
      return {
        canEditMetadata: true,
        canReviewTags: true,
        canAddFacts: true,
        canApproveFacts: true,
        canSyncDrive: false,
        canManageSettings: false,
      }
    case 'editor':
      return {
        canEditMetadata: true,
        canReviewTags: false,
        canAddFacts: true,
        canApproveFacts: false,
        canSyncDrive: true,
        canManageSettings: false,
      }
    case 'viewer':
    default:
      return {
        canEditMetadata: false,
        canReviewTags: false,
        canAddFacts: false,
        canApproveFacts: false,
        canSyncDrive: false,
        canManageSettings: false,
      }
  }
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [role, setRoleState] = useState<UserRole>(() => {
    const saved = localStorage.getItem('cws_current_role')
    return (saved as UserRole) || 'admin'
  })

  const [user, setUser] = useState<User>(() => {
    const savedUserId = localStorage.getItem('cws_current_user_id')
    const match = KNOWN_PERSONAS.find(p => p.id === savedUserId)
    return match || DEFAULT_USERS[role] || KNOWN_PERSONAS[0]
  })

  const [permissions, setPermissions] = useState<UserPermissions>(calculatePermissions(role))

  // Refresh profile from live API if available
  const refreshProfile = async () => {
    try {
      const res = await authService.getCurrentUser()
      if (res?.user) {
        setUser(res.user)
        setRoleState(res.user.role)
        setPermissions(calculatePermissions(res.user.role))
      }
    } catch {
      // In mock/offline mode, keep local persona
    }
  }

  useEffect(() => {
    localStorage.setItem('cws_current_role', role)
    localStorage.setItem('cws_current_user_id', user.id)
    localStorage.setItem('cws_current_user_email', user.email)
    setPermissions(calculatePermissions(role))
  }, [role, user])

  const setRole = (newRole: UserRole) => {
    setRoleState(newRole)
    const persona = DEFAULT_USERS[newRole]
    if (persona) {
      setUser(persona)
    }
  }

  const switchUserPersona = (selectedUser: User) => {
    setUser(selectedUser)
    setRoleState(selectedUser.role)
    setPermissions(calculatePermissions(selectedUser.role))
  }

  const logout = () => {
    setRoleState('viewer')
    const viewer = DEFAULT_USERS.viewer
    setUser(viewer)
    localStorage.removeItem('cws_auth_token')
  }

  return (
    <AuthContext.Provider value={{ user, permissions, setRole, switchUserPersona, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
