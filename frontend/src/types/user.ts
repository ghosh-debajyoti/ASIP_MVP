export type UserRole = 'admin' | 'reviewer' | 'editor' | 'viewer'

export interface User {
  id: string
  name: string
  email: string
  role: UserRole
  title: string
  avatarInitials: string
}

export interface UserPermissions {
  canEditMetadata: boolean
  canReviewTags: boolean
  canAddFacts: boolean
  canApproveFacts: boolean
  canSyncDrive: boolean
  canManageSettings: boolean
}
