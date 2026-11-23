import React, { createContext, useContext, useState, useEffect } from 'react'
import { User, UserRole, UserPermissions } from '../types/user'

interface AuthContextType {
  user: User
  permissions: UserPermissions
  setRole: (role: UserRole) => void
  logout: () => void
}

const DEFAULT_USERS: Record<UserRole, User> = {
  admin: {
    id: 'usr-admin',
    name: 'Dr. Krithi K. Karanth',
    email: 'krithi.karanth@cwsindia.org',
    role: 'admin',
    title: 'Chief Conservation Scientist & Admin',
    avatarInitials: 'KK',
  },
  reviewer: {
    id: 'usr-reviewer',
    name: 'Dr. V. Menon',
    email: 'v.menon@cwsindia.org',
    role: 'reviewer',
    title: 'Lead Ecologist & Fact Reviewer',
    avatarInitials: 'VM',
  },
  editor: {
    id: 'usr-editor',
    name: 'M. Sharma',
    email: 'm.sharma@cwsindia.org',
    role: 'editor',
    title: 'Media & Outreach Coordinator',
    avatarInitials: 'MS',
  },
  viewer: {
    id: 'usr-viewer',
    name: 'Authorised CWS Staff',
    email: 'outreach.staff@cwsindia.org',
    role: 'viewer',
    title: 'Media Outreach Team',
    avatarInitials: 'AS',
  },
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

  const [user, setUser] = useState<User>(DEFAULT_USERS[role])
  const [permissions, setPermissions] = useState<UserPermissions>(calculatePermissions(role))

  useEffect(() => {
    setUser(DEFAULT_USERS[role])
    setPermissions(calculatePermissions(role))
    localStorage.setItem('cws_current_role', role)
  }, [role])

  const setRole = (newRole: UserRole) => {
    setRoleState(newRole)
  }

  const logout = () => {
    setRoleState('viewer')
  }

  return (
    <AuthContext.Provider value={{ user, permissions, setRole, logout }}>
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
